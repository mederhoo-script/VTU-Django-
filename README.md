# VTU-Django

A self-hosted, white-label VTU business platform powered by the MederSub v1 API.

**Every business owns an independent installation.** Each owner deploys their own copy of this project, connects their own database and manages their own customers, balances, transactions, branding, staff and settings. MederSub is the VTU engine/API provider only; it does not host this installation's customer-facing website or database.

## How each installation works

- One business = one independent GitHub repository copy and one Vercel project.
- Each business owner supplies and controls their own PostgreSQL database.
- Each installation has its own database tables, administrator, customer accounts, transaction history and business settings.
- The business owner saves their own MederSub v1 API key in the server-side admin settings. The key is encrypted in that installation's database.
- The API key authenticates the business owner's MederSub account and wallet. It is not a shared key supplied by this template.
- Customers use the business's website. They do not need MederSub accounts or API keys.
- Catalogue, service IDs, pricing, provider routing and VTU processing remain controlled by the main MederSub platform. This project must not call suppliers directly.

There is no central operator deployment, shared tenant database, tenant schema, tenant provisioning service or shared customer database.

## Requirements

- GitHub account.
- Vercel account.
- A PostgreSQL database that the business owner controls (for example, a separate Supabase project, Neon database or another PostgreSQL provider).
- The business owner's own MederSub v1 API key.
- A unique Django secret key for this installation.
- An owner-chosen private encryption code entered in the Django admin page.

## Deploy from your phone

