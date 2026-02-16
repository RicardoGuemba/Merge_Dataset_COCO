"""Tests for validation_engine."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from domain.validation_engine import (
    Severity,
    ValidationIssue,
    validate_coco_split,
    has_blocking_errors,
)


def test_validate_coco_split_missing_key():
    """Missing images key produces ERROR."""
    data = {"annotations": [], "categories": []}
    issues = validate_coco_split(data, Path("."), "train")
    assert any(i.code == "missing_key" and "images" in i.message for i in issues)
    assert has_blocking_errors(issues)


def test_validate_coco_split_orphan_category_ref(invalid_coco_json, tmp_path):
    """category_id not in categories produces ERROR."""
    (tmp_path / "x.jpg").touch()
    issues = validate_coco_split(invalid_coco_json, tmp_path, "train")
    assert any(i.code == "orphan_category_ref" for i in issues)
    assert has_blocking_errors(issues)


def test_validate_coco_split_valid(minimal_coco_json, tmp_path):
    """Valid COCO produces no errors."""
    (tmp_path / "img1.jpg").touch()
    issues = validate_coco_split(minimal_coco_json, tmp_path, "train")
    assert not has_blocking_errors(issues)
    assert all(i.severity != Severity.ERROR for i in issues)


def test_validate_coco_split_missing_area(minimal_coco_json, tmp_path):
    """Missing area produces INFO."""
    minimal_coco_json["annotations"][0].pop("area", None)
    (tmp_path / "img1.jpg").touch()
    issues = validate_coco_split(minimal_coco_json, tmp_path, "train")
    assert any(i.code == "missing_area" and i.severity == Severity.INFO for i in issues)
