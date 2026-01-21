"""Input validation and system state checks."""

import subprocess

from git import Repo
from git.exc import InvalidGitRepositoryError

from .exceptions import ValidationError


class Validator:
    """Validate user inputs and system state."""

    @staticmethod
    def validate_git_repo(path: str = ".") -> Repo:
        """Check if directory is a git repository.

        Returns:
            Repo object if valid

        Raises:
            ValidationError: If not a git repository
        """
        try:
            return Repo(path, search_parent_directories=True)
        except InvalidGitRepositoryError:
            raise ValidationError("Not a git repository. Initialize with: git init")

    @staticmethod
    def validate_has_staged_changes(repo: Repo) -> bool:
        """Check if there are staged changes.

        Raises:
            ValidationError: If no staged changes
        """
        try:
            # Check for staged changes
            staged = repo.index.diff("HEAD")
            if staged:
                return True
        except Exception:
            pass

        # Check for new files in index
        try:
            diff_output = repo.git.diff("--cached", "--name-only")
            if diff_output.strip():
                return True
        except Exception:
            pass

        raise ValidationError(
            "No staged changes found. Stage files with: git add <files>"
        )

    @staticmethod
    def validate_ollama_running(host: str = "http://localhost:11434") -> bool:
        """Check if Ollama service is accessible.

        Raises:
            ValidationError: If Ollama is not running
        """
        import requests

        try:
            response = requests.get(f"{host}/api/tags", timeout=5)
            if response.status_code == 200:
                return True
        except requests.RequestException:
            pass

        raise ValidationError("Ollama is not running. Start with: ollama serve")

    @staticmethod
    def validate_remote_exists(repo: Repo, remote_name: str = "origin") -> bool:
        """Check if remote is configured.

        Raises:
            ValidationError: If remote not configured
        """
        try:
            repo.remote(remote_name)
            return True
        except ValueError:
            raise ValidationError(
                f"No remote '{remote_name}' configured. "
                f"Add with: git remote add {remote_name} <url>"
            )

    @staticmethod
    def validate_cli_installed(cli_name: str) -> bool:
        """Check if a CLI tool is installed.

        Args:
            cli_name: Name of CLI tool (e.g., 'gh', 'glab')

        Raises:
            ValidationError: If CLI not installed
        """
        import shutil

        if shutil.which(cli_name):
            return True

        raise ValidationError(
            f"CLI tool '{cli_name}' is not installed. "
            f"Please install it to use PR creation features."
        )

    @staticmethod
    def validate_branch_not_exists(repo: Repo, branch_name: str) -> bool:
        """Check if branch name is available.

        Raises:
            ValidationError: If branch already exists
        """
        if branch_name in [h.name for h in repo.heads]:
            raise ValidationError(
                f"Branch '{branch_name}' already exists. "
                f"Use a different name or delete the existing branch."
            )
        return True

    @staticmethod
    def validate_not_on_protected_branch(
        repo: Repo,
        protected_branches: list = None,
    ) -> bool:
        """Check if currently on a protected branch.

        Raises:
            ValidationError: If on protected branch
        """
        if protected_branches is None:
            protected_branches = ["main", "master", "develop"]

        try:
            current = repo.active_branch.name
            if current in protected_branches:
                raise ValidationError(
                    f"Currently on protected branch '{current}'. "
                    f"Create a new branch first."
                )
        except TypeError:
            # Detached HEAD - this is fine
            pass

        return True

    @staticmethod
    def validate_clean_working_tree(repo: Repo, allow_staged: bool = True) -> bool:
        """Check for uncommitted changes.

        Args:
            allow_staged: If True, staged changes are allowed

        Raises:
            ValidationError: If working tree is not clean
        """
        if repo.is_dirty(untracked_files=True):
            if not allow_staged:
                raise ValidationError(
                    "Working tree has uncommitted changes. Commit or stash them first."
                )
        return True

    @staticmethod
    def validate_model_available(host: str, model: str) -> bool:
        """Check if specific Ollama model is available.

        Raises:
            ValidationError: If model not available
        """
        import requests

        try:
            response = requests.get(f"{host}/api/tags", timeout=5)
            if response.status_code == 200:
                models = response.json().get("models", [])
                model_names = [m.get("name", "") for m in models]
                if any(model in name for name in model_names):
                    return True

                raise ValidationError(
                    f"Model '{model}' not found. Pull it with: ollama pull {model}"
                )
        except requests.RequestException:
            raise ValidationError("Ollama is not running. Start with: ollama serve")

        return False
