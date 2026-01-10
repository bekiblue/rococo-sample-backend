"""
Unit tests for 2FA functionality in AuthService
"""
import pytest
from unittest.mock import MagicMock, patch
from common.services.auth import AuthService
from common.models import Person, Email, LoginMethod
from common.helpers.exceptions import InputValidationError


class TestLoginWith2FA:
    """Tests for login with 2FA enabled."""

    @patch('common.services.auth.totp')
    @patch('common.services.auth.check_password_hash', return_value=True)
    @patch('common.services.auth.generate_access_token', return_value=("token", 123456))
    @patch('common.services.auth.PersonService')
    @patch('common.services.auth.EmailService')
    @patch('common.services.auth.LoginMethodService')
    @patch('common.services.auth.OrganizationService')
    @patch('common.services.auth.PersonOrganizationRoleService')
    @patch('common.services.auth.MessageSender')
    def test_login_with_2fa_requires_code(
        self, mock_msg, mock_por, mock_org, mock_lm_svc_cls, mock_email_svc_cls,
        mock_person_svc_cls, mock_gen_token, mock_check_pass, mock_totp, mock_config
    ):
        """Test that login with 2FA enabled requires a code."""
        # Setup
        mock_email = MagicMock(entity_id="email-123")
        mock_email_svc = mock_email_svc_cls.return_value
        mock_email_svc.get_email_by_email_address.return_value = mock_email

        mock_login_method = MagicMock(
            password="hashed_pass",
            is_oauth_method=False,
            person_id="person-123"
        )
        mock_lm_svc = mock_lm_svc_cls.return_value
        mock_lm_svc.get_login_method_by_email_id.return_value = mock_login_method

        mock_person = MagicMock()
        mock_person.has_2fa_enabled = True
        mock_person.totp_secret = "SECRET123"
        mock_person_svc = mock_person_svc_cls.return_value
        mock_person_svc.get_person_by_id.return_value = mock_person

        auth_service = AuthService(mock_config)

        # Execute & Verify
        with pytest.raises(InputValidationError, match="2FA is enabled"):
            auth_service.login_user_by_email_password("test@example.com", "password")

    @patch('common.services.auth.totp')
    @patch('common.services.auth.check_password_hash', return_value=True)
    @patch('common.services.auth.generate_access_token', return_value=("token", 123456))
    @patch('common.services.auth.PersonService')
    @patch('common.services.auth.EmailService')
    @patch('common.services.auth.LoginMethodService')
    @patch('common.services.auth.OrganizationService')
    @patch('common.services.auth.PersonOrganizationRoleService')
    @patch('common.services.auth.MessageSender')
    def test_login_with_valid_totp_code(
        self, mock_msg, mock_por, mock_org, mock_lm_svc_cls, mock_email_svc_cls,
        mock_person_svc_cls, mock_gen_token, mock_check_pass, mock_totp, mock_config
    ):
        """Test successful login with valid TOTP code."""
        # Setup
        mock_email = MagicMock(entity_id="email-123")
        mock_email_svc = mock_email_svc_cls.return_value
        mock_email_svc.get_email_by_email_address.return_value = mock_email

        mock_login_method = MagicMock(
            password="hashed_pass",
            is_oauth_method=False,
            person_id="person-123"
        )
        mock_lm_svc = mock_lm_svc_cls.return_value
        mock_lm_svc.get_login_method_by_email_id.return_value = mock_login_method

        mock_person = MagicMock()
        mock_person.has_2fa_enabled = True
        mock_person.totp_secret = "SECRET123"
        mock_person_svc = mock_person_svc_cls.return_value
        mock_person_svc.get_person_by_id.return_value = mock_person

        # Mock TOTP verification to succeed
        mock_totp.verify_totp_code.return_value = True

        auth_service = AuthService(mock_config)

        # Execute
        token, expiry = auth_service.login_user_by_email_password(
            "test@example.com", "password", totp_code="123456"
        )

        # Verify
        assert token == "token"
        assert expiry == 123456
        mock_totp.verify_totp_code.assert_called_once_with("SECRET123", "123456")

    @patch('common.services.auth.totp')
    @patch('common.services.auth.check_password_hash', return_value=True)
    @patch('common.services.auth.generate_access_token', return_value=("token", 123456))
    @patch('common.services.auth.PersonService')
    @patch('common.services.auth.EmailService')
    @patch('common.services.auth.LoginMethodService')
    @patch('common.services.auth.OrganizationService')
    @patch('common.services.auth.PersonOrganizationRoleService')
    @patch('common.services.auth.MessageSender')
    def test_login_with_invalid_totp_code(
        self, mock_msg, mock_por, mock_org, mock_lm_svc_cls, mock_email_svc_cls,
        mock_person_svc_cls, mock_gen_token, mock_check_pass, mock_totp, mock_config
    ):
        """Test login fails with invalid TOTP code."""
        # Setup
        mock_email = MagicMock(entity_id="email-123")
        mock_email_svc = mock_email_svc_cls.return_value
        mock_email_svc.get_email_by_email_address.return_value = mock_email

        mock_login_method = MagicMock(
            password="hashed_pass",
            is_oauth_method=False,
            person_id="person-123"
        )
        mock_lm_svc = mock_lm_svc_cls.return_value
        mock_lm_svc.get_login_method_by_email_id.return_value = mock_login_method

        mock_person = MagicMock()
        mock_person.has_2fa_enabled = True
        mock_person.totp_secret = "SECRET123"
        mock_person_svc = mock_person_svc_cls.return_value
        mock_person_svc.get_person_by_id.return_value = mock_person

        # Mock TOTP verification to fail
        mock_totp.verify_totp_code.return_value = False

        auth_service = AuthService(mock_config)

        # Execute & Verify
        with pytest.raises(InputValidationError, match="Invalid 2FA code"):
            auth_service.login_user_by_email_password(
                "test@example.com", "password", totp_code="000000"
            )

    @patch('common.services.auth.totp')
    @patch('common.services.auth.check_password_hash', return_value=True)
    @patch('common.services.auth.generate_access_token', return_value=("token", 123456))
    @patch('common.services.auth.PersonService')
    @patch('common.services.auth.EmailService')
    @patch('common.services.auth.LoginMethodService')
    @patch('common.services.auth.OrganizationService')
    @patch('common.services.auth.PersonOrganizationRoleService')
    @patch('common.services.auth.MessageSender')
    def test_login_with_valid_backup_code(
        self, mock_msg, mock_por, mock_org, mock_lm_svc_cls, mock_email_svc_cls,
        mock_person_svc_cls, mock_gen_token, mock_check_pass, mock_totp, mock_config
    ):
        """Test successful login with valid backup code."""
        # Setup
        mock_email = MagicMock(entity_id="email-123")
        mock_email_svc = mock_email_svc_cls.return_value
        mock_email_svc.get_email_by_email_address.return_value = mock_email

        mock_login_method = MagicMock(
            password="hashed_pass",
            is_oauth_method=False,
            person_id="person-123"
        )
        mock_lm_svc = mock_lm_svc_cls.return_value
        mock_lm_svc.get_login_method_by_email_id.return_value = mock_login_method

        mock_person = MagicMock()
        mock_person.has_2fa_enabled = True
        mock_person.totp_secret = "SECRET123"
        mock_person.backup_codes_hash = "hashed_codes"
        mock_person_svc = mock_person_svc_cls.return_value
        mock_person_svc.get_person_by_id.return_value = mock_person

        # Mock backup code verification to succeed
        mock_totp.verify_backup_code.return_value = (True, "updated_hash")

        auth_service = AuthService(mock_config)

        # Execute
        token, expiry = auth_service.login_user_by_email_password(
            "test@example.com", "password", backup_code="ABC123"
        )

        # Verify
        assert token == "token"
        assert expiry == 123456
        mock_totp.verify_backup_code.assert_called_once_with("hashed_codes", "ABC123")
        # Verify backup codes were updated
        mock_person_svc.save_person.assert_called_once()
        assert mock_person.backup_codes_hash == "updated_hash"

    @patch('common.services.auth.totp')
    @patch('common.services.auth.check_password_hash', return_value=True)
    @patch('common.services.auth.generate_access_token', return_value=("token", 123456))
    @patch('common.services.auth.PersonService')
    @patch('common.services.auth.EmailService')
    @patch('common.services.auth.LoginMethodService')
    @patch('common.services.auth.OrganizationService')
    @patch('common.services.auth.PersonOrganizationRoleService')
    @patch('common.services.auth.MessageSender')
    def test_login_with_invalid_backup_code(
        self, mock_msg, mock_por, mock_org, mock_lm_svc_cls, mock_email_svc_cls,
        mock_person_svc_cls, mock_gen_token, mock_check_pass, mock_totp, mock_config
    ):
        """Test login fails with invalid backup code."""
        # Setup
        mock_email = MagicMock(entity_id="email-123")
        mock_email_svc = mock_email_svc_cls.return_value
        mock_email_svc.get_email_by_email_address.return_value = mock_email

        mock_login_method = MagicMock(
            password="hashed_pass",
            is_oauth_method=False,
            person_id="person-123"
        )
        mock_lm_svc = mock_lm_svc_cls.return_value
        mock_lm_svc.get_login_method_by_email_id.return_value = mock_login_method

        mock_person = MagicMock()
        mock_person.has_2fa_enabled = True
        mock_person.totp_secret = "SECRET123"
        mock_person.backup_codes_hash = "hashed_codes"
        mock_person_svc = mock_person_svc_cls.return_value
        mock_person_svc.get_person_by_id.return_value = mock_person

        # Mock backup code verification to fail
        mock_totp.verify_backup_code.return_value = (False, "hashed_codes")

        auth_service = AuthService(mock_config)

        # Execute & Verify
        with pytest.raises(InputValidationError, match="Invalid backup code"):
            auth_service.login_user_by_email_password(
                "test@example.com", "password", backup_code="INVALID"
            )

    @patch('common.services.auth.totp')
    @patch('common.services.auth.check_password_hash', return_value=True)
    @patch('common.services.auth.generate_access_token', return_value=("token", 123456))
    @patch('common.services.auth.PersonService')
    @patch('common.services.auth.EmailService')
    @patch('common.services.auth.LoginMethodService')
    @patch('common.services.auth.OrganizationService')
    @patch('common.services.auth.PersonOrganizationRoleService')
    @patch('common.services.auth.MessageSender')
    def test_login_without_2fa(
        self, mock_msg, mock_por, mock_org, mock_lm_svc_cls, mock_email_svc_cls,
        mock_person_svc_cls, mock_gen_token, mock_check_pass, mock_totp, mock_config
    ):
        """Test normal login when 2FA is not enabled."""
        # Setup
        mock_email = MagicMock(entity_id="email-123")
        mock_email_svc = mock_email_svc_cls.return_value
        mock_email_svc.get_email_by_email_address.return_value = mock_email

        mock_login_method = MagicMock(
            password="hashed_pass",
            is_oauth_method=False,
            person_id="person-123"
        )
        mock_lm_svc = mock_lm_svc_cls.return_value
        mock_lm_svc.get_login_method_by_email_id.return_value = mock_login_method

        mock_person = MagicMock()
        mock_person.has_2fa_enabled = False  # 2FA disabled
        mock_person_svc = mock_person_svc_cls.return_value
        mock_person_svc.get_person_by_id.return_value = mock_person

        auth_service = AuthService(mock_config)

        # Execute
        token, expiry = auth_service.login_user_by_email_password(
            "test@example.com", "password"
        )

        # Verify
        assert token == "token"
        assert expiry == 123456
        # TOTP verification should not be called
        mock_totp.verify_totp_code.assert_not_called()
        mock_totp.verify_backup_code.assert_not_called()
