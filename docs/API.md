# API guide

How to talk to the BiletFlow API: the conventions every endpoint follows, then worked examples of
the main flows. The complete list of endpoints is in [API_REFERENCE.md](API_REFERENCE.md).

The fastest way to explore is the interactive documentation the API serves itself:

- **Swagger UI** - http://localhost:8000/docs - press **Authorize**, enter a demo account's email in
  the *username* field and its password, and every "Try it out" button then calls the API as that user.
- **ReDoc** - http://localhost:8000/redoc - the same information as a readable reference.
- **OpenAPI document** - http://localhost:8000/openapi.json (a copy is kept in `docs/openapi.json`),
  which Postman, Insomnia and code generators can import.

## Conventions

### Base address and format

All endpoints live under `/api/v1` (for example `http://localhost:8000/api/v1/events`). The only
exception is `GET /health`. Requests and responses are JSON (`Content-Type: application/json`),
except file downloads (PDF, PNG, CSV, `.ics`) and the image upload (multipart form).

### Signing in

`POST /api/v1/auth/login` returns an access token. Send it with every later request:

```
Authorization: Bearer <access_token>
```

The token is valid for 24 hours. There is nothing to call on the server to sign out - the client
simply forgets the token.

### Who may call what

| Prefix | Who |
|---|---|
| `/auth`, `GET /events`, `GET /venues`, `/promo`, `POST /orders/quote` | Anyone |
| `/users/me`, `/orders`, `/tickets`, `/support` | Any signed-in user, limited to their own data |
| `/organizer/...` | The organizer who owns the event (platform admins may also open them) |
| `/checkin/...` | The event's organizer and the Event Admins assigned to it |
| `/admin/...` | Platform admins |

### Errors

Every error has the same shape:

```json
{ "detail": "This promo code has expired", "code": "promo_expired" }
```

- `detail` is an English sentence meant for developers and logs.
- `code` is a stable identifier. The web and mobile apps look it up in their translation files to
  show the message in Kazakh, Russian or English - so **never change a code without updating the
  translations**.

| HTTP status | Meaning | Example codes |
|---|---|---|
| 400 | The request breaks a business rule | `invalid_dates`, `order_limit_exceeded`, `promo_not_applicable` |
| 401 | Not signed in, or the token expired | `not_authenticated`, `invalid_credentials` |
| 403 | Signed in, but not allowed | `forbidden`, `not_your_order` |
| 404 | The thing does not exist (or you may not know that it exists) | `not_found`, `event_not_found` |
| 409 | Valid request, but the current state does not allow it | `sold_out`, `seat_unavailable`, `paid_sales_inactive`, `promo_exhausted` |
| 422 | A field is missing or has the wrong format | `validation_error` |

Validation errors additionally list the fields:

```json
{
  "detail": "name: String should have at least 1 character",
  "code": "validation_error",
  "errors": [
    { "field": "name", "message": "String should have at least 1 character" },
    { "field": "password", "message": "String should have at least 8 characters" }
  ]
}
```

### Lists

Long lists accept `limit` and `offset` and answer with `{ "items": [...], "total": 123 }`.
Short lists (ticket types, campaigns, staff) are plain JSON arrays.

### Dates, money, ids

- Dates are ISO 8601 in UTC: `"2026-12-12T14:00:00Z"`. Show them in the event's `timezone`.
- Money is a whole number of tenge: `6000` means 6 000 ₸. `currency` is `"KZT"`.
- Ids are UUIDs. An event can be addressed by its id **or** its slug (the readable part of its web
  address, such as `jazz-evening-on-the-roof-pabgv5`).

### Simulation flag

Anything involving money carries `"is_simulation": true` (orders, payments, refunds, sales
summaries, activation). Clients must show these as demonstrations, never as real transactions.

## Worked examples

