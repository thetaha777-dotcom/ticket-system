# Architecture

How BiletFlow is put together, why it is built this way, and which open questions of the SRS were
decided.

## 1. The system at a glance

```mermaid
flowchart LR
    subgraph Clients
        W["Web app (Vue 3)<br/>attendee · organizer · platform admin"]
        M["Check-in app (Flutter)<br/>Event Admin"]
    end
    subgraph Server
        A["API (FastAPI)<br/>one process, modules per feature"]
        D[("PostgreSQL 16")]
        F["media/ folder<br/>event images"]
    end
    S["SMTP server<br/>(Mailpit in the demo)"]

    W -- "HTTPS + JSON, Bearer token" --> A
    M -- "HTTPS + JSON, Bearer token" --> A
    A --> D
    A --> F
    A -- "emails with PDF ticket<br/>and calendar file" --> S
```

There is **one backend** (the SRS asks for a single primary backend implementation and no
microservices). Both clients talk to the same REST API under `/api/v1`. The API is the only thing
that reads or writes the database, and it is the only place where prices, discounts, availability and
ticket validity are decided - the clients display what the server calculated.

Deployment is four containers defined in `docker-compose.yml`: `db` (PostgreSQL), `api` (FastAPI),
`web` (nginx serving the built Vue app) and `mail` (Mailpit, a mailbox that catches every email).

## 2. Technology choices and rationale

| Choice | Rationale |
|---|---|
| **Python + FastAPI** | FastAPI generates interactive API documentation from the code, validates every request against typed schemas, and needs very little boilerplate - which matters for a 10-12 week term. |
| **PostgreSQL** | The data is strongly relational (orders → items → tickets → seats) and the hardest requirement - never selling the same seat or the last ticket twice - needs real transactions, row locks and conditional updates. PostgreSQL gives these out of the box; a document database would require building them by hand. |
| **SQLAlchemy 2 + Alembic** | Tables are described once as Python classes; Alembic records every schema change as a migration file so each teammate's database can be brought to the same state with one command. |
| **Vue 3 + TypeScript + Vite** | Single-file components keep template, logic and style of a screen together. TypeScript catches mismatches with the API at build time. |
| **Tailwind CSS 4** | Design tokens (colours, fonts) live in one place: `frontend/src/styles.css`. |
| **Flutter** | One code base produces the Android and the iOS app, and camera scanning is covered by the well-maintained `mobile_scanner` package. |
| **Simulated payments** | The SRS allows "a clearly labelled internal simulation". It needs no merchant account, cannot move real money by accident, and lets a demo show both a successful and a declined payment on demand. |
| **Docker Compose** | Required by the SRS for the demonstration deployment. |

Things the SRS suggests that were intentionally simplified: uploaded images are stored in a local
folder (`media/`) instead of S3-compatible storage, and email goes through plain SMTP instead of a
transactional email provider. Both sit behind one small module each (`app/shared/uploads.py`,
`app/shared/mailer.py`).

## 3. Backend structure

```
app/
  main.py            creates the FastAPI app, registers routers and error handlers
  core/              config.py (settings), database.py (engine, session, base class), security.py
  shared/            code used by several modules: errors, mailer, QR, PDF, calendar, uploads
  <module>/          one folder per feature area
      models.py      database tables                        (SQLAlchemy)
      schemas.py     what a request / response looks like   (Pydantic)
      services.py    the business rules                     (plain Python functions)
      routes.py      the HTTP endpoints                     (FastAPI router)
```

A request travels **route → service → model**. Routes are thin: they declare the URL, who may call
it and which schema goes in and out, then call one service function. All rules live in services, so
they can be reused (the demo-data script `app/seed.py` calls the same services as the API) and tested.

Modules: `auth`, `users`, `venues`, `events`, `tickets`, `orders`, `activation`, `promos`,
`checkin`, `support`, `notifications`, `audit`, `analytics`, `admin`.

