"""Secure credential storage using keyring with fallback to obfuscated file storage."""

import base64
import json
import logging
import os

logger = logging.getLogger(__name__)


# Service name prefix for keyring entries
SERVICE_PREFIX = "cashbook"


def _get_keyring():
    """Try to import keyring, return None if unavailable."""
    try:
        import keyring
        # Test that keyring backend is functional
        keyring.get_keyring()
        return keyring
    except Exception:
        logger.warning("Keyring backend unavailable, using file fallback")
        return None


def store_credential(service, key, secret):
    """Store a credential securely using keyring, with file fallback."""
    full_key = f"{SERVICE_PREFIX}_{service}_{key}"
    kr = _get_keyring()
    if kr:
        try:
            kr.set_password(SERVICE_PREFIX, full_key, secret)
            return
        except Exception:
            logger.warning("Failed to store credential in keyring, falling back to file", exc_info=True)
    # Fallback: obfuscated file storage (better than plaintext)
    _store_to_file(full_key, secret)


def get_credential(service, key):
    """Retrieve a credential from keyring, with file fallback."""
    full_key = f"{SERVICE_PREFIX}_{service}_{key}"
    kr = _get_keyring()
    if kr:
        try:
            value = kr.get_password(SERVICE_PREFIX, full_key)
            if value is not None:
                return value
        except Exception:
            logger.warning("Failed to retrieve credential from keyring, falling back to file", exc_info=True)
    # Fallback: obfuscated file storage
    return _load_from_file(full_key)


def delete_credential(service, key):
    """Delete a stored credential."""
    full_key = f"{SERVICE_PREFIX}_{service}_{key}"
    kr = _get_keyring()
    if kr:
        try:
            kr.delete_password(SERVICE_PREFIX, full_key)
        except Exception:
            logger.warning("Failed to delete credential from keyring", exc_info=True)
    _delete_from_file(full_key)


def _get_cred_file():
    """Get the path to the fallback credential file."""
    return os.path.join(os.path.expanduser("~"), ".cashbook_credentials")


def _store_to_file(key, secret):
    """Store credential in obfuscated file (fallback when keyring unavailable)."""
    cred_file = _get_cred_file()
    creds = {}
    if os.path.exists(cred_file):
        try:
            with open(cred_file, 'r') as f:
                creds = json.load(f)
        except Exception:
            logger.warning("Failed to read credential file, starting fresh", exc_info=True)
            creds = {}
    creds[key] = base64.b64encode(secret.encode()).decode()
    with open(cred_file, 'w') as f:
        json.dump(creds, f)
    # Restrict file permissions (Unix only)
    try:
        os.chmod(cred_file, 0o600)
    except Exception:
        logger.warning("Failed to set credential file permissions", exc_info=True)


def _load_from_file(key):
    """Load credential from obfuscated file."""
    cred_file = _get_cred_file()
    if not os.path.exists(cred_file):
        return None
    try:
        with open(cred_file, 'r') as f:
            creds = json.load(f)
        encoded = creds.get(key)
        if encoded:
            return base64.b64decode(encoded.encode()).decode()
    except Exception:
        logger.warning("Failed to load credential from file", exc_info=True)
    return None


def _delete_from_file(key):
    """Delete credential from obfuscated file."""
    cred_file = _get_cred_file()
    if not os.path.exists(cred_file):
        return
    try:
        with open(cred_file, 'r') as f:
            creds = json.load(f)
        if key in creds:
            del creds[key]
            with open(cred_file, 'w') as f:
                json.dump(creds, f)
    except Exception:
        logger.warning("Failed to delete credential from file", exc_info=True)
