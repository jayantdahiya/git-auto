"""Configuration management for git-auto."""

import os
from pathlib import Path
from typing import Any, Optional

import yaml


class Config:
    """Handle user preferences and configuration."""

    DEFAULT_CONFIG = {
        "ollama": {
            "host": "http://localhost:11434",
            "model": "qwen2.5-coder:latest",
            "temperature": 0.3,
            "timeout": 30,
        },
        "git": {
            "default_base_branch": "main",
            "auto_push": True,
            "create_pr_by_default": False,
        },
        "behavior": {
            "require_confirmation": True,
            "dry_run_mode": False,
            "verbose": False,
        },
        "branch": {
            "prefix_style": "conventional",
            "max_length": 50,
            "separator": "-",
        },
        "commit": {
            "style": "conventional",
            "include_scope": True,
            "include_body": False,
        },
        "pr": {
            "default_draft": False,
            "auto_assign": True,
            "include_commit_details": True,
        },
    }

    CONFIG_FILENAME = ".gitautorc"

    def __init__(self, config_path: Optional[str] = None):
        """Initialize configuration.

        Args:
            config_path: Optional explicit path to config file
        """
        self.config_path = config_path or self._find_config()
        self.data = self._load_config()

    def _find_config(self) -> Optional[str]:
        """Search for config in standard locations."""
        search_paths = [
            # Project root
            Path.cwd() / self.CONFIG_FILENAME,
            Path.cwd() / ".gitautorc.yaml",
            Path.cwd() / ".gitautorc.yml",
            # Home directory
            Path.home() / self.CONFIG_FILENAME,
            Path.home() / ".gitautorc.yaml",
            # XDG config
            Path.home() / ".config" / "git-auto" / "config.yaml",
            Path.home() / ".config" / "git-auto" / "config.yml",
        ]

        for path in search_paths:
            if path.exists():
                return str(path)

        return None

    def _load_config(self) -> dict:
        """Load and merge configuration with defaults."""
        config = self.DEFAULT_CONFIG.copy()

        if self.config_path and Path(self.config_path).exists():
            try:
                with open(self.config_path, "r") as f:
                    user_config = yaml.safe_load(f) or {}
                    config = self._deep_merge(config, user_config)
            except Exception:
                # If config file is invalid, use defaults
                pass

        # Check environment variables
        if os.environ.get("OLLAMA_HOST"):
            config["ollama"]["host"] = os.environ["OLLAMA_HOST"]
        if os.environ.get("GIT_AUTO_MODEL"):
            config["ollama"]["model"] = os.environ["GIT_AUTO_MODEL"]

        return config

    def _deep_merge(self, base: dict, override: dict) -> dict:
        """Deep merge two dictionaries."""
        result = base.copy()
        for key, value in override.items():
            if (
                key in result
                and isinstance(result[key], dict)
                and isinstance(value, dict)
            ):
                result[key] = self._deep_merge(result[key], value)
            else:
                result[key] = value
        return result

    def get(self, key: str, default: Any = None) -> Any:
        """Get config value with dot notation support.

        Args:
            key: Dot-separated key (e.g., 'ollama.model')
            default: Default value if key not found

        Returns:
            Configuration value
        """
        keys = key.split(".")
        value = self.data

        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default

        return value

    def set(self, key: str, value: Any) -> None:
        """Set config value with dot notation support."""
        keys = key.split(".")
        data = self.data

        for k in keys[:-1]:
            if k not in data:
                data[k] = {}
            data = data[k]

        data[keys[-1]] = value

    def save(self, path: Optional[str] = None) -> None:
        """Save configuration to file."""
        save_path = path or self.config_path or (Path.cwd() / self.CONFIG_FILENAME)

        with open(save_path, "w") as f:
            yaml.dump(self.data, f, default_flow_style=False, sort_keys=False)

    def create_default_config(self, path: Optional[str] = None) -> str:
        """Create a default configuration file."""
        save_path = path or (Path.cwd() / self.CONFIG_FILENAME)

        with open(save_path, "w") as f:
            yaml.dump(self.DEFAULT_CONFIG, f, default_flow_style=False, sort_keys=False)

        return str(save_path)

    def to_dict(self) -> dict:
        """Return configuration as dictionary."""
        return self.data.copy()
