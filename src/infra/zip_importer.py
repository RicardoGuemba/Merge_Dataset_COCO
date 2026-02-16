"""Import and extract Roboflow COCO zips, discover splits and JSON paths."""

import json
import zipfile
from pathlib import Path

from infra.filesystem import ensure_dir, get_dataset_workdir
from domain.coco_model import ExtractedDataset, SplitInfo


ANNOTATIONS_FILE = "_annotations.coco.json"
KNOWN_SPLITS = ("train", "valid", "test")


def extract_zip(zip_path: Path, workdir_root: Path, label: str) -> ExtractedDataset:
    """Extract a Roboflow COCO zip and discover splits.

    Args:
        zip_path: Path to the .zip file.
        workdir_root: Base workdir (e.g. ~/Downloads/coco-dataset-merger/workdir).
        label: "A" or "B" for the dataset.

    Returns:
        ExtractedDataset with splits and paths populated.
    """
    dest = get_dataset_workdir(workdir_root, label)
    ensure_dir(dest)

    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(dest)

    return discover_splits(dest, label)


def discover_splits(root_path: Path, label: str = "") -> ExtractedDataset:
    """Discover train/valid/test splits by presence of _annotations.coco.json.

    Roboflow structure: dataset/train/, dataset/valid/, dataset/test/
    Each contains _annotations.coco.json and image files.
    """
    splits: list[SplitInfo] = []

    # Roboflow zips often have a single top-level folder (e.g. "dataset-name/")
    # or direct train/valid/test at root
    candidates: list[Path] = []
    for item in root_path.iterdir():
        if item.is_dir():
            candidates.append(item)

    # If there is a single subdir, use it as the dataset root
    if len(candidates) == 1 and not (root_path / "train").exists():
        root_path = candidates[0]

    for split_name in KNOWN_SPLITS:
        split_dir = root_path / split_name
        ann_path = split_dir / ANNOTATIONS_FILE
        if split_dir.is_dir() and ann_path.exists():
            images_count = 0
            annotations_count = 0
            categories_count = 0
            try:
                with open(ann_path, encoding="utf-8") as f:
                    data = json.load(f)
                images_count = len(data.get("images", []))
                annotations_count = len(data.get("annotations", []))
                categories_count = len(data.get("categories", []))
            except (json.JSONDecodeError, OSError):
                pass

            splits.append(
                SplitInfo(
                    name=split_name,
                    path=split_dir,
                    annotations_path=ann_path,
                    images_count=images_count,
                    annotations_count=annotations_count,
                    categories_count=categories_count,
                )
            )

    return ExtractedDataset(label=label, root_path=root_path, splits=splits)


def load_coco_json(path: Path) -> dict | None:
    """Load COCO JSON from file. Returns None on failure."""
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return None
