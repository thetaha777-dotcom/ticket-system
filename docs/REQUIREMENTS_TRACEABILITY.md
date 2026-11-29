# Requirements traceability

Every requirement of *BiletFlow SRS v0.3 (Initial Draft)* with where it is implemented and how it is
verified.

**How to read the tables**

- **Status** - *Done*: implemented and verified. *Partial*: implemented with a stated limit.
  *Not included*: deliberately left out, with the reason.
- **Where** - the API path (all under `/api/v1`), the backend module, and the screen. Screens are
  named *Web: ...* (Vue app) or *App: ...* (Flutter check-in app).
- **Verified by** - an automated test (`file::test name`, all in `tests/`) or *manual* with a pointer.

## 4.1 Account Management

| Requirement | Status | Where | Verified by |
|---|---|---|---|
| Register using an email address | Done | `POST /auth/register` · Web: Create account | `test_auth::test_register_sends_verification_email_and_link_verifies`, `::test_duplicate_email_and_weak_password_are_rejected` |
| Verify email address | Done | `POST /auth/verify-email`, `/auth/resend-verification` · Web: Email confirmation | same test; `::test_a_login_token_cannot_be_used_as_a_verification_token` |
| Sign in, sign out, reset password | Done | `/auth/login`, `/auth/logout`, `/auth/forgot-password`, `/auth/reset-password` | `::test_login_and_me`, `::test_password_reset_link_works_once`, `::test_forgot_password_does_not_reveal_unknown_emails` |
| Organizer profile with contact and payout information | Done | `/users/me/organizer-profile`, `/users/me/payout-account` · Web: Organizer profile | `::test_creating_an_organizer_profile_upgrades_an_attendee`, `test_checkout::test_uc2_activation_checklist` |
| Role-based permissions | Done | `app/auth/dependencies.py` (attendee, organizer, event_admin, platform_admin) | `::test_role_based_permissions`, `::test_suspended_user_is_locked_out`, `test_events::test_only_the_owner_manages_an_event` |

## 4.2 Event Management

| Requirement | Status | Where | Verified by |
|---|---|---|---|
| Create, edit, duplicate, publish, unpublish, cancel | Done | `/organizer/events...` · Web: event form, Overview tab | `test_events::test_uc1_organizer_creates_and_publishes_a_free_event`, `::test_unpublish_pauses_registration`, `::test_uc12_duplicate_copies_configuration_but_no_transactions`, `test_refunds::test_cancelling_an_event_refunds_and_notifies_everyone` |
| Title, description, category, images, venue, date, time | Done | `EventIn` schema, `POST /uploads/images` · Web: event form | `::test_uc1...`, `test_tickets_calendar::test_image_upload` |
| Physical, venue-based events | Done | every event requires `venue_id`; `/venues` | `::test_uc1...` |
| Public, unlisted or private | Done | `visibility` + `access_key` · Web: event form, invitation link on Overview | `::test_visibility_public_unlisted_private` |
| Registration opening and closing times | Done | `registration_open_at`, `registration_close_at` | `test_checkout::test_sales_windows` |
| Event capacity | Done | `capacity`, enforced at checkout across all ticket types | `test_checkout::test_event_capacity_limits_all_ticket_types_together` |
| Preview before publication | Done | organizer opens the own draft at `GET /events/{slug}` · Web: Preview button with banner | `::test_uc1...` (draft visible to its organizer only) |

## 4.3 Ticket Management

