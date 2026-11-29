# Data model

## Conventions

- **Primary keys are UUIDs** (random 128-bit identifiers), not counters. They cannot be guessed, which
  matters for things like ticket and order links.
- **Money is a whole number of tenge** in an `INTEGER` column. There are no fractions to round.
- **Timestamps are stored in UTC** (`TIMESTAMP WITH TIME ZONE`). Each event carries its own time zone
  name (for example `Asia/Almaty`) for display.
- **Status columns are short text** (`'pending'`, `'completed'`, ...) checked by the application.
  They are readable in any database tool and adding a new value needs no special migration.
- **Counters are kept next to the thing they count** (`ticket_categories.sold`,
  `promo_campaigns.redemption_count`) and are only changed with conditional `UPDATE` statements, so
  they stay correct when many people buy at once (see [ARCHITECTURE.md](ARCHITECTURE.md), section 4.1).

## From the SRS entities to tables

| SRS entity | Table | Module | Notes |
|---|---|---|---|
| User | `users` | `users` | Role is one of attendee, organizer, event_admin, platform_admin |
| Organizer Profile | `organizer_profiles` | `users` | One per organizer; holds contact details and the simulated identity status |
| Payout Account | `payout_accounts` | `users` | Demonstration only; keeps just the last 4 characters of the number |
| Venue | `venues` | `venues` | |
| Venue Section | `venue_sections` | `venues` | Each section has a price category (VIP, Standard, Economy) |
| Row | `venue_rows` | `venues` | The Python class is called `SeatRow` |
| Seat | `seats` | `venues` | A physical seat of the venue, with the accessible flag |
| Seat Hold | `event_seats` | `events` | One row per seat **per event**: status `available`, `held`, `sold` or `unavailable`. A hold is a row with status `held`, the holding order and `held_until` |
| Event | `events` | `events` | |
| Ticket Type | `ticket_categories` | `tickets` | Name kept from the starter repository; the API and the screens call it "ticket type" |
| Order | `orders` | `orders` | |
| Order Item | `order_items` | `orders` | One line per ticket type, or one line per seat for assigned seating |
| Ticket | `tickets` | `tickets` | |
| Attendee | columns `attendee_name`, `attendee_email` on `tickets` | `tickets` | An attendee exists only as "the person named on a ticket", so a separate table would add joins and no information |
| Payment | `payments` | `orders` | Ticket purchases and activation fees; always `is_simulation = true` |
| Refund | `refunds` | `orders` | Always `is_simulation = true` |
| Check-In Record | `check_in_records` | `tickets` | One row per check-in **and** per undo, so the history is complete |
| Staff Assignment | `staff_assignments` | `events` | Which Event Admin may work at which event, and whether they may undo a check-in |
| Notification | `notifications` | `notifications` | In-app notifications; the same call also sends the email |
| Support Case | `support_cases` | `support` | Linked to the event, order and ticket it was opened from |
| Support Message | `support_messages` | `support` | |
| Promotional Campaign | `promo_campaigns` | `promos` | |
| Promo Code | `promo_codes` | `promos` | The typed code plus the opaque token used inside the Campaign QR link |
| Promo Redemption | `promo_redemptions` | `promos` | One per order that used a campaign |
| Audit Log | `audit_logs` | `audit` | Append-only |

Four tables exist in addition to the SRS list:

| Table | Why it exists |
|---|---|
| `paid_sales_activations` | The Paid Sales Activation checklist of one event (fee paid, terms accepted, active or suspended) |
| `event_reports` | "Report this event" submissions that platform admins review |
| `platform_settings` | Values a platform admin can change at runtime (activation fee, processing-fee percentage, checkout hold time) |
| `promo_campaign_ticket_categories` | Link table: which ticket types a campaign applies to (none = all) |

## How the tables relate

