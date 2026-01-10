"""
Extended unit tests for common/services/email.py to improve coverage
"""
import pytest
from unittest.mock import MagicMock, patch
from common.services.email import EmailService
from common.models import Email


class TestGetEmailByPersonId:
    """Tests for get_email_by_person_id method."""

    @patch('common.services.email.RepositoryFactory')
    def test_get_email_by_person_id_with_default(self, mock_factory_class, mock_config):
        """Test getting email by person_id with default email."""
        mock_repo = MagicMock()
        default_email = MagicMock(entity_id="email-123", person_id="person-123", is_default=True)
        mock_repo.get_one.return_value = default_email

        mock_factory = mock_factory_class.return_value
        mock_factory.get_repository.return_value = mock_repo

        service = EmailService(mock_config)
        result = service.get_email_by_person_id("person-123")

        assert result == default_email
        mock_repo.get_one.assert_called_once_with({'person_id': 'person-123', 'is_default': True})

    @patch('common.services.email.RepositoryFactory')
    def test_get_email_by_person_id_fallback_to_any(self, mock_factory_class, mock_config):
        """Test getting email by person_id falls back to any email when no default."""
        mock_repo = MagicMock()
        any_email = MagicMock(entity_id="email-456", person_id="person-123", is_default=False)

        # First call returns None (no default), second call returns any email
        mock_repo.get_one.side_effect = [None, any_email]

        mock_factory = mock_factory_class.return_value
        mock_factory.get_repository.return_value = mock_repo

        service = EmailService(mock_config)
        result = service.get_email_by_person_id("person-123")

        assert result == any_email
        assert mock_repo.get_one.call_count == 2
        # First call looks for default
        assert mock_repo.get_one.call_args_list[0][0][0] == {'person_id': 'person-123', 'is_default': True}
        # Second call looks for any email
        assert mock_repo.get_one.call_args_list[1][0][0] == {'person_id': 'person-123'}

    @patch('common.services.email.RepositoryFactory')
    def test_get_email_by_person_id_no_emails(self, mock_factory_class, mock_config):
        """Test getting email by person_id when person has no emails."""
        mock_repo = MagicMock()
        # Both calls return None
        mock_repo.get_one.return_value = None

        mock_factory = mock_factory_class.return_value
        mock_factory.get_repository.return_value = mock_repo

        service = EmailService(mock_config)
        result = service.get_email_by_person_id("person-123")

        assert result is None
        assert mock_repo.get_one.call_count == 2
