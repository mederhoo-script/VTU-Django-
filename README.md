# VTU-Django

A white-label VTU business application powered by the existing MederSub v1 API. Each deployment is operated by one independent business administrator, who manages their own customers. MederSub remains the transaction engine; it is not the customer-management dashboard for these businesses.

## One-time operator control plane

Before sharing the template, the platform owner deploys the original repository as a private operator project in Vercel. This is the only deployment that receives the Supabase project's privileged postgres connection. Do not share this operator deployment or its environment variables with business owners.

Set these operator-project variables:
- DATABASE_URL: the Supabase shared session-pooler URL for postgres (port 5432).
- DATABASE_MIGRATION_URL: the same postgres session-pooler URL.
- DATABASE_SCHEMA=public.
- DJANGO_SECRET_KEY and FIELD_ENCRYPTION_KEY: private secrets for this operator deployment.
- SUPABASE_POOLER_HOST: the exact shared-pooler hostname copied from Supabase Connect.
- SUPABASE_PROJECT_REF=qtawkfzqfhrbckzhxtpd.
- PROVISIONING_ENABLED=True and DJANGO_DEBUG=False.

Deploy the operator project, open /setup/ once to create the platform owner's administrator account, then use /operator/installations/ to provision each business. The operator page returns that business's restricted database URLs and fresh application secrets once. Give those values only to that business owner. Customer deployments must use their own schema credentials and PROVISIONING_ENABLED=False.

## Deploy from your phone

