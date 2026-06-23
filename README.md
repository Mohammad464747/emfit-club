# Emfit Club

Emfit Club is a Django 5 gym and wellness club management system. It includes a public bilingual website, member accounts, service booking, membership QR cards, attendance check-in, reviews, complaints, drinks, blog posts, offers, class schedules, payments, coupons, and an internal dashboard for staff.

## Stack

- Django 5
- Custom `accounts.User`
- SQLite for local development, PostgreSQL through Docker/production `DATABASE_URL`
- Bootstrap 5.3, vanilla JavaScript, Chart.js
- Pillow, qrcode, WhiteNoise, Gunicorn
- Ruff, Black, pre-commit, GitHub Actions

## Features

- Public pages: home, about, services, service detail, membership plans, trainers/staff, drinks/bar menu, FAQ, contact, reviews, offers, transformations, equipment, terms, privacy, custom 404/500.
- Member area: profile, bookings, payments, membership status, days remaining, status badge.
- Booking: massage service selection, compatible staff filtering, AJAX available slots, opening-hour checks, service duration support, overlap prevention, edit/cancel, cancellation deadline, waitlist.
- Membership: plans, package features, member status and renewal tracking.
- Payments: manual/cash payment records, dashboard mark-paid action, coupon validation for active dates, max uses, and discount range.
- Dashboard: KPI cards, booking/member/contact/complaint/payment management, filters/search, CSV export, role-restricted access.
- Content: bilingual database fields with localized fallback through `localize_field`.
- Security: production settings, secure cookies, SSL redirect, proxy SSL header, form honeypot and cache rate limiting, upload validation.
- SEO: sitemap, robots.txt, canonical links, meta blocks, lazy-loaded images.

## Roles

- `super_admin` and `manager`: full dashboard access.
- `receptionist`: operational dashboard access.
- `massage_staff` and `trainer`: booking dashboard access scoped to own bookings.
- `member`: public/member pages only, no dashboard access.

## Local Development

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py runserver
```

Open `http://127.0.0.1:8000/en/` or `http://127.0.0.1:8000/tr/`.

## Docker

```bash
cp .env.example .env
docker compose up --build
```

The Docker setup uses PostgreSQL, runs migrations, collects static files, seeds demo data, and starts Gunicorn.

## Environment Variables

Use `.env.example` as the template. Important values:

- `DJANGO_SETTINGS_MODULE`
- `SECRET_KEY`
- `DEBUG`
- `ALLOWED_HOSTS`
- `CSRF_TRUSTED_ORIGINS`
- `DATABASE_URL`
- `BOOKING_SLOT_MINUTES`
- `BOOKING_CANCELLATION_DEADLINE_HOURS`
- `ATTENDANCE_DUPLICATE_WINDOW_MINUTES`
- SMTP settings
- optional superuser creation variables

Production refuses unsafe default `SECRET_KEY` values.

## Commands

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m black --check .
```

Production check example:

```powershell
$env:DJANGO_SETTINGS_MODULE='config.settings.production'
$env:SECRET_KEY='use-a-real-long-random-secret-key-here'
$env:ALLOWED_HOSTS='example.com'
$env:CSRF_TRUSTED_ORIGINS='https://example.com'
.\.venv\Scripts\python.exe manage.py check --deploy
```

## Demo Data

`seed_demo` creates:

- site settings
- branches and working hours
- services
- staff and trainers
- membership plans and features
- drinks
- FAQ
- offers
- equipment
- demo member and active QR membership

## Repository Hygiene

Do not commit local/runtime files:

- `.env`
- `.venv/`
- `db.sqlite3`
- `media/`
- `staticfiles/`
- `__pycache__/`
- `*.pyc`

These are ignored by `.gitignore`.

## Known Limitations

- Online Stripe/iyzico/PayTR charging is intentionally not faked. The project keeps a clean manual payment workflow and service-layer hooks for future provider integration.
- WhatsApp notifications are represented by preferences and data structure, but no provider API is configured by default.
- Gallery demo records do not ship copyrighted local image assets.