| Requirement | Status | Where | Verified by |
|---|---|---|---|
| Free and paid ticket types | Done | `/organizer/events/{id}/ticket-types` · Web: Ticket types tab | `test_events::test_ticket_type_rules` |
| Name, description, price, quantity | Done | `TicketTypeIn` | `::test_ticket_type_rules` |
| Sales start and end times | Done | `sale_start`, `sale_end` | `test_checkout::test_sales_windows` |
| Limit tickets per order | Done | `order_limit` | `::test_ticket_type_rules`, `test_checkout::test_inventory_cannot_be_oversold` |
| Hide ticket types without deleting | Done | `hidden` · Web: Hide / Show | `::test_ticket_type_rules` |
| See available, reserved, sold, refunded, checked-in counts | Done | counters on `ticket_categories` · Web: Ticket types tab | reserved and sold: `test_checkout::test_uc3_paid_checkout_with_simulated_payment`; refunded: `test_refunds::test_uc5_organizer_refunds_an_order`; checked-in: `test_checkin::test_uc4_scan_checks_in_once_and_undo_reverses_it` |
| No sales when inventory is exhausted | Done | conditional `UPDATE` in `orders/services.py` | `test_checkout::test_inventory_cannot_be_oversold`, `test_seating::test_concurrent_checkouts_never_oversell_general_admission` (PostgreSQL) |

## 4.3.1 Assigned Seating and Seat Selection (bonus feature)

| Requirement | Status | Where | Verified by |
|---|---|---|---|
| General admission or assigned seating per event | Done | `events.seating` | `test_seating::test_publishing_assigned_seating_requires_a_configured_seat_map` |
| One predefined layout with sections, rows, seat numbers, accessible seats, price categories | Done | `PREDEFINED_LAYOUT` in `venues/services.py` (152 seats) | `::test_seat_map_shows_layout_prices_and_statuses` |
| Organizer selects and configures the layout (no visual editor) | Done | `PUT /organizer/events/{id}/seating` · Web: Seat map tab | `::test_seat_map_shows_layout_prices_and_statuses`, `::test_seat_map_is_locked_after_sales` |
| Interactive seat map at checkout | Done | `GET /events/{id}/seats` · Web: `SeatMap.vue` | `::test_uc8_seat_is_held_then_sold_and_stored_on_the_ticket`; manual (browser) |
| States distinguished by colour **and** text or symbol | Done | `SeatMap.vue`: each state has a symbol, a legend entry and an accessible label | manual: [TESTING.md](TESTING.md) checklist |
| Select one or more seats and see the price first | Done | `POST /orders/quote` with `seat_ids` | `::test_uc8...` |
| Seats held during checkout | Done | `event_seats.status = 'held'`, `held_until` | `::test_uc8...` |
| Hold expires and releases the seat | Done | `expire_stale_orders` (on read and every 30 s) | `::test_expired_hold_releases_the_seat` |
| No two orders for one seat, also concurrently | Done | conditional `UPDATE` per seat | `::test_concurrent_checkouts_never_double_sell_a_seat` (PostgreSQL) |
| Section, row, seat stored on ticket and order item | Done | `tickets.seat_*`, `order_items.seat_*` | `::test_uc8...` |

## 4.4 Free Registration

| Requirement | Status | Where | Verified by |
|---|---|---|---|
| Reserve a free ticket without payment information | Done | `POST /orders` completes at once when the total is 0 | `test_checkout::test_free_registration_issues_tickets_and_email` |
| Order with a zero-value total | Done | same | same |
| Confirmation email and QR-code ticket | Done | `notifications`, `shared/pdf.py`, `shared/qr.py` | same |
| Organizer sees the registration in the attendee list | Done | `GET /organizer/events/{id}/attendees` (+ `.csv`) · Web: Attendees tab | same |

## 4.5 Paid Sales Activation

