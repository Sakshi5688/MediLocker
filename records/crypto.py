"""AES-256-GCM: hides the data and detects any change to it."""

import base64
import binascii
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

NONCE_BYTES = 12


def _cipher():
    try:
        key = base64.b64decode(settings.RECORD_KEY, validate=True)
    except binascii.Error:
        key = b""
    if len(key) != 32:
        raise ImproperlyConfigured("RECORD_KEY is missing or wrong. Run: python manage.py make_record_key")
    return AESGCM(key)


def encrypt(data: bytes, context: str) -> bytes:
    """`context` is not stored. The same value is needed to decrypt."""
    nonce = os.urandom(NONCE_BYTES)  # must be new every time
    return nonce + _cipher().encrypt(nonce, data, context.encode())


def decrypt(blob: bytes, context: str) -> bytes:
    blob = bytes(blob)
    return _cipher().decrypt(blob[:NONCE_BYTES], blob[NONCE_BYTES:], context.encode())
