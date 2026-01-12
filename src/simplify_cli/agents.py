"""Agent adapters for different coding assistants."""

import os
import subprocess
import tempfile
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional, Tuple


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


class AgentAdapter(ABC):
    """Base class for agent adapters."""

    @abstractmethod
    def simplify_code(self, code: str, file_path: Optional[str] = None) -> Tuple[str, str]:
        """
        Simplify code using the agent.

        Args:
            code: The code to simplify
            file_path: Optional path to the file being simplified

        Returns:
            Tuple of (simplified_code, explanation)
        """
        pass


class ClaudeCodeAgent(AgentAdapter):
    """Adapter for Claude Code CLI."""

    def simplify_code(self, code: str, file_path: Optional[str] = None) -> Tuple[str, str]:
        """Simplify code using Claude Code."""
        # Create a temporary file with the code
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            context = f"File: {file_path}\n\n" if file_path else ""
            f.write(f"{context}```\n{code}\n```\n\n{CODE_SIMPLIFIER_PROMPT}")
            temp_file = f.name

        try:
            # Use Claude Code to process the request
            result = subprocess.run(
                ["claude", "chat", "--file", temp_file],
                capture_output=True,
                text=True,
                timeout=60,
            )

            if result.returncode != 0:
                raise RuntimeError(f"Claude Code failed: {result.stderr}")

            response = result.stdout
            return self._parse_response(response)

        finally:
            # Clean up temp file
            Path(temp_file).unlink(missing_ok=True)

    def _parse_response(self, response: str) -> Tuple[str, str]:
        """Parse Claude Code response to extract code and explanation."""
        lines = response.split("\n")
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

        if code_blocks:
            return code_blocks[0], response
        return response, "Code simplified."


class CopilotAgent(AgentAdapter):
    """Adapter for GitHub Copilot."""

    def simplify_code(self, code: str, file_path: Optional[str] = None) -> Tuple[str, str]:
        """Simplify code using GitHub Copilot CLI."""
        # Create prompt for Copilot
        context = f"File: {file_path}\n\n" if file_path else ""
        prompt = f"{CODE_SIMPLIFIER_PROMPT}\n\n{context}```\n{code}\n```"

        try:
            # Use GitHub Copilot CLI
            result = subprocess.run(
                ["gh", "copilot", "suggest", "-t", "shell", prompt],
                capture_output=True,
                text=True,
                timeout=60,
            )

            if result.returncode != 0:
                raise RuntimeError(f"Copilot failed: {result.stderr}")

            response = result.stdout
            return self._parse_response(response)

        except FileNotFoundError:
            raise RuntimeError(
                "GitHub Copilot CLI not found. Install with: gh extension install github/gh-copilot"
            )

    def _parse_response(self, response: str) -> Tuple[str, str]:
        """Parse Copilot response."""
        # Similar parsing logic
        lines = response.split("\n")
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

        if code_blocks:
            return code_blocks[0], response
        return response, "Code simplified."


class CursorAgent(AgentAdapter):
    """Adapter for Cursor AI."""

    def __init__(self, cursor_path: Optional[str] = None):
        self.cursor_path = cursor_path or self._find_cursor()

    def _find_cursor(self) -> str:
        """Find Cursor installation."""
        possible_paths = [
            "/Applications/Cursor.app/Contents/MacOS/Cursor",
            "C:\\Users\\%USERNAME%\\AppData\\Local\\Programs\\cursor\\Cursor.exe",
            os.path.expanduser("~/.cursor/cursor"),
        ]

        for path in possible_paths:
            expanded = os.path.expandvars(os.path.expanduser(path))
            if os.path.exists(expanded):
                return expanded

        raise RuntimeError("Cursor not found. Please specify path during setup.")

    def simplify_code(self, code: str, file_path: Optional[str] = None) -> Tuple[str, str]:
        """Simplify code using Cursor."""
        # Create a temporary file with the code and prompt
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            context = f"File: {file_path}\n\n" if file_path else ""
            f.write(f"{CODE_SIMPLIFIER_PROMPT}\n\n{context}```\n{code}\n```")
            temp_file = f.name

        try:
            # Use Cursor's CLI (if available)
            result = subprocess.run(
                [self.cursor_path, "--wait", temp_file],
                capture_output=True,
                text=True,
                timeout=60,
            )

            if result.returncode != 0:
                raise RuntimeError(f"Cursor failed: {result.stderr}")

            # Read the modified file
            response = Path(temp_file).read_text()
            return self._parse_response(response)

        finally:
            Path(temp_file).unlink(missing_ok=True)

    def _parse_response(self, response: str) -> Tuple[str, str]:
        """Parse Cursor response."""
        lines = response.split("\n")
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

        if code_blocks:
            return code_blocks[0], response
        return response, "Code simplified."


class DirectAPIAgent(AgentAdapter):
    """Fallback adapter that uses Anthropic API directly."""

    def __init__(self):
        from anthropic import Anthropic

        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise RuntimeError("ANTHROPIC_API_KEY environment variable not set")
        self.client = Anthropic(api_key=api_key)

    def simplify_code(self, code: str, file_path: Optional[str] = None) -> Tuple[str, str]:
        """Simplify code using Anthropic API directly."""
        context = f"\n\nFile: {file_path}\n\n" if file_path else "\n\n"
        user_message = f"{context}```\n{code}\n```"

        message = self.client.messages.create(
            model="claude-opus-4-5-20250514",
            max_tokens=4096,
            system=CODE_SIMPLIFIER_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )

        response_text = message.content[0].text
        return self._parse_response(response_text)

    def _parse_response(self, response: str) -> Tuple[str, str]:
        """Parse API response."""
        lines = response.split("\n")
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

        if code_blocks:
            return code_blocks[0], response
        return response, "Code simplified."


def get_agent(agent_type: str, **kwargs) -> AgentAdapter:
    """Factory function to get the appropriate agent."""
    agents = {
        "claude-code": ClaudeCodeAgent,
        "copilot": CopilotAgent,
        "cursor": CursorAgent,
        "direct-api": DirectAPIAgent,
    }

    agent_class = agents.get(agent_type)
    if not agent_class:
        raise ValueError(f"Unknown agent type: {agent_type}")

    return agent_class(**kwargs)