The examples use `curl` and [`jq`](https://jqlang.org)
against the demo data. Set the base address once:

```bash
B=http://localhost:8000/api/v1
```

### 1. Sign in

```bash
TOKEN=$(curl -s -X POST $B/auth/login -H 'Content-Type: application/json' \
  -d '{"email":"attendee@example.com","password":"Demo12345"}' | jq -r .access_token)
```

The full response also contains the account:

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "user": { "id": "4148...", "name": "Alia Attendee", "email": "attendee@example.com",
            "role": "attendee", "is_verified": true, "is_active": true, "locale": "ru" }
}
```

Registration is `POST /auth/register` with `name`, `email`, `password` (8-72 characters), optional
`role` (`attendee` or `organizer`) and `locale` (`kk`, `ru`, `en`). A verification link is emailed;
the link's token goes to `POST /auth/verify-email`.

### 2. Find an event

```bash
curl -s "$B/events?q=jazz" | jq '.items[] | {id, slug, title, price_from, is_on_sale}'
```

Filters: `q` (text), `category`, `city`, `date_from`, `date_to`, plus `limit` and `offset`.
`GET /events/filters` returns the categories and cities that currently have events.

```bash
EVENT=$(curl -s "$B/events?q=jazz" | jq -r '.items[0].id')
curl -s $B/events/$EVENT | jq '.ticket_types[] | {id, name, price, available, on_sale}'
TYPE=$(curl -s $B/events/$EVENT | jq -r '.ticket_types[0].id')
```

Each ticket type says whether it can be bought right now (`on_sale`) and, if not, why
(`unavailable_reason`: `sold_out`, `not_started`, `ended`, `paid_sales_inactive` or `event_closed`).

### 3. Ask the server for the price

Clients never calculate prices. They ask:

```bash
curl -s -X POST $B/orders/quote -H 'Content-Type: application/json' -d "{
  \"event_id\": \"$EVENT\",
  \"items\": [{ \"ticket_category_id\": \"$TYPE\", \"quantity\": 2 }],
  \"promo_code\": \"EARLY20\"
}" | jq
```

```json
{
  "lines": [{ "name": "Standard", "quantity": 2, "unit_price": 6000, "discount": 2400, "line_total": 9600 }],
  "quantity": 2, "subtotal": 12000, "discount_total": 2400, "total": 9600, "currency": "KZT",
  "promo": { "code": "EARLY20", "campaign_name": "Early birds", "discount_type": "percent", "discount_value": 20 }
}
```

### 4. Check out

Creating the order reserves the tickets for the checkout hold (10 minutes by default):

```bash
ORDER=$(curl -s -X POST $B/orders -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' -d "{
  \"event_id\": \"$EVENT\",
  \"items\": [{ \"ticket_category_id\": \"$TYPE\", \"quantity\": 2 }],
  \"promo_code\": \"EARLY20\",
  \"attendees\": [{ \"name\": \"Alia Attendee\" }, { \"name\": \"Dana Friend\" }]
}" | jq -r .id)
```

The order comes back with `"status": "pending"` and `expires_at`. A free order comes back
`"completed"` with its tickets straight away - there is nothing to pay.

For an **assigned-seating** event send `seat_ids` instead of `items`. The ids come from
`GET /events/{id}/seats`, which returns every seat with its status and price.

Pay with the payment simulator. `outcome` is `success` or `failure`:

```bash
curl -s -X POST $B/orders/$ORDER/pay -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' -d '{"outcome":"failure"}' | jq '{status, payments: [.payments[].status]}'
# { "status": "pending", "payments": ["failed"] }      <- no tickets; the hold is still running

curl -s -X POST $B/orders/$ORDER/pay -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' -d '{"outcome":"success"}' | jq '{status, tickets: [.tickets[] | {code, status, qr_payload}]}'
```

```json
{
  "status": "completed",
  "tickets": [
    { "code": "P6FB-KPHW", "status": "valid", "qr_payload": "BFT1.021197B9B3884938B3DB09B71A24232F.NXPVSEK54TFI5MIQMGLKEXG7" },
    { "code": "QWC7-S8UN", "status": "valid", "qr_payload": "BFT1.9A7C78A094CF4457A373F16DEBC8A32B.WQL36NVL46FT73ZTAIIOQL5M" }
  ]
}
```

`qr_payload` is the exact text inside the ticket's QR code. Abandon a pending order with
`POST /orders/{id}/cancel`.

### 5. Download tickets and the calendar entry

```bash
curl -s -H "Authorization: Bearer $TOKEN" $B/orders/$ORDER/tickets.pdf -o tickets.pdf      # all tickets, one per A4 page
TICKET=$(curl -s -H "Authorization: Bearer $TOKEN" $B/tickets | jq -r '.[0].id')
curl -s -H "Authorization: Bearer $TOKEN" $B/tickets/$TICKET/pdf -o ticket.pdf             # one ticket
curl -s -H "Authorization: Bearer $TOKEN" $B/tickets/$TICKET/qr.png -o ticket-qr.png       # just the QR image
curl -s $B/events/$EVENT/calendar.ics -o event.ics                                          # iCalendar file
curl -s $B/events/$EVENT/calendar-links | jq                                                # Google, Outlook, Office 365, Yahoo
```

### 6. Check in (what the mobile app does)

```bash
STAFF=$(curl -s -X POST $B/auth/login -H 'Content-Type: application/json' \
  -d '{"email":"staff@example.com","password":"Demo12345"}' | jq -r .access_token)

curl -s -H "Authorization: Bearer $STAFF" $B/checkin/events | jq '.[] | {id, title, stats}'    # only assigned events

QR=$(curl -s -H "Authorization: Bearer $TOKEN" $B/tickets/$TICKET | jq -r .qr_payload)
curl -s -X POST $B/checkin/events/$EVENT/scan -H "Authorization: Bearer $STAFF" \
  -H 'Content-Type: application/json' -d "{\"qr_payload\": \"$QR\"}" | jq
