"""Application paths for LU-HRMS."""
from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "LU-HRMS"


def app_data_dir() -> Path:
    """Return a per-user writable directory, independent of install location."""
    override = os.environ.get("LU_HRMS_HOME")
    if override:
        root = Path(override).expanduser()
    elif sys.platform == "win32":
        root = Path(os.environ.get("LOCALAPPDATA", Path.home())) / APP_NAME
    elif sys.platform == "darwin":
        root = Path.home() / "Library" / "Application Support" / APP_NAME
    else:
        root = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / APP_NAME
    root.mkdir(parents=True, exist_ok=True)
    (root / "photos").mkdir(parents=True, exist_ok=True)
    (root / "backups").mkdir(parents=True, exist_ok=True)
    return root


def resource_path(relative: str) -> Path:
    """Resolve bundled resources in source and PyInstaller one-file modes."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base / relative
