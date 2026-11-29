# User guide

What each kind of user can do in BiletFlow and where to find it. Screen and button names are given
as they appear in the English interface; the web app and the mobile app are also available in Kazakh
and Russian (language switch in the top bar).

> BiletFlow is an academic project. **Payments, refunds, identity checks and payouts are
> simulations** - no real money moves and no card details are ever asked for.

| Role | Uses | Gets the role by |
|---|---|---|
| [Attendee](#attendee) | Web app | Creating an account |
| [Organizer](#organizer) | Web app → **Organize** | Choosing "Organize events" at registration, or creating an organizer profile later |
| [Event Admin](#event-admin-mobile-app) | Mobile app *BiletFlow Check-in* | Being added by an organizer under **Check-in staff** |
| [Platform Admin](#platform-admin) | Web app → **Admin** | The demo data creates one. Another admin can grant the role through the API (`PATCH /api/v1/admin/users/{id}`); the admin screens have no role editor |

---

## Attendee

### Create an account and sign in

1. **Create account** (top right) → enter your name, email and a password of at least 8 characters.
2. Open the confirmation email and follow the link. (In the demo deployment all emails arrive in the
   Mailpit mailbox at http://localhost:8025.)
3. Forgot the password? **Sign in → Forgot your password?** sends a reset link that works once and
   expires after 30 minutes.

Browsing events needs no account. You are asked to sign in when you continue to checkout.

### Find an event

The home page lists upcoming public events. Search by event or venue name, and filter by **City** and
**Category**. Each card shows the date, venue and the lowest price ("Free" or "from 6 000 ₸").

### Register for a free event

1. Open the event and choose the number of tickets with **+** and **−**.
2. **Register for free** → check your details, optionally give a name for each ticket → confirm.
3. The tickets appear immediately and are also emailed to you with a PDF attached.

### Buy tickets for a paid event

1. Choose the tickets. Have a promo code? Enter it under **Promo code** → **Apply**; the discount and
   new total are shown before you continue.
2. **Continue to checkout** → check your details → **Continue to payment**.
3. Your tickets are now held for you; a countdown shows the time left (10 minutes by default).
4. On the **Demonstration payment** panel choose **Pay ... (simulate success)**. To see what a
   failed payment looks like choose **Simulate a declined payment** - no tickets are issued and you
   can try again while the hold lasts.

If the countdown reaches zero the tickets are released and you start again with
**Choose tickets again**.

### Choose seats (events with assigned seating)

The event page shows a seat map instead of quantity buttons.

- Click free seats to select them; click again to deselect. The price list updates as you choose.
- Every seat state has a colour **and** a symbol, explained in the legend: Available, Selected,
  Held by another buyer, Sold, Not on sale, Accessible seat.
- Seats can also be reached with the keyboard (Tab to a seat, Enter or Space to select).
- Selected seats are held for you once you continue to payment.

### Arriving through a Campaign QR code

Scanning a promotional QR code from a poster opens the event page with the promo code already
applied. You see the code, the discount and the reduced total before paying. A Campaign QR code is
**not** a ticket and will be refused at the entrance.

### Your tickets

- **My tickets** shows every ticket with its QR code. Show the QR code on your phone at the entrance.
- **Download PDF to print** gives an A4 page with the event, date, venue, ticket type, your name,
  seat (if any), ticket code and a large QR code that scans from paper, also in black and white.
- The printed and the on-screen ticket are the same ticket: it admits one person once.
- A ticket's status is shown on it: valid, checked in, cancelled or refunded.

### Add the event to your calendar

On the event page and on your order: **Add to calendar** offers Google Calendar, Outlook, Office 365
and Yahoo, plus **Download .ics file** for Apple Calendar and others. BiletFlow never asks for access
to your calendar. If the organizer later changes the time, download the file again and your calendar
replaces the old entry.

### Orders, cancellations and refunds

- **My orders** lists everything you ordered; open an order for its tickets and payment summary.
- A **free registration** can be cancelled by you: open the order → **Cancel my registration**.
- A **paid order** is refunded by the organizer according to the event's refund policy (shown on the
  event page under *Refunds*). Ask through **Support** from the order page.
- If the organizer cancels the event, paid orders are refunded automatically and you are notified.

### Get help

On an event, order or ticket page press **Ask for help**. Choose a topic, write your message and
send it; the event, order and ticket are attached automatically. The organizer's reply appears under
**Support** and arrives by email. It is not a live chat - answers may take a while.

### Report an event

**Report this event** at the bottom of an event page sends your reason to the platform team.

### Account

Under **Account** (your name in the top bar): change your name, preferred language and password,
re-send the confirmation email, read your notifications, and **Become an organizer**.

---

## Organizer

Everything is under **Organize** in the top bar.

### Set up your organizer profile

**Organize → Organizer profile**: the name and contact details attendees will see. Creating events
and giving out free tickets needs nothing more. To sell paid tickets, two one-time steps are on the
same page (both are simulations):

- **Verify identity (simulation)** - approved at once.
- **Connect payout account** - enter any demonstration value; only the last 4 characters are kept.
  *Do not enter a real account number.*

### Create an event

1. **Create event** → fill in the title, category, description and images (the first image is the cover).
2. **When and where**: choose a venue or add a **New venue** (tick *Use the predefined seat map* if
   you want assigned seats), set the time zone, start and end. Optionally limit when registration
   opens and closes.
3. **Access and rules**:
   - **Visibility** - *Public* (listed in search), *Unlisted* (only people with the link),
     *Private* (only people with the invitation link, which contains an access key).
   - **Capacity** - an optional cap across all ticket types.
   - **Seating** - *General admission* or *Assigned seats*.
   - **Refund policy** - *No refunds*, *Refundable until the event starts*, or *Refundable at any time*.
4. **Create draft**. A draft is visible only to you.

### The event's sections

Opening an event shows tabs:

| Tab | What you do there |
|---|---|
| **Overview** | Publish, unpublish, preview, edit, duplicate or cancel; copy the public or invitation link; see sales and money at a glance |
| **Ticket types** | Create free and paid ticket types; see available / reserved / sold / refunded / checked-in counts |
| **Seat map** | For assigned seating: choose which ticket type (price) each section is sold at and block individual seats |
| **Orders** | Search orders; refund a paid order or cancel a free registration |
| **Attendees** | Search the attendee list; **Export CSV** |
| **Promo codes** | Create campaigns, get the Campaign QR code, see redemptions and revenue |
| **Check-in staff** | Give people access to the mobile check-in app for this event |
| **Paid sales** | The activation checklist for selling paid tickets |
| **Analytics** | Capacity, revenue, sales over time, ticket types, campaigns, attendance |
| **History** | A timeline of everything that happened to the event |
| **Support** | Requests from attendees of this event |

### Ticket types

**Add ticket type** → name, kind (Free or Paid), price in ₸, quantity, **Max per order**, optional
sales start and end. **Hide** removes a type from the event page without deleting it. A type that has
been sold cannot be deleted - hide it instead.

With assigned seating the quantity is set automatically to the number of seats priced with that type.

### Seat map (assigned seating)

The predefined layout is a concert hall with three sections: VIP, Parterre and Balcony (152 seats).
For each section choose the ticket type it is sold as, or *Closed, not on sale*. Click single seats
under **Blocked seats** to take them off sale (equipment, reserved guests). **Save seat map**. The
map is locked once seats have been reserved or sold.

### Publish

**Overview → Publish**. Publishing needs a confirmed email address, at least one visible ticket type
and, for assigned seating, a saved seat map. **Preview** shows the event page exactly as attendees
will see it, before publication. **Unpublish** takes the event off sale; issued tickets stay valid.

### Sell paid tickets: Paid sales activation

Free tickets always work. Paid tickets can be bought only after the checklist under **Paid sales** is
complete **for that event**:

1. The event has a paid ticket type.
2. Identity verified (on your organizer profile).
3. Payout account connected (on your organizer profile).
4. Activation fee paid - **Pay 5 000 ₸ (simulate success)**.
5. Terms accepted.

Until then paid ticket types are shown on the event page but cannot be bought. A platform admin can
suspend paid sales of an event; the reason is shown on this tab.

### Promo codes and Campaign QR codes

**Promo codes → Create campaign**: a name, a percentage or a fixed amount off each ticket, optional
validity dates, an optional maximum number of redemptions (orders), and optionally the ticket types
it applies to. Leave the code empty to have one generated.

Each campaign has a **Campaign QR code** (download as PNG) and a link to copy. Print it on posters;
scanning opens your event with the code applied. It looks different from a ticket QR code on purpose
and never admits anyone. The campaign card shows link visits, redemptions, orders, tickets, gross
revenue, discounts given and net revenue. **Disable** stops a code immediately.

### Orders, refunds and cancellations

- **Orders → Refund** refunds a paid order in full (simulation) if the event's refund policy allows
  it. The tickets become invalid, return to sale, and the attendee is notified.
- **Orders → Cancel** cancels a free registration.
- **Overview → Cancel event** cancels the whole event: every paid order is refunded, every free
  registration cancelled, and all ticket holders are notified with a cancellation calendar file.
  This cannot be undone.

### Check-in staff

**Check-in staff → Add an event admin**: enter the email of a person who already has a BiletFlow
account, and decide whether they **may undo an accidental check-in**. They are notified and see the
event in the mobile app. You can always check attendees in yourself with your own account.

### Analytics

The **Analytics** tab shows, for a date range and optionally one ticket type:

- capacity, tickets sold, remaining and percentage sold;
- gross sales, discounts, refunds and net revenue in ₸ (demonstration figures);
- tickets sold per day and net revenue per day (chart, or **Show as table**);
- a comparison by ticket type;
- each promo campaign's redemptions, tickets and revenue;
- checked-in attendees, absentees and the attendance percentage.

All figures come from BiletFlow's own orders, tickets and check-ins. Attendees are never asked for
extra information.

### Past events and history

**My events** groups events into Upcoming, Active, Drafts, Completed and Cancelled. Completed and cancelled
events keep all their orders, tickets, refunds, check-ins, campaigns, support requests and analytics.

- **History** is a read-only timeline: who did what and when (publication, price or quantity changes,
  refunds, promo codes created or disabled, support status changes, check-ins and undos). Filter by
  date and activity type.
- **Duplicate** creates a new draft with the same details, ticket types and seat-map prices - and
  none of the orders, tickets, payments, check-ins or support requests.

### Support

- **Requests about my events** (under **Support**, or the event's **Support** tab): reply, **Assign
  to me**, change the status (Open, In progress, Waiting for customer, Resolved), or **Escalate to
  platform support**.
- **Write to platform support** opens a request to the platform team about your account, activation,
  payments or a technical problem.

---

## Event Admin (mobile app)

The *BiletFlow Check-in* app is for the people at the door.

1. **Sign in** with the BiletFlow account the organizer added under *Check-in staff*. If the app
   cannot reach the server, correct the **Server address** on the sign-in screen.
2. **My events** lists only the events you are assigned to, with how many people are registered and
   checked in.
3. Open an event:
   - **Scan tickets** - point the camera at the QR code (on a phone screen or on paper). The result
     fills the screen:

     | Result | What to do |
     |---|---|
     | **Valid ticket** (green) | Entry recorded. Let the guest in |
     | **Already used** | Checked in before - the time is shown. Do not admit again |
     | **Cancelled ticket** / **Refunded ticket** | Not valid |
     | **Ticket for another event** | Genuine, but not for this event |
     | **Not a valid ticket** | Not a BiletFlow ticket |
     | **Promo code, not a ticket** | A promotional QR code. Ask for the ticket QR code |

     Each result has its own colour, icon and wording, so it can be read at a glance and without
     relying on colour. **Scan next ticket** continues. Turn off **Record entry** to only verify a
     ticket without checking it in. The **Flashlight** button helps in the dark.
   - **Find attendee** - search by name, email, ticket code or order number and press **Check in**.
     Use this when a QR code is damaged or the camera is unavailable.
   - **Undo check-in** - on an attendee who was checked in by mistake (only if the organizer allowed
     you to undo).
   - **Recent check-ins** - the latest check-ins and undos, with who did them.
4. The counters (Registered, Checked in, Still to arrive) update after every scan. Several phones can
   work at the same event; a ticket is accepted by exactly one of them.

The app needs an internet connection: every scan is verified by the server.

---

## Platform Admin

**Admin** in the top bar (visible only to platform admins).

| Section | What it is for |
|---|---|
| **Overview** | What needs attention (open reports, open support cases, payment failures, suspended events), platform totals, and CSV exports of orders, payments, users and events |
| **Users** | Search by name or email and filter by role; **Suspend** or **Reactivate** an account |
| **Events** | Search all events; **Suspend** an event (hides it and stops all sales, with a reason shown to the organizer) or **Restore** it |
| **Orders** | Search all orders by number, name or email |
| **Payments** | All simulated payments and refunds; search by reference, order number, name or email; filter failed payments |
| **Paid sales** | Every event's activation record; **Suspend paid sales** of one event (free tickets keep working) or **Reinstate** |
| **Reports** | Events reported by users; mark as reviewed or dismissed with a note |
| **Support** | Requests from organizers and escalated attendee requests |
| **Promo codes** | Promo activity across all events |
| **Audit log** | Every recorded organizer and admin action, payment and refund |
| **Settings** | Activation fee, processing-fee percentage, checkout hold time |

A suspended user is signed out and cannot sign in. A suspended event disappears from search, its page
says it is temporarily unavailable, and nothing can be bought.
