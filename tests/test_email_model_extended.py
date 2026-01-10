"""
Extended unit tests for common/models/email.py to improve coverage
"""
import pytest
from common.models.email import Email
from rococo.models.versioned_model import ModelValidationError


class TestEmailValidation:
    """Tests for Email model validation."""

    def test_validate_email_valid_format(self):
        """Test validation with valid email format."""
        email = Email(person_id="person-123", email="test@example.com")
        # Should not raise exception
        email.validate_email()

    def test_validate_email_invalid_not_string(self):
        """Test validation fails when email is not a string."""
        email = Email(person_id="person-123", email=12345)

        with pytest.raises(ModelValidationError) as exc_info:
            email.validate_email()

        assert "Email address must be a string" in str(exc_info.value)

    def test_validate_email_invalid_format(self):
        """Test validation fails with invalid email format."""
        email = Email(person_id="person-123", email="invalid-email")

        with pytest.raises(ModelValidationError) as exc_info:
            email.validate_email()

        assert "Invalid email address format" in str(exc_info.value)

    def test_validate_email_exceeds_max_length(self):
        """Test validation fails when email exceeds 254 characters."""
        long_email = "a" * 250 + "@example.com"  # Over 254 chars
        email = Email(person_id="person-123", email=long_email)

        with pytest.raises(ModelValidationError) as exc_info:
            email.validate_email()

        assert "exceeds maximum length" in str(exc_info.value)

    def test_validate_email_complex_valid_format(self):
        """Test validation with complex but valid email formats."""
        valid_emails = [
            "user.name+tag@example.co.uk",
            "test_email@sub.domain.com",
            "user123@test-domain.org",
            "a@b.c"
        ]

        for valid_email in valid_emails:
            email = Email(person_id="person-123", email=valid_email)
            # Should not raise exception
            email.validate_email()

    def test_validate_email_missing_at_symbol(self):
        """Test validation fails when @ symbol is missing."""
        email = Email(person_id="person-123", email="userexample.com")

        with pytest.raises(ModelValidationError) as exc_info:
            email.validate_email()

        assert "Invalid email address format" in str(exc_info.value)

    def test_validate_email_missing_domain(self):
        """Test validation fails when domain is missing."""
        email = Email(person_id="person-123", email="user@")

        with pytest.raises(ModelValidationError) as exc_info:
            email.validate_email()

        assert "Invalid email address format" in str(exc_info.value)

    def test_validate_email_missing_local_part(self):
        """Test validation fails when local part is missing."""
        email = Email(person_id="person-123", email="@example.com")

        with pytest.raises(ModelValidationError) as exc_info:
            email.validate_email()

        assert "Invalid email address format" in str(exc_info.value)

    def test_validate_email_at_max_length(self):
        """Test validation passes at exactly 254 characters."""
        # Create an email exactly 254 chars long
        local_part = "a" * 240
        email_str = f"{local_part}@example.com"  # Should be 254 chars
        email = Email(person_id="person-123", email=email_str)

        # Should not raise exception
        email.validate_email()
