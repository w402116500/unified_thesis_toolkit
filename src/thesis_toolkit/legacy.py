from __future__ import annotations

import subprocess
import sys
from pathlib import Path


ROOT_MARKERS = ("score_blocks.py", "rewrite_sections_iterative.py", "strategy_runner.py")
TOOLKIT_MARKERS = ("toolkit_config.json", "src/thesis_toolkit")


def toolkit_root(start: Path | None = None) -> Path:
    current = (start or Path(__file__).resolve()).resolve()
    if current.is_file():
        current = current.parent
    for candidate in (current, *current.parents):
        if all((candidate / marker).exists() for marker in TOOLKIT_MARKERS):
            return candidate
    return Path.cwd().resolve()


def project_root(start: Path | None = None) -> Path:
    current = (start or toolkit_root()).resolve()
    if current.is_file():
        current = current.parent
    for candidate in (current, *current.parents):
        if all((candidate / marker).exists() for marker in ROOT_MARKERS):
            return candidate
    return Path.cwd().resolve()


def run_legacy_script(script_name: str, args: list[str], root: Path | None = None) -> int:
    base = root or project_root()
    script_path = base / script_name
    if not script_path.exists():
        raise FileNotFoundError(f"Legacy script not found: {script_path}")
    completed = subprocess.run([sys.executable, str(script_path), *args], cwd=str(base))
    return completed.returncode
