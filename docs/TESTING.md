# Testing

| Area | Tool | How many | Command |
|---|---|---|---|
| API | pytest + FastAPI TestClient | 64 tests in 10 files | `pytest` |
| API, concurrency | the same suite on PostgreSQL | 2 of the 64 run only here | `TEST_DATABASE_URL=... pytest` |
| Backend style | ruff | - | `ruff check app tests scripts` |
| Database schema | Alembic | - | `alembic upgrade head && alembic check` |
| Web app | vue-tsc (type check), Vite build, translation check | 727 keys × 3 languages | `npm run build && npm run i18n:check` |
| Mobile app | flutter analyze, flutter test | 13 tests | `flutter analyze && flutter test` |

GitHub Actions runs all rows on every push and pull request (`.github/workflows/ci.yml`).

## API tests

### Running

```bash
pip install -r requirements-dev.txt
pytest                         # everything, on an in-memory SQLite database - no set-up needed
pytest tests/test_checkout.py  # one file
pytest -k promo                # every test whose name contains "promo"
pytest -x -q                   # stop at the first failure, short output
```

SQLite keeps the feedback loop fast, but it cannot run two transactions at the same moment, so the
two tests that prove "no double selling under concurrent checkout" are skipped there. Before a
release - and in CI - run the suite on PostgreSQL as well:

```bash
docker compose up -d db
docker compose exec db createdb -U biletflow biletflow_test
TEST_DATABASE_URL=postgresql+psycopg2://biletflow:biletflow@localhost:5432/biletflow_test pytest
```

The tests create and drop their own tables in that database; they never touch the `biletflow`
database with your demo data.

### How the tests are built

- `tests/conftest.py` prepares the environment: test database, emails collected in memory instead
  of being sent, and a `client` fixture (a fake browser that calls the API in-process). Every test
  starts with empty tables and an empty mailbox.
- `tests/helpers.py` has small builders so a test reads like a story: `signup`, `login`,
  `make_venue`, `make_event`, `activate_paid_sales`, `paid_event`, `buy`.
- Tests go **through the HTTP API**, not around it. That checks routing, permissions, validation and
  business rules together - exactly what a client experiences.

A complete test, from `tests/test_checkin.py`:

```python
def test_campaign_qr_is_never_accepted_as_a_ticket(client):
    """Success criterion: the scanner rejects Campaign QR codes while accepting ticket QR codes."""
    organizer, staff, event = _staffed_event(client, paid=True)
    campaign = client.post(f"{API}/organizer/events/{event['id']}/campaigns", headers=organizer, json={
        "name": "Promo", "discount_type": "percent", "discount_value": 10}).json()
    result = _scan(client, staff, event, campaign["link"])
    assert result["result"] == "campaign_qr" and result["ticket"] is None and result["stats"]["checked_in"] == 0
    assert _scan(client, staff, event, campaign["code"])["result"] == "invalid"
```

`_staffed_event` and `_scan` are two small helpers at the top of that file: the first creates an event
with an assigned Event Admin, the second posts a QR text to the scan endpoint.

### Testing files

| File | Tests | Covers |
|---|---|---|
| `test_auth.py` | 9 | Registration and verification email, duplicate email, sign-in, password reset link (single use), no account enumeration, token purposes, roles, becoming an organizer, suspended accounts |
| `test_events.py` | 11 | Create and publish (use case 1 of the SRS), publication rules, date validation, public / unlisted / private, search filters, ownership, unpublish, ticket-type rules, duplication (use case 12), dashboard groups, reporting an event |
| `test_checkout.py` | 9 | Free registration with email and PDF, inventory limits, event capacity, paid sales blocked before activation, the activation checklist (use case 2), paid checkout with a declined and a successful simulated payment (use case 3), expired holds, sales windows, order privacy |
| `test_seating.py` | 7 | Seat map contents, seat-map publication rule, hold → sold → stored on the ticket (use case 8), hold expiry, lock after sales, **concurrent seat checkout**, **concurrent general-admission checkout** |
| `test_promos.py` | 5 | Campaign QR link applies the discount and attributes the order (use case 10), fixed discounts capped at the price, redemption limit and its release, clear rejection reasons, QR image and duplicate codes |
| `test_checkin.py` | 6 | Scan once and undo (use case 4), forged and foreign codes, Campaign QR never accepted, cancelled and refunded tickets, staff permissions, manual search and check-in |
| `test_refunds.py` | 4 | Organizer refund (use case 5), refund policy, cancelling free registrations, cancelling an event |
| `test_support.py` | 3 | Attendee ↔ organizer conversation (use case 9), access control, organizer ↔ platform support |
| `test_analytics_admin.py` | 5 | Analytics totals add up (use case 11), history timeline and filters, admin suspends an event, admin suspends paid sales only, admin overview / search / settings / exports |
| `test_tickets_calendar.py` | 5 | Tamper-resistant QR payload, printable PDF and QR image (use case 7), calendar export incl. cancellation (use case 6), update notifications, image upload |
| `test_config.py` | 1 | select database driver |
| `test_mailer.py` | 1 | resend sends email content and attachments |
| `conftest.py` | 1 | Prepares BiletFlow backend for automated testing. |
| `helpers.py` | 7 | Testing helpers |

