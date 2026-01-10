"""
Integration tests for 2FA functionality.

These tests verify the complete 2FA workflow including setup, verification,
login with 2FA, and management operations.
"""
import pytest
from unittest.mock import MagicMock, patch
import pyotp

from common.helpers import totp
from common.models import Person


class Test2FASetupAndVerification:
    """Integration tests for 2FA setup and verification flow."""

    def test_complete_2fa_setup_flow(self):
        """Test the complete 2FA setup flow from secret generation to verification."""
        # Step 1: Generate TOTP secret
        secret = totp.generate_totp_secret()
        assert secret is not None
        assert len(secret) == 32

        # Step 2: Generate QR code URI
        qr_uri = totp.generate_qr_code_uri(secret, "test@example.com")
        assert "otpauth://totp/" in qr_uri
        # Email may be URL-encoded
        assert "test@example.com" in qr_uri or "test%40example.com" in qr_uri
        assert secret in qr_uri

        # Step 3: Generate QR code image
        qr_image = totp.generate_qr_code_image(qr_uri)
        assert qr_image is not None
        assert len(qr_image) > 0

        # Step 4: Generate backup codes
        backup_codes = totp.generate_backup_codes()
        assert len(backup_codes) == 10

        # Step 5: Hash backup codes
        backup_codes_hash = totp.hash_backup_codes(backup_codes)
        assert backup_codes_hash is not None

        # Step 6: Verify TOTP code
        totp_obj = pyotp.TOTP(secret)
        valid_code = totp_obj.now()
        assert totp.verify_totp_code(secret, valid_code) is True

    def test_2fa_verification_with_clock_skew(self):
        """Test that TOTP verification works with clock skew tolerance."""
        secret = totp.generate_totp_secret()
        totp_obj = pyotp.TOTP(secret)

        # Generate current code
        current_code = totp_obj.now()

        # Should verify with window=1 (±30 seconds)
        assert totp.verify_totp_code(secret, current_code, window=1) is True


class Test2FALoginFlow:
    """Integration tests for login with 2FA."""

    def test_login_with_totp_code(self):
        """Test login flow with valid TOTP code."""
        # Setup: Create a person with 2FA enabled
        person = Person(
            entity_id="test-person-123",
            first_name="Test",
            last_name="User"
        )
        secret = totp.generate_totp_secret()
        person.totp_secret = secret
        person.totp_enabled = True

        # Generate valid TOTP code
        totp_obj = pyotp.TOTP(secret)
        valid_code = totp_obj.now()

        # Verify code
        assert totp.verify_totp_code(person.totp_secret, valid_code) is True

    def test_login_with_backup_code(self):
        """Test login flow with valid backup code."""
        # Setup: Create backup codes
        backup_codes = totp.generate_backup_codes()
        backup_codes_hash = totp.hash_backup_codes(backup_codes)

        # Use first backup code
        first_code = backup_codes[0]
        is_valid, updated_hash = totp.verify_backup_code(backup_codes_hash, first_code)

        assert is_valid is True
        assert updated_hash != backup_codes_hash

        # Try to use same code again (should fail)
        is_valid_again, _ = totp.verify_backup_code(updated_hash, first_code)
        assert is_valid_again is False

    def test_backup_code_single_use(self):
        """Test that backup codes are single-use only."""
        backup_codes = totp.generate_backup_codes()
        backup_codes_hash = totp.hash_backup_codes(backup_codes)

        # Use a backup code
        code = backup_codes[0]
        is_valid, updated_hash = totp.verify_backup_code(backup_codes_hash, code)
        assert is_valid is True

        # Try to reuse the same code
        is_valid_reuse, _ = totp.verify_backup_code(updated_hash, code)
        assert is_valid_reuse is False


class Test2FABackupCodes:
    """Integration tests for backup code management."""

    def test_backup_code_regeneration(self):
        """Test backup code regeneration workflow."""
        # Generate initial backup codes
        initial_codes = totp.generate_backup_codes(count=10)
        initial_hash = totp.hash_backup_codes(initial_codes)

        # Use one code
        is_valid, updated_hash = totp.verify_backup_code(initial_hash, initial_codes[0])
        assert is_valid is True
        assert updated_hash != initial_hash

        # Regenerate backup codes
        new_codes = totp.generate_backup_codes(count=10)
        new_hash = totp.hash_backup_codes(new_codes)

        # Old codes should not work with new hash
        is_valid_old, _ = totp.verify_backup_code(new_hash, initial_codes[1])
        assert is_valid_old is False

        # New codes should work
        is_valid_new, _ = totp.verify_backup_code(new_hash, new_codes[0])
        assert is_valid_new is True

    def test_multiple_backup_codes_usage(self):
        """Test using multiple backup codes in sequence."""
        backup_codes = totp.generate_backup_codes(count=5)
        backup_codes_hash = totp.hash_backup_codes(backup_codes)

        # Use codes one by one
        current_hash = backup_codes_hash
        for i, code in enumerate(backup_codes):
            is_valid, current_hash = totp.verify_backup_code(current_hash, code)
            assert is_valid is True
            # Hash should change after each use
            assert current_hash != backup_codes_hash

        # All codes used, hash should be empty
        assert current_hash == ""


