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
The first start builds the images, creates the database, applies the migrations and loads demo data,
so expect it to take a few minutes. Then open:

| What | Address |
|---|---|
| Web app | http://localhost:8080 |
| Interactive API documentation (Swagger UI) | http://localhost:8000/docs |
| Mailbox with every email the platform "sends" (Mailpit) | http://localhost:8025 |

Stop with `Ctrl+C`. `docker compose down` removes the containers; add `-v` to also delete the database.
If startup fails with "port is already allocated", another program is using 8080, 8000, 8025 or 5432:
stop it or change the port mapping in `docker-compose.yml`.

### Demo accounts

All of them use the password **`Demo12345`**.

| Email | Role | What to try |
|---|---|---|
| `attendee@example.com` | Attendee | Has tickets for two events and an open support conversation |
| `organizer@example.com` | Organizer | Owns six demo events (free, paid, assigned seating, draft, completed, cancelled) |
| `staff@example.com` | Event Admin | Sign in with this account in the **mobile app** to scan tickets |
| `admin@example.com` | Platform Admin | Opens the admin portal at `/admin` |

Promo codes that work on "Jazz Evening on the Roof": `EARLY20` (20 % off) and `STUDENT1000`
(1 000 ₸ off each Standard ticket).

## Run it for development (without Docker for the code)

Prerequisites: Python 3.13, Node.js (current LTS), Flutter 3 (only for the mobile app), and Docker
for the database.

You still need a PostgreSQL database. The easiest way is to start only the database and the mailbox
from the Compose file:

```bash
docker compose up -d db mail
```

### 1. API

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt

cp .env.example .env                 # Windows: copy .env.example .env
                                     # then edit .env: at least set SECRET_KEY
alembic upgrade head                 # create the tables
python -m app.seed                   # optional: load the demo data
fastapi dev app/main.py              # http://localhost:8000/docs, restarts when you save a file
```

To see emails in Mailpit instead of the server log, set `EMAIL_BACKEND=smtp` in `.env`.

Key settings (the full list, with comments, is in `.env.example`):

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Signs login tokens and ticket QR codes. Generate your own: `python -c "import secrets; print(secrets.token_urlsafe(32))"` |
| `EMAIL_BACKEND` | `log` prints emails to the server log; `smtp` sends them to Mailpit |
| `VITE_API_URL` | (`frontend/.env`) where the web app finds the API |

### 2. Web app

```bash
cd frontend
npm install
npm run dev                          # http://localhost:5173
```

The web app calls the API at `http://localhost:8000` unless `VITE_API_URL` says otherwise
(see `frontend/.env.example`).

### 3. Mobile app

```bash
cd mobile
flutter pub get
flutter run                          # Android emulator: reaches the API at http://10.0.2.2:8000
```

On a real phone, put the phone and the computer on the same Wi-Fi and type the computer's address
(for example `http://192.168.1.20:8000`) into the **Server address** field of the sign-in screen.
Details: [mobile/README.md](mobile/README.md).

## Tests and checks

API tests run on an in-memory SQLite database by default:

```bash
pytest
```

To run the same tests on PostgreSQL, including the concurrency tests that SQLite skips, create an
empty test database once and point `TEST_DATABASE_URL` at it:

```bash
docker compose exec db createdb -U biletflow biletflow_test

# macOS / Linux
TEST_DATABASE_URL=postgresql+psycopg2://biletflow:biletflow@localhost:5432/biletflow_test pytest

# Windows (PowerShell)
$env:TEST_DATABASE_URL="postgresql+psycopg2://biletflow:biletflow@localhost:5432/biletflow_test"; pytest
```

Style and the other apps:

```bash
ruff check app tests scripts

cd frontend && npm run build && npm run i18n:check    # type-check, build, compare the three languages
cd mobile && flutter analyze && flutter test
```

GitHub Actions runs all of this on every push (`.github/workflows/ci.yml`).
More in [docs/TESTING.md](docs/TESTING.md).

## Repository layout

```
app/                    FastAPI application
  core/                 settings, database session, security helpers (passwords, tokens, ticket QR signature)
  shared/               errors, email, QR images, PDF tickets, calendar files, image upload
  auth/ users/          registration, sign-in, roles, organizer profile, payout account
  venues/ events/       venues with the predefined seat map; events, seating, staff, reports
  tickets/ orders/      ticket types, tickets, checkout, simulated payments, refunds
  activation/           Paid Sales Activation checklist (per event)
  promos/               promo campaigns, promo codes, Campaign QR codes
  checkin/              ticket verification for the mobile app
  support/              support cases and message threads
  notifications/ audit/ in-app + email notifications; audit log and event history
  analytics/ admin/     organizer analytics; platform administration
  seed.py               demo data
alembic/                database migrations
tests/                  automated API tests
frontend/               Vue web app
mobile/                 Flutter check-in app
docs/                   documentation
scripts/                documentation generators: export_openapi.py (API reference), export_schema.py (table reference)
```

Every feature module (everything except `core/` and `shared/`) follows the same pattern:
`models.py` (database tables), `schemas.py` (request and response shapes), `services.py` (the rules)
and `routes.py` (the HTTP endpoints).

## Documentation

| Document |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) |
| [docs/TESTING.md](docs/TESTING.md) | 
| [docs/API.md](docs/API.md) | 
| [docs/API_REFERENCE.md](docs/API_REFERENCE.md) | 
| [docs/DATABASE_TABLES.md](docs/DATABASE_TABLES.md) | 
| [docs/DATA_MODEL.md](docs/DATA_MODEL.md) | 
| [docs/REQUIREMENTS_TRACEABILITY.md](docs/REQUIREMENTS_TRACEABILITY.md) | 
| [docs/USER_GUIDE.md](docs/USER_GUIDE.md) | 
| [mobile/README.md](mobile/README.md) |

## What is deliberately not here

Following the SRS scope: real payments and payouts, real identity verification, a visual venue
editor, offline scanning, App Store / Google Play publication, ticket resale, recurring events.
Known limitations and ideas for a production version are listed at the end of
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Team and license
| Team member | Student ID | Contribution |
|---|---|---|
| Aissulu Kalpen | 202315164 |  primarily worked on the backend. Worked on the entities organization and their functionality, such as venues, tickets, orders, etc. Worked on testing. |
| Zhangir Karimzhan | 202382173 |  worked on the mobile application, its features, design, and testing. |
| Arsen Ablay | 202337968 |  worked on the web application, its structure, functionality, testing and deployment. |
| Alina Issanbekova | 202340520 |  primarily worked on the backend. Worked on the entities structure and functionality, mainly on orders, tickets, events, as well as others. |
| Takhmina Aitkulova | 202336582 |  primarily worked on the backend. Created and organized the repository; mainly worked on auth, core, sessions, and notifications functionality, did minor work on other entities. |

"All rights reserved - academic project"



