"""Merge engine for combining two COCO datasets."""

import shutil
import uuid
from pathlib import Path
from typing import Any, Callable

from domain.coco_model import CocoDataset
from domain.validation_engine import Severity, ValidationIssue, validate_coco_split
from infra.zip_importer import load_coco_json


# Strategy constants
CATEGORY_STRATEGY_UNITE = "unite_by_name"
CATEGORY_STRATEGY_SEPARATE = "keep_separate"
CATEGORY_STRATEGY_MANUAL = "manual_mapping"

NAME_STRATEGY_PREFIX = "prefix"
NAME_STRATEGY_UUID = "uuid"


def _normalize_cat_name(s: str) -> str:
    return s.strip().lower()


def build_category_mapping(
    cats_a: list[dict],
    cats_b: list[dict],
    strategy: str,
    manual_map: dict[str, str] | None = None,
    category_start: int = 1,
) -> tuple[dict[int, int], dict[int, int], list[dict]]:
    """Build mapping from old category_id to new, and produce merged categories list.

    Args:
        cats_a: categories from dataset A
        cats_b: categories from dataset B
        strategy: CATEGORY_STRATEGY_* 
        manual_map: for manual, dict mapping "B:name" -> "A:name" or new name
        category_start: 0 or 1 for 0-index vs 1-index

    Returns:
        (map_a: old_id -> new_id for A, map_b for B, merged_categories)
    """
    map_a: dict[int, int] = {}
    map_b: dict[int, int] = {}
    merged: list[dict] = []
    next_id = category_start

    if strategy == CATEGORY_STRATEGY_UNITE:
        name_to_new_id: dict[str, int] = {}
        for c in cats_a:
            n = _normalize_cat_name(c.get("name", ""))
            if n not in name_to_new_id:
                name_to_new_id[n] = next_id
                merged.append({**c, "id": next_id, "name": c.get("name", "")})
                next_id += 1
            map_a[c["id"]] = name_to_new_id[n]
        for c in cats_b:
            n = _normalize_cat_name(c.get("name", ""))
            if n not in name_to_new_id:
                name_to_new_id[n] = next_id
                merged.append({**c, "id": next_id, "name": c.get("name", "")})
                next_id += 1
            map_b[c["id"]] = name_to_new_id[n]

    elif strategy == CATEGORY_STRATEGY_SEPARATE:
        for c in cats_a:
            merged.append({
                **c,
                "id": next_id,
                "name": f"A:{c.get('name', '')}",
            })
            map_a[c["id"]] = next_id
            next_id += 1
        for c in cats_b:
            merged.append({
                **c,
                "id": next_id,
                "name": f"B:{c.get('name', '')}",
            })
            map_b[c["id"]] = next_id
            next_id += 1

    elif strategy == CATEGORY_STRATEGY_MANUAL and manual_map:
        # manual_map: "B:oldname" -> "merged_name"; we build equivalence
        name_to_new_id = {}
        for c in cats_a:
            n = c.get("name", "")
            key = f"A:{n}"
            if n not in name_to_new_id:
                name_to_new_id[n] = next_id
                merged.append({**c, "id": next_id, "name": n})
                next_id += 1
            map_a[c["id"]] = name_to_new_id[n]
        for c in cats_b:
            bname = c.get("name", "")
            target = manual_map.get(f"B:{bname}", f"B:{bname}")
            if target in name_to_new_id:
                map_b[c["id"]] = name_to_new_id[target]
            else:
                name_to_new_id[target] = next_id
                merged.append({**c, "id": next_id, "name": target})
                map_b[c["id"]] = next_id
                next_id += 1
    else:
        # fallback: separate
        return build_category_mapping(
            cats_a, cats_b, CATEGORY_STRATEGY_SEPARATE, None, category_start
        )

    return map_a, map_b, merged


