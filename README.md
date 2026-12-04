# PDF237 Backend — Django 6.1

Backend API + Django homepage for PDF237. This package replaces the earlier backend draft and fixes the `date_joined` field error.

## Versions

- Python 3.12–3.15 (Django 6.1 supported range)
- Django 6.1.3
- Django REST Framework 3.18.3
- PostgreSQL recommended for production; SQLite for local development.

Version references: Django's official download/support page and DRF requirements/release notes are linked at the end.

## Critical `date_joined` fix

`AbstractUser` already declares `date_joined`. The custom `User` model MUST NOT declare it again. This version inherits Django's field and only adds PDF237-specific fields. Do not exclude `date_joined` from admin or serializers just to hide the collision.

## Install

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
copy .env.example .env  # Windows; on macOS/Linux use: cp .env.example .env
```

Edit `.env`. For local development use `DEBUG=True`. Set a unique SECRET_KEY.

## Database and first run

```bash
python manage.py check
python manage.py makemigrations accounts catalog orders
python manage.py migrate
python manage.py seed_categories
python manage.py createsuperuser
python manage.py runserver
```

Visit `/` for the Django homepage, `/admin/` for admin, `/api/` for the API and `/health/` for health status.

## API endpoints

### Auth
- POST `/api/auth/register/` — username, email, first_name, last_name, phone, password, password_confirm; returns user + access + refresh.
- POST `/api/auth/token/` — username or email + password; returns access + refresh.
- POST `/api/auth/token/refresh/` — refresh token rotation with server-side revocation.
- POST `/api/auth/logout/` — authenticated; body `{ "refresh": "..." }`.
- GET/PATCH `/api/auth/me/`.

JWT uses a small first-party implementation with PyJWT and a database-backed refresh-token allowlist/revocation table. Access tokens are short-lived. Keep the signing key secret and use HTTPS.

### Catalogue
- GET `/api/categories/`
- GET `/api/pdfs/?search=&category__slug=&ordering=-sales_count`
- GET `/api/pdfs/<slug>/`
- POST `/api/pdfs/` — seller multipart upload; new documents enter moderation as pending.
- GET `/api/pdfs/mine/`
- GET/POST `/api/pdfs/<slug>/reviews/`
- GET `/api/pdfs/<slug>/preview/` — streams limited preview PDF; paid buyers can read all pages.
- POST `/api/pdfs/<slug>/preview_count/` — compatibility counter endpoint.
- GET `/api/pdfs/<slug>/download/` — confirmed buyers only.
- POST/DELETE `/api/pdfs/<slug>/wishlist/` / `/wishlist_remove/`.
- GET/POST `/api/wishlist/`, POST `/api/wishlist/add/`, DELETE `/api/wishlist/<pdf_id>/`.
- GET/POST `/api/reading-progress/`.

### Orders
- POST `/api/orders/` — guest or authenticated order creation. Always creates pending order and snapshots current PDF price.
- GET `/api/orders/mine/?status=confirmed`
- GET `/api/seller/orders/?status=pending`
- POST `/api/orders/<id>/confirm/`
- POST `/api/orders/<id>/reject/`
- POST `/api/orders/guest-claim/request/`
- POST `/api/orders/guest-claim/verify/`

### Dashboards
- GET `/api/seller/dashboard/`
- GET `/api/customer/dashboard/`

## Frontend connection

React `.env`:
```env
VITE_API_BASE_URL=http://localhost:8000/api/
```

Send:
`Authorization: Bearer <access>`

The API supports JSON and multipart uploads. For PDF uploads use FormData and do not manually set the multipart Content-Type header in browser fetch/axios; allow the browser to add its boundary.

## Guest order claiming

A guest order is created without a buyer account and remains pending until seller/admin confirmation. A confirmed guest order can be claimed by a registered account only after matching the order phone number and verifying a one-time code.

IMPORTANT: the included request endpoint deliberately does NOT reveal or return the OTP. Configure a real SMS/WhatsApp OTP provider and send the generated code from the server before enabling guest claim in production. The current request view is a safe integration stub, not an operational OTP delivery system.

## Payment status

This project implements manual seller/admin confirmation for WhatsApp + MoMo workflows. It does NOT pretend to verify MTN MoMo or Orange Money automatically. Add official provider integrations and webhook signature verification before switching payment statuses automatically.

## Production checklist

1. Use PostgreSQL and a private object-storage bucket for original PDFs.
2. Set `DEBUG=False`, unique `SECRET_KEY`, explicit `ALLOWED_HOSTS`, HTTPS, secure proxy configuration, CORS and CSRF origins.
3. Set `SECURE_SSL_REDIRECT=True`; terminate TLS at a trusted reverse proxy.
4. Configure a real email backend and phone OTP provider.
5. Serve private media through authenticated views or short-lived signed object URLs. Do not expose `MEDIA_ROOT` publicly.
6. Set backup/restore, monitoring, logging, error reporting and retention policies.
7. Run migrations, tests, `collectstatic`, `check --deploy`, and a production build.
8. Configure real MoMo provider integration before claiming automated payments.

## Important implementation notes

- `date_joined` is inherited from `AbstractUser`; no duplicate field.
- Original PDFs are stored under a private-style upload path. Configure storage permissions; Django's local MEDIA_ROOT is not a private storage boundary by itself.
- Preview count is enforced server-side, but IP + user-agent identity can be shared or changed. For robust abuse prevention, use authenticated per-user counters plus a privacy-reviewed device token and edge rate limits.
- Watermarking is a deterrent, not DRM. A determined user can capture rendered content.
- Guest OTP request requires a real provider; do not enable guest claiming until that provider is connected.
- No app can promise zero crashes. Run the provided test/check commands in the target environment before deployment.

## Official version references

- Django downloads/support: https://www.djangoproject.com/download/
- Django 6.1 release notes: https://docs.djangoproject.com/en/6.1/releases/6.1/
- DRF requirements: https://www.django-rest-framework.org/
- DRF release notes: https://www.django-rest-framework.org/community/release-notes/