[![Deploy with Vercel](https://vercel.com/button)](https://vercel.com/new/clone?repository-url=https%3A%2F%2Fgithub.com%2Fmederhoo-script%2FVTU-Django-&env=DB_NAME&env=DB_USER&env=DB_PASSWORD&env=DB_HOST&env=DB_PORT&env=DJANGO_SECRET_KEY)

1. Tap **Deploy to Vercel** and sign in to GitHub and Vercel.
2. Import the project as a new repository under the business owner's GitHub account.
3. Create a PostgreSQL database under the business owner's account. For Supabase, open the project's **Connect** dialog and select the Session Pooler connection details.
4. Enter the separate database environment variables described below. Enter the database password exactly as supplied; do not add quotes or URL-encode it.
5. Deploy the project. On a Production deployment, Vercel automatically applies pending Django migrations before completing the build.
6. Open `https://YOUR-DOMAIN/setup/` and create the first administrator account.
7. Sign in and open Django admin → MederSub v1 connection. Save a private owner encryption code (any strong phrase/code; it is not a Fernet key).
8. Complete business setup and enter the owner's MederSub API key. The app encrypts it before storing it.
9. Use the admin dashboard to manage the installation.

The owner should keep control of their Vercel project, GitHub repository, database account and environment variables. Do not send database passwords or Django secrets to the template provider.

## Environment variables

| Variable | Required | Purpose |
|---|---|---|
| `DB_NAME` | Yes in production | PostgreSQL database name (usually `postgres` for Supabase). |
| `DB_USER` | Yes in production | PostgreSQL username supplied by the database provider. |
| `DB_PASSWORD` | Yes in production | Original database password, entered unchanged. Special characters are supported. |
| `DB_HOST` | Yes in production | PostgreSQL host supplied by the database provider. |
| `DB_PORT` | No | PostgreSQL port; defaults to `5432`. |
| `DJANGO_SECRET_KEY` | Yes | A unique, private Django signing secret for this installation. |
| `DJANGO_DEBUG` | No | Keep `False` in production. |
| `DJANGO_ALLOWED_HOSTS` | No | Comma-separated allowed hosts; defaults include Vercel domains. |
| `FIELD_ENCRYPTION_KEY` | No (legacy only) | Optional backwards-compatibility key for installations created with the older encryption setup. New installations set an owner encryption code in Django admin instead. |

| `VTU_DEMO_MODE` | No | Enables simulated airtime/data checkouts only when `DJANGO_DEBUG=True`; never sends orders or charges a wallet. |

For Supabase, use the host, port, database and user shown in that business owner's own project's **Connect → Session Pooler** details. For example:

- `DB_HOST=aws-1-eu-west-1.pooler.supabase.com`
- `DB_PORT=5432`
- `DB_NAME=postgres`
- `DB_USER=postgres.<project-ref>`
- `DB_PASSWORD` = the original Supabase database password

Enter each value as a separate Vercel environment variable. Do not combine them into `DATABASE_URL`; do not put quote marks around the values. Django passes the password directly to the PostgreSQL driver, so characters such as `@`, `#`, `%` and `/` do not need URL encoding.

Generate the `DJANGO_SECRET_KEY` locally with:

```bash
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

Keep it private and back it up securely. The owner encryption code is entered in Django admin and is stored encrypted using `DJANGO_SECRET_KEY`. Keep both the Django secret and owner code safe. If either is lost, saved API credentials may become unrecoverable.

For local development, set `DJANGO_DEBUG=True` and omit all `DB_*` variables to use the local SQLite database. Production requires PostgreSQL.

## Automatic database migrations on Vercel

The Vercel build script checks the deployment environment:

- **Production:** runs `python manage.py migrate --noinput` using the `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST` and optional `DB_PORT` environment variables.
- **Preview:** skips migrations, so preview builds cannot change the live production database.
- **Local development/CI:** migrations are run explicitly by the developer or test workflow.

When adding a model or changing a field, create and commit the migration file with the code:

```bash
python manage.py makemigrations
git add .
git commit -m "Add database change"
git push
```

Vercel then applies the committed migration on the next Production deployment. For risky database changes, take a database backup first and use backward-compatible changes where possible. Do not delete or edit migration files that have already been applied to a live installation.

## First administrator protection

- The first administrator is created at `/setup/`.
- Setup runs inside a database transaction and locks a setup-guard row to prevent two first-admin requests from racing.
- The setup page closes after a superuser exists.
- Public registration always creates a normal customer account, never a staff user or superuser.
- Further staff accounts must be created by an authenticated administrator.

## MederSub, customer wallets and BillStack funding

The business owner configures the MederSub v1 API URL and their own API key in the installation's staff/admin settings. The API key stays server-side and is encrypted in the installation database. It authenticates only the business owner's MederSub account and upstream wallet; customers do not need MederSub accounts or API keys.

Each customer has a separate local wallet in this installation. The customer wallet is not the business owner's MederSub wallet. BillStack API credentials, webhook secret, enablement and default bank are configured in Django admin → MederSub v1 connection. Credentials are encrypted before storage.

Set the BillStack callback/webhook URL in the BillStack merchant dashboard to:

`https://YOUR-DOMAIN/webhooks/billstack/`

The webhook verifies BillStack's timestamped HMAC-SHA256 signature, checks the event, NGN currency, account reference and account number, then credits the local customer wallet and records a unique ledger entry. Repeated notifications with the same BillStack payment reference do not credit the wallet twice. Customers add their phone number under Profile before generating a dedicated virtual account.

The main MederSub platform remains the source of truth for service catalogue, service IDs, pricing, provider routing and supplier processing. Customer purchase submissions remain disabled until wallet reservations, purchase idempotency, refunds and upstream reconciliation are implemented and tested.

## Current implementation status

- Independent self-hosted deployment model.
- Per-installation business branding and owner setup.
- First administrator setup and customer registration.
- Staff/admin configuration for MederSub and BillStack with encrypted credentials.
- Customer wallet balances and an append-only funding ledger.
- BillStack dedicated-account provisioning, with customer phone details stored in the installation database.
- Signed, replay-window-checked and idempotent BillStack payment webhook credits.
- Customer wallet funding page and dashboard balance display.
- Read-only live catalogue retrieval and MederSub balance connection test.
- Production-only automatic migrations in the Vercel build script; preview deployments skip database migrations.
- BillStack has not yet been tested with a live merchant account. Live VTU purchases remain disabled; no real purchases or payments have been made during development.
- Airtime and data checkout pages support a local-only demo provider when both `DJANGO_DEBUG=True` and `VTU_DEMO_MODE=True`. The mock writes clearly labeled simulated transaction history and never contacts a network or charges a wallet. Production keeps this mode disabled and rejects checkout submissions.
