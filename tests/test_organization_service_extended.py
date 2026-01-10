"""
Extended unit tests for common/services/organization.py to improve coverage
"""
import pytest
from unittest.mock import MagicMock, patch
from common.services.organization import OrganizationService
from common.models import Organization


class TestGetOrganizationById:
    """Tests for get_organization_by_id method."""

    @patch('common.services.organization.RepositoryFactory')
    def test_get_organization_by_id_found(self, mock_factory_class, mock_config):
        """Test getting organization by ID when found."""
        mock_repo = MagicMock()
        organization = MagicMock(entity_id="org-123", name="Test Organization")
        mock_repo.get_one.return_value = organization

        mock_factory = mock_factory_class.return_value
        mock_factory.get_repository.return_value = mock_repo

        service = OrganizationService(mock_config)
        result = service.get_organization_by_id("org-123")

        assert result == organization
        mock_repo.get_one.assert_called_once_with({"entity_id": "org-123"})

    @patch('common.services.organization.RepositoryFactory')
    def test_get_organization_by_id_not_found(self, mock_factory_class, mock_config):
        """Test getting organization by ID when not found."""
        mock_repo = MagicMock()
        mock_repo.get_one.return_value = None

        mock_factory = mock_factory_class.return_value
        mock_factory.get_repository.return_value = mock_repo

        service = OrganizationService(mock_config)
        result = service.get_organization_by_id("nonexistent-id")

        assert result is None
        mock_repo.get_one.assert_called_once_with({"entity_id": "nonexistent-id"})


class TestGetOrganizationsWithRolesByPerson:
    """Tests for get_organizations_with_roles_by_person method."""

    @patch('common.services.organization.RepositoryFactory')
    def test_get_organizations_with_roles_by_person_found(self, mock_factory_class, mock_config):
        """Test getting organizations with roles for a person."""
        mock_repo = MagicMock()
        organizations = [
            {"entity_id": "org-1", "name": "Org 1", "role": "admin"},
            {"entity_id": "org-2", "name": "Org 2", "role": "member"}
        ]
        mock_repo.get_organizations_by_person_id.return_value = organizations

        mock_factory = mock_factory_class.return_value
        mock_factory.get_repository.return_value = mock_repo

        service = OrganizationService(mock_config)
        result = service.get_organizations_with_roles_by_person("person-123")

        assert result == organizations
        assert len(result) == 2
        mock_repo.get_organizations_by_person_id.assert_called_once_with("person-123")

    @patch('common.services.organization.RepositoryFactory')
    def test_get_organizations_with_roles_by_person_no_results(self, mock_factory_class, mock_config):
        """Test getting organizations when person has no organizations."""
        mock_repo = MagicMock()
        mock_repo.get_organizations_by_person_id.return_value = []

        mock_factory = mock_factory_class.return_value
        mock_factory.get_repository.return_value = mock_repo

        service = OrganizationService(mock_config)
        result = service.get_organizations_with_roles_by_person("person-no-orgs")

        assert result == []
        mock_repo.get_organizations_by_person_id.assert_called_once_with("person-no-orgs")


class TestSaveOrganization:
    """Tests for save_organization method."""

    @patch('common.services.organization.RepositoryFactory')
    def test_save_organization_success(self, mock_factory_class, mock_config):
        """Test successful organization save."""
        mock_repo = MagicMock()
        organization = Organization(name="New Organization")
        saved_organization = MagicMock(entity_id="org-456", name="New Organization")
        mock_repo.save.return_value = saved_organization

        mock_factory = mock_factory_class.return_value
        mock_factory.get_repository.return_value = mock_repo

        service = OrganizationService(mock_config)
        result = service.save_organization(organization)

        assert result == saved_organization
        mock_repo.save.assert_called_once_with(organization)

    @patch('common.services.organization.RepositoryFactory')
    def test_save_organization_returns_saved_instance(self, mock_factory_class, mock_config):
        """Test that save_organization returns the saved instance."""
        mock_repo = MagicMock()
        org_input = Organization(name="Test Org")
        org_saved = MagicMock(entity_id="new-org-id", name="Test Org")
        mock_repo.save.return_value = org_saved

        mock_factory = mock_factory_class.return_value
        mock_factory.get_repository.return_value = mock_repo

        service = OrganizationService(mock_config)
        result = service.save_organization(org_input)

        assert result == org_saved
        assert result.entity_id == "new-org-id"
