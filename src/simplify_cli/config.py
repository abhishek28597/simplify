"""Configuration management for simplify-cli."""

import json
from pathlib import Path
from typing import Optional

CONFIG_DIR = Path.home() / ".config" / "simplify-cli"
CONFIG_FILE = CONFIG_DIR / "config.json"


class Config:
    """Manages simplify-cli configuration."""

    def __init__(self):
        self.agent_type: Optional[str] = None
        self.shell_type: Optional[str] = None
        self.ide_path: Optional[str] = None

    @classmethod
    def load(cls) -> "Config":
        """Load configuration from file."""
        config = cls()
        if CONFIG_FILE.exists():
            try:
                data = json.loads(CONFIG_FILE.read_text())
                config.agent_type = data.get("agent_type")
                config.shell_type = data.get("shell_type")
                config.ide_path = data.get("ide_path")
            except Exception:
                pass
        return config

    def save(self) -> None:
        """Save configuration to file."""
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        data = {
            "agent_type": self.agent_type,
            "shell_type": self.shell_type,
            "ide_path": self.ide_path,
        }
        CONFIG_FILE.write_text(json.dumps(data, indent=2))

    def is_configured(self) -> bool:
        """Check if the tool is configured."""
        return self.agent_type is not None

    def clear(self) -> None:
        """Clear configuration."""
        if CONFIG_FILE.exists():
            CONFIG_FILE.unlink()
