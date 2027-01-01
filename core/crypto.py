import base64
import hashlib
import secrets

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from django.conf import settings


def is_valid_fernet_key(key):
    """Return whether a configured legacy Fernet value is valid."""
    if not key:
        return False
    try:
        Fernet(key.encode() if isinstance(key, str) else key)
    except (TypeError, ValueError):
        return False
    return True


def _legacy_fernet():
    key = getattr(settings, "FIELD_ENCRYPTION_KEY", "")
    if not key:
        raise RuntimeError("Set an owner encryption code in Django admin before saving API credentials.")
    try:
        return Fernet(key.encode() if isinstance(key, str) else key)
    except (TypeError, ValueError) as exc:
        raise RuntimeError("The legacy FIELD_ENCRYPTION_KEY is invalid.") from exc


def _wrapping_fernet():
    """Derive a wrapping key from Django's deployment secret."""
    secret = getattr(settings, "SECRET_KEY", "")
    if not secret:
        raise RuntimeError("DJANGO_SECRET_KEY is required to protect the owner's encryption code.")
    digest = hashlib.sha256(("vtu-owner-secret-wrap:" + secret).encode()).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt_owner_secret(secret):
    return _wrapping_fernet().encrypt(secret.encode()).decode()


def decrypt_owner_secret(config):
    try:
        return _wrapping_fernet().decrypt(config.encrypted_encryption_secret.encode()).decode()
    except InvalidToken as exc:
        raise RuntimeError(
            "The stored owner encryption code cannot be opened. Check that DJANGO_SECRET_KEY has not changed."
        ) from exc


def _passphrase_fernet(secret, salt):
    try:
        salt_bytes = bytes.fromhex(salt)
    except (TypeError, ValueError) as exc:
        raise RuntimeError("The owner encryption salt is invalid. Re-save the encryption code in Django admin.") from exc
    if len(salt_bytes) < 16:
        raise RuntimeError("The owner encryption salt is missing. Re-save the encryption code in Django admin.")
    derived = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt_bytes,
        iterations=600000,
    ).derive(secret.encode())
    return Fernet(base64.urlsafe_b64encode(derived))


def encryption_is_configured():
    from .models import PlatformConfiguration
    config = PlatformConfiguration.objects.first()
    return bool(
        (config and config.encrypted_encryption_secret and config.encryption_salt)
        or is_valid_fernet_key(getattr(settings, "FIELD_ENCRYPTION_KEY", ""))
    )


def encrypt_secret(value, secret=None, salt=None):
    if secret is not None:
        if not salt:
            salt = secrets.token_hex(16)
        return _passphrase_fernet(secret, salt).encrypt(value.encode()).decode()
    from .models import PlatformConfiguration
    config = PlatformConfiguration.objects.first()
    if config and config.encrypted_encryption_secret and config.encryption_salt:
        owner_secret = decrypt_owner_secret(config)
        return _passphrase_fernet(owner_secret, config.encryption_salt).encrypt(value.encode()).decode()
    return _legacy_fernet().encrypt(value.encode()).decode()


def decrypt_secret(value):
    from .models import PlatformConfiguration
    config = PlatformConfiguration.objects.first()
    try:
        if config and config.encrypted_encryption_secret and config.encryption_salt:
            owner_secret = decrypt_owner_secret(config)
            return _passphrase_fernet(owner_secret, config.encryption_salt).decrypt(value.encode()).decode()
        return _legacy_fernet().decrypt(value.encode()).decode()
    except InvalidToken as exc:
        raise RuntimeError(
            "Stored API key cannot be decrypted. Check the owner's encryption code and DJANGO_SECRET_KEY."
        ) from exc
