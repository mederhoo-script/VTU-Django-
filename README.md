# VTU-Django

A separate Django VTU application powered by the existing MederSub v1 API.

## Infrastructure separation
- Dedicated Supabase organization: `mederhoodev's Org`.
- Dedicated Supabase project: `VTU-Django`, ref `qtawkfzqfhrbckzhxtpd`, region `eu-west-2`.
- This app must never connect to, read, or write the Medersub platform's `medersend` database.
- The only integration with the existing platform is through its public v1 HTTP API.

## Verified MederSub v1 routes
- `GET /api/v1/services`: public live catalogue.
- `GET /api/v1/balance`: authenticated wallet balance.
- `POST /api/v1/airtime`
- `POST /api/v1/data`
- `POST /api/v1/validatecable`
- `POST /api/v1/subcable`
- `POST /api/v1/validatemeter`
- `POST /api/v1/payelectric`
- `POST /api/v1/education`
- `POST /api/v1/rechargepin`
- `POST /api/v1/transaction`: transaction lookup/reconciliation.

Service IDs must be taken from the live catalogue. Provider-prefixed IDs such as `MTN-S-...` and `MTN-I-...` are not to be reconstructed by Django. Provider routing remains controlled by the main platform. Do not call suppliers directly.

## Important wallet/account behavior
The v1 API key authenticates a specific Medersub profile. The v1 API reads and debits that profile's Medersub wallet and writes transactions against that profile. A single admin-configured key therefore represents one Medersub API account; it is not automatically a separate Medersub wallet for every Django customer. Final customer-wallet behavior must be agreed before enabling purchase submissions.

## Local development
1. Create a Python virtual environment.
2. Install `requirements.txt`.
3. Copy `.env.example` to `.env`.
4. Set `DATABASE_URL` to the PostgreSQL connection string for the dedicated VTU-Django Supabase project.
5. Generate a Fernet key for `FIELD_ENCRYPTION_KEY` and keep it private.
6. Run `python manage.py migrate`, then `python manage.py createsuperuser`.
7. Run `python manage.py runserver`.

## API key handling
A staff-only settings page accepts the v1 API key. It is encrypted with Fernet before being stored in this project's database. The plaintext key is never returned to a template or browser JavaScript. Back up `FIELD_ENCRYPTION_KEY`; without it the saved key cannot be decrypted.

## Current implementation status
- Django project structure and responsive customer dashboard scaffolded.
- Dedicated Supabase project created; database connection must be configured via deployment environment.
- Live public v1 service catalogue is fetched and displayed (read-only).
- No purchase requests are sent. No supplier calls or real purchases are performed.
