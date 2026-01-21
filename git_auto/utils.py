"""Utility functions and Rich console helpers for git-auto."""

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm
from rich.syntax import Syntax

console = Console()


def display_banner() -> None:
    """Display git-auto banner."""
    banner = """
    ╔═══════════════════════════════════╗
    ║   Git Auto - AI Workflow Tool     ║
    ╚═══════════════════════════════════╝
    """
    console.print(banner, style="bold cyan")


def confirm_action(message: str, default: bool = False) -> bool:
    """Ask user for confirmation."""
    return Confirm.ask(message, default=default)


def display_diff(diff: str, language: str = "diff") -> None:
    """Display syntax-highlighted diff."""
    syntax = Syntax(diff, language, theme="monokai", line_numbers=True)
    console.print(Panel(syntax, title="Changes", border_style="blue"))


def display_success(message: str) -> None:
    """Display success message."""
    console.print(f"✓ {message}", style="bold green")


def display_error(message: str) -> None:
    """Display error message."""
    console.print(f"✗ {message}", style="bold red")


def display_info(message: str) -> None:
    """Display info message."""
    console.print(f"ℹ {message}", style="bold blue")


def display_warning(message: str) -> None:
    """Display warning message."""
    console.print(f"⚠ {message}", style="bold yellow")


def truncate_text(text: str, max_length: int = 100) -> str:
    """Truncate text with ellipsis."""
    return text if len(text) <= max_length else text[: max_length - 3] + "..."
