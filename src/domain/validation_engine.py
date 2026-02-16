"""COCO validation engine - structure, IDs, references, bbox, disk presence."""

from pathlib import Path
from typing import Any

from enum import Enum


class Severity(str, Enum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


class ValidationIssue:
    """A single validation issue."""

    def __init__(
        self,
        severity: Severity,
        code: str,
        message: str,
        split: str = "",
        item_id: int | str | None = None,
        extra: dict[str, Any] | None = None,
    ):
        self.severity = severity
        self.code = code
        self.message = message
        self.split = split
        self.item_id = item_id
        self.extra = extra or {}

    def to_dict(self) -> dict[str, Any]:
        return {
            "severity": self.severity.value,
            "code": self.code,
            "message": self.message,
            "split": self.split,
            "item_id": self.item_id,
            **self.extra,
        }


def validate_coco_split(
    data: dict[str, Any],
    split_path: Path,
    split_name: str = "",
) -> list[ValidationIssue]:
    """Validate a COCO JSON structure and its references.

    Args:
        data: Parsed COCO JSON dict.
        split_path: Directory containing images (file_name is relative to this).
        split_name: Name of the split for reporting.

    Returns:
        List of ValidationIssue.
    """
    issues: list[ValidationIssue] = []

    # 1. Structure
    for key in ("images", "annotations", "categories"):
        if key not in data:
            issues.append(
                ValidationIssue(
                    Severity.ERROR,
                    "missing_key",
                    f"Chave '{key}' ausente no JSON COCO",
                    split_name,
                )
            )
            continue
        if not isinstance(data[key], list):
            issues.append(
                ValidationIssue(
                    Severity.ERROR,
                    "invalid_type",
                    f"'{key}' deve ser uma lista",
                    split_name,
                )
            )

    images = data.get("images", [])
    annotations = data.get("annotations", [])
    categories = data.get("categories", [])

    if not isinstance(images, list) or not isinstance(annotations, list) or not isinstance(categories, list):
        return issues

    # 2. Unique IDs
    image_ids = [img.get("id") for img in images if "id" in img]
    if len(image_ids) != len(set(image_ids)):
        dupes = [x for x in image_ids if image_ids.count(x) > 1]
        issues.append(
            ValidationIssue(
                Severity.ERROR,
                "duplicate_image_id",
                f"IDs de imagens duplicados: {list(set(dupes))}",
                split_name,
            )
        )

    ann_ids = [a.get("id") for a in annotations if "id" in a]
    if len(ann_ids) != len(set(ann_ids)):
        dupes = [x for x in ann_ids if ann_ids.count(x) > 1]
        issues.append(
            ValidationIssue(
                Severity.ERROR,
                "duplicate_annotation_id",
                f"IDs de anotações duplicados: {list(set(dupes))}",
                split_name,
            )
        )

    cat_ids = [c.get("id") for c in categories if "id" in c]
    if len(cat_ids) != len(set(cat_ids)):
        dupes = [x for x in cat_ids if cat_ids.count(x) > 1]
        issues.append(
            ValidationIssue(
                Severity.ERROR,
                "duplicate_category_id",
                f"IDs de categorias duplicados: {list(set(dupes))}",
                split_name,
            )
        )

    image_id_set = set(img.get("id") for img in images if "id" in img)
    category_id_set = set(c.get("id") for c in categories if "id" in c)
    img_by_id: dict[int, dict] = {img["id"]: img for img in images if "id" in img}

    # 3. Referential integrity
    for ann in annotations:
        img_id = ann.get("image_id")
        cat_id = ann.get("category_id")
        if img_id is not None and img_id not in image_id_set:
            issues.append(
                ValidationIssue(
                    Severity.ERROR,
                    "orphan_annotation",
                    f"annotation.image_id={img_id} não existe em images",
                    split_name,
                    item_id=ann.get("id"),
                )
            )
        if cat_id is not None and cat_id not in category_id_set:
            issues.append(
                ValidationIssue(
                    Severity.ERROR,
                    "orphan_category_ref",
                    f"annotation.category_id={cat_id} não existe em categories",
                    split_name,
                    item_id=ann.get("id"),
                )
            )

    # 4. Image exists on disk
    for img in images:
        fn = img.get("file_name")
        if not fn:
            issues.append(
                ValidationIssue(
                    Severity.ERROR,
                    "missing_file_name",
                    "Imagem sem file_name",
                    split_name,
                    item_id=img.get("id"),
                )
            )
            continue
        full_path = (split_path / fn).resolve()
        if not full_path.is_file():
            issues.append(
                ValidationIssue(
                    Severity.ERROR,
                    "image_not_found",
                    f"Arquivo não encontrado: {fn}",
                    split_name,
                    item_id=img.get("id"),
                    extra={"file_name": fn},
                )
            )

    # 5. Valid bbox
    for ann in annotations:
        bbox = ann.get("bbox")
        if bbox is None:
            issues.append(
                ValidationIssue(
                    Severity.ERROR,
                    "missing_bbox",
                    "Anotação sem bbox",
                    split_name,
                    item_id=ann.get("id"),
                )
            )
            continue
        if not isinstance(bbox, (list, tuple)) or len(bbox) != 4:
            issues.append(
                ValidationIssue(
                    Severity.ERROR,
                    "invalid_bbox_format",
                    f"bbox deve ter 4 valores [x,y,w,h], obteve: {bbox}",
                    split_name,
                    item_id=ann.get("id"),
                )
            )
            continue

        try:
            x, y, w, h = float(bbox[0]), float(bbox[1]), float(bbox[2]), float(bbox[3])
        except (TypeError, ValueError):
            issues.append(
                ValidationIssue(
                    Severity.ERROR,
                    "invalid_bbox_values",
                    f"bbox com valores não numéricos: {bbox}",
                    split_name,
                    item_id=ann.get("id"),
                )
            )
            continue

        if w <= 0 or h <= 0:
            issues.append(
                ValidationIssue(
                    Severity.ERROR,
                    "invalid_bbox_size",
                    f"bbox com w ou h <= 0: [{x},{y},{w},{h}]",
                    split_name,
                    item_id=ann.get("id"),
                )
            )
        if x < 0 or y < 0:
            issues.append(
                ValidationIssue(
                    Severity.WARNING,
                    "bbox_negative_xy",
                    f"bbox com x ou y negativo: [{x},{y},{w},{h}]",
                    split_name,
                    item_id=ann.get("id"),
                )
            )

        # Check bounds against image dimensions
        img_id = ann.get("image_id")
        if img_id is not None and img_id in img_by_id:
            iw = img_by_id[img_id].get("width")
            ih = img_by_id[img_id].get("height")
            if iw is not None and ih is not None:
                if x + w > iw + 1e-6 or y + h > ih + 1e-6:  # small tolerance
                    issues.append(
                        ValidationIssue(
                            Severity.WARNING,
                            "bbox_out_of_bounds",
                            f"bbox [{x},{y},{w},{h}] fora da imagem ({iw}x{ih})",
                            split_name,
                            item_id=ann.get("id"),
                        )
                    )

    # 6. area present (info)
    for ann in annotations:
        if "area" not in ann or ann.get("area") is None:
            issues.append(
                ValidationIssue(
                    Severity.INFO,
                    "missing_area",
                    "Anotação sem área (sugerir preencher com w*h)",
                    split_name,
                    item_id=ann.get("id"),
                )
            )
            break  # One info per split to avoid spam

    return issues


def validate_extracted_dataset(
    root_path: Path,
    split_infos: list[Any],
    load_json_fn,
) -> list[ValidationIssue]:
    """Validate all splits of an extracted dataset.

    Args:
        root_path: Root of extracted dataset.
        split_infos: List of SplitInfo with annotations_path.
        load_json_fn: Callable(path) -> dict | None to load JSON.

    Returns:
        All issues from all splits.
    """
    all_issues: list[ValidationIssue] = []
    for sinfo in split_infos:
        data = load_json_fn(sinfo.annotations_path)
        if data is None:
            all_issues.append(
                ValidationIssue(
                    Severity.ERROR,
                    "json_load_failed",
                    f"Não foi possível carregar {sinfo.annotations_path}",
                    sinfo.name,
                )
            )
            continue
        split_path = sinfo.path
        all_issues.extend(
            validate_coco_split(data, split_path, sinfo.name)
        )
    return all_issues


def has_blocking_errors(issues: list[ValidationIssue]) -> bool:
    """True if any issue has severity ERROR."""
    return any(i.severity == Severity.ERROR for i in issues)
