"""Commit management operations."""

import re
from typing import Dict, Optional

from git import Repo


class CommitManager:
    """Generate commit messages and create commits."""

    COMMIT_TYPES = [
        "feat",
        "fix",
        "refactor",
        "docs",
        "test",
        "chore",
        "perf",
        "style",
        "ci",
        "build",
    ]

    def __init__(self, repo: Repo):
        """Initialize with git repository."""
        self.repo = repo

    def validate_commit_message(self, message: str) -> bool:
        """Validate conventional commit format."""
        # Get first line
        first_line = message.split("\n")[0]

        # Pattern: type(scope): description OR type: description
        pattern = r"^(feat|fix|refactor|docs|test|chore|perf|style|ci|build)(\([a-z0-9-]+\))?: .{1,72}$"
        return bool(re.match(pattern, first_line))

    def parse_commit_message(self, message: str) -> Optional[Dict[str, str]]:
        """Parse commit message into components."""
        first_line = message.split("\n")[0]
        match = re.match(r"^([a-z]+)(?:\(([a-z0-9-]+)\))?: (.+)$", first_line)

        if match:
            return {
                "type": match.group(1),
                "scope": match.group(2),
                "description": match.group(3),
            }
        return None

    def create_commit(self, message: str, add_all: bool = False) -> str:
        """Create commit with message.

        Args:
            message: Commit message
            add_all: If True, stage all changes before commit

        Returns:
            Commit SHA hash
        """
        if add_all:
            self.repo.git.add(A=True)  # git add -A

        # Check if there are staged changes
        if not self.repo.index.diff("HEAD") and not self._has_new_staged_files():
            raise ValueError("No changes staged for commit")

        self.repo.index.commit(message)
        return self.repo.head.commit.hexsha

    def _has_new_staged_files(self) -> bool:
        """Check if there are new files staged."""
        try:
            # Compare index to HEAD
            diff = self.repo.git.diff("--cached", "--name-only")
            return bool(diff.strip())
        except Exception:
            # No commits yet, check if index has entries
            return len(self.repo.index.entries) > 0

    def get_last_commit_message(self) -> str:
        """Get the last commit message."""
        return self.repo.head.commit.message.strip()

    def get_last_commit_sha(self) -> str:
        """Get the last commit SHA."""
        return self.repo.head.commit.hexsha

    def amend_commit(self, new_message: Optional[str] = None) -> str:
        """Amend the last commit.

        Args:
            new_message: New commit message. If None, keeps existing message.

        Returns:
            New commit SHA hash
        """
        if new_message:
            self.repo.git.commit("--amend", "-m", new_message)
        else:
            self.repo.git.commit("--amend", "--no-edit")

        return self.repo.head.commit.hexsha

    def format_commit_message(
        self,
        commit_type: str,
        description: str,
        scope: Optional[str] = None,
        body: Optional[str] = None,
    ) -> str:
        """Format a conventional commit message.

        Args:
            commit_type: Type of commit (feat, fix, etc.)
            description: Short description
            scope: Optional scope
            body: Optional body text

        Returns:
            Formatted commit message
        """
        if scope:
            header = f"{commit_type}({scope}): {description}"
        else:
            header = f"{commit_type}: {description}"

        if body:
            return f"{header}\n\n{body}"

        return header
