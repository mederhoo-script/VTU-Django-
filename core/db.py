from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db.backends.signals import connection_created


def verify_installation_schema(sender, connection, **kwargs):
    if connection.vendor != "postgresql":
        return
    expected = getattr(settings, "DATABASE_SCHEMA", None)
    if not expected:
        return
    with connection.cursor() as cursor:
        cursor.execute("SELECT current_schema()")
        actual = cursor.fetchone()[0]
    if actual != expected:
        raise ImproperlyConfigured(
            f"Database role resolved schema {actual!r}, but this installation requires {expected!r}. "
            "Check the tenant role's search_path and DATABASE_SCHEMA."
        )


connection_created.connect(
    verify_installation_schema,
    dispatch_uid="core.verify_installation_schema",
)