[![Deploy with Vercel](https://vercel.com/button)](https://vercel.com/new/clone?repository-url=https%3A%2F%2Fgithub.com%2Fmederhoo-script%2FVTU-Django-&env=DATABASE_URL&env=DATABASE_MIGRATION_URL&env=DATABASE_SCHEMA&env=DJANGO_SECRET_KEY&env=FIELD_ENCRYPTION_KEY)

Each business owner deploys a separate copy of this repository. The operator first provisions that installation and securely provides its one-time environment values. During Vercel import, create a new GitHub repository for the copy, enter the provided environment variables, and deploy. The Vercel build automatically applies database migrations using the session-pooler URL. When deployment succeeds, open /setup/ to create the business administrator.

## Business and data boundaries

- Each deployed copy represents one independent VTU business.
- That business administrator manages only their own customers, transactions, branding, settings and staff.
- Customers register on that administrator's website. They do not need MederSub accounts or API keys.
- The administrator configures their own MederSub v1 API key. It stays server-side and is encrypted in that installation's database.
- The API key represents that administrator's MederSub profile and wallet. Customer purchases use the administrator's connected MederSub account; customers do not share a global MederSub login.
- The main MederSub platform remains the source of truth for catalogue, service IDs, pricing, provider routing and purchase processing. Django must not call suppliers directly.

## Shared Supabase project, isolated installation schemas

All installations use the single dedicated Supabase project VTU-Django (ref qtawkfzqfhrbckzhxtpd, eu-west-2). Never use the main Medersub medersend project. Vercel deployments use the Supabase shared transaction pooler (IPv4, port 6543), not the direct database host. The central operator deployment connects through the shared session pooler (IPv4, port 5432) so its privileged provisioning and migration tasks have session semantics.

Each installation must be provisioned with:
- A unique PostgreSQL schema, for example vtu_shop_abc123.
- A unique PostgreSQL login role that owns that schema and has no elevated database privileges.
- A DATABASE_URL using that role through the transaction pooler (port 6543) for Vercel runtime.
- A DATABASE_MIGRATION_URL using the same role through the session pooler (port 5432) for build-time migrations.
- DATABASE_SCHEMA set to that installation's schema.

The restricted PostgreSQL role is configured with a role-level search_path containing only its installation schema. Django checks current_schema() on each new PostgreSQL connection against DATABASE_SCHEMA and disables prepared statements for Supavisor transaction pooling. Migrations and all Django tables (including auth users, sessions, and transactions) are created in that schema. The scoped role is not a member of postgres, service_role, or another privileged role. Never give a deployment the project-level postgres password or a shared administrator connection string.

### Provisioning an installation (operator-only)

The provision_installation management command is for the project operator, not for a customer deployment. Run it from a trusted environment using the dedicated project's postgres connection and DATABASE_SCHEMA=public:

    DATABASE_URL='postgresql://postgres.qtawkfzqfhrbckzhxtpd:...@YOUR-POOLER-HOST:5432/postgres?sslmode=require' \
    DATABASE_SCHEMA=public \
    SUPABASE_POOLER_HOST='YOUR-POOLER-HOST' \
    SUPABASE_PROJECT_REF='qtawkfzqfhrbckzhxtpd' \
    DJANGO_SECRET_KEY='...' \
    DJANGO_DEBUG=False \
    python manage.py provision_installation --slug shop-abc123

The command creates a schema and a low-privilege login role, sets the role's default search path, and prints a tenant-only connection URL once. The trusted operator can also enable the superuser-only phone-friendly page at /operator/installations/ by setting PROVISIONING_ENABLED=True on the central operator deployment. That central deployment must use the dedicated project's postgres database connection and DATABASE_SCHEMA=public. Keep its master database URL server-side and never put it on customer deployments. The page returns a tenant URL once and disables browser caching. Deliver that URL securely to the business owner. Do not paste it into chat, commit it, or put it in frontend code. If provisioning reports that the schema or role already exists, stop and investigate instead of reusing credentials.

The provisioning command also generates a fresh Django secret and Fernet encryption key for each installation. The business owner deploys their copy to Vercel and copies the one-time output into the project environment variables:
- DATABASE_URL: the tenant-only transaction-pooler URL for runtime.
- DATABASE_MIGRATION_URL: the tenant-only session-pooler URL for automatic build-time migrations.
- DATABASE_SCHEMA: the exact schema name supplied by the operator.
- DJANGO_SECRET_KEY: a new random secret for this deployment.
- FIELD_ENCRYPTION_KEY: a new Fernet key for this deployment.
- DJANGO_DEBUG=False.

The central operator deployment must set both DATABASE_URL and DATABASE_MIGRATION_URL to the same shared session-pooler URL from Supabase Connect (port 5432), set DATABASE_SCHEMA=public, SUPABASE_POOLER_HOST to the exact shared-pooler hostname, SUPABASE_PROJECT_REF to qtawkfzqfhrbckzhxtpd, and PROVISIONING_ENABLED=True. It also needs its own DJANGO_SECRET_KEY and FIELD_ENCRYPTION_KEY. Do not guess the pooler hostname from the region; Supabase assigns it. Keep the operator's postgres password only in the central operator deployment. Customer deployments must use PROVISIONING_ENABLED=False.

The GitHub Actions migration workflow remains available as a manual fallback; if used, set its DATABASE_URL secret to the tenant's session-pooler URL. The normal Vercel deployment does not require configuring GitHub Actions secrets. Never use the operator's master database URL in a customer deployment.

## First administrator setup

1. Tap Deploy to Vercel, sign in to GitHub and Vercel, and import your own repository copy.
2. Enter the five values supplied by the operator: DATABASE_URL, DATABASE_MIGRATION_URL, DATABASE_SCHEMA, DJANGO_SECRET_KEY and FIELD_ENCRYPTION_KEY.
3. Deploy. Vercel automatically runs the database migrations during the build.
4. Open https://YOUR-DOMAIN/setup/ and create the first administrator.
5. Sign in and complete /owner/setup/ to set the business name, logo, colours, support contacts and MederSub v1 API key. Use /admin/ to manage customers and inspect transaction records.

The setup route closes after a superuser exists. Public registration always creates an ordinary customer account.

## Initial administrator protection

- Setup runs inside a database transaction.
- A singleton setup-guard row is created by migration and locked with select_for_update() to serialize simultaneous first-admin submissions on PostgreSQL.
- The database is checked again for an existing superuser after acquiring the lock.
- Setup creates a new first administrator; it never promotes an existing customer account.
- Ordinary public registration always creates a non-staff, non-superuser account.
- Once any superuser exists, setup redirects to login. Further staff accounts must be created by an authenticated administrator.

## Verified MederSub v1 routes

- GET /api/v1/services: public live catalogue.
- GET /api/v1/balance: authenticated wallet balance.
- POST /api/v1/airtime, /data, /validatecable, /subcable, /validatemeter, /payelectric, /education, /rechargepin, /transaction.

Service IDs must come from the live catalogue. Provider-prefixed IDs must never be reconstructed by Django. Provider routing remains controlled by the main platform.

## Purchase and wallet behavior

The v1 API key authenticates one MederSub profile and accesses/debits that profile's MederSub wallet. It does not create a separate MederSub wallet for each Django customer. The administrator owns the connected engine account; the Django installation owns its customer accounts and local transaction history. Do not enable purchase submissions until the customer-facing funding, balance, order and reconciliation behavior has been explicitly implemented and tested.

## Local development

1. Create a Python virtual environment and install requirements.txt.
2. Copy .env.example to .env.
3. For local SQLite development, set DJANGO_DEBUG=True and omit DATABASE_URL.
4. For PostgreSQL development, set DATABASE_URL and an explicit DATABASE_SCHEMA.
5. Generate a Fernet key for FIELD_ENCRYPTION_KEY and keep it private.
6. Run python manage.py migrate, then python manage.py runserver.
7. Open /setup/ to create the first administrator.

## API key handling

The staff-only settings page accepts the v1 API key. It is encrypted with Fernet before being stored. The plaintext key is never returned to a template or browser JavaScript. Back up each installation's FIELD_ENCRYPTION_KEY; without it, that installation's saved key cannot be decrypted.

## Current implementation status

- Django project scaffold and responsive customer dashboard.
- Dedicated Supabase project is active.
- Per-installation PostgreSQL schema and restricted-role connection support.
- Operator-only schema/role provisioning command.
- Per-installation business branding, support contacts and owner setup wizard.
- Live public v1 service catalogue is read-only.
- No purchase requests are sent. No supplier calls or real purchases are performed.
