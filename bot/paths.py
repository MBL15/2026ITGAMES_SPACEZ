"""Project root and portable paths (no machine-specific directories)."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def venv_python() -> Path:
    if sys.platform == "win32":
        return PROJECT_ROOT / ".venv" / "Scripts" / "python.exe"
    return PROJECT_ROOT / ".venv" / "bin" / "python"


def python_cmd(*args: str) -> str:
    """Example command line relative to project root."""
    py = venv_python().relative_to(PROJECT_ROOT)
    return " ".join([str(py).replace("/", "\\" if sys.platform == "win32" else "/"), *args])