## 4. How the difficult parts work

### 4.1 atomic reservations

"Atomic" means the check ("is it still free?") and the change ("it is mine now") happen as one
indivisible database step, so two buyers cannot both pass the check.

Creating an order (`app/orders/services.py`, `create_order`) does this inside one transaction:

1. Lock the event row (`SELECT ... FOR UPDATE`). Two checkouts for the same event now run one after
   the other for the few milliseconds the reservation takes.
2. **General admission** - one conditional update per ticket type:

   ```sql
   UPDATE ticket_categories SET reserved = reserved + :q
   WHERE id = :id AND quantity - sold - reserved >= :q
   ```

   If no row was changed, there were not enough tickets left and the order is refused (`sold_out`).
3. **Assigned seating** - one conditional update per seat:

   ```sql
   UPDATE event_seats SET status = 'held', held_until = :deadline, order_id = :order
   WHERE id = :seat AND (status = 'available' OR (status = 'held' AND held_until < now()))
   ```

   If no row was changed, somebody else has the seat (`seat_unavailable`).
4. A promo code is reserved the same way: `redemption_count` is increased only while it is still
   below `max_redemptions` (`promo_exhausted` otherwise). A cancelled or expired order gives the
   redemption back.

The order is now `pending` and holds its tickets or seats for 10 minutes (the *checkout hold*,
configurable by a platform admin). Paying turns `reserved` into `sold` and `held` into `sold`, and
only then are tickets created. A failed payment leaves the order pending so the buyer can try again
within the hold. If the hold runs out the order becomes `expired` and everything is released - this
is checked whenever availability is read and additionally every 30 seconds by a background loop
started in `app/main.py`.

Two automated tests fire many simultaneous checkouts at PostgreSQL and assert that exactly one wins
a seat and that general admission never exceeds its quantity (`tests/test_seating.py`).

### 4.2 Tamper-resistant ticket QR codes

A ticket QR code contains `BFT1.<ticket id>.<signature>`:

- `BFT1` - a fixed prefix ("BiletFlow Ticket, format 1").
- the ticket's id, a random 128-bit identifier written as 32 hexadecimal characters.
- the first 15 bytes of an HMAC-SHA256 of that id, computed with the server's `SECRET_KEY`, in base32.

Nobody without the secret key can produce a valid signature, so a made-up or edited code is rejected
before the database is even asked (`app/core/security.py`, `parse_ticket_qr`). The code holds no
personal data and no status: the scanner always asks the server, so a ticket refunded a minute ago is
refused. The payload uses only capital letters, digits and dots, which lets the QR code use its
compact "alphanumeric" mode - larger squares, easier to scan from paper. The PDF ticket, the email
and the web page all show the same code, so a printed and a digital copy are one admission.

### 4.3 Check-in exactly once

Scanning (`app/checkin/services.py`, `scan`) verifies the signature, loads the ticket, checks that it
belongs to the selected event and then runs

```sql
UPDATE tickets SET status = 'checked_in', checked_in_at = now() WHERE id = :id AND status = 'valid'
```

Only one of two simultaneous scans can change the row; the other is told `already_used`. The possible
answers are `valid`, `already_used`, `cancelled`, `refunded`, `invalid`, `wrong_event` and
`campaign_qr`. Undo (if the staff member was given that permission) puts the ticket back to `valid`
and is recorded like the check-in itself.

### 4.4 Campaign QR codes are not tickets

A Campaign QR code is an ordinary web link: `https://<site>/e/<event-slug>?c=<token>`. The token is
random and opaque - it says nothing about the discount. Opening the link shows the event page; the
web app sends the token to the server, which answers with the promo code if the campaign is still
valid. The discount itself is always calculated by the server when the price is quoted and again when
the order is created.

The scanner endpoint rejects anything that looks like a link (`campaign_qr`), and a link could never
pass the signature check anyway. The image is also visually different: teal instead of black, with a
"% PROMO ... NOT A TICKET" frame.

