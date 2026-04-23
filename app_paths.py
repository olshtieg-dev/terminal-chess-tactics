import os
from pathlib import Path


def _xdg_path(env_name, default_suffix):
    base = os.environ.get(env_name)
    if base:
        return Path(base)
    return Path.home() / default_suffix


def config_dir():
    return _xdg_path("XDG_CONFIG_HOME", ".config") / "terminal-chess"


def state_dir():
    return _xdg_path("XDG_STATE_HOME", ".local/state") / "terminal-chess"


def config_path():
    return config_dir() / "config.json"


def user_stats_path():
    return state_dir() / "user_stats.json"
