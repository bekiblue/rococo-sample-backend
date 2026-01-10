"""
Extended unit tests for common/repositories/base.py to improve coverage
"""
import pytest
from unittest.mock import MagicMock, patch
from common.repositories.base import BaseRepository
from common.models import Person


class TestBaseRepositoryInitSubclass:
    """Tests for BaseRepository __init_subclass__ validation."""

    def test_init_subclass_with_model_defined(self):
        """Test that subclass with MODEL defined works correctly."""
        # This should work without raising an error
        class ValidRepository(BaseRepository):
            MODEL = Person

        # Instantiate to verify it works
        mock_adapter = MagicMock()
        repo = ValidRepository(
            db_adapter=mock_adapter,
            message_adapter=None,
            queue_name="test-queue"
        )
        assert repo.MODEL == Person

    def test_init_subclass_without_model_raises_error(self):
        """Test that subclass without MODEL raises TypeError."""
        with pytest.raises(TypeError) as exc_info:
            class InvalidRepository(BaseRepository):
                pass

        assert "must define the MODEL attribute" in str(exc_info.value)

    def test_init_subclass_with_model_none_raises_error(self):
        """Test that subclass with MODEL=None raises TypeError."""
        with pytest.raises(TypeError) as exc_info:
            class InvalidRepositoryWithNone(BaseRepository):
                MODEL = None

        assert "must define the MODEL attribute" in str(exc_info.value)


class TestBaseRepositoryInitialization:
    """Tests for BaseRepository initialization."""

    def test_init_with_all_parameters(self):
        """Test initialization with all parameters."""
        mock_adapter = MagicMock()
        mock_message_adapter = MagicMock()

        class TestRepository(BaseRepository):
            MODEL = Person

        repo = TestRepository(
            db_adapter=mock_adapter,
            message_adapter=mock_message_adapter,
            queue_name="test-queue",
            user_id="user-123"
        )

        # Verify the repository was created
        assert repo is not None

    def test_init_without_optional_parameters(self):
        """Test initialization without optional parameters."""
        mock_adapter = MagicMock()

        class TestRepository(BaseRepository):
            MODEL = Person

        repo = TestRepository(
            db_adapter=mock_adapter,
            message_adapter=None,
            queue_name="test-queue"
        )

        # Verify the repository was created
        assert repo is not None

    def test_init_passes_model_to_parent(self):
        """Test that MODEL is passed to parent PostgreSQLRepository."""
        mock_adapter = MagicMock()

        class TestRepository(BaseRepository):
            MODEL = Person

        with patch('common.repositories.base.PostgreSQLRepository.__init__') as mock_parent_init:
            mock_parent_init.return_value = None

            repo = TestRepository(
                db_adapter=mock_adapter,
                message_adapter=None,
                queue_name="test-queue",
                user_id="user-456"
            )

            # Verify parent __init__ was called with correct parameters
            mock_parent_init.assert_called_once_with(
                mock_adapter,
                Person,
                None,
                "test-queue",
                user_id="user-456"
            )
