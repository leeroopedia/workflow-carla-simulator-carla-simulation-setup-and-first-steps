"""Tests for configuration loading."""

import os
import tempfile
from pathlib import Path

import pytest
import yaml

from src.utils.config import load_config


def test_load_config_valid():
    """load_config returns a dict for a valid YAML file."""
    data = {"server": {"host": "localhost", "port": 2000}}
    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        yaml.dump(data, f)
        tmp_path = f.name

    try:
        result = load_config(tmp_path)
        assert result == data
        assert result["server"]["host"] == "localhost"
    finally:
        os.unlink(tmp_path)


def test_load_config_missing_file():
    """load_config raises FileNotFoundError for a non-existent file."""
    with pytest.raises(FileNotFoundError):
        load_config("/nonexistent/path/config.yaml")


def test_load_default_config():
    """The default config file parses without error and has expected sections."""
    config_path = Path(__file__).resolve().parent.parent / "config" / "default.yaml"
    if not config_path.exists():
        pytest.skip("default.yaml not found")

    cfg = load_config(str(config_path))
    assert "server" in cfg
    assert "world" in cfg
    assert "vehicle" in cfg
    assert "sensors" in cfg
    assert "autopilot" in cfg
    assert "simulation" in cfg
