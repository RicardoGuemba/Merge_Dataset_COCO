"""Fix engine - apply corrections with backup."""

import json
from pathlib import Path
from typing import Any

from infra.zip_importer import load_coco_json


# Fix risk levels
RISK_SAFE = "safe"
RISK_MEDIUM = "medium"
RISK_HIGH = "high"


def _backup_json(path: Path) -> Path:
    """Create backup of JSON file. Returns backup path."""
    backup = path.with_suffix(path.suffix + ".backup")
    if path.exists():
        backup.write_bytes(path.read_bytes())
    return backup


def _load_and_backup(path: Path) -> tuple[dict | None, Path | None]:
    """Load JSON and create backup. Returns (data, backup_path)."""
    data = load_coco_json(path)
    if data is None:
        return None, None
    backup = _backup_json(path)
    return data, backup


def apply_safe_fixes(data: dict, split_path: Path) -> dict:
    """Apply safe fixes: reindex IDs, fix width/height from disk, clip bbox, fill area."""
    images = list(data.get("images", []))
    annotations = list(data.get("annotations", []))
    categories = list(data.get("categories", []))

    # Reindex IDs
    img_id_map: dict[int, int] = {}
    for i, img in enumerate(images):
        old_id = img.get("id")
        new_id = i + 1
        img_id_map[old_id] = new_id
        img["id"] = new_id

    cat_id_map: dict[int, int] = {}
    for i, cat in enumerate(categories):
        old_id = cat.get("id")
        new_id = i + 1
        cat_id_map[old_id] = new_id
        cat["id"] = new_id

    ann_id = 1
    for ann in annotations:
        ann["id"] = ann_id
        ann_id += 1
        if ann.get("image_id") is not None:
            ann["image_id"] = img_id_map.get(ann["image_id"], ann["image_id"])
        if ann.get("category_id") is not None:
            ann["category_id"] = cat_id_map.get(ann["category_id"], ann["category_id"])

    # Fix width/height from disk
    for img in images:
        fn = img.get("file_name")
        if fn:
            fp = split_path / fn
            if fp.is_file():
                try:
                    from PIL import Image
                    with Image.open(fp) as pil:
                        w, h = pil.size
                        if img.get("width") != w or img.get("height") != h:
                            img["width"] = w
                            img["height"] = h
                except Exception:
                    pass

    # Clip bbox and fill area
    img_by_id = {x["id"]: x for x in images}
    for ann in annotations:
        bbox = ann.get("bbox")
        if bbox and len(bbox) == 4:
            x, y, w, h = float(bbox[0]), float(bbox[1]), float(bbox[2]), float(bbox[3])
            img_id = ann.get("image_id")
            if img_id in img_by_id:
                iw = img_by_id[img_id].get("width")
                ih = img_by_id[img_id].get("height")
                if iw is not None and ih is not None:
                    x = max(0, min(x, iw))
                    y = max(0, min(y, ih))
                    w = max(0.1, min(w, iw - x))
                    h = max(0.1, min(h, ih - y))
                    ann["bbox"] = [x, y, w, h]
            if "area" not in ann or ann.get("area") is None:
                ann["area"] = float(bbox[2]) * float(bbox[3])

    return {"info": data.get("info", {}), "licenses": data.get("licenses", []), "images": images, "annotations": annotations, "categories": categories}


def apply_medium_fixes(data: dict) -> dict:
    """Remove invalid/orphan annotations."""
    images = list(data.get("images", []))
    annotations = list(data.get("annotations", []))
    categories = list(data.get("categories", []))

    img_ids = set(img["id"] for img in images)
    cat_ids = set(c["id"] for c in categories)

    def valid_bbox(ann: dict) -> bool:
        bbox = ann.get("bbox")
        if not bbox or len(bbox) != 4:
            return False
        w, h = float(bbox[2]), float(bbox[3])
        return w > 0 and h > 0

    kept = []
    for ann in annotations:
        if ann.get("image_id") not in img_ids:
            continue
        if ann.get("category_id") not in cat_ids:
            continue
        if not valid_bbox(ann):
            continue
        kept.append(ann)

    return {"info": data.get("info", {}), "licenses": data.get("licenses", []), "images": images, "annotations": kept, "categories": categories}


def apply_high_fixes(data: dict, split_path: Path) -> dict:
    """Remove missing images and their annotations."""
    images = list(data.get("images", []))
    annotations = list(data.get("annotations", []))
    categories = list(data.get("categories", []))

    kept_images = []
    for img in images:
        fn = img.get("file_name")
        if fn and (split_path / fn).is_file():
            kept_images.append(img)

    kept_ids = set(img["id"] for img in kept_images)
    kept_anns = [a for a in annotations if a.get("image_id") in kept_ids]

    return {"info": data.get("info", {}), "licenses": data.get("licenses", []), "images": kept_images, "annotations": kept_anns, "categories": categories}


def apply_fixes_to_split(
    split_path: Path,
    safe: bool = True,
    medium: bool = False,
    high: bool = False,
) -> tuple[bool, list[str]]:
    """Apply selected fixes to a split. Returns (success, messages)."""
    ann_path = split_path / "_annotations.coco.json"
    if not ann_path.exists():
        return False, ["Arquivo de anotações não encontrado"]

    data, backup = _load_and_backup(ann_path)
    if data is None:
        return False, ["Não foi possível carregar o JSON"]

    messages = []
    if backup:
        messages.append(f"Backup criado: {backup.name}")

    if safe:
        data = apply_safe_fixes(data, split_path)
        messages.append("Correções seguras aplicadas")
    if medium:
        data = apply_medium_fixes(data)
        messages.append("Correções de risco médio aplicadas")
    if high:
        data = apply_high_fixes(data, split_path)
        messages.append("Correções de risco alto aplicadas")

    with open(ann_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    return True, messages


def apply_fixes_to_dataset(
    root_path: Path,
    split_names: list[str],
    safe: bool = True,
    medium: bool = False,
    high: bool = False,
) -> tuple[bool, list[str]]:
    """Apply fixes to all splits of a dataset."""
    all_messages = []
    success = True
    for sn in split_names:
        split_path = root_path / sn
        if split_path.is_dir():
            ok, msgs = apply_fixes_to_split(split_path, safe, medium, high)
            success = success and ok
            all_messages.extend(msgs)
    return success, all_messages
