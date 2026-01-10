"""
Extended unit tests for common/repositories/organization.py to improve coverage
"""
import pytest
from unittest.mock import MagicMock, patch
from common.repositories.organization import OrganizationRepository
from common.models.organization import Organization


class TestOrganizationRepositoryGetOrganizationsByPersonId:
    """Tests for get_organizations_by_person_id method."""

    def test_get_organizations_by_person_id_with_results(self):
        """Test getting organizations by person_id with results."""
        mock_adapter = MagicMock()
        mock_adapter.__enter__ = MagicMock(return_value=mock_adapter)
        mock_adapter.__exit__ = MagicMock(return_value=False)
        mock_adapter.execute_query.return_value = [
            {"entity_id": "org-1", "name": "Organization 1", "role": "admin"},
            {"entity_id": "org-2", "name": "Organization 2", "role": "member"}
        ]

        repo = OrganizationRepository(
            db_adapter=mock_adapter,
            message_adapter=None,
            queue_name="test-queue",
            user_id="user-123"
        )

        results = repo.get_organizations_by_person_id("person-123")

        assert len(results) == 2
        assert results[0]["entity_id"] == "org-1"
        assert results[0]["role"] == "admin"
        assert results[1]["entity_id"] == "org-2"
        assert results[1]["role"] == "member"

        # Verify the query was called with correct parameters
        call_args = mock_adapter.execute_query.call_args
        assert "person_organization_role" in call_args[0][0]
        assert call_args[0][1] == ("person-123",)

    def test_get_organizations_by_person_id_no_results(self):
        """Test getting organizations by person_id with no results."""
        mock_adapter = MagicMock()
        mock_adapter.__enter__ = MagicMock(return_value=mock_adapter)
        mock_adapter.__exit__ = MagicMock(return_value=False)
        mock_adapter.execute_query.return_value = []

        repo = OrganizationRepository(
            db_adapter=mock_adapter,
            message_adapter=None,
            queue_name="test-queue",
            user_id="user-123"
        )

        results = repo.get_organizations_by_person_id("person-no-orgs")

        assert results == []
        mock_adapter.execute_query.assert_called_once()

    def test_get_organizations_by_person_id_query_structure(self):
        """Test that the SQL query has correct structure."""
        mock_adapter = MagicMock()
        mock_adapter.__enter__ = MagicMock(return_value=mock_adapter)
        mock_adapter.__exit__ = MagicMock(return_value=False)
        mock_adapter.execute_query.return_value = []

        repo = OrganizationRepository(
            db_adapter=mock_adapter,
            message_adapter=None,
            queue_name="test-queue"
        )

        repo.get_organizations_by_person_id("person-456")

        # Verify the query structure
        call_args = mock_adapter.execute_query.call_args
        query = call_args[0][0]

        assert "SELECT o.*, por.role" in query
        assert "FROM organization AS o" in query
        assert "JOIN person_organization_role AS por" in query
        assert "WHERE por.person_id = %s" in query
