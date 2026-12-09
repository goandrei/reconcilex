"""Encryption helpers for provider credentials at rest."""

import json
from typing import Any

from cryptography.fernet import Fernet, InvalidToken

from app.config import get_settings


class CredentialConfigurationError(Exception):
    """Raised when credential encryption has not been safely configured."""


def _fernet() -> Fernet:
    key = get_settings().provider_credentials_key.encode()
    if not key:
        raise CredentialConfigurationError("PROVIDER_CREDENTIALS_KEY must be configured before storing credentials.")
    try:
        return Fernet(key)
    except ValueError as error:
        raise CredentialConfigurationError("PROVIDER_CREDENTIALS_KEY is not a valid Fernet key.") from error


def encrypt_credentials(credentials: dict[str, Any]) -> str:
    """Encrypt JSON credentials for persistence; plaintext is never logged or returned."""
    serialized = json.dumps(credentials, sort_keys=True, separators=(",", ":")).encode()
    return _fernet().encrypt(serialized).decode()


def decrypt_credentials(ciphertext: str) -> dict[str, Any]:
    """Decrypt stored credentials for a provider adapter only."""
    try:
        value = _fernet().decrypt(ciphertext.encode())
        decoded = json.loads(value)
    except (InvalidToken, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise CredentialConfigurationError("Stored provider credentials cannot be decrypted.") from error
    if not isinstance(decoded, dict):
        raise CredentialConfigurationError("Stored provider credentials have an invalid shape.")
    return decoded