| Requirement | Status | Where | Verified by |
|---|---|---|---|
| Paid tickets not purchasable before activation | Done | check in `create_order`; `unavailable_reason = paid_sales_inactive` | `test_checkout::test_paid_tickets_cannot_be_bought_before_activation` |
| Activation checklist | Done | `GET /organizer/events/{id}/activation` · Web: Paid sales tab | `::test_uc2_activation_checklist` |
| Record payment of the activation fee | Done | `POST .../activation/pay-fee` → `payments` row (`kind = activation_fee`) | `::test_uc2_activation_checklist` |
| Verify simulated payout requirements | Done | checklist steps `identity_verified`, `payout_account` | `::test_uc2_activation_checklist` |
| Activation applies only to the selected event | Done | one `paid_sales_activations` row per event | `::test_uc2_activation_checklist` |
| Admins can suspend paid sales | Done | `POST /admin/activations/{id}/suspend`, `/reinstate` · Web: Admin → Paid sales | `test_analytics_admin::test_admin_suspends_paid_sales_only` |

## 4.6 Checkout and Payments

| Requirement | Status | Where | Verified by |
|---|---|---|---|
| Select tickets and provide attendee details | Done | `OrderCreate` (`items` / `seat_ids`, buyer, `attendees`) · Web: event page, details dialog | `test_checkout::test_uc3_paid_checkout_with_simulated_payment` |
| Inventory temporarily reserved during checkout | Done | `reserved` counter, `orders.expires_at` | `::test_abandoned_checkout_expires_and_releases_inventory` |
| Calculate totals and processing charges | Done | `quote`, `processing_fee` on order and payment | `::test_uc3...`, `test_analytics_admin::test_uc11_event_analytics_add_up` |
| Sandbox or clearly labelled simulation | Done | `POST /orders/{id}/pay` with `outcome`; `is_simulation` everywhere · Web: "Demonstration payment" panel | `::test_uc3...` |
| Tickets issued only after successful payment | Done | `_complete_order` | `::test_uc3...` |
| Failed or abandoned transactions create no valid tickets | Done | failed payment keeps the order pending; expiry releases it | `::test_uc3...`, `::test_abandoned_checkout_expires_and_releases_inventory` |
| Organizer sees gross sales, fees, refunds, estimated payouts | Done | `GET /organizer/events/{id}/sales` · Web: Overview tab | `test_refunds::test_uc5_organizer_refunds_an_order`, `test_analytics_admin::test_uc11...` |
| Demonstration payments never presented as real | Done | labels on checkout, order, emails, admin lists, footer | manual (screens); `is_simulation` asserted in `::test_uc3...` |

## 4.7 Digital Tickets

| Requirement | Status | Where | Verified by |
|---|---|---|---|
| Unique ticket identifier | Done | `tickets.id` (UUID) and readable `code` | `test_tickets_calendar::test_qr_payload_is_tamper_resistant` |
| Event and ticket-type information; attendee information | Done | `TicketOut` · Web: ticket pass | `::test_uc7_printable_pdf_and_qr_image` |
| Tamper-resistant QR code | Done | HMAC-signed payload, `core/security.py` | `::test_qr_payload_is_tamper_resistant`, `test_checkin::test_forged_and_foreign_codes_are_rejected` |
| Status valid / checked in / cancelled / refunded | Done | `tickets.status` | `test_checkin::test_cancelled_and_refunded_tickets_are_refused` |
| Available by email and in the account | Done | ticket email with PDF; Web: My tickets, order page | `test_checkout::test_free_registration_issues_tickets_and_email` |
| Print-optimised PDF per ticket | Done | `GET /tickets/{id}/pdf`, `GET /orders/{id}/tickets.pdf` | `::test_uc7...` |
| Printed ticket content (event, date, venue, type, name, seat, id, QR) | Done | `shared/pdf.py` | `::test_uc7...` reads the text back out of the PDF (Kazakh letters included); seat line: `test_seating::test_uc8...` |
| No payment-card or unnecessary sensitive data | Done | no card data exists in the system; the PDF shows the attendee's name but not the email | `::test_uc7...` |
| QR scannable from paper, also in grayscale | Done | 80 mm black-on-white vector QR, error-correction level Q | decoded from a rendered grayscale page during development; manual: print checklist in [TESTING.md](TESTING.md) |
| Digital and printed copy share one identifier / one admission | Done | both encode the same payload | `test_checkin::test_uc4_scan_checks_in_once_and_undo_reverses_it` |

