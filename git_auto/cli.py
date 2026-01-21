"""CLI entry point for git-auto."""

import time

import click
from git import Repo
from rich.console import Console
from rich.table import Table

from .branch_manager import BranchManager
from .commit_manager import CommitManager
from .config import Config
from .exceptions import (
    GitAutoException,
    LLMError,
    PRCreationError,
    ValidationError,
)
from .git_analyzer import GitAnalyzer, GitAnalysis
from .llm_engine import LLMEngine
from .pr_creator import PRCreator
from .utils import (
    confirm_action,
    display_banner,
    display_error,
    display_info,
    display_success,
    display_warning,
)
from .validators import Validator

console = Console()


@click.group()
@click.version_option(version="0.1.0", prog_name="git-auto")
def cli():
    """Git Auto - AI-powered git workflow automation.

    Analyze staged changes and generate semantic branch names,
    conventional commit messages, and create pull requests.
    """
    pass


@cli.command()
@click.option(
    "--base-branch",
    "-b",
    default=None,
    help="Base branch for PR (default: main)",
)
@click.option(
    "--branch-name",
    "-n",
    default=None,
    help="Override generated branch name",
)
@click.option(
    "--commit-msg",
    "-m",
    default=None,
    help="Override generated commit message",
)
@click.option(
    "--dry-run",
    "-d",
    is_flag=True,
    help="Preview actions without executing",
)
@click.option(
    "--no-confirm",
    is_flag=True,
    help="Skip confirmation prompts",
)
@click.option(
    "--create-pr",
    is_flag=True,
    help="Create pull request after push",
)
@click.option(
    "--model",
    default=None,
    help="Ollama model to use",
)
@click.option(
    "--skip-push",
    is_flag=True,
    help="Skip pushing to remote",
)
@click.option(
    "--add",
    "-a",
    multiple=True,
    help="Specific files to stage (default: stages all changes)",
)
def auto(
    base_branch,
    branch_name,
    commit_msg,
    dry_run,
    no_confirm,
    create_pr,
    model,
    skip_push,
    add,
):
    """Execute automated git workflow.

    Analyzes staged changes, generates a branch name and commit message
    using AI, creates the branch, commits changes, and optionally pushes
    and creates a pull request.

    By default, stages all changes. Use --add to specify specific files.
    """
    display_banner()

    try:
        # 1. Load Configuration
        config = Config()
        model = model or config.get("ollama.model", "qwen2.5-coder:latest")
        base_branch = base_branch or config.get("git.default_base_branch", "main")

        # 2. Validate Environment
        display_info("Validating environment...")
        repo = Validator.validate_git_repo()

        # Stage files: specific files if --add provided, otherwise all changes
        if add:
            display_info(f"Staging {len(add)} specified file(s)...")
            for file in add:
                repo.git.add(file)
            display_success(f"Staged: {', '.join(add)}")
        else:
            display_info("Staging all changes...")
            repo.git.add(A=True)
            display_success("All changes staged")

        Validator.validate_has_staged_changes(repo)

        # Only validate Ollama if we need to generate content
        if not branch_name or not commit_msg:
            Validator.validate_ollama_running(config.get("ollama.host"))

        # 3. Initialize Components
        analyzer = GitAnalyzer()
        llm = LLMEngine(
            host=config.get("ollama.host"),
            model=model,
            temperature=config.get("ollama.temperature", 0.3),
        )
        branch_mgr = BranchManager(repo)
        commit_mgr = CommitManager(repo)

        # 4. Analyze Git Status
        display_info("Analyzing git changes...")
        analysis = analyzer.analyze()

        # Display change summary
        _display_analysis_summary(analysis)

        # 5. Generate Branch Name
        if not branch_name:
            display_info(f"Generating branch name using {model}...")
            change_type = analyzer.infer_change_type(analysis.staged_files)
            features = analyzer.extract_affected_features()
            context = analyzer.get_change_context()

            branch_name = llm.generate_branch_name(context, change_type, features)
            branch_name = branch_mgr.sanitize_branch_name(branch_name)

            if not branch_mgr.validate_branch_name(branch_name):
                display_warning(
                    f"Generated branch name '{branch_name}' is invalid, using fallback"
                )
                branch_type = {"feat": "feature", "fix": "bugfix"}.get(
                    change_type, "feature"
                )
                branch_name = f"{branch_type}/auto-{int(time.time())}"

            # Ensure unique name
            branch_name = branch_mgr.generate_unique_name(branch_name)

        display_success(f"Branch name: {branch_name}")

        # 6. Generate Commit Message
        if not commit_msg:
            display_info("Generating commit message...")
            diff_summary = analyzer.get_change_context()
            change_type = analyzer.infer_change_type(analysis.staged_files)
            files = [f.path for f in analysis.staged_files]

            commit_msg = llm.generate_commit_message(diff_summary, change_type, files)

            if not commit_mgr.validate_commit_message(commit_msg):
                display_warning(
                    "Generated commit message format invalid, using basic format"
                )
                commit_msg = f"{change_type}: update {len(files)} files"

        display_success(f"Commit message: {commit_msg}")

        # 7. Display Plan
        _display_execution_plan(
            branch_name, commit_msg, base_branch, create_pr, skip_push
        )

        # 8. Confirm Execution
        if not no_confirm and not dry_run:
            if not confirm_action("Proceed with this workflow?", default=True):
                display_info("Operation cancelled")
                return

        # 9. Execute (if not dry-run)
        if dry_run:
            display_info("Dry-run mode: No changes made")
            return

        # Create branch
        display_info(f"Creating and checking out branch: {branch_name}")
        branch_mgr.create_branch(branch_name, checkout=True)
        display_success(f"Switched to new branch: {branch_name}")

        # Create commit
        display_info("Creating commit...")
        commit_hash = commit_mgr.create_commit(commit_msg, add_all=False)
        display_success(f"Created commit: {commit_hash[:7]}")

        # Push branch
        if not skip_push:
            display_info("Pushing branch to remote...")
            pr_creator = PRCreator()
            pr_creator.push_branch(branch_name)
            display_success(f"Pushed branch: {branch_name}")

            # Create PR
            if create_pr:
                display_info("Creating pull request...")
                pr_result = pr_creator.create_pr(
                    base_branch=base_branch,
                    head_branch=branch_name,
                    title=commit_msg.split("\n")[0],
                    description=f"Automated PR created by git-auto\n\n{commit_msg}",
                )
                display_success(f"Pull request created: {pr_result['url']}")

        # Final Summary
        console.print("\n[bold green]✓ Workflow completed successfully![/bold green]")

    except ValidationError as e:
        display_error(f"Validation failed: {e}")
        raise SystemExit(1)
    except LLMError as e:
        display_error(f"LLM generation failed: {e}")
        raise SystemExit(1)
    except PRCreationError as e:
        display_error(f"PR creation failed: {e}")
        raise SystemExit(1)
    except GitAutoException as e:
        display_error(f"Error: {e}")
        raise SystemExit(1)
    except Exception as e:
        display_error(f"Unexpected error: {e}")
        console.print_exception()
        raise SystemExit(1)