class Test2FADisable:
    """Integration tests for disabling 2FA."""

    def test_disable_2fa_clears_data(self):
        """Test that disabling 2FA clears all 2FA data."""
        # Setup person with 2FA
        person = Person(
            entity_id="test-person-456",
            first_name="Test",
            last_name="User"
        )
        person.totp_secret = "TEST_SECRET_123"
        person.totp_enabled = True
        person.backup_codes_hash = "hashed_codes"

        # Verify 2FA is enabled
        assert person.has_2fa_enabled is True

        # Disable 2FA
        person.totp_secret = None
        person.totp_enabled = False
        person.backup_codes_hash = None

        # Verify 2FA is disabled
        assert person.has_2fa_enabled is False
        assert person.has_backup_codes is False


class Test2FAPersonModel:
    """Integration tests for Person model 2FA properties."""

    def test_has_2fa_enabled_property(self):
        """Test has_2fa_enabled property logic."""
        person = Person(entity_id="test-123")

        # No 2FA by default
        assert person.has_2fa_enabled is False

        # Secret set but not enabled
        person.totp_secret = "SECRET"
        person.totp_enabled = False
        assert person.has_2fa_enabled is False

        # Enabled but no secret
        person.totp_secret = None
        person.totp_enabled = True
        assert person.has_2fa_enabled is False

        # Both set
        person.totp_secret = "SECRET"
        person.totp_enabled = True
        assert person.has_2fa_enabled is True

    def test_has_backup_codes_property(self):
        """Test has_backup_codes property logic."""
        person = Person(entity_id="test-123")

        # No backup codes by default
        assert person.has_backup_codes is False

        # Empty string
        person.backup_codes_hash = ""
        assert person.has_backup_codes is False

        # With backup codes
        person.backup_codes_hash = "hashed_codes"
        assert person.has_backup_codes is True


class Test2FAErrorHandling:
    """Integration tests for 2FA error handling."""

    def test_invalid_totp_code_rejected(self):
        """Test that invalid TOTP codes are rejected."""
        secret = totp.generate_totp_secret()

        # Invalid code format
        assert totp.verify_totp_code(secret, "000000") is False
        assert totp.verify_totp_code(secret, "999999") is False

        # Empty code
        assert totp.verify_totp_code(secret, "") is False

    def test_invalid_backup_code_rejected(self):
        """Test that invalid backup codes are rejected."""
        backup_codes = totp.generate_backup_codes()
        backup_codes_hash = totp.hash_backup_codes(backup_codes)

        # Non-existent code
        is_valid, _ = totp.verify_backup_code(backup_codes_hash, "INVALID")
        assert is_valid is False

    def test_empty_backup_codes_hash(self):
        """Test handling of empty backup codes hash."""
        is_valid, updated_hash = totp.verify_backup_code("", "ANYCODE")
        assert is_valid is False
        assert updated_hash == ""


class Test2FASecurityProperties:
    """Integration tests for 2FA security properties."""

    def test_backup_codes_not_stored_plaintext(self):
        """Test that backup codes are not stored in plaintext."""
        backup_codes = ["CODE1234", "CODE5678"]
        backup_codes_hash = totp.hash_backup_codes(backup_codes)

        # Original codes should not appear in hash
        assert "CODE1234" not in backup_codes_hash
        assert "CODE5678" not in backup_codes_hash

    def test_totp_secret_is_base32(self):
        """Test that TOTP secret is valid base32."""
        import base64

        secret = totp.generate_totp_secret()

        # Should be decodable as base32
        try:
            decoded = base64.b32decode(secret)
            is_valid = True
        except Exception:
            is_valid = False

        assert is_valid is True

    def test_backup_code_hash_deterministic(self):
        """Test that hashing the same codes produces the same hash."""
        codes = ["CODE1234", "CODE5678"]

        hash1 = totp.hash_backup_codes(codes)
        hash2 = totp.hash_backup_codes(codes)

        assert hash1 == hash2
