#!/usr/bin/env python3
"""
Simplify CLI - A tool to simplify and refine code for clarity, consistency, and maintainability.
"""

import os
import sys
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.prompt import Prompt, Confirm

from .config import Config
from .agents import get_agent

app = typer.Typer(
    name="simplify",
    help="Simplify and refine code for clarity, consistency, and maintainability",
    add_completion=False,
)

console = Console()

def read_file(file_path: Path) -> str:
    """Read content from a file."""
    try:
        return file_path.read_text(encoding="utf-8")
    except Exception as e:
        console.print(f"[red]Error reading file {file_path}: {e}[/red]")
        raise typer.Exit(1)


def write_file(file_path: Path, content: str) -> None:
    """Write content to a file."""
    try:
        file_path.write_text(content, encoding="utf-8")
    except Exception as e:
        console.print(f"[red]Error writing file {file_path}: {e}[/red]")
        raise typer.Exit(1)


def get_configured_agent():
    """Get the configured agent or prompt user to set up."""
    config = Config.load()

    if not config.is_configured():
        console.print("[yellow]Simplify CLI is not configured yet.[/yellow]")
        console.print("Please run: [cyan]simplify setup[/cyan]")
        raise typer.Exit(1)

    try:
        kwargs = {}
        if config.agent_type == "cursor" and config.ide_path:
            kwargs["cursor_path"] = config.ide_path

        return get_agent(config.agent_type, **kwargs)
    except Exception as e:
        console.print(f"[red]Error initializing agent: {e}[/red]")
        console.print("Try running: [cyan]simplify setup[/cyan]")
        raise typer.Exit(1)


def simplify_code(code: str, file_path: Optional[str] = None) -> tuple[str, str]:
    """
    Simplify code using the configured agent.

    Returns:
        tuple: (simplified_code, explanation)
    """
    agent = get_configured_agent()

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        progress.add_task(description="Simplifying code...", total=None)

        try:
            simplified_code, explanation = agent.simplify_code(code, file_path)
        except Exception as e:
            console.print(f"[red]Error during simplification: {e}[/red]")
            raise typer.Exit(1)

    return simplified_code, explanation


@app.command()
def setup() -> None:
    """
    Interactive setup wizard for configuring simplify-cli.

    Guides you through selecting your IDE/coding agent and shell type.
    """
    console.print("\n[bold cyan]Welcome to Simplify CLI Setup![/bold cyan]\n")
    console.print(
        "This wizard will help you configure simplify-cli to work with your coding agent.\n"
    )

    # Ask which agent/IDE they're using
    console.print("[bold]Which coding agent/IDE are you using?[/bold]")
    console.print("  1. Claude Code CLI")
    console.print("  2. GitHub Copilot (VSCode)")
    console.print("  3. Cursor")
    console.print("  4. Direct API (requires ANTHROPIC_API_KEY)")

    agent_choice = Prompt.ask(
        "\nEnter your choice",
        choices=["1", "2", "3", "4"],
        default="1",
    )

    agent_map = {
        "1": "claude-code",
        "2": "copilot",
        "3": "cursor",
        "4": "direct-api",
    }
    agent_type = agent_map[agent_choice]

    # Ask for shell type
    console.print("\n[bold]Which shell are you using?[/bold]")
    console.print("  1. bash")
    console.print("  2. zsh")
    console.print("  3. fish")
    console.print("  4. PowerShell")

    shell_choice = Prompt.ask(
        "\nEnter your choice",
        choices=["1", "2", "3", "4"],
        default="1",
    )

    shell_map = {
        "1": "bash",
        "2": "zsh",
        "3": "fish",
        "4": "powershell",
    }
    shell_type = shell_map[shell_choice]

    # Additional setup for specific agents
    ide_path = None
    if agent_type == "cursor":
        console.print("\n[bold]Enter path to Cursor executable (or press Enter for auto-detect):[/bold]")
        ide_path = Prompt.ask("Path", default="")
        if not ide_path:
            ide_path = None

    # Save configuration
    config = Config()
    config.agent_type = agent_type
    config.shell_type = shell_type
    config.ide_path = ide_path
    config.save()

    console.print("\n[green]✓ Configuration saved successfully![/green]")
    console.print(f"\nAgent: [cyan]{agent_type}[/cyan]")
    console.print(f"Shell: [cyan]{shell_type}[/cyan]")

    if agent_type == "direct-api":
        console.print(
            "\n[yellow]Note:[/yellow] You'll need to set ANTHROPIC_API_KEY environment variable:"
        )
        console.print("  export ANTHROPIC_API_KEY='your-api-key-here'")

    console.print("\n[green]You're all set! Try running:[/green]")
    console.print("  [cyan]simplify file your_file.py[/cyan]\n")