## 4.8 Mobile Ticket Verification and Event Check-In

| Requirement | Status | Where | Verified by |
|---|---|---|---|
| Dedicated mobile app for event administrators | Done | `mobile/` (Flutter, Android + iOS) | `flutter analyze`, `flutter test` |
| Sign in securely, see only assigned events | Done | `GET /checkin/events` · App: sign-in, My events; token in the device's secure storage | `test_checkin::test_uc4...`, `::test_only_assigned_staff_can_scan_and_undo_needs_permission`; app test "sign-in shows the assigned events" |
| Scan ticket QR codes with the camera | Partial | App: Scan tickets (`mobile_scanner`) | everything after the camera is tested; **the camera itself was not exercised on a physical phone** - manual checklist in [TESTING.md](TESTING.md) |
| Validate authenticity and status in real time | Done | `POST /checkin/events/{id}/scan` | `::test_forged_and_foreign_codes_are_rejected`, `::test_cancelled_and_refunded_tickets_are_refused` |
| Clear valid / invalid / cancelled / refunded / already-used result | Done | App: full-screen result with colour, icon and text per outcome | app tests "every scan outcome has a title, a hint and a look" |
| Record check-in, prevent double use | Done | conditional `UPDATE ... WHERE status = 'valid'` | `::test_uc4...` |
| Search attendees manually | Done | `GET .../attendees?q=`, `POST .../tickets/{id}/check-in` · App: Find attendee | `::test_manual_search_and_check_in` |
| Undo an accidental check-in where authorised | Done | `POST .../tickets/{id}/undo`, `staff_assignments.can_undo` | `::test_uc4...`, `::test_only_assigned_staff...` |
| Totals of registered and checked-in attendees | Done | `GET .../stats`, returned with every scan | `::test_uc4...` |
| Synchronise check-in records with the platform | Done | the app is online-only: every action is written to the server at once | `::test_uc4...` |

## 4.9 Orders, Cancellations, and Refunds

| Requirement | Status | Where | Verified by |
|---|---|---|---|
| Attendees view their orders | Done | `GET /orders`, `/orders/{id}` · Web: My orders | `test_checkout::test_orders_are_private` |
| Organizer defines a refund policy | Done | `events.refund_policy` (+ free text) | `test_refunds::test_refund_policy_none_blocks_refunds` |
| Organizer cancels free registrations | Done | `POST /orders/{id}/cancel` · Web: Orders tab | `::test_free_registration_can_be_cancelled_by_attendee_or_organizer` |
| Organizer initiates full refunds | Done | `POST /orders/{id}/refund` | `::test_uc5_organizer_refunds_an_order` |
| Refunded or cancelled tickets become invalid | Done | `_void_tickets` | `::test_uc5...`, `test_checkin::test_cancelled_and_refunded_tickets_are_refused` |
| Payment and refund actions in the audit log | Done | `audit.record` calls in `orders/services.py` | `::test_uc5...`, `test_analytics_admin::test_history_timeline_records_and_filters` |

## 4.10 Notifications

Each is stored as an in-app notification and sent by email (`app/notifications/services.py`).

| Notification | Status | Sent from | Verified by |
|---|---|---|---|
| Account verification | Done | `auth/services.py` | `test_auth::test_register_sends_verification_email_and_link_verifies` |
| Registration or purchase confirmation; ticket delivery | Done | `orders/services.py` (one email: confirmation with PDF tickets and calendar file) | `test_checkout::test_free_registration_issues_tickets_and_email` |
| Payment failure | Done | `pay_order` | `test_checkout::test_uc3...` |
| Event updates | Done | `events/services.py`, `update_event` (schedule or venue change) | `test_tickets_calendar::test_event_update_notifies_ticket_holders` |
| Event cancellation | Done | `cancel_event_orders` | `test_refunds::test_cancelling_an_event_refunds_and_notifies_everyone` |
| Refund completion | Done | `refund_order` | `test_refunds::test_uc5...` |
| Organizer payout status | Done | payout account connected, paid sales activated / suspended / reinstated (no real payouts exist, so there is no "payout sent" message) | `test_checkout::test_uc2_activation_checklist` |
| Support: new message, assignment, status change | Done | `support/services.py` | `test_support::test_uc9_attendee_and_organizer_exchange_messages` |

