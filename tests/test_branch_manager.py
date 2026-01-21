"""Tests for branch_manager module."""

import pytest

from git_auto.branch_manager import BranchManager


class TestBranchManager:
    """Tests for BranchManager class."""

    def test_validate_branch_name_valid(self, temp_git_repo):
        """Test valid branch names pass validation."""
        repo, path = temp_git_repo
        manager = BranchManager(repo)

        valid_names = [
            "feature/user-auth",
            "bugfix/login-error",
            "hotfix/critical-fix",
            "refactor/database-layer",
            "docs/readme-update",
            "test/unit-tests",
            "chore/cleanup",
            "perf/optimize-queries",
        ]

        for name in valid_names:
            assert manager.validate_branch_name(name) is True, f"{name} should be valid"

    def test_validate_branch_name_invalid(self, temp_git_repo):
        """Test invalid branch names fail validation."""
        repo, path = temp_git_repo
        manager = BranchManager(repo)

        invalid_names = [
            "feature",  # No description
            "invalid/name",  # Invalid type
            "Feature/Name",  # Uppercase
            "feature/name_with_underscore",  # Underscore
            "feature/" + "a" * 50,  # Too long
        ]

        for name in invalid_names:
            assert manager.validate_branch_name(name) is False, (
                f"{name} should be invalid"
            )

    def test_sanitize_branch_name(self, temp_git_repo):
        """Test branch name sanitization."""
        repo, path = temp_git_repo
        manager = BranchManager(repo)

        # Test various inputs
        assert manager.sanitize_branch_name("Feature/User Auth") == "feature/user-auth"
        assert manager.sanitize_branch_name("BUGFIX/ERROR") == "bugfix/error"
        assert (
            manager.sanitize_branch_name("feature/name--double")
            == "feature/name-double"
        )
        assert manager.sanitize_branch_name("feature/-name-") == "feature/name"

    def test_sanitize_branch_name_max_length(self, temp_git_repo):
        """Test branch name is truncated to max length."""
        repo, path = temp_git_repo
        manager = BranchManager(repo)

        long_name = "feature/" + "a" * 100
        result = manager.sanitize_branch_name(long_name)

        assert len(result) <= manager.MAX_BRANCH_LENGTH

    def test_branch_exists_false(self, temp_git_repo):
        """Test branch_exists returns False for non-existent branch."""
        repo, path = temp_git_repo
        manager = BranchManager(repo)

        assert manager.branch_exists("feature/nonexistent") is False

    def test_branch_exists_true(self, temp_repo_with_files):
        """Test branch_exists returns True for existing branch."""
        repo, path = temp_repo_with_files
        manager = BranchManager(repo)

        # Create a branch
        repo.create_head("feature/test")

        assert manager.branch_exists("feature/test") is True

    def test_create_branch(self, temp_repo_with_files):
        """Test branch creation."""
        repo, path = temp_repo_with_files
        manager = BranchManager(repo)

        result = manager.create_branch("feature/new-branch", checkout=False)

        assert result is True
        assert manager.branch_exists("feature/new-branch") is True

    def test_create_branch_and_checkout(self, temp_repo_with_files):
        """Test branch creation with checkout."""
        repo, path = temp_repo_with_files
        manager = BranchManager(repo)

        manager.create_branch("feature/checkout-test", checkout=True)

        assert manager.get_current_branch() == "feature/checkout-test"

    def test_create_branch_already_exists(self, temp_repo_with_files):
        """Test creating branch that already exists raises error."""
        repo, path = temp_repo_with_files
        manager = BranchManager(repo)

        manager.create_branch("feature/duplicate", checkout=False)

        with pytest.raises(ValueError, match="already exists"):
            manager.create_branch("feature/duplicate", checkout=False)

    def test_get_current_branch(self, temp_repo_with_files):
        """Test getting current branch name."""
        repo, path = temp_repo_with_files
        manager = BranchManager(repo)

        # Default branch is usually 'master' or 'main'
        current = manager.get_current_branch()
        assert current in ["master", "main"]

    def test_generate_unique_name_no_collision(self, temp_repo_with_files):
        """Test unique name generation when no collision."""
        repo, path = temp_repo_with_files
        manager = BranchManager(repo)

        result = manager.generate_unique_name("feature/unique")
        assert result == "feature/unique"

    def test_generate_unique_name_with_collision(self, temp_repo_with_files):
        """Test unique name generation with collision."""
        repo, path = temp_repo_with_files
        manager = BranchManager(repo)

        # Create colliding branch
        manager.create_branch("feature/collide", checkout=False)

        result = manager.generate_unique_name("feature/collide")

        assert result == "feature/collide-1"
        assert not manager.branch_exists(result)

    def test_list_branches(self, temp_repo_with_files):
        """Test listing all branches."""
        repo, path = temp_repo_with_files
        manager = BranchManager(repo)

        # Create some branches
        manager.create_branch("feature/one", checkout=False)
        manager.create_branch("feature/two", checkout=False)

        branches = manager.list_branches()

        assert "feature/one" in branches
        assert "feature/two" in branches

    def test_delete_branch(self, temp_repo_with_files):
        """Test deleting a branch."""
        repo, path = temp_repo_with_files
        manager = BranchManager(repo)

        manager.create_branch("feature/to-delete", checkout=False)
        assert manager.branch_exists("feature/to-delete")

        manager.delete_branch("feature/to-delete")
        assert not manager.branch_exists("feature/to-delete")

    def test_delete_current_branch_fails(self, temp_repo_with_files):
        """Test cannot delete currently checked out branch."""
        repo, path = temp_repo_with_files
        manager = BranchManager(repo)

        current = manager.get_current_branch()

        with pytest.raises(ValueError, match="Cannot delete"):
            manager.delete_branch(current)
