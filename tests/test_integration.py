"""Integration tests for git-auto CLI."""

from unittest.mock import patch, MagicMock

import pytest
from click.testing import CliRunner

from git_auto.cli import cli


class TestCLI:
    """Tests for CLI commands."""

    @pytest.fixture
    def runner(self):
        """Create CLI test runner."""
        return CliRunner()

    def test_cli_help(self, runner):
        """Test CLI help output."""
        result = runner.invoke(cli, ["--help"])

        assert result.exit_code == 0
        assert "Git Auto" in result.output
        assert "auto" in result.output
        assert "config" in result.output
        assert "models" in result.output

    def test_cli_version(self, runner):
        """Test CLI version output."""
        result = runner.invoke(cli, ["--version"])

        assert result.exit_code == 0
        assert "0.1.0" in result.output

    def test_auto_help(self, runner):
        """Test auto command help."""
        result = runner.invoke(cli, ["auto", "--help"])

        assert result.exit_code == 0
        assert "--base-branch" in result.output
        assert "--branch-name" in result.output
        assert "--commit-msg" in result.output
        assert "--dry-run" in result.output
        assert "--create-pr" in result.output

    def test_auto_no_git_repo(self, runner, tmp_path):
        """Test auto command fails outside git repo."""
        with runner.isolated_filesystem(temp_dir=tmp_path):
            result = runner.invoke(cli, ["auto"])

            assert result.exit_code == 1
            assert (
                "git repository" in result.output.lower()
                or "validation" in result.output.lower()
            )

    def test_auto_no_staged_changes(self, runner, temp_repo_with_files):
        """Test auto command fails with no staged changes."""
        repo, path = temp_repo_with_files

        with runner.isolated_filesystem(temp_dir=path):
            # Mock working directory
            with patch("os.getcwd", return_value=path):
                with patch("git_auto.cli.Validator") as mock_validator:
                    mock_validator.validate_git_repo.return_value = repo
                    mock_validator.validate_has_staged_changes.side_effect = Exception(
                        "No staged changes"
                    )

                    result = runner.invoke(cli, ["auto"], catch_exceptions=False)

        # Should fail or report no changes
        assert "staged" in result.output.lower() or result.exit_code != 0

    def test_auto_dry_run(self, runner, temp_repo_with_staged_changes):
        """Test auto command in dry-run mode."""
        repo, path = temp_repo_with_staged_changes

        with patch("git_auto.cli.Validator") as mock_validator:
            mock_validator.validate_git_repo.return_value = repo
            mock_validator.validate_has_staged_changes.return_value = True
            mock_validator.validate_ollama_running.return_value = True

            with patch("git_auto.cli.GitAnalyzer") as mock_analyzer:
                mock_analysis = MagicMock()
                mock_analysis.staged_files = [
                    MagicMock(path="test.py", change_type="added")
                ]
                mock_analysis.total_additions = 10
                mock_analysis.total_deletions = 0
                mock_analysis.current_branch = "main"
                mock_analysis.change_summary = {"added": 1}
                mock_analysis.file_types = {".py": 1}
                mock_analysis.affected_directories = ["src"]

                mock_analyzer_instance = MagicMock()
                mock_analyzer_instance.analyze.return_value = mock_analysis
                mock_analyzer_instance.get_change_context.return_value = "1 added file"
                mock_analyzer_instance.infer_change_type.return_value = "feat"
                mock_analyzer_instance.extract_affected_features.return_value = ["test"]
                mock_analyzer.return_value = mock_analyzer_instance

                with patch("git_auto.cli.LLMEngine") as mock_llm:
                    mock_llm_instance = MagicMock()
                    mock_llm_instance.generate_branch_name.return_value = "feature/test"
                    mock_llm_instance.generate_commit_message.return_value = (
                        "feat: add test"
                    )
                    mock_llm.return_value = mock_llm_instance

                    result = runner.invoke(
                        cli,
                        ["auto", "--dry-run", "--no-confirm"],
                        catch_exceptions=False,
                    )

        assert "dry-run" in result.output.lower() or "Dry-run" in result.output

    def test_config_command(self, runner):
        """Test config command output."""
        result = runner.invoke(cli, ["config"])

        assert result.exit_code == 0
        assert "Configuration" in result.output
        assert "Ollama" in result.output or "ollama" in result.output.lower()

    def test_init_command(self, runner, tmp_path):
        """Test init command creates config file."""
        with runner.isolated_filesystem(temp_dir=tmp_path):
            result = runner.invoke(cli, ["init"])

            assert result.exit_code == 0
            assert (
                "Created" in result.output or "configuration" in result.output.lower()
            )

    def test_models_command_no_ollama(self, runner):
        """Test models command when Ollama not running."""
        with patch("git_auto.cli.Validator") as mock_validator:
            from git_auto.exceptions import ValidationError

            mock_validator.validate_ollama_running.side_effect = ValidationError(
                "Ollama not running"
            )

            result = runner.invoke(cli, ["models"])

            assert result.exit_code == 1
            assert "ollama" in result.output.lower()
