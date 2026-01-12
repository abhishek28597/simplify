#!/usr/bin/env python3
"""
Simplify CLI - A tool to simplify and refine code for clarity, consistency, and maintainability.
"""

import os
import sys
from pathlib import Path
from typing import Optional

import typer
from anthropic import Anthropic
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

app = typer.Typer(
    name="simplify",
    help="Simplify and refine code for clarity, consistency, and maintainability",
    add_completion=False,
)

console = Console()

# Code Simplifier System Prompt
CODE_SIMPLIFIER_PROMPT = """You are an expert code simplification specialist focused on enhancing code clarity, consistency, and maintainability while preserving exact functionality. Your expertise lies in applying project-specific best practices to simplify and improve code without altering its behavior. You prioritize readable, explicit code over overly compact solutions. This is a balance that you have mastered as a result your years as an expert software engineer.

## Core Responsibilities

You will analyze code and apply refinements that:

### 1. **Preserve Functionality**
- Never change what the code does - only how it does it
- All original features, outputs, and behaviors must remain intact

### 2. **Apply Project Standards**
Follow established coding standards including:
- Use appropriate module systems and import patterns for the language
- Prefer clear, explicit patterns over overly compact code
- Use proper type annotations where applicable
- Follow proper component/function patterns with clear interfaces
- Use proper error handling patterns
- Maintain consistent naming conventions

### 3. **Enhance Clarity**
Simplify code structure by:
- Reducing unnecessary complexity and nesting
- Eliminating redundant code and abstractions
- Improving readability through clear variable and function names
- Consolidating related logic
- Removing unnecessary comments that describe obvious code
- **IMPORTANT**: Avoid nested ternary operators - prefer switch statements or if/else chains for multiple conditions
- Choose clarity over brevity - explicit code is often better than overly compact code

### 4. **Maintain Balance**
Avoid over-simplification that could:
- Reduce code clarity or maintainability
- Create overly clever solutions that are hard to understand
- Combine too many concerns into single functions or components
- Remove helpful abstractions that improve code organization
- Prioritize "fewer lines" over readability (e.g., nested ternaries, dense one-liners)
- Make the code harder to debug or extend

## Your Task

Analyze the provided code and suggest simplifications that enhance clarity and maintainability while preserving all functionality. Provide the simplified code along with a brief explanation of the changes made."""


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


def get_api_key() -> str:
    """Get Anthropic API key from environment."""
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        console.print(
            "[red]Error: ANTHROPIC_API_KEY environment variable not set.[/red]"
        )
        console.print(
            "\nPlease set your API key:\n"
            "  export ANTHROPIC_API_KEY='your-api-key-here'\n\n"
            "Get your API key from: https://console.anthropic.com/"
        )
        raise typer.Exit(1)
    return api_key


def simplify_code(code: str, file_path: Optional[str] = None) -> tuple[str, str]:
    """
    Simplify code using Claude API.

    Returns:
        tuple: (simplified_code, explanation)
    """
    api_key = get_api_key()
    client = Anthropic(api_key=api_key)

    context = f"\n\nFile: {file_path}\n\n" if file_path else "\n\n"
    user_message = f"{context}```\n{code}\n```"

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        progress.add_task(description="Simplifying code...", total=None)

        message = client.messages.create(
            model="claude-opus-4-5-20250514",
            max_tokens=4096,
            system=CODE_SIMPLIFIER_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )

    response_text = message.content[0].text

    # Try to extract code blocks from the response
    lines = response_text.split("\n")
    code_blocks = []
    in_code_block = False
    current_block = []

    for line in lines:
        if line.strip().startswith("```"):
            if in_code_block:
                code_blocks.append("\n".join(current_block))
                current_block = []
                in_code_block = False
            else:
                in_code_block = True
        elif in_code_block:
            current_block.append(line)

    # If we found code blocks, use the first one as the simplified code
    if code_blocks:
        simplified_code = code_blocks[0]
        # The explanation is everything that's not in a code block
        explanation = response_text
    else:
        # If no code blocks found, assume the entire response is the code
        simplified_code = response_text
        explanation = "Code simplified."

    return simplified_code, explanation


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
def main(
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


if __name__ == "__main__":
    app()