### 4.5 Simulations

| Real-world step | What the MVP does | Where it is labelled |
|---|---|---|
| Card payment | The buyer presses "Pay ... (simulate success)" or "Simulate a declined payment"; the server records a `Payment` row with `is_simulation = true` | Checkout page, order page, emails, admin payments list |
| Activation fee | One click records a simulated payment of the fee | Activation checklist |
| Identity verification | One click marks the organizer profile as verified | Organizer profile |
| Payout account | A form connects a demonstration account; only the last 4 characters of the number are stored | Organizer profile |
| Refund | Recorded as a `Refund` row with `is_simulation = true`; tickets become invalid | Orders, emails |

### 4.6 Notifications and email

`notify()` in `app/notifications/services.py` stores an in-app notification and queues an email. The
email is sent only **after the database transaction has committed**, so a failed checkout can never
send a "your tickets" email. Ticket emails attach the PDF tickets and the calendar file. Where emails
go is a setting (`EMAIL_BACKEND`): to an SMTP server, to the server log, or to an in-memory list for
the tests.

### 4.7 Audit log and event history

`record()` in `app/audit/services.py` appends a row to `audit_logs` (who, when, what, which entity,
short description) for every organizer and admin action, every payment and refund, every check-in and
undo. There is no endpoint that edits or deletes these rows. The organizer's "History" tab and the
admin's "Audit log" read the same table with different filters.

### 4.8 Analytics

All figures are SQL aggregations over the authoritative tables (orders, order items, tickets,
refunds, promo redemptions, check-in records) in `app/analytics/services.py`. They are read-only
queries and are never part of the checkout transaction, so a heavy dashboard cannot slow down a sale.

### 4.9 Languages, currency and time

- The web app and the mobile app are translated into Kazakh, Russian and English. Server error
  responses carry a stable machine code (`"code": "sold_out"`) that the clients translate.
  Texts produced by the server itself - emails, in-app notification texts and the labels on the PDF
  ticket - are in English only (see section 8).
- Money is stored as whole tenge in integer columns (no rounding errors). The currency code is a
  setting and is returned with every price.
- All timestamps are stored in UTC. Each event has its own time zone (default `Asia/Almaty`), which
  is used on tickets, in emails and in calendar files.

## 5. Security

| Topic | What is done |
|---|---|
| Passwords | Hashed with bcrypt (never stored or logged in readable form); 8 to 72 characters |
| Sign-in | JSON Web Token valid for 24 hours, sent as `Authorization: Bearer <token>` |
| Email verification and password reset | Separate short-lived tokens with a `purpose` claim, so a login token cannot be used as a reset link; a reset link stops working once the password changed |
| Roles | `attendee`, `organizer`, `event_admin`, `platform_admin`; every route states who may call it |
| Ownership | Organizer routes load the event through one shared check (`managed_event`): it must be yours (or you are a platform admin). Orders, tickets and support cases are checked against the requester in the same way |
| Card data | Never requested, transmitted or stored |
| Payout account | Only the last 4 characters of the account number are kept in the database |
| Uploads | Images only (JPEG, PNG, WebP), verified by actually decoding them, size-limited, stored under random names |
| Secrets | Read from environment variables; `.env` is git-ignored; the API refuses to start in production with the default secret key |

## 6. Backup and recovery

The database holds everything except uploaded images. With the Docker deployment:

```bash
# Back up the database into a dated file
docker compose exec -T db pg_dump -U biletflow -d biletflow --format=custom > backup-$(date +%F).dump

# Back up uploaded images
docker compose cp api:/code/media ./media-backup

# Restore into a running, empty database
docker compose exec -T db pg_restore -U biletflow -d biletflow --clean --if-exists < backup-2026-11-21.dump
docker compose cp ./media-backup/. api:/code/media
```
