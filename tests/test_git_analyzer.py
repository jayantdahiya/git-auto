"""Tests for git_analyzer module."""

import os
from pathlib import Path

import pytest

from git_auto.git_analyzer import FileChange, GitAnalysis, GitAnalyzer


class TestFileChange:
    """Tests for FileChange dataclass."""

    def test_file_change_creation(self):
        """Test creating a FileChange instance."""
        change = FileChange(
            path="src/main.py",
            change_type="modified",
            additions=10,
            deletions=5,
            diff="@@ -1 +1 @@\n-old\n+new",
        )

        assert change.path == "src/main.py"
        assert change.change_type == "modified"
        assert change.additions == 10
        assert change.deletions == 5

    def test_file_change_defaults(self):
        """Test FileChange default values."""
        change = FileChange(path="test.py", change_type="added")

        assert change.additions == 0
        assert change.deletions == 0
        assert change.diff == ""


class TestGitAnalyzer:
    """Tests for GitAnalyzer class."""

    def test_analyzer_initialization(self, temp_git_repo):
        """Test analyzer initializes with valid repo."""
        repo, path = temp_git_repo
        analyzer = GitAnalyzer(path)

        assert analyzer.repo is not None
        assert analyzer.repo_path == path

    def test_analyzer_invalid_repo(self, tmp_path):
        """Test analyzer raises error for non-repo directory."""
        with pytest.raises(ValueError, match="Not a valid git repository"):
            GitAnalyzer(str(tmp_path))

    def test_get_staged_changes_empty(self, temp_repo_with_files):
        """Test getting staged changes when none exist."""
        repo, path = temp_repo_with_files
        analyzer = GitAnalyzer(path)

        changes = analyzer.get_staged_changes()
        assert len(changes) == 0

    def test_get_staged_changes_with_modifications(self, temp_repo_with_staged_changes):
        """Test getting staged changes with modifications."""
        repo, path = temp_repo_with_staged_changes
        analyzer = GitAnalyzer(path)

        changes = analyzer.get_staged_changes()
        assert len(changes) >= 1

        paths = [c.path for c in changes]
        assert "main.py" in paths or "src/feature.py" in paths

    def test_analyze_returns_git_analysis(self, temp_repo_with_staged_changes):
        """Test analyze returns complete GitAnalysis."""
        repo, path = temp_repo_with_staged_changes
        analyzer = GitAnalyzer(path)

        analysis = analyzer.analyze()

        assert isinstance(analysis, GitAnalysis)
        assert analysis.repo_path == path
        assert len(analysis.staged_files) >= 1

    def test_has_staged_changes_false(self, temp_repo_with_files):
        """Test has_staged_changes returns False when no changes."""
        repo, path = temp_repo_with_files
        analyzer = GitAnalyzer(path)

        assert analyzer.has_staged_changes() is False

    def test_has_staged_changes_true(self, temp_repo_with_staged_changes):
        """Test has_staged_changes returns True with staged changes."""
        repo, path = temp_repo_with_staged_changes
        analyzer = GitAnalyzer(path)

        assert analyzer.has_staged_changes() is True

    def test_get_change_context(self, temp_repo_with_staged_changes):
        """Test get_change_context returns readable summary."""
        repo, path = temp_repo_with_staged_changes
        analyzer = GitAnalyzer(path)

        context = analyzer.get_change_context()

        assert isinstance(context, str)
        assert len(context) > 0

    def test_infer_change_type_docs(self, temp_repo_with_files):
        """Test inferring docs change type."""
        repo, path = temp_repo_with_files

        # Create and stage markdown file
        doc = Path(path) / "docs.md"
        doc.write_text("# Documentation\n")
        repo.index.add(["docs.md"])

        analyzer = GitAnalyzer(path)
        changes = analyzer.get_staged_changes()
        change_type = analyzer.infer_change_type(changes)

        assert change_type == "docs"

    def test_infer_change_type_feat(self, temp_repo_with_staged_changes):
        """Test inferring feat change type for new files."""
        repo, path = temp_repo_with_staged_changes
        analyzer = GitAnalyzer(path)

        # With mixed changes, should infer feat
        change_type = analyzer.infer_change_type()
        assert change_type in ["feat", "refactor"]

    def test_extract_affected_features(self, temp_repo_with_staged_changes):
        """Test extracting feature names from paths."""
        repo, path = temp_repo_with_staged_changes
        analyzer = GitAnalyzer(path)

        features = analyzer.extract_affected_features()

        assert isinstance(features, list)
        assert len(features) >= 1