```mermaid
erDiagram
    users ||--o| organizer_profiles : "has"
    organizer_profiles ||--o| payout_accounts : "has"
    users ||--o{ events : "organizes"
    venues ||--o{ events : "hosts"
    venues ||--o{ venue_sections : ""
    venue_sections ||--o{ venue_rows : ""
    venue_rows ||--o{ seats : ""

    events ||--o{ ticket_categories : "offers"
    events ||--o{ event_seats : "sells seat"
    seats ||--o{ event_seats : ""
    ticket_categories ||--o{ event_seats : "prices"
    events ||--o| paid_sales_activations : ""
    events ||--o{ staff_assignments : ""
    users ||--o{ staff_assignments : "works at"

    users ||--o{ orders : "places"
    events ||--o{ orders : ""
    orders ||--|{ order_items : "contains"
    ticket_categories ||--o{ order_items : ""
    order_items ||--o{ tickets : "issues"
    orders ||--o{ payments : ""
    orders ||--o{ refunds : ""
    tickets ||--o{ check_in_records : ""

    events ||--o{ promo_campaigns : ""
    promo_campaigns ||--|| promo_codes : ""
    promo_campaigns ||--o{ promo_redemptions : ""
    orders ||--o| promo_redemptions : ""

    events ||--o{ support_cases : ""
    support_cases ||--|{ support_messages : ""
    users ||--o{ notifications : ""
    events ||--o{ audit_logs : ""
```

Representation: `||--o{` means "one to many" (one event offers many ticket types), `||--o|` means
"one to at most one" (an event has at most one activation record), `||--|{` means "one to at least
one" (an order always has at least one item).

## Life cycles

### Event

| Status | Meaning |
|---|---|
| `draft` | Being prepared. Only the organizer (and platform admins) can see it |
| `published` | Visible according to its visibility setting; tickets can be bought while sales are open |
| `unpublished` | Taken off sale. Issued tickets stay valid |
| `cancelled` | Final. All orders were refunded or cancelled; the calendar file becomes a cancellation |

Independent of the status, `is_suspended = true` (set by a platform admin) hides the event and stops
all sales.

**Visibility**: `public` events appear in search; `unlisted` events are reachable only by their link;
`private` events additionally need the access key in the link (`?access_key=...`; the organizer copies the full link from the event's overview page).

For the organizer dashboard an event is also *classified* from its dates: **Upcoming** (not started),
**Active** (between start and end), **Completed** (ended) or **Cancelled**. This is calculated when
read (`Event.event_class`), not stored.

### Order

```mermaid
stateDiagram-v2
    [*] --> pending: checkout started (inventory or seats reserved)
    pending --> completed: payment succeeded, or the total is 0
    pending --> expired: hold time ran out
    pending --> cancelled: buyer abandoned checkout
    completed --> refunded: paid order refunded in full
    completed --> cancelled: free registration cancelled
```

A free order skips `pending` in practice: it is created and completed in the same request.

### Ticket

| Status | Scanner answer | How it gets there |
|---|---|---|
| `valid` | valid | Issued when the order completes |
| `checked_in` | already used | Scanned or checked in manually; undo returns it to `valid` |
| `cancelled` | cancelled | Free registration cancelled, or the event was cancelled |
| `refunded` | refunded | The order was refunded |

### Paid Sales Activation (per event)

`pending` until all five checklist steps are done - a paid ticket type exists, identity verified
(simulation), payout account connected (simulation), activation fee paid (simulation), terms accepted -
then `active`. A platform admin can set it to `suspended`, which blocks paid checkout for that event
only; free ticket types keep working.

### Support case

`open` → `in_progress` → `waiting_for_customer` → `resolved`, in any order the staff chooses. Two
changes happen by themselves: the first staff reply moves an open case to `in_progress`, and a reply
from the requester to a waiting or resolved case moves it back to `in_progress`. `kind` says who the case is between:
`attendee` (attendee ↔ the event's organizer team) or `organizer` (organizer ↔ platform admins). An
attendee case can be *escalated*, which also lets platform admins see and answer it.

