"""Branch management operations."""

import re
from typing import List

from git import Repo


class BranchManager:
    """Handle branch naming, creation, and validation."""

    CONVENTIONAL_TYPES = [
        "feature",
        "bugfix",
        "hotfix",
        "refactor",
        "docs",
        "test",
        "chore",
        "perf",
    ]
    MAX_BRANCH_LENGTH = 50

    def __init__(self, repo: Repo):
        """Initialize with git repository."""
        self.repo = repo

    def validate_branch_name(self, name: str) -> bool:
        """Validate branch name follows conventions."""
        pattern = r"^(feature|bugfix|hotfix|refactor|docs|test|chore|perf)/[a-z0-9-]+$"
        return bool(re.match(pattern, name)) and len(name) <= self.MAX_BRANCH_LENGTH

    def sanitize_branch_name(self, name: str) -> str:
        """Clean and format branch name."""
        # Convert to lowercase
        name = name.lower()

        # Remove special characters except forward slash and hyphen
        name = re.sub(r"[^a-z0-9/-]", "-", name)

        # Remove duplicate hyphens
        name = re.sub(r"-+", "-", name)

        # Remove leading/trailing hyphens from each part
        parts = name.split("/")
        parts = [p.strip("-") for p in parts]
        name = "/".join(parts)

        # Ensure max length
        return name[: self.MAX_BRANCH_LENGTH]

    def branch_exists(self, name: str, check_remote: bool = False) -> bool:
        """Check if branch exists locally or remotely."""
        # Check local branches
        if name in [h.name for h in self.repo.heads]:
            return True

        # Check remote branches if requested
        if check_remote:
            try:
                remote_refs = self.repo.remote().refs
                remote_name = f"origin/{name}"
                return any(ref.name == remote_name for ref in remote_refs)
            except Exception:
                pass

        return False

    def create_branch(self, name: str, checkout: bool = True) -> bool:
        """Create and optionally checkout new branch."""
        if self.branch_exists(name):
            raise ValueError(f"Branch '{name}' already exists")

        # Create the branch from current HEAD
        new_branch = self.repo.create_head(name)

        if checkout:
            new_branch.checkout()

        return True

    def get_current_branch(self) -> str:
        """Get name of current branch."""
        try:
            return self.repo.active_branch.name
        except TypeError:
            # Detached HEAD state
            return f"HEAD@{self.repo.head.commit.hexsha[:7]}"

    def generate_unique_name(self, base_name: str) -> str:
        """Generate unique branch name if collision occurs."""
        if not self.branch_exists(base_name):
            return base_name

        counter = 1
        while True:
            candidate = f"{base_name}-{counter}"
            if len(candidate) > self.MAX_BRANCH_LENGTH:
                # Truncate base name to fit counter
                max_base = self.MAX_BRANCH_LENGTH - len(f"-{counter}")
                candidate = f"{base_name[:max_base]}-{counter}"

            if not self.branch_exists(candidate):
                return candidate
            counter += 1

    def list_branches(self) -> List[str]:
        """List all local branches."""
        return [h.name for h in self.repo.heads]

    def delete_branch(self, name: str, force: bool = False) -> bool:
        """Delete a branch."""
        if not self.branch_exists(name):
            raise ValueError(f"Branch '{name}' does not exist")

        if name == self.get_current_branch():
            raise ValueError("Cannot delete currently checked out branch")

        self.repo.delete_head(name, force=force)
        return True
