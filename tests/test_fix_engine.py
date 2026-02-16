"""Tests for fix_engine."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from domain.fix_engine import apply_safe_fixes, apply_medium_fixes, apply_high_fixes


def test_apply_safe_fixes_reindex(tmp_path):
    """Safe fixes reindex IDs."""
    (tmp_path / "img1.jpg").touch()
    data = {
        "images": [{"id": 99, "file_name": "img1.jpg", "width": 10, "height": 10}],
        "annotations": [{"id": 1, "image_id": 99, "category_id": 1, "bbox": [0, 0, 5, 5]}],
        "categories": [{"id": 1, "name": "dog"}],
    }
    result = apply_safe_fixes(data, tmp_path)
    assert result["images"][0]["id"] == 1
    assert result["annotations"][0]["image_id"] == 1
    assert result["annotations"][0].get("area") == 25


def test_apply_safe_fixes_fill_area():
    """Safe fixes fill missing area."""
    data = {
        "images": [{"id": 1, "file_name": "x.jpg", "width": 10, "height": 10}],
        "annotations": [{"id": 1, "image_id": 1, "category_id": 1, "bbox": [1, 1, 2, 3]}],
        "categories": [{"id": 1, "name": "dog"}],
    }
    result = apply_safe_fixes(data, Path("."))
    assert result["annotations"][0]["area"] == 6


def test_apply_medium_fixes_remove_orphans():
    """Medium fixes remove orphan annotations."""
    data = {
        "images": [{"id": 1, "file_name": "x.jpg"}],
        "annotations": [
            {"id": 1, "image_id": 1, "category_id": 1, "bbox": [0, 0, 5, 5]},
            {"id": 2, "image_id": 999, "category_id": 1, "bbox": [0, 0, 5, 5]},
        ],
        "categories": [{"id": 1, "name": "dog"}],
    }
    result = apply_medium_fixes(data)
    assert len(result["annotations"]) == 1
    assert result["annotations"][0]["image_id"] == 1


def test_apply_high_fixes_remove_missing_images(tmp_path):
    """High fixes remove images not on disk."""
    (tmp_path / "a.jpg").touch()
    data = {
        "images": [
            {"id": 1, "file_name": "a.jpg"},
            {"id": 2, "file_name": "missing.jpg"},
        ],
        "annotations": [
            {"id": 1, "image_id": 1, "category_id": 1, "bbox": [0, 0, 5, 5]},
            {"id": 2, "image_id": 2, "category_id": 1, "bbox": [0, 0, 5, 5]},
        ],
        "categories": [{"id": 1, "name": "dog"}],
    }
    result = apply_high_fixes(data, tmp_path)
    assert len(result["images"]) == 1
    assert len(result["annotations"]) == 1
