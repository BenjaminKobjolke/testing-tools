"""Tests for the commands exposed to Tickets Watcher."""

import tomllib
from pathlib import Path


def test_declared_pytest_commands_have_a_per_test_timeout() -> None:
    project_root = Path(__file__).parents[2]
    with (project_root / "pyproject.toml").open("rb") as config_file:
        config = tomllib.load(config_file)

    assert config["tool"]["pytest"]["ini_options"]["timeout"] == 120
    assert any(
        dependency.startswith("pytest-timeout") for dependency in config["dependency-groups"]["dev"]
    )
