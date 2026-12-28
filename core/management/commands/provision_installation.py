import os
import re
import secrets
from cryptography.fernet import Fernet
from urllib.parse import quote, urlunsplit

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from psycopg import sql


class Command(BaseCommand):
    help = "Provision an isolated PostgreSQL schema and login role for one VTU installation."

    def add_arguments(self, parser):
        parser.add_argument("--slug", required=True, help="Unique lowercase installation slug (letters, numbers and hyphens).")

    def handle(self, *args, **options):
        slug = options["slug"].strip().lower()
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,35}", slug):
            raise CommandError("Use a 1-36 character slug containing lowercase letters, numbers or hyphens.")

        if connection.vendor != "postgresql":
            raise CommandError("Provisioning requires the dedicated Supabase PostgreSQL database.")
        if not settings.DATABASES["default"].get("HOST"):
            raise CommandError("DATABASE_URL must point to the dedicated Supabase PostgreSQL project.")

        schema_name = "vtu_" + slug.replace("-", "_")
        role_name = schema_name + "_app"
        password = secrets.token_urlsafe(40)
        django_secret = secrets.token_urlsafe(64)
        field_encryption_key = Fernet.generate_key().decode()
        pooler_host = os.environ.get("SUPABASE_POOLER_HOST", "").strip()
        project_ref = os.environ.get("SUPABASE_PROJECT_REF", "").strip()
        if not pooler_host.endswith(".pooler.supabase.com") or not re.fullmatch(r"[a-z0-9]{20}", project_ref):
            raise CommandError(
                "Set SUPABASE_POOLER_HOST and SUPABASE_PROJECT_REF from the Supabase Connect dialog "
                "before provisioning Vercel installations."
            )

        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT to_regnamespace(%s), to_regrole(%s)",
                    [schema_name, role_name],
                )
                existing_schema, existing_role = cursor.fetchone()
                if existing_schema or existing_role:
                    raise CommandError(
                        "This installation schema or role already exists. Stop and investigate; "
                        "the command will not reuse or overwrite existing database access."
                    )

                cursor.execute(
                    sql.SQL(
                        "CREATE ROLE {} WITH LOGIN PASSWORD {} NOINHERIT "
                        "NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION "
                        "NOBYPASSRLS CONNECTION LIMIT 10"
                    ).format(sql.Identifier(role_name), sql.Literal(password))
                )
                cursor.execute(
                    sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(
                        sql.Identifier(settings.DATABASES["default"].get("NAME") or "postgres"),
                        sql.Identifier(role_name),
                    )
                )
                cursor.execute(
                    sql.SQL("CREATE SCHEMA {} AUTHORIZATION {}").format(
                        sql.Identifier(schema_name), sql.Identifier(role_name)
                    )
                )
                cursor.execute(
                    sql.SQL("ALTER ROLE {} SET search_path TO {}").format(
                        sql.Identifier(role_name), sql.Identifier(schema_name)
                    )
                )

        tenant_username = f"{role_name}.{project_ref}"
        database_name = settings.DATABASES["default"].get("NAME") or "postgres"
        tenant_netloc = f"{quote(tenant_username, safe='.')}:{quote(password, safe='')}@{pooler_host}:6543"
        tenant_url = urlunsplit(("postgresql", tenant_netloc, f"/{quote(database_name)}", "sslmode=require", ""))
        migration_netloc = f"{quote(tenant_username, safe='.')}:{quote(password, safe='')}@{pooler_host}:5432"
        migration_url = urlunsplit(("postgresql", migration_netloc, f"/{quote(database_name)}", "sslmode=require", ""))


        self.stdout.write(self.style.SUCCESS("Installation database access created."))
        self.stdout.write(f"DATABASE_SCHEMA={schema_name}")
        self.stdout.write(f"DATABASE_URL={tenant_url}")
        self.stdout.write(f"DATABASE_MIGRATION_URL={migration_url}")
        self.stdout.write("DJANGO_SECRET_KEY=" + django_secret)
        self.stdout.write("FIELD_ENCRYPTION_KEY=" + field_encryption_key)
        self.stdout.write("DJANGO_DEBUG=False")
        self.stdout.write(self.style.WARNING(
            "Copy these credentials securely now. The password is generated once and is not stored or shown again."
        ))