```

```json
{
  "result": "valid",
  "message": "Welcome! Entry recorded.",
  "ticket": { "code": "QWC7-S8UN", "status": "checked_in", "attendee_name": "Alia Attendee",
              "ticket_type": "Standard", "seat": null, "order_number": "BF-94RG6RSW" },
  "stats": { "registered": 23, "checked_in": 1, "remaining": 22 }
}
```

A scan always answers with HTTP 200; the outcome is in `result`:

| `result` | Meaning |
|---|---|
| `valid` | Genuine and unused. The entry has been recorded |
| `already_used` | The ticket was checked in before |
| `cancelled` / `refunded` | The ticket is no longer valid |
| `wrong_event` | A genuine ticket, but for another event |
| `invalid` | Not a BiletFlow ticket, or the signature does not match |
| `campaign_qr` | A promotional QR code was scanned. It never grants entry |

Send `"check_in": false` to verify without recording the entry. Other check-in endpoints: search
(`GET .../attendees?q=`), manual check-in (`POST .../tickets/{id}/check-in`), undo
(`POST .../tickets/{id}/undo`), recent activity (`GET .../recent`) and counters (`GET .../stats`).

### 7. Organizer: from draft to on sale

```bash
ORG=$(curl -s -X POST $B/auth/login -H 'Content-Type: application/json' \
  -d '{"email":"organizer@example.com","password":"Demo12345"}' | jq -r .access_token)
AUTH="Authorization: Bearer $ORG"
VENUE=$(curl -s $B/venues | jq -r '.[0].id')

# 1. Create a draft
NEW=$(curl -s -X POST $B/organizer/events -H "$AUTH" -H 'Content-Type: application/json' -d "{
  \"title\": \"API Demo Evening\", \"category\": \"Technology\", \"venue_id\": \"$VENUE\",
  \"start_at\": \"2027-03-01T13:00:00Z\", \"end_at\": \"2027-03-01T16:00:00Z\",
  \"visibility\": \"public\", \"refund_policy\": \"before_event\"
}" | jq -r .id)

# 2. Add a paid ticket type
curl -s -X POST $B/organizer/events/$NEW/ticket-types -H "$AUTH" -H 'Content-Type: application/json' \
  -d '{"name":"Standard","type":"paid","price":3000,"quantity":100,"order_limit":4}' | jq '{id, name, price}'

# 3. Paid Sales Activation: look at the checklist, then complete the two per-event steps
curl -s $B/organizer/events/$NEW/activation -H "$AUTH" | jq '{status, steps}'
curl -s -X POST $B/organizer/events/$NEW/activation/pay-fee -H "$AUTH" -H 'Content-Type: application/json' -d '{}' | jq .status
curl -s -X POST $B/organizer/events/$NEW/activation/accept-terms -H "$AUTH" | jq .status     # "active"

# 4. Publish
curl -s -X POST $B/organizer/events/$NEW/publish -H "$AUTH" | jq '{status, slug}'
```

The checklist has five steps: `paid_ticket_type`, `identity_verified`, `payout_account`, `fee_paid`,
`terms_accepted`. The demo organizer already completed the two account-level steps (identity and
payout account, both under `/users/me/...`), so only the fee and the terms remain for a new event.

A promo campaign, its QR image, sales figures and analytics:

```bash
CAMPAIGN=$(curl -s -X POST $B/organizer/events/$NEW/campaigns -H "$AUTH" -H 'Content-Type: application/json' \
  -d '{"name":"Launch","discount_type":"percent","discount_value":15,"max_redemptions":30,"code":"LAUNCH15"}' | jq -r .id)
curl -s $B/organizer/events/$NEW/campaigns/$CAMPAIGN/qr.png -H "$AUTH" -o campaign-qr.png
curl -s $B/organizer/events/$NEW/sales -H "$AUTH" | jq
curl -s "$B/organizer/events/$NEW/analytics?date_from=2026-11-01T00:00:00Z" -H "$AUTH" | jq '{capacity, revenue, attendance}'
curl -s "$B/organizer/events/$NEW/history?action=ticket_type" -H "$AUTH" | jq '.[] | {created_at, actor_name, action, description}'
```

`action` on the history endpoint filters by the beginning of the action name: `event`, `ticket_type`,
`order`, `payment`, `refund`, `promo`, `checkin`, `support`, `activation`, `staff`.

### 8. Support

```bash
CASE=$(curl -s -X POST $B/support/cases -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' -d "{
  \"category\": \"seating\", \"subject\": \"Is there step-free access?\",
  \"message\": \"One of us uses a wheelchair.\", \"order_id\": \"$ORDER\"
}" | jq -r .id)

curl -s -X POST $B/support/cases/$CASE/messages -H "Authorization: Bearer $ORG" \
  -H 'Content-Type: application/json' -d '{"body":"Yes - the lift is next to the entrance."}' | jq '{status, messages: [.messages[].body]}'
```

A case must be opened from an event, order or ticket (`event_id`, `order_id` or `ticket_id`); the
server fills in the rest of the context. An organizer writes to platform support with
`"kind": "organizer"` and needs no context. Staff change the status or assignee with
`PATCH /support/cases/{id}`.