## 4.11 Calendar Export (bonus feature)

| Requirement | Status | Where | Verified by |
|---|---|---|---|
| Download an iCalendar (.ics) file | Done | `GET /events/{id}/calendar.ics` | `test_tickets_calendar::test_uc6_calendar_export` |
| One-click options for common calendar services | Done | `GET /events/{id}/calendar-links` (Google, Outlook, Office 365, Yahoo) · Web: Add to calendar on event and order pages | same |
| Title, start/end, time zone, venue name and address, description, URL | Done | `shared/ics.py` | same |
| Stable event identifier so updates replace the entry | Done | `UID:event-<id>@biletflow`, `SEQUENCE` increases with each schedule change | same |
| Cancellation calendar file | Done | `METHOD:CANCEL`, `STATUS:CANCELLED`; attached to the cancellation email | same |
| No write access to the attendee's calendar | Done | files and links only | by design |

## 4.12 Administration

| Requirement | Status | Where | Verified by |
|---|---|---|---|
| Search users, events, orders and payments | Done | `/admin/users`, `/admin/events`, `/admin/orders`, `/admin/payments` all take a text query `q` (payments: reference, order number, payer name or email) plus filters | `test_analytics_admin::test_admin_overview_search_settings_and_exports` |
| Suspend users or events | Done | `PATCH /admin/users/{id}`, `POST /admin/events/{id}/suspend` | `test_auth::test_suspended_user_is_locked_out`, `test_analytics_admin::test_admin_suspends_event_and_sales_stop` |
| Review reported events | Done | `POST /events/{id}/report`, `/admin/reports` | `test_events::test_report_event_reaches_admin` |
| Inspect paid-sales activation records | Done | `/admin/activations` | `test_analytics_admin::test_admin_suspends_paid_sales_only` |
| Monitor refunds, disputes and payment failures | Partial | `/admin/refunds`, `/admin/payments?status=failed`, overview counters. **There is no separate dispute object** (the SRS excludes advanced dispute workflows); a dispute is handled as an escalated support case | `::test_admin_overview_search_settings_and_exports` |
| Configure activation fees and platform settings | Done | `/admin/settings` | same |
| Review escalated support cases and promo-code activity | Done | `/support/cases?scope=platform`, `/admin/promo-activity` | `test_support::test_organizer_writes_to_platform_support`, `::test_admin_overview...` |
| Export basic operational reports | Done | `/admin/export/{orders,payments,users,events}.csv` | `::test_admin_overview...` |

## 4.13 Support Chat and Case Management

| Requirement | Status | Where | Verified by |
|---|---|---|---|
| Attendee opens a request from an event, order or ticket page | Done | `POST /support/cases` · Web: Ask for help | `test_support::test_uc9_attendee_and_organizer_exchange_messages` |
| Organizer opens a platform-support request | Done | `kind = organizer` · Web: Write to platform support | `::test_organizer_writes_to_platform_support` |
| Case carries user, event, order and ticket context | Done | `_resolve_context` fills in event and order from the most specific id | `::test_uc9...` |
| Issue category | Done | nine categories incl. ticket delivery, payment, refund, seating, event information, check-in, account, activation, technical | `::test_uc9...` |
| Asynchronous chat-like thread | Done | `support_messages`; the web page refreshes every 8 seconds | `::test_uc9...` |
| Attendee ↔ organizer staff messages | Done | organizer and assigned Event Admins of the event | `::test_uc9...` |
| Organizer ↔ Platform Admin messages | Done | | `::test_organizer_writes_to_platform_support` |
| Assign a case; status Open / In Progress / Waiting for Customer / Resolved | Done | `PATCH /support/cases/{id}` | `::test_uc9...` |
| Notifications on reply or status change | Done | in-app and email | `::test_uc9...` |
| History retained; no unauthorised access | Done | `_roles` check on every read and write | `::test_cases_are_hidden_from_unrelated_users` |

