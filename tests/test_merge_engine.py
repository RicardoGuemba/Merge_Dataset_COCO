"""Tests for merge_engine."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from domain.merge_engine import (
    build_category_mapping,
    merge_datasets,
    CATEGORY_STRATEGY_UNITE,
    CATEGORY_STRATEGY_SEPARATE,
)
from infra.zip_importer import discover_splits


def test_build_category_mapping_unite():
    """Unite by name merges same categories."""
    cats_a = [{"id": 1, "name": "dog"}, {"id": 2, "name": "cat"}]
    cats_b = [{"id": 1, "name": "Dog"}, {"id": 2, "name": "bird"}]
    map_a, map_b, merged = build_category_mapping(cats_a, cats_b, CATEGORY_STRATEGY_UNITE)
    assert map_a[1] == map_b[1]  # dog/Dog -> same id
    assert len(merged) == 3  # dog, cat, bird


def test_build_category_mapping_separate():
    """Keep separate prefixes categories."""
    cats_a = [{"id": 1, "name": "dog"}]
    cats_b = [{"id": 1, "name": "dog"}]
    map_a, map_b, merged = build_category_mapping(cats_a, cats_b, CATEGORY_STRATEGY_SEPARATE)
    assert map_a[1] != map_b[1]
    assert len(merged) == 2
    assert "A:dog" in [c["name"] for c in merged]
    assert "B:dog" in [c["name"] for c in merged]


def test_merge_datasets(tmp_path):
    """Merge two extracted datasets."""
    from infra.filesystem import ensure_dir

    ds_a = tmp_path / "dataset_A" / "ds"
    ds_b = tmp_path / "dataset_B" / "ds"
    ensure_dir(ds_a / "train")
    ensure_dir(ds_b / "train")

    (ds_a / "train" / "a1.jpg").touch()
    with open(ds_a / "train" / "_annotations.coco.json", "w") as f:
        json.dump({
            "images": [{"id": 1, "file_name": "a1.jpg", "width": 10, "height": 10}],
            "annotations": [{"id": 1, "image_id": 1, "category_id": 1, "bbox": [0, 0, 5, 5], "area": 25}],
            "categories": [{"id": 1, "name": "dog"}],
        }, f)

    (ds_b / "train" / "b1.jpg").touch()
    with open(ds_b / "train" / "_annotations.coco.json", "w") as f:
        json.dump({
            "images": [{"id": 1, "file_name": "b1.jpg", "width": 10, "height": 10}],
            "annotations": [{"id": 1, "image_id": 1, "category_id": 1, "bbox": [1, 1, 3, 3], "area": 9}],
            "categories": [{"id": 1, "name": "dog"}],
        }, f)

    ext_a = discover_splits(tmp_path / "dataset_A", "A")
    ext_b = discover_splits(tmp_path / "dataset_B", "B")
    out = tmp_path / "merged"

    merged_path, issues = merge_datasets(ext_a, ext_b, out)

    assert merged_path == out
    assert (out / "train" / "_annotations.coco.json").exists()
    with open(out / "train" / "_annotations.coco.json") as f:
        data = json.load(f)
    assert len(data["images"]) == 2
    assert len(data["annotations"]) == 2
    assert len(data["categories"]) == 1
    assert (out / "train" / "A_a1.jpg").exists()
    assert (out / "train" / "B_b1.jpg").exists()
