"""
Extended unit tests for common/services/person.py to improve coverage
"""
import pytest
from unittest.mock import MagicMock, patch
from common.services.person import PersonService
from common.models.person import Person


class TestGetPersonByEmailAddress:
    """Tests for get_person_by_email_address method."""

    @patch('common.services.person.RepositoryFactory')
    def test_get_person_by_email_address_found(self, mock_factory_class, mock_config):
        """Test getting person by email address when found."""
        # Setup repository mock
        mock_repo = MagicMock()
        person = MagicMock(entity_id="person-123", first_name="John", last_name="Doe")
        mock_repo.get_one.return_value = person

        mock_factory = mock_factory_class.return_value
        mock_factory.get_repository.return_value = mock_repo

        with patch.object(PersonService, '__init__', lambda self, config: None):
            service = PersonService.__new__(PersonService)
            service.config = mock_config
            service.person_repo = mock_repo

            # Mock the email service
            mock_email_service = MagicMock()
            email_obj = MagicMock(entity_id="email-123", person_id="person-123", email="test@example.com")
            mock_email_service.get_email_by_email_address.return_value = email_obj
            service.email_service = mock_email_service

            result = service.get_person_by_email_address("test@example.com")

            assert result == person
            mock_email_service.get_email_by_email_address.assert_called_once_with("test@example.com")
            mock_repo.get_one.assert_called_once_with({"entity_id": "person-123"})

    @patch('common.services.person.RepositoryFactory')
    def test_get_person_by_email_address_email_not_found(self, mock_factory_class, mock_config):
        """Test getting person by email address when email doesn't exist."""
        # Setup repository mock
        mock_repo = MagicMock()
        mock_factory = mock_factory_class.return_value
        mock_factory.get_repository.return_value = mock_repo

        with patch.object(PersonService, '__init__', lambda self, config: None):
            service = PersonService.__new__(PersonService)
            service.config = mock_config
            service.person_repo = mock_repo

            # Mock the email service to return None
            mock_email_service = MagicMock()
            mock_email_service.get_email_by_email_address.return_value = None
            service.email_service = mock_email_service

            result = service.get_person_by_email_address("nonexistent@example.com")

            assert result is None
            mock_email_service.get_email_by_email_address.assert_called_once_with("nonexistent@example.com")
            # Repository should not be called
            mock_repo.get_one.assert_not_called()

    @patch('common.services.person.RepositoryFactory')
    def test_get_person_by_email_address_person_not_found(self, mock_factory_class, mock_config):
        """Test getting person by email address when person doesn't exist."""
        # Setup repository mock to return None
        mock_repo = MagicMock()
        mock_repo.get_one.return_value = None

        mock_factory = mock_factory_class.return_value
        mock_factory.get_repository.return_value = mock_repo

        with patch.object(PersonService, '__init__', lambda self, config: None):
            service = PersonService.__new__(PersonService)
            service.config = mock_config
            service.person_repo = mock_repo

            # Mock the email service
            mock_email_service = MagicMock()
            email_obj = MagicMock(entity_id="email-123", person_id="person-123")
            mock_email_service.get_email_by_email_address.return_value = email_obj
            service.email_service = mock_email_service

            result = service.get_person_by_email_address("test@example.com")

            assert result is None
            mock_repo.get_one.assert_called_once_with({"entity_id": "person-123"})


class TestGetPersonById:
    """Tests for get_person_by_id method."""

    @patch('common.services.person.RepositoryFactory')
    def test_get_person_by_id_found(self, mock_factory_class, mock_config):
        """Test getting person by ID when found."""
        mock_repo = MagicMock()
        person = MagicMock(entity_id="person-123", first_name="Jane", last_name="Smith")
        mock_repo.get_one.return_value = person

        mock_factory = mock_factory_class.return_value
        mock_factory.get_repository.return_value = mock_repo

        with patch.object(PersonService, '__init__', lambda self, config: None):
            service = PersonService.__new__(PersonService)
            service.config = mock_config
            service.person_repo = mock_repo

            result = service.get_person_by_id("person-123")

            assert result == person
            mock_repo.get_one.assert_called_once_with({"entity_id": "person-123"})

    @patch('common.services.person.RepositoryFactory')
    def test_get_person_by_id_not_found(self, mock_factory_class, mock_config):
        """Test getting person by ID when not found."""
        mock_repo = MagicMock()
        mock_repo.get_one.return_value = None

        mock_factory = mock_factory_class.return_value
        mock_factory.get_repository.return_value = mock_repo

        with patch.object(PersonService, '__init__', lambda self, config: None):
            service = PersonService.__new__(PersonService)
            service.config = mock_config
            service.person_repo = mock_repo

            result = service.get_person_by_id("nonexistent-id")

            assert result is None
            mock_repo.get_one.assert_called_once_with({"entity_id": "nonexistent-id"})


class TestSavePerson:
    """Tests for save_person method."""

    @patch('common.services.person.RepositoryFactory')
    def test_save_person_success(self, mock_factory_class, mock_config):
        """Test successful person save."""
        mock_repo = MagicMock()
        person = Person(first_name="Alice", last_name="Johnson")
        saved_person = MagicMock(entity_id="person-456", first_name="Alice", last_name="Johnson")
        mock_repo.save.return_value = saved_person

        mock_factory = mock_factory_class.return_value
        mock_factory.get_repository.return_value = mock_repo

        with patch.object(PersonService, '__init__', lambda self, config: None):
            service = PersonService.__new__(PersonService)
            service.config = mock_config
            service.person_repo = mock_repo

            result = service.save_person(person)

            assert result == saved_person
            mock_repo.save.assert_called_once_with(person)

    @patch('common.services.person.RepositoryFactory')
    def test_save_person_returns_saved_instance(self, mock_factory_class, mock_config):
        """Test that save_person returns the saved instance with new entity_id."""
        mock_repo = MagicMock()
        person_input = Person(first_name="Bob", last_name="Smith")
        person_saved = MagicMock(entity_id="new-person-id", first_name="Bob", last_name="Smith")
        mock_repo.save.return_value = person_saved

        mock_factory = mock_factory_class.return_value
        mock_factory.get_repository.return_value = mock_repo

        with patch.object(PersonService, '__init__', lambda self, config: None):
            service = PersonService.__new__(PersonService)
            service.config = mock_config
            service.person_repo = mock_repo

            result = service.save_person(person_input)

            assert result == person_saved
            assert result.entity_id == "new-person-id"