## 4.14 Promo Codes and Campaign QR Codes

| Requirement | Status | Where | Verified by |
|---|---|---|---|
| Create a promotional campaign for an event | Done | `/organizer/events/{id}/campaigns` · Web: Promo codes tab | `test_promos::test_uc10_campaign_qr_link_applies_the_discount_and_attributes_the_order` |
| Percentage or fixed-KZT discount, dates, maximum redemptions, ticket types | Done | `CampaignIn` | `::test_fixed_discount_never_exceeds_the_ticket_price`, `::test_invalid_codes_are_rejected_with_clear_reasons` |
| Unique promo code and Campaign QR code | Done | `promo_codes.code` / `.token`, `.../campaigns/{id}/qr.png` | `::test_campaign_qr_image_and_duplicate_code` |
| QR encodes a trackable HTTPS link with an opaque token | Done | `{FRONTEND_URL}/e/{slug}?c={token}`; visits are counted | `::test_uc10...` |
| Scanning opens the event page and applies the code after server validation | Done | `GET /promo/resolve?token=` · Web: event page | `::test_uc10...` |
| Attendee sees code, discount and new total before paying | Done | `POST /orders/quote` · Web: event summary | `::test_uc10...` |
| Expired, disabled, exhausted or inapplicable codes rejected clearly | Done | codes `promo_expired`, `promo_disabled`, `promo_exhausted`, `promo_not_applicable`, `promo_not_started`, `promo_not_found` | `::test_invalid_codes_are_rejected_with_clear_reasons` |
| Server calculates discounts and enforces the limit | Done | `unit_discount`, atomic `reserve_redemption` | `::test_redemption_limit_is_enforced_and_released_on_cancel` |
| Campaign QR visually and functionally distinct from a ticket QR | Done | teal, framed "% PROMO ... NOT A TICKET"; a link instead of a signed payload | `::test_campaign_qr_image_and_duplicate_code` |
| Scanner and admission endpoint never accept a Campaign QR | Done | `checkin/services.py`, `scan` → `campaign_qr` | `test_checkin::test_campaign_qr_is_never_accepted_as_a_ticket`; app test "a Campaign QR answer never admits" |
| Record redemptions, orders, tickets, gross, discount, net per campaign | Done | `campaign_stats` · Web: campaign card, Analytics tab | `::test_uc10...`, `test_analytics_admin::test_uc11...` |
| GA4 may record campaign visits (optional) | Not included | Visits are counted by BiletFlow itself (`visit_count`); no data is sent to GA4 | - |

## 4.15 Basic Organizer Analytics

| Requirement | Status | Where | Verified by |
|---|---|---|---|
| Only for events the organizer manages | Done | `managed_event` dependency | `test_events::test_only_the_owner_manages_an_event` (another organizer gets 403 on analytics and history) |
| Capacity, sold, remaining, percentage sold | Done | `GET /organizer/events/{id}/analytics` → `capacity` · Web: Analytics tab | `::test_uc11...` |
| Gross sales, discounts, refunds, net revenue in KZT | Done | → `revenue` | `::test_uc11...` |
| Sales over time from order timestamps | Done | → `sales_over_time` (bar chart with a table view) | `::test_uc11...` |
| Compare sales by ticket type | Done | → `by_ticket_type` | `::test_uc11...` |
| Campaign redemptions, attributed tickets, revenue | Done | → `campaigns` | `::test_uc11...` |
| Checked-in, absent, check-in percentage | Done | → `attendance` | `::test_uc11...` |
| Filters: event, date range, ticket type | Done | analytics are per event; `date_from`, `date_to`, `ticket_type_id`; cross-event totals at `/organizer/summary` | `::test_uc11...` |
| Calculated from authoritative records | Done | SQL aggregation in `analytics/services.py` | `::test_uc11...` |
| No demographic or extra checkout fields | Done | checkout asks only for name, email, optional phone | by design |
| GA4 reporting (optional advanced feature) | Not included | - | - |

