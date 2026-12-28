# VTU-Django

A separate Django VTU application powered by the existing MederSub v1 API. It is designed for independent deployments by non-technical platform owners.

## Infrastructure separation
- Dedicated Supabase organization: `mederhoodev's Org`.
- Dedicated Supabase project: `VTU-Django`, ref `qtawkfzqfhrbckzhxtpd`, region `eu-west-2`.
- This app must never connect to, read, or write the Medersub platform's `medersend` database.
- The only integration with the existing platform is through its public v1 HTTP API.

## First deployment and owner setup
1. Deploy the repository to Vercel.
2. Add the environment variables from `.env.example` in Vercel Project Settings. Use the connection string for the dedicated VTU-Django Supabase project only.
3. Add `DATABASE_URL` as a GitHub Actions repository secret too, so the manual migration workflow can access the same database. Never commit credentials.
4. In GitHub, open **Actions → Apply production database migrations → Run workflow**. This runs Django migrations against persistent Supabase PostgreSQL; it does not depend on Vercel's temporary build filesystem.
5. Open `https://YOUR-DOMAIN/setup/` and create the first administrator. The setup route closes after a superuser exists.
6. Sign in at `/admin/` to configure the installation.

The migration workflow is deliberately manual. Run it after deploying schema changes and before relying on features that need the new schema. It is safe to rerun because Django tracks applied migrations in the database.

## Initial administrator protection
- The setup operation runs inside a database transaction.
- A singleton setup-guard row is created by migration and locked with `select_for_update()` to serialize simultaneous first-admin submissions on PostgreSQL.
- The database is checked again for an existing superuser after acquiring the lock.
- Setup creates a new first administrator; it never promotes an existing customer account.
- Ordinary public registration always creates a non-staff, non-superuser account.
- Once any superuser exists, setup redirects to login and cannot be used to create another initial administrator. Further staff accounts must be created by an authenticated administrator.

## Verified MederSub v1 routes
- `GET /api/v1/services`: public live catalogue.
- `GET /api/v1/balance`: authenticated wallet balance.
- `POST /api/v1/airtime`, `/data`, `/validatecable`, `/subcable`, `/validatemeter`, `/payelectric`, `/education`, `/rechargepin`, `/transaction`.

Service IDs must be taken from the live catalogue. Provider-prefixed IDs are not to be reconstructed by Django. Provider routing remains controlled by the main platform. Do not call suppliers directly.

## Important wallet/account behavior
The v1 API key authenticates a specific Medersub profile. It reads and debits that profile's Medersub wallet and writes transactions against that profile. A single admin-configured key is one Medersub API account, not a separate wallet for every Django customer. Do not enable purchase submissions until customer-wallet behavior is explicitly designed.

## Local development
1. Create a Python virtual environment and install `requirements.txt`.
2. Copy `.env.example` to `.env`.
3. Set `DATABASE_URL` to the PostgreSQL connection string for the dedicated VTU-Django Supabase project.
4. Generate a Fernet key for `FIELD_ENCRYPTION_KEY` and keep it private.
5. Run `python manage.py migrate`.
6. Open `/setup/` to create the first administrator.
7. Run `python manage.py runserver`.

## API key handling
A staff-only settings page accepts the v1 API key. It is encrypted with Fernet before being stored in this project's database. The plaintext key is never returned to a template or browser JavaScript. Back up `FIELD_ENCRYPTION_KEY`; without it the saved key cannot be decrypted.

## Current implementation status
- Django project scaffold and responsive customer dashboard.
- Dedicated Supabase project; configure its database connection through environment variables.
- Live public v1 service catalogue is read-only.
- No purchase requests are sent. No supplier calls or real purchases are performed.