@app.command()
def status() -> None:
    """Display current configuration status."""
    config = Config.load()

    if not config.is_configured():
        console.print("[yellow]Simplify CLI is not configured.[/yellow]")
        console.print("Run [cyan]simplify setup[/cyan] to configure.\n")
        return

    console.print("\n[bold cyan]Current Configuration[/bold cyan]\n")
    console.print(f"Agent: [green]{config.agent_type}[/green]")
    console.print(f"Shell: [green]{config.shell_type}[/green]")
    if config.ide_path:
        console.print(f"IDE Path: [green]{config.ide_path}[/green]")
    console.print()


@app.command()
def reset() -> None:
    """Reset configuration and run setup again."""
    config = Config.load()

    if config.is_configured():
        if Confirm.ask("Are you sure you want to reset the configuration?"):
            config.clear()
            console.print("[green]Configuration reset successfully.[/green]")
            console.print("Run [cyan]simplify setup[/cyan] to reconfigure.\n")
    else:
        console.print("[yellow]No configuration found.[/yellow]")
        console.print("Run [cyan]simplify setup[/cyan] to configure.\n")


@app.command()
def file(
    file_path: Path = typer.Argument(
        ..., help="Path to the code file to simplify", exists=True, dir_okay=False
    ),
    output: Optional[Path] = typer.Option(
        None, "--output", "-o", help="Output file path (defaults to overwriting input)"
    ),
    diff: bool = typer.Option(
        False, "--diff", "-d", help="Show diff instead of applying changes"
    ),
) -> None:
    """
    Simplify code in a file while preserving functionality.

    Examples:
        simplify file main.py
        simplify file main.py --output main_simplified.py
        simplify file main.py --diff
    """
    console.print(f"\n[cyan]Reading {file_path}...[/cyan]")
    code = read_file(file_path)

    simplified_code, explanation = simplify_code(code, str(file_path))

    # Display the explanation
    console.print("\n[green]✓ Code simplified![/green]\n")
    console.print(Panel(Markdown(explanation), title="Changes", border_style="green"))

    if diff:
        # Show diff (simple version)
        console.print("\n[yellow]Original → Simplified[/yellow]\n")
        console.print(Panel(simplified_code, title="Simplified Code", border_style="blue"))
    else:
        # Write output
        output_path = output or file_path
        write_file(output_path, simplified_code)
        console.print(f"\n[green]✓ Written to {output_path}[/green]\n")


@app.command()
def code(
    code_input: str = typer.Argument(..., help="Code to simplify (as string)"),
) -> None:
    """
    Simplify code provided as a string argument.

    Example:
        simplify code "def foo(x): return x if x > 0 else 0 if x == 0 else -1"
    """
    simplified_code, explanation = simplify_code(code_input)

    console.print("\n[green]✓ Code simplified![/green]\n")
    console.print(Panel(Markdown(explanation), title="Changes", border_style="green"))
    console.print("\n")
    console.print(Panel(simplified_code, title="Simplified Code", border_style="blue"))
    console.print()


@app.command()
def version() -> None:
    """Display version information."""
    console.print("[cyan]simplify-cli[/cyan] version [green]0.0.1[/green]")
    console.print("A tool to simplify and refine code for clarity and maintainability.")


@app.callback(invoke_without_command=True)
def callback(
    ctx: typer.Context,
    version_flag: bool = typer.Option(
        False, "--version", "-v", help="Show version and exit"
    ),
) -> None:
    """
    Simplify and refine code for clarity, consistency, and maintainability.

    This tool uses Claude to analyze your code and suggest simplifications that:
    - Preserve all functionality
    - Enhance clarity and readability
    - Follow best practices
    - Maintain proper balance between brevity and clarity
    """
    if version_flag:
        version()
        raise typer.Exit()

    if ctx.invoked_subcommand is None:
        console.print(ctx.get_help())
        raise typer.Exit()


def main() -> None:
    """Entry point for the CLI."""
    app()


if __name__ == "__main__":
    main()