## 4.16 Organizer Event History and Audit Trail

| Requirement | Status | Where | Verified by |
|---|---|---|---|
| Events classified Upcoming / Active / Completed / Cancelled | Done | `Event.event_class` · Web: My events groups (plus Drafts) | `test_events::test_dashboard_groups` |
| Open completed and cancelled events with retained records | Done | all management tabs stay readable | `::test_dashboard_groups`; demo data: *Winter Charity Ball*, *Outdoor Cinema Night* |
| Duplicate a past event without its transactions | Done | `POST /organizer/events/{id}/duplicate` | `::test_uc12_duplicate_copies_configuration_but_no_transactions` |
| Chronological activity timeline | Done | `GET /organizer/events/{id}/history` · Web: History tab | `test_analytics_admin::test_history_timeline_records_and_filters` |
| Timeline includes publication, cancellation, price/capacity changes, refunds, promo codes, support status, check-ins, undos | Done | `audit.record` calls throughout the services | same |
| Entry has timestamp, actor, action type, entity, description | Done | `audit_logs` columns | same |
| Filter by date range and activity type | Done | `date_from`, `date_to`, `action` | same |
| Staff see only authorised events; admins may view for moderation | Done | `managed_event`; `/admin/audit-log` | same; `test_events::test_only_the_owner_manages_an_event` |
| Entries not editable or deletable | Done | no update or delete endpoint exists | by design |

## 7. Non-functional requirements

| Requirement | Status | Notes |
|---|---|---|
| Modern desktop and mobile browsers | Done | Responsive layout; checked in headless Chrome at desktop and phone widths. Other browsers: manual checklist |
| App supports current iOS and Android | Partial | One Flutter code base with both platform folders. Static analysis and tests pass; **no build was installed on a physical device here**, and an iOS build needs a Mac with Xcode |
| Kazakh and Russian, with English | Partial | The interface is complete in all three: web 727 keys, checked by `npm run i18n:check`; app checked by a test. **Emails, notification texts and the labels on PDF tickets are English only.** The Kazakh text needs a native-speaker review |
| Prices, fees, refunds, payouts in KZT | Done | Integer tenge everywhere; currency code is a setting |
| Sensitive information encrypted in transit and at rest | Partial | A deployment matter: the local demo runs over plain HTTP. For anything public, terminate HTTPS at a reverse proxy and enable volume encryption at the host ([ARCHITECTURE.md](ARCHITECTURE.md), section 5) |
| Secure password hashing | Done | bcrypt |
| No payment-card data stored | Done | None is ever collected |
| Organizer and administrator actions auditable | Done | `audit_logs` |
| Event pages meet WCAG 2.1 AA | Partial | Built for it - semantic headings, labelled controls, visible keyboard focus, a skip link, colour never the only signal, dark text on light surfaces, reduced-motion respected - but **not measured with a contrast tool on every screen and not audited with assistive technology** |
| Checkout usable under temporary traffic increases | Done | Short transactions, row-level conditional updates, connection pool; not load-tested beyond the concurrency tests |
| Seat availability updates promptly; atomic reservation | Done | See [ARCHITECTURE.md](ARCHITECTURE.md), section 4.1; concurrency tests on PostgreSQL |
| Seat map usable on desktop and mobile with accessible labels | Done | Each seat is a button with a text label ("Parterre, row 3, seat 1, Available, Accessible seat, 12 000 ₸") |
| QR validation normally within two seconds | Done | The verification request takes about 10 ms on the server (measured locally); the rest is network time |
| Printable tickets legible on A4, colour or grayscale | Done | See 4.7 |
| Calendar exports keep the event's time zone | Done | `VTIMEZONE` block and `TZID` in the `.ics` file |
| Support-case access enforced by role and relationship | Done | See 4.13 |
| Promo validation and limits enforced atomically on the server | Done | See 4.14 |
| Campaign QR links hold no trusted values and are never accepted for entry | Done | See 4.14 |
| Analytics do not block checkout | Done | Read-only queries outside the checkout transaction |
| History protected by event-level authorisation | Done | See 4.16 |
| Architecture supports more currencies and languages | Done | Currency is stored with every amount and comes from a setting; languages are translation files |
| Regular backups and recovery procedures | Done | Procedure in [ARCHITECTURE.md](ARCHITECTURE.md), section 7; scheduling it is up to the operator |

