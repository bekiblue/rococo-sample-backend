"""
Tests for common/helpers/totp.py
"""
import base64
import time
from unittest.mock import patch

import pyotp
import pytest

from common.helpers.totp import (
    generate_totp_secret,
    verify_totp_code,
    generate_qr_code_uri,
    generate_qr_code_image,
    generate_backup_codes,
    hash_backup_codes,
    verify_backup_code,
)


class TestGenerateTotpSecret:
    """Test cases for generate_totp_secret function."""

    def test_generate_secret_returns_string(self):
        """Test that generate_totp_secret returns a string."""
        secret = generate_totp_secret()
        assert isinstance(secret, str)

    def test_generate_secret_returns_base32(self):
        """Test that the secret is valid base32."""
        secret = generate_totp_secret()
        # Should be decodable as base32
        try:
            base64.b32decode(secret)
            is_valid = True
        except Exception:
            is_valid = False
        assert is_valid

    def test_generate_secret_length(self):
        """Test that the secret has appropriate length."""
        secret = generate_totp_secret()
        # 20 bytes encoded in base32 = 32 characters
        assert len(secret) == 32

    def test_generate_secret_uniqueness(self):
        """Test that consecutive calls generate different secrets."""
        secret1 = generate_totp_secret()
        secret2 = generate_totp_secret()
        assert secret1 != secret2


