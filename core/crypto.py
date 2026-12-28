from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
def _fernet():
    key=settings.FIELD_ENCRYPTION_KEY
    if not key: raise RuntimeError("FIELD_ENCRYPTION_KEY is not configured.")
    return Fernet(key.encode() if isinstance(key,str) else key)
def encrypt_secret(value): return _fernet().encrypt(value.encode()).decode()
def decrypt_secret(value):
    try: return _fernet().decrypt(value.encode()).decode()
    except InvalidToken as exc: raise RuntimeError("Stored API key cannot be decrypted. Check FIELD_ENCRYPTION_KEY.") from exc
