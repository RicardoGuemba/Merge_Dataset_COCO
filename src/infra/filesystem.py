"""Filesystem helpers for paths and directory creation."""

from pathlib import Path


def get_project_root() -> Path:
    """Return project root (Merge_Dataset_COCO)."""
    return Path(__file__).resolve().parent.parent.parent


def get_outputs_dir() -> Path:
    """Diretório para datasets mesclados (abaixo do projeto)."""
    return get_project_root() / "outputs"


def get_output_zip_dir() -> Path:
    """Diretório para arquivos ZIP (output_zip no mesmo nível que outputs)."""
    return get_project_root() / "output_zip"


def ensure_dir(path: Path) -> Path:
    """Create directory if it does not exist."""
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_workdir_root(base_dir: Path, app_name: str = "coco-dataset-merger") -> Path:
    """Return workdir root under base_dir."""
    return base_dir / app_name / "workdir"


def get_outputs_root(base_dir: Path, app_name: str = "coco-dataset-merger") -> Path:
    """Return outputs root under base_dir."""
    return base_dir / app_name / "outputs"




def get_dataset_workdir(workdir_root: Path, label: str) -> Path:
    """Return path for extracted dataset A or B."""
    name = f"dataset_{label}"
    return workdir_root / name


def get_downloads_path() -> Path:
    """Return platform Downloads directory (for use when not in Qt context)."""
    try:
        from PySide6.QtCore import QStandardPaths

        urls = QStandardPaths.standardLocations(QStandardPaths.StandardLocation.DownloadLocation)
        if urls:
            return Path(urls[0])
    except Exception:
        pass
    return Path.home() / "Downloads"