def _display_analysis_summary(analysis: GitAnalysis):
    """Display git analysis summary in table."""
    table = Table(title="Change Summary")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="magenta")

    table.add_row("Staged Files", str(len(analysis.staged_files)))
    table.add_row("Additions", f"+{analysis.total_additions}", style="green")
    table.add_row("Deletions", f"-{analysis.total_deletions}", style="red")
    table.add_row("Current Branch", analysis.current_branch)

    console.print(table)

    # Show file list
    if analysis.staged_files:
        console.print("\n[bold]Staged files:[/bold]")
        for f in analysis.staged_files[:10]:
            icon = {"added": "➕", "modified": "📝", "deleted": "➖"}.get(
                f.change_type, "📄"
            )
            console.print(f"  {icon} {f.path}")
        if len(analysis.staged_files) > 10:
            console.print(f"  ... and {len(analysis.staged_files) - 10} more")


def _display_execution_plan(
    branch_name: str,
    commit_msg: str,
    base_branch: str,
    create_pr: bool,
    skip_push: bool,
):
    """Display execution plan."""
    console.print("\n[bold]Execution Plan:[/bold]")
    console.print(f"  1. Create branch: [cyan]{branch_name}[/cyan]")
    console.print(f"  2. Commit with: [yellow]{commit_msg}[/yellow]")
    if not skip_push:
        console.print("  3. Push to remote")
    if create_pr:
        console.print(f"  4. Create PR to [cyan]{base_branch}[/cyan]")
    console.print()


@cli.command()
def config():
    """View current configuration."""
    display_banner()
    cfg = Config()

    console.print("[bold]Current Configuration:[/bold]\n")

    table = Table()
    table.add_column("Setting", style="cyan")
    table.add_column("Value", style="magenta")

    table.add_row("Config file", cfg.config_path or "Using defaults")
    table.add_row("Ollama Host", cfg.get("ollama.host"))
    table.add_row("Model", cfg.get("ollama.model"))
    table.add_row("Default Base Branch", cfg.get("git.default_base_branch"))
    table.add_row("Require Confirmation", str(cfg.get("behavior.require_confirmation")))

    console.print(table)


@cli.command()
@click.option("--path", "-p", default=None, help="Path for config file")
def init(path):
    """Create default configuration file."""
    display_banner()
    cfg = Config()

    try:
        config_path = cfg.create_default_config(path)
        display_success(f"Created configuration file: {config_path}")
        display_info("Edit this file to customize git-auto behavior.")
    except Exception as e:
        display_error(f"Failed to create config: {e}")


@cli.command()
def models():
    """List available Ollama models."""
    display_banner()
    cfg = Config()

    try:
        Validator.validate_ollama_running(cfg.get("ollama.host"))
        llm = LLMEngine(host=cfg.get("ollama.host"))

        models_list = llm.list_models()

        table = Table(title="Available Ollama Models")
        table.add_column("Model", style="cyan")
        table.add_column("Size", style="magenta")
        table.add_column("Modified", style="dim")

        for model in models_list:
            name = model.get("name", "unknown")
            size = model.get("size", 0)
            size_gb = f"{size / 1e9:.1f} GB" if size else "N/A"
            modified = (
                model.get("modified_at", "")[:10] if model.get("modified_at") else "N/A"
            )
            table.add_row(name, size_gb, modified)

        console.print(table)

        current = cfg.get("ollama.model")
        console.print(f"\n[dim]Current model:[/dim] [bold]{current}[/bold]")

    except ValidationError as e:
        display_error(str(e))
        raise SystemExit(1)
    except Exception as e:
        display_error(f"Failed to list models: {e}")
        raise SystemExit(1)


if __name__ == "__main__":
    cli()
