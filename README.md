# Simplify CLI

A CLI tool to simplify and refine code for clarity, consistency, and maintainability while preserving all functionality.

## Overview

Simplify CLI uses Claude's advanced language model to analyze your code and suggest simplifications that enhance clarity and readability without changing functionality. It's based on the code-simplifier agent from [Anthropic's official Claude plugins](https://github.com/anthropics/claude-plugins-official/blob/main/plugins/code-simplifier/agents/code-simplifier.md).

## Features

- **Preserve Functionality**: Never changes what the code does - only how it does it
- **Enhance Clarity**: Reduces unnecessary complexity and nesting
- **Apply Best Practices**: Follows established coding standards
- **Language Agnostic**: Works with any programming language
- **Multiple Input Methods**: Simplify files or inline code snippets

## Installation

### Using `uv` (Recommended)

```bash
uv tool install simplify-cli --from git+https://github.com/yourusername/simplify.git
```

### Using `pip`

```bash
pip install git+https://github.com/yourusername/simplify.git
```

### One-time Usage with `uvx`

```bash
uvx --from git+https://github.com/yourusername/simplify.git simplify file yourfile.py
```

## Setup

You'll need an Anthropic API key to use this tool:

1. Get your API key from [Anthropic Console](https://console.anthropic.com/)
2. Set the environment variable:

```bash
export ANTHROPIC_API_KEY='your-api-key-here'
```

To make it permanent, add it to your shell profile (`~/.bashrc`, `~/.zshrc`, etc.)

## Usage

### Simplify a File

Simplify code in a file (overwrites the file):

```bash
simplify file main.py
```

Save simplified code to a different file:

```bash
simplify file main.py --output main_simplified.py
```

Preview changes without modifying the file:

```bash
simplify file main.py --diff
```

### Simplify Inline Code

Simplify a code snippet directly:

```bash
simplify code "def foo(x): return x if x > 0 else 0 if x == 0 else -1"
```

### Get Help

```bash
simplify --help
simplify file --help
simplify code --help
```

### Version Information

```bash
simplify --version
```

## How It Works

The tool uses Claude Opus to analyze your code using a specialized system prompt that focuses on:

1. **Preserving Functionality**: All original features, outputs, and behaviors remain intact
2. **Applying Project Standards**: Uses appropriate patterns for your language
3. **Enhancing Clarity**: Reduces complexity, improves naming, consolidates logic
4. **Maintaining Balance**: Avoids over-simplification that reduces readability

### What Gets Simplified

- Nested ternary operators → switch/if-else chains
- Redundant code and abstractions
- Overly complex nesting
- Unclear variable and function names
- Unnecessary comments

### What Stays the Same

- All functionality and behavior
- Program outputs
- External interfaces and APIs
- Test coverage

## Examples

### Before

```python
def process(x):
    return x if x > 0 else 0 if x == 0 else -1 if x < -10 else x + 10
```

### After

```python
def process(x):
    if x > 0:
        return x
    elif x == 0:
        return 0
    elif x < -10:
        return -1
    else:
        return x + 10
```

## Development

### Local Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/simplify.git
cd simplify

# Install in development mode
pip install -e .
```

### Project Structure

```
simplify/
├── src/
│   └── simplify_cli/
│       └── __init__.py      # Main CLI implementation
├── pyproject.toml           # Package configuration
├── README.md
└── .gitignore
```

## How This Package Works

This package is installable via `uv tool install` because of the configuration in `pyproject.toml`:

```toml
[project.scripts]
simplify = "simplify_cli:main"
```

This entry point tells Python package installers to create a `simplify` executable that calls the `main()` function in the `simplify_cli` module. This is the same pattern used by many modern Python CLI tools.

## Inspired By

This tool is based on the [code-simplifier agent](https://github.com/anthropics/claude-plugins-official/blob/main/plugins/code-simplifier/agents/code-simplifier.md) from Anthropic's official Claude plugins repository.

## License

MIT License - feel free to use, modify, and distribute this tool.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Troubleshooting

### API Key Not Found

If you see "ANTHROPIC_API_KEY environment variable not set", make sure you've exported your API key:

```bash
export ANTHROPIC_API_KEY='your-api-key-here'
```

### Installation Issues

Make sure you have Python 3.11 or higher:

```bash
python --version
```

If you're having issues with `uv`, try using `pip` instead:

```bash
pip install git+https://github.com/yourusername/simplify.git
```

## Support

For issues and questions:
- Open an issue on GitHub
- Check the [Anthropic documentation](https://docs.anthropic.com/)

---

Built with Claude by Anthropic