class TestVerifyTotpCode:
    """Test cases for verify_totp_code function."""

    def test_verify_valid_code(self):
        """Test verification of a valid TOTP code."""
        secret = pyotp.random_base32()
        totp = pyotp.TOTP(secret)
        valid_code = totp.now()

        result = verify_totp_code(secret, valid_code)
        assert result is True

    def test_verify_invalid_code(self):
        """Test verification of an invalid TOTP code."""
        secret = pyotp.random_base32()
        invalid_code = "000000"

        result = verify_totp_code(secret, invalid_code)
        assert result is False

    def test_verify_code_with_clock_skew(self):
        """Test that clock skew tolerance works."""
        secret = pyotp.random_base32()
        totp = pyotp.TOTP(secret)

        # Get code from 30 seconds ago
        past_time = time.time() - 30
        with patch('pyotp.TOTP.timecode') as mock_timecode:
            mock_timecode.return_value = int(past_time // 30)
            past_code = totp.now()

        # Verify the past code with window=1 (should work)
        result = verify_totp_code(secret, past_code, window=1)
        assert result is True

    def test_verify_expired_code(self):
        """Test that expired codes are rejected."""
        secret = pyotp.random_base32()
        totp = pyotp.TOTP(secret)

        # Get code from 2 minutes ago
        past_time = time.time() - 120
        with patch('pyotp.TOTP.timecode') as mock_timecode:
            mock_timecode.return_value = int(past_time // 30)
            past_code = totp.now()

        # Verify with window=1 (should fail as it's beyond tolerance)
        result = verify_totp_code(secret, past_code, window=1)
        assert result is False

    def test_verify_code_with_invalid_secret(self):
        """Test verification with invalid secret."""
        result = verify_totp_code("invalid-secret", "123456")
        assert result is False

    def test_verify_code_with_empty_code(self):
        """Test verification with empty code."""
        secret = pyotp.random_base32()
        result = verify_totp_code(secret, "")
        assert result is False


class TestGenerateQrCodeUri:
    """Test cases for generate_qr_code_uri function."""

    def test_generate_uri_format(self):
        """Test that the URI follows otpauth:// format."""
        secret = pyotp.random_base32()
        email = "test@example.com"

        uri = generate_qr_code_uri(secret, email)

        assert uri.startswith("otpauth://totp/")
        # Email may be URL-encoded (@ becomes %40)
        assert email in uri or "test%40example.com" in uri
        assert secret in uri

    def test_generate_uri_with_custom_issuer(self):
        """Test URI generation with custom issuer name."""
        secret = pyotp.random_base32()
        email = "test@example.com"
        issuer = "MyApp"

        uri = generate_qr_code_uri(secret, email, issuer_name=issuer)

        assert issuer in uri

    def test_generate_uri_with_default_issuer(self):
        """Test URI generation with default issuer name."""
        secret = pyotp.random_base32()
        email = "test@example.com"

        uri = generate_qr_code_uri(secret, email)

        assert "Rococo" in uri


class TestGenerateQrCodeImage:
    """Test cases for generate_qr_code_image function."""

    def test_generate_image_returns_base64(self):
        """Test that the function returns a base64-encoded string."""
        secret = pyotp.random_base32()
        uri = generate_qr_code_uri(secret, "test@example.com")

        img_base64 = generate_qr_code_image(uri)

        assert isinstance(img_base64, str)
        # Should be decodable as base64
        try:
            base64.b64decode(img_base64)
            is_valid = True
        except Exception:
            is_valid = False
        assert is_valid

    def test_generate_image_length(self):
        """Test that the generated image has reasonable length."""
        secret = pyotp.random_base32()
        uri = generate_qr_code_uri(secret, "test@example.com")

        img_base64 = generate_qr_code_image(uri)

        # QR code images are typically at least a few hundred bytes
        assert len(img_base64) > 100


class TestGenerateBackupCodes:
    """Test cases for generate_backup_codes function."""

    def test_generate_default_count(self):
        """Test generating default number of backup codes."""
        codes = generate_backup_codes()
        assert len(codes) == 10

    def test_generate_custom_count(self):
        """Test generating custom number of backup codes."""
        codes = generate_backup_codes(count=5)
        assert len(codes) == 5

    def test_backup_codes_format(self):
        """Test that backup codes have correct format."""
        codes = generate_backup_codes()
        for code in codes:
            # Should be 8 characters
            assert len(code) == 8
            # Should be uppercase hex
            assert code.isupper()
            assert all(c in "0123456789ABCDEF" for c in code)

    def test_backup_codes_uniqueness(self):
        """Test that backup codes are unique."""
        codes = generate_backup_codes(count=20)
        assert len(codes) == len(set(codes))


class TestHashBackupCodes:
    """Test cases for hash_backup_codes function."""

    def test_hash_codes_returns_string(self):
        """Test that hashing returns a string."""
        codes = ["CODE1234", "CODE5678"]
        hashed = hash_backup_codes(codes)
        assert isinstance(hashed, str)

    def test_hash_codes_format(self):
        """Test that hashed codes are newline-separated."""
        codes = ["CODE1234", "CODE5678", "CODE9012"]
        hashed = hash_backup_codes(codes)
        lines = hashed.split('\n')
        assert len(lines) == 3

    def test_hash_codes_not_plaintext(self):
        """Test that codes are not stored in plaintext."""
        codes = ["CODE1234", "CODE5678"]
        hashed = hash_backup_codes(codes)
        assert "CODE1234" not in hashed
        assert "CODE5678" not in hashed

    def test_hash_codes_deterministic(self):
        """Test that hashing the same code produces the same hash."""
        codes = ["CODE1234"]
        hashed1 = hash_backup_codes(codes)
        hashed2 = hash_backup_codes(codes)
        assert hashed1 == hashed2


class TestVerifyBackupCode:
    """Test cases for verify_backup_code function."""

    def test_verify_valid_code(self):
        """Test verification of a valid backup code."""
        codes = ["CODE1234", "CODE5678"]
        hashed = hash_backup_codes(codes)

        is_valid, updated_hash = verify_backup_code(hashed, "CODE1234")

        assert is_valid is True
        # The code should be removed from the hash
        assert updated_hash != hashed

    def test_verify_invalid_code(self):
        """Test verification of an invalid backup code."""
        codes = ["CODE1234", "CODE5678"]
        hashed = hash_backup_codes(codes)

        is_valid, updated_hash = verify_backup_code(hashed, "INVALID")

        assert is_valid is False
        # The hash should remain unchanged
        assert updated_hash == hashed

    def test_verify_code_single_use(self):
        """Test that backup codes can only be used once."""
        codes = ["CODE1234", "CODE5678"]
        hashed = hash_backup_codes(codes)

        # Use the code once
        is_valid1, updated_hash = verify_backup_code(hashed, "CODE1234")
        assert is_valid1 is True

        # Try to use the same code again
        is_valid2, _ = verify_backup_code(updated_hash, "CODE1234")
        assert is_valid2 is False

    def test_verify_code_removes_only_used(self):
        """Test that only the used code is removed."""
        codes = ["CODE1234", "CODE5678", "CODE9012"]
        hashed = hash_backup_codes(codes)

        # Use one code
        is_valid, updated_hash = verify_backup_code(hashed, "CODE5678")
        assert is_valid is True

        # The other codes should still be valid
        is_valid1, _ = verify_backup_code(updated_hash, "CODE1234")
        is_valid2, _ = verify_backup_code(updated_hash, "CODE9012")
        assert is_valid1 is True
        assert is_valid2 is True

    def test_verify_with_empty_hash(self):
        """Test verification with empty hash string."""
        is_valid, updated_hash = verify_backup_code("", "CODE1234")
        assert is_valid is False
        assert updated_hash == ""

    def test_verify_all_codes_consumed(self):
        """Test behavior when all codes are consumed."""
        codes = ["CODE1234"]
        hashed = hash_backup_codes(codes)

        # Use the only code
        is_valid, updated_hash = verify_backup_code(hashed, "CODE1234")
        assert is_valid is True
        # Updated hash should be empty or contain no codes
        assert updated_hash == ""
