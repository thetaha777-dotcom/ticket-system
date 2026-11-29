# BiletFlow

BiletFlow is an event ticketing system developed as an academic project for the Kazakhstan market. The platform provides event organizers with tools to publish and manage free or paid events, enables attendees to register and obtain QR-code tickets, and allows Event Admins to verify tickets and manage entry using a mobile device.

The project is an MVP implementation based on BiletFlow SRS v0.3 (Initial Draft).

| Component | Folder | Technology |
|---|---|---|
| Backend API | `app/` | Python 3.13, FastAPI, SQLAlchemy 2, Alembic, PostgreSQL 16 |
| Web application | `frontend/` | Vue 3, TypeScript, Vite, Pinia, Tailwind CSS 4 |
| Mobile application (Android and iOS) | `mobile/` | Flutter 3, Dart |
| Documentation | `docs/` | Markdown |

> **Everything that touches money is a simulation.** Payments, the activation fee, identity
> verification, payout accounts and refunds are clearly labelled demonstrations. No real money moves
> and no card data is ever asked for or stored.

## What it does

| Role | What they can do |
|---|---|
| **Attendee** | Browse events, register or buy tickets, pick seats, download and print QR tickets, contact support |
| **Organizer** | Create events and ticket types, activate paid sales, run promo campaigns, view analytics and event history |
| **Event Admin** | Scan QR tickets with the mobile app and check attendees in at assigned events |
| **Platform Admin** | Moderate events and users, review activations, handle escalated support cases |

Highlights: free and paid ticketing in KZT, assigned seating with an interactive seat map,
print-ready PDF tickets, promo codes with Campaign QR codes, asynchronous support chat, calendar
export, and a Kazakh / Russian / English interface.

## Quick start (Docker)

You need Docker Desktop (or Docker Engine with the Compose plugin). 

```bash
docker compose up --build
```




