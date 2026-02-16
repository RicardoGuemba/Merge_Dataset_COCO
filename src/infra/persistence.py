"""Persistência de caminhos da última utilização."""

import json
from pathlib import Path


def _config_path() -> Path:
    candidates = [
        Path.home() / "Library" / "Application Support" / "coco-dataset-merger",  # macOS
        Path.home() / ".config" / "coco-dataset-merger",  # Linux
        Path.home() / ".coco-dataset-merger",
    ]
    for base in candidates:
        try:
            base.mkdir(parents=True, exist_ok=True)
            return base / "last_paths.json"
        except (OSError, PermissionError):
            continue
    return Path.home() / "last_paths.json"  # fallback: home


def load_last_paths() -> dict[str, str]:
    """Carrega os caminhos da última execução."""
    p = _config_path()
    if not p.exists():
        return {}
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return {}


def save_last_paths(paths: dict[str, str]) -> None:
    """Salva os caminhos para a próxima execução."""
    try:
        with open(_config_path(), "w", encoding="utf-8") as f:
            json.dump(paths, f, indent=2)
    except OSError:
        pass
