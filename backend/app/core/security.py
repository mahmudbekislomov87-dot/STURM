from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import settings


def get_fernet() -> Fernet:
    configured_key = settings.credentials_encryption_key.strip()
    if configured_key:
        return Fernet(configured_key.encode("utf-8"))

    key_path = Path(__file__).resolve().parents[2] / ".sturm-vault.key"
    if not key_path.exists():
        key_path.write_bytes(Fernet.generate_key())
    return Fernet(key_path.read_bytes().strip())


def encrypt_secret(value: str) -> str:
    return get_fernet().encrypt(value.encode("utf-8")).decode("utf-8")


def decrypt_secret(value: str) -> str:
    try:
        return get_fernet().decrypt(value.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise ValueError("Provider credential could not be decrypted") from exc
