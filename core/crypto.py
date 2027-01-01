from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings


def is_valid_fernet_key(key):
    """Return whether a configured value is a valid Fernet key."""
    if not key:
        return False
    try:
        Fernet(key.encode() if isinstance(key, str) else key)
    except (TypeError, ValueError):
        return False
    return True


def _fernet():
    key = settings.FIELD_ENCRYPTION_KEY
    if not key:
        raise RuntimeError("FIELD_ENCRYPTION_KEY is not configured.")
    try:
        return Fernet(key.encode() if isinstance(key, str) else key)
    except (TypeError, ValueError) as exc:
        raise RuntimeError(
            "FIELD_ENCRYPTION_KEY is invalid. Set it to a valid Fernet key."
        ) from exc


def encrypt_secret(value):
    return _fernet().encrypt(value.encode()).decode()


def decrypt_secret(value):
    try:
        return _fernet().decrypt(value.encode()).decode()
    except InvalidToken as exc:
        raise RuntimeError(
            "Stored API key cannot be decrypted. Check FIELD_ENCRYPTION_KEY."
        ) from exc
