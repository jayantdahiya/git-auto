"""Pytest configuration and fixtures for git-auto tests."""

import os
import tempfile
from pathlib import Path
from typing import Generator

import pytest
from git import Repo


@pytest.fixture
def temp_git_repo() -> Generator[tuple[Repo, str], None, None]:
    """Create a temporary git repository for testing.

    Yields:
        Tuple of (Repo, path) for the temporary repository
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        # Initialize git repo
        repo = Repo.init(tmpdir)

        # Configure git user for commits
        repo.config_writer().set_value("user", "name", "Test User").release()
        repo.config_writer().set_value("user", "email", "test@example.com").release()

        yield repo, tmpdir


@pytest.fixture
def temp_repo_with_files(temp_git_repo) -> Generator[tuple[Repo, str], None, None]:
    """Create a temp repo with some initial files and a commit.

    Yields:
        Tuple of (Repo, path) with initial commit
    """
    repo, path = temp_git_repo

    # Create initial files
    readme = Path(path) / "README.md"
    readme.write_text("# Test Project\n")

    main_py = Path(path) / "main.py"
    main_py.write_text('print("hello")\n')

    # Stage and commit
    repo.index.add(["README.md", "main.py"])
    repo.index.commit("Initial commit")

    yield repo, path


@pytest.fixture
def temp_repo_with_staged_changes(
    temp_repo_with_files,
) -> Generator[tuple[Repo, str], None, None]:
    """Create a temp repo with staged changes ready for testing.

    Yields:
        Tuple of (Repo, path) with staged changes
    """
    repo, path = temp_repo_with_files

    # Create new file
    new_file = Path(path) / "src" / "feature.py"
    new_file.parent.mkdir(parents=True, exist_ok=True)
    new_file.write_text('def new_feature():\n    return "feature"\n')

    # Modify existing file
    main_py = Path(path) / "main.py"
    main_py.write_text('print("hello world")\n\ndef main():\n    pass\n')

    # Stage changes
    repo.index.add(["src/feature.py", "main.py"])

    yield repo, path