## 8. MVP scope

| Required MVP feature | Status |
|---|---|
| User registration and authentication | Done |
| Organizer profiles | Done |
| Event creation and publication | Done |
| Free and paid ticket types | Done |
| Simulated paid-sales activation | Done |
| Simulated KZT checkout | Done |
| QR-code ticket generation | Done |
| Downloadable and printable PDF tickets | Done |
| Email confirmations | Done |
| Attendee and order management | Done |
| Dedicated iOS and Android ticket-verification app | Done (see the note on physical devices above) |
| Basic cancellations and refunds | Done |
| Administrative moderation | Done |
| Basic organizer analytics | Done |
| Organizer event history, duplication, activity timeline | Done |
| Asynchronous support chat with case status and context | Done |
| Promo codes with Campaign QR codes and campaign reporting | Done |
| Docker-based local or demonstration deployment | Done (`docker compose up --build`) |

| Bonus feature | Status |
|---|---|
| One predefined assigned-seating layout with interactive seat selection | Done |
| Calendar export (.ics and common calendar links) | Done |
| Advanced analytics with GA4 | Not included |
| Offline ticket-verification synchronisation | Not included |
| Support attachments or real-time delivery | Not included |

## 5. Use cases

Each use case of SRS section 5 has a test named after it.

| Use case | Test |
|---|---|
| UC1 Organizer creates a free event | `test_events::test_uc1_organizer_creates_and_publishes_a_free_event` |
| UC2 Organizer activates paid ticket sales | `test_checkout::test_uc2_activation_checklist` |
| UC3 Attendee purchases a ticket | `test_checkout::test_uc3_paid_checkout_with_simulated_payment` |
| UC4 Event Admin verifies and checks in an attendee | `test_checkin::test_uc4_scan_checks_in_once_and_undo_reverses_it` |
| UC5 Organizer refunds an order | `test_refunds::test_uc5_organizer_refunds_an_order` |
| UC6 Attendee adds an event to a calendar | `test_tickets_calendar::test_uc6_calendar_export` |
| UC7 Attendee prints a ticket | `test_tickets_calendar::test_uc7_printable_pdf_and_qr_image` |
| UC8 Attendee selects an assigned seat | `test_seating::test_uc8_seat_is_held_then_sold_and_stored_on_the_ticket` |
| UC9 Attendee requests support | `test_support::test_uc9_attendee_and_organizer_exchange_messages` |
| UC10 Attendee purchases through a Campaign QR code | `test_promos::test_uc10_campaign_qr_link_applies_the_discount_and_attributes_the_order` |
| UC11 Organizer reviews basic analytics | `test_analytics_admin::test_uc11_event_analytics_add_up` |
| UC12 Organizer reviews and reuses event history | `test_events::test_uc12_duplicate_copies_configuration_but_no_transactions`, `test_analytics_admin::test_history_timeline_records_and_filters` |

