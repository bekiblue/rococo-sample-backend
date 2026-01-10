"""
TOTP (Time-based One-Time Password) helper functions for two-factor authentication.

This module provides utilities for:
- Generating TOTP secrets
- Verifying TOTP codes with clock skew tolerance
- Generating QR codes for authenticator app setup
- Managing backup codes for account recovery
"""

import base64
import hashlib
import io
import secrets
from typing import List, Tuple

import pyotp
import qrcode


def generate_totp_secret() -> str:
    """
    Generate a random base32-encoded TOTP secret.

    Returns:
        str: A 32-character base32-encoded secret suitable for TOTP
    """
    # Generate 20 random bytes (160 bits) and encode as base32
    random_bytes = secrets.token_bytes(20)
    secret = base64.b32encode(random_bytes).decode('utf-8')
    return secret


def verify_totp_code(secret: str, code: str, window: int = 1) -> bool:
    """
    Verify a TOTP code against a secret with clock skew tolerance.

    Args:
        secret: The base32-encoded TOTP secret
        code: The 6-digit TOTP code to verify
        window: Number of time windows to check before and after current time
                (default: 1, which allows ±30 seconds tolerance)

    Returns:
        bool: True if the code is valid, False otherwise
    """
    try:
        totp = pyotp.TOTP(secret)
        return totp.verify(code, valid_window=window)
    except Exception:
        return False


def generate_qr_code_uri(secret: str, email: str, issuer_name: str = "Rococo") -> str:
    """
    Generate an otpauth:// URI for QR code generation.

    Args:
        secret: The base32-encoded TOTP secret
        email: The user's email address (used as account identifier)
        issuer_name: The name of the application/service (default: "Rococo")

    Returns:
        str: An otpauth:// URI that can be used to generate a QR code
    """
    totp = pyotp.TOTP(secret)
    return totp.provisioning_uri(name=email, issuer_name=issuer_name)


def generate_qr_code_image(uri: str) -> str:
    """
    Generate a QR code image from an otpauth:// URI.

    Args:
        uri: The otpauth:// URI to encode in the QR code

    Returns:
        str: Base64-encoded PNG image of the QR code
    """
    # Create QR code
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(uri)
    qr.make(fit=True)

    # Generate image
    img = qr.make_image(fill_color="black", back_color="white")

    # Convert to base64
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    buffer.seek(0)
    img_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')

    return img_base64


def generate_backup_codes(count: int = 10) -> List[str]:
    """
    Generate a list of backup codes for account recovery.

    Args:
        count: Number of backup codes to generate (default: 10)

    Returns:
        List[str]: List of backup codes (8 characters each, alphanumeric)
    """
    codes = []
    for _ in range(count):
        # Generate 8 random alphanumeric characters
        code = secrets.token_hex(4).upper()  # 4 bytes = 8 hex chars
        codes.append(code)
    return codes


def hash_backup_codes(codes: List[str]) -> str:
    """
    Hash a list of backup codes for secure storage.

    The codes are hashed individually and stored as a newline-separated string.

    Args:
        codes: List of backup codes to hash

    Returns:
        str: Newline-separated string of hashed backup codes
    """
    hashed_codes = []
    for code in codes:
        # Use SHA-256 for hashing (simpler than bcrypt, sufficient for backup codes)
        code_hash = hashlib.sha256(code.encode('utf-8')).hexdigest()
        hashed_codes.append(code_hash)
    return '\n'.join(hashed_codes)


def verify_backup_code(codes_hash: str, code: str) -> Tuple[bool, str]:
    """
    Verify a backup code and return updated hash list with the code removed.

    Args:
        codes_hash: Newline-separated string of hashed backup codes
        code: The backup code to verify

    Returns:
        Tuple[bool, str]: (is_valid, updated_codes_hash)
            - is_valid: True if the code matches one of the hashes
            - updated_codes_hash: The hash list with the matched code removed,
                                 or the original hash list if no match
    """
    if not codes_hash:
        return False, codes_hash

    # Hash the provided code
    code_hash = hashlib.sha256(code.encode('utf-8')).hexdigest()

    # Split the stored hashes
    stored_hashes = codes_hash.split('\n')

    # Check if the code hash exists
    if code_hash in stored_hashes:
        # Remove the used code
        stored_hashes.remove(code_hash)
        updated_hash = '\n'.join(stored_hashes)
        return True, updated_hash

    return False, codes_hash