[REQUIREMENTS_TRACEABILITY.md](REQUIREMENTS_TRACEABILITY.md) links every SRS requirement to its tests.

## Web app checks

```bash
cd frontend
npm run type-check     # vue-tsc: every component against the TypeScript types in src/types.ts
npm run build          # type check + production build
npm run i18n:check     # every translation key exists in en, ru and kk; every key used in code exists
```

## Mobile app checks

```bash
cd mobile
flutter analyze        # static analysis
flutter test           # 13 tests
```

- `test/api_test.dart` (7 tests) - the API client against a fake HTTP server: the token is stored and
  sent, the scan request carries the exact QR text, a Campaign QR answer never admits, unknown answers
  count as invalid, server and network errors are mapped to codes, search handles Cyrillic.
- `test/app_test.dart` (6 tests) - all three languages have the same texts, every scan outcome has a
  title, hint and look, the session survives a restart, and three widget tests: sign-in leads to the
  assigned events, a wrong password shows a translated error, a scanned promo code is clearly refused.

The camera itself cannot be tested automatically; see the checklist below.

## Manual checklist

Run through this on real devices before a demonstration. Start from fresh demo data.

### Tickets on paper

- [ ] Download a ticket PDF and print it on A4 **in black and white**.
- [ ] The event name, date and time, venue, ticket type, attendee name, ticket code and (for the
      Nauryz Gala Concert) section / row / seat are readable.
- [ ] No payment details appear on it.
- [ ] The check-in app reads the QR code from the paper at arm's length.

### Check-in app on a phone (Android and iOS)

- [ ] Sign in as `staff@example.com`; only assigned events are listed.
- [ ] The camera permission prompt appears; after allowing, the preview is shown.
- [ ] Scan a valid ticket from another screen → *Valid ticket*; the counter increases.
- [ ] Scan it again → *Already used* with the time of the first check-in.
- [ ] Scan a Campaign QR code → *Promo code, not a ticket*.
- [ ] Scan any other QR code (a Wi-Fi code, a web link) → *Not a valid ticket* or *Promo code*.
- [ ] Refund an order in the web app, scan its ticket → *Refunded ticket*.
- [ ] Scan a ticket of a different event → *Ticket for another event*.
- [ ] *Find attendee* → check in manually → *Undo check-in*.
- [ ] Switch the phone to airplane mode and scan → a clear "server cannot be reached" message.
- [ ] A valid scan answers within about two seconds on venue Wi-Fi or mobile data.
- [ ] Switch the language to Kazakh and Russian; nothing is cut off.

### Web app in real browsers

- [ ] Chrome, Firefox, Safari, and one phone browser: home page, event page, seat map, checkout.
- [ ] Seat map with the keyboard only: Tab reaches seats, Enter selects, the selection is announced.
- [ ] Zoom the browser to 200 %: nothing overlaps on the event page and at checkout.
- [ ] Add to calendar: the `.ics` file opens in the calendar app with the right local time; after
      cancelling the event, the new file removes the entry.

### Email

- [ ] In Mailpit: verification, ticket delivery (PDF + calendar attachment), declined payment,
      refund, event update, event cancellation, support reply.