def merge_split(
    split_name: str,
    data_a: dict,
    data_b: dict,
    root_a: Path,
    root_b: Path,
    out_path: Path,
    cat_map_a: dict[int, int],
    cat_map_b: dict[int, int],
    merged_categories: list[dict],
    ann_id_start: int,
    name_strategy: str,
    prefix_a: str = "A",
    prefix_b: str = "B",
) -> tuple[dict, int]:
    """Merge one split (train/valid/test) from A and B into output dir.

    Returns:
        (coco_dict, next_ann_id for global uniqueness)
    """
    images_out: list[dict] = []
    annotations_out: list[dict] = []
    img_id_next = 1
    ann_id_next = ann_id_start

    def copy_and_record(
        img: dict,
        root: Path,
        prefix: str,
        cat_map: dict[int, int],
        anns: list[dict],
    ) -> None:
        nonlocal img_id_next, ann_id_next
        old_id = img["id"]
        fn = img.get("file_name", "")
        src = root / fn
        if name_strategy == NAME_STRATEGY_UUID:
            ext = Path(fn).suffix or ".jpg"
            new_fn = f"{uuid.uuid4().hex[:8]}{ext}"
        else:
            base = Path(fn).name
            new_fn = f"{prefix}_{base}"
        dst = out_path / new_fn
        if src.is_file():
            shutil.copy2(src, dst)
        new_img = {
            **img,
            "id": img_id_next,
            "file_name": new_fn,
        }
        images_out.append(new_img)

        # Remap annotations
        for ann in anns:
            if ann.get("image_id") == old_id:
                new_ann = dict(ann)
                new_ann["id"] = ann_id_next
                new_ann["image_id"] = img_id_next
                new_ann["category_id"] = cat_map.get(ann["category_id"], ann["category_id"])
                if "area" not in new_ann or new_ann["area"] is None:
                    b = new_ann.get("bbox", [0, 0, 0, 0])
                    if len(b) == 4:
                        new_ann["area"] = float(b[2]) * float(b[3])
                annotations_out.append(new_ann)
                ann_id_next += 1

        img_id_next += 1

    imgs_a = {x["id"]: x for x in data_a.get("images", [])}
    imgs_b = {x["id"]: x for x in data_b.get("images", [])}
    anns_a = [a for a in data_a.get("annotations", [])]
    anns_b = [a for a in data_b.get("annotations", [])]

    split_a = root_a / split_name
    split_b = root_b / split_name

    for img in data_a.get("images", []):
        copy_and_record(img, split_a, prefix_a, cat_map_a, anns_a)
    for img in data_b.get("images", []):
        copy_and_record(img, split_b, prefix_b, cat_map_b, anns_b)

    coco = {
        "info": data_a.get("info", {}) or data_b.get("info", {}),
        "licenses": data_a.get("licenses", []) or data_b.get("licenses", []),
        "images": images_out,
        "annotations": annotations_out,
        "categories": merged_categories,
    }
    return coco, ann_id_next


def merge_datasets(
    extracted_a: Any,
    extracted_b: Any,
    output_root: Path,
    category_strategy: str = CATEGORY_STRATEGY_UNITE,
    category_start: int = 1,
    name_strategy: str = NAME_STRATEGY_PREFIX,
    manual_category_map: dict[str, str] | None = None,
) -> tuple[Path, list[ValidationIssue]]:
    """Merge two ExtractedDatasets into output_root.

    Creates train/valid/test with _annotations.coco.json and images.

    Returns:
        (output_root, validation_issues from merged result)
    """
    output_root.mkdir(parents=True, exist_ok=True)
    root_a = extracted_a.root_path
    root_b = extracted_b.root_path

    splits_a = {s.name: s for s in extracted_a.splits}
    splits_b = {s.name: s for s in extracted_b.splits}
    all_splits = sorted(set(splits_a.keys()) | set(splits_b.keys()))

    # Build category mapping from first common split
    cats_a = []
    cats_b = []
    for sn in all_splits:
        if sn in splits_a and sn in splits_b:
            da = load_coco_json(splits_a[sn].annotations_path)
            db = load_coco_json(splits_b[sn].annotations_path)
            if da:
                cats_a = da.get("categories", [])
            if db:
                cats_b = db.get("categories", [])
            break
    if not cats_a and all_splits and all_splits[0] in splits_a:
        da = load_coco_json(splits_a[all_splits[0]].annotations_path)
        if da:
            cats_a = da.get("categories", [])
    if not cats_b and all_splits and all_splits[0] in splits_b:
        db = load_coco_json(splits_b[all_splits[0]].annotations_path)
        if db:
            cats_b = db.get("categories", [])

    cat_map_a, cat_map_b, merged_cats = build_category_mapping(
        cats_a, cats_b, category_strategy, manual_category_map, category_start
    )

    ann_id_next = 1

    for split_name in all_splits:
        split_out = output_root / split_name
        split_out.mkdir(parents=True, exist_ok=True)

        data_a = load_coco_json(splits_a[split_name].annotations_path) if split_name in splits_a else {}
        data_b = load_coco_json(splits_b[split_name].annotations_path) if split_name in splits_b else {}

        if not data_a:
            data_a = {"images": [], "annotations": [], "categories": []}
        if not data_b:
            data_b = {"images": [], "annotations": [], "categories": []}

        coco, ann_id_next = merge_split(
            split_name,
            data_a,
            data_b,
            root_a,
            root_b,
            split_out,
            cat_map_a,
            cat_map_b,
            merged_cats,
            ann_id_next,
            name_strategy,
            "A",
            "B",
        )

        ann_path = split_out / "_annotations.coco.json"
        import json
        with open(ann_path, "w", encoding="utf-8") as f:
            json.dump(coco, f, indent=2, ensure_ascii=False)

    # Validate merged output
    issues: list[ValidationIssue] = []
    for split_name in all_splits:
        split_out = output_root / split_name
        ann_path = split_out / "_annotations.coco.json"
        data = load_coco_json(ann_path)
        if data:
            issues.extend(validate_coco_split(data, split_out, split_name))

    return output_root, issues
