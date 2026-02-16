"""Pytest configuration and fixtures."""

import json
import zipfile
from pathlib import Path

import pytest


@pytest.fixture
def src_path():
    """Path to src directory."""
    return Path(__file__).resolve().parent.parent / "src"


@pytest.fixture
def fixtures_dir():
    """Path to fixtures directory."""
    return Path(__file__).resolve().parent / "fixtures"


@pytest.fixture
def minimal_coco_json():
    """Minimal valid COCO JSON structure."""
    return {
        "info": {},
        "licenses": [],
        "images": [
            {"id": 1, "file_name": "img1.jpg", "width": 100, "height": 100},
        ],
        "annotations": [
            {"id": 1, "image_id": 1, "category_id": 1, "bbox": [10, 10, 20, 20], "area": 400},
        ],
        "categories": [{"id": 1, "name": "dog"}],
    }


@pytest.fixture
def invalid_coco_json():
    """COCO JSON with validation issues."""
    return {
        "images": [{"id": 1, "file_name": "x.jpg", "width": 100, "height": 100}],
        "annotations": [{"id": 1, "image_id": 1, "category_id": 99, "bbox": [0, 0, 10, 10]}],
        "categories": [{"id": 1, "name": "a"}],
    }


@pytest.fixture
def roboflow_zip_a(tmp_path, minimal_coco_json):
    """Create a minimal Roboflow-style zip (dataset A)."""
    root = tmp_path / "ds_a"
    (root / "train").mkdir(parents=True)
    (root / "train" / "img1.jpg").touch()
    with open(root / "train" / "_annotations.coco.json", "w") as f:
        json.dump(minimal_coco_json, f)

    zip_path = tmp_path / "dataset_a.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in root.rglob("*"):
            if f.is_file():
                zf.write(f, f.relative_to(root.parent))
    return zip_path


@pytest.fixture
def extracted_dataset_a(tmp_path, minimal_coco_json):
    """Extracted dataset A structure (no zip)."""
    root = tmp_path / "dataset_A" / "ds"
    (root / "train").mkdir(parents=True)
    (root / "train" / "a1.jpg").touch()
    coco = {**minimal_coco_json, "images": [{"id": 1, "file_name": "a1.jpg", "width": 10, "height": 10}], "annotations": [{"id": 1, "image_id": 1, "category_id": 1, "bbox": [0, 0, 5, 5], "area": 25}], "categories": [{"id": 1, "name": "dog"}]}
    with open(root / "train" / "_annotations.coco.json", "w") as f:
        json.dump(coco, f)
    return root.parent, "A"


@pytest.fixture
def extracted_dataset_b(tmp_path, minimal_coco_json):
    """Extracted dataset B structure."""
    root = tmp_path / "dataset_B" / "ds"
    (root / "train").mkdir(parents=True)
    (root / "train" / "b1.jpg").touch()
    coco = {**minimal_coco_json, "images": [{"id": 1, "file_name": "b1.jpg", "width": 10, "height": 10}], "annotations": [{"id": 1, "image_id": 1, "category_id": 1, "bbox": [1, 1, 3, 3], "area": 9}], "categories": [{"id": 1, "name": "dog"}]}
    with open(root / "train" / "_annotations.coco.json", "w") as f:
        json.dump(coco, f)
    return root.parent, "B"
