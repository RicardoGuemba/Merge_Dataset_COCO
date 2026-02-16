"""COCO dataset DTOs and structures."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class SplitInfo:
    """Info about a dataset split (train/valid/test)."""

    name: str
    path: Path
    annotations_path: Path
    images_count: int = 0
    annotations_count: int = 0
    categories_count: int = 0


@dataclass
class ExtractedDataset:
    """Result of extracting a Roboflow COCO zip."""

    label: str  # "A" or "B"
    root_path: Path
    splits: list[SplitInfo] = field(default_factory=list)

    @property
    def split_names(self) -> list[str]:
        return [s.name for s in self.splits]


@dataclass
class CocoImage:
    """COCO image entry."""

    id: int
    file_name: str
    width: int
    height: int
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass
class CocoCategory:
    """COCO category entry."""

    id: int
    name: str
    supercategory: str = ""
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass
class CocoAnnotation:
    """COCO annotation entry."""

    id: int
    image_id: int
    category_id: int
    bbox: list[float]  # [x_min, y_min, width, height]
    area: float = 0.0
    segmentation: list[Any] | None = None
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass
class CocoDataset:
    """In-memory COCO dataset for a single split."""

    images: list[dict[str, Any]]
    annotations: list[dict[str, Any]]
    categories: list[dict[str, Any]]
    info: dict[str, Any] = field(default_factory=dict)
    licenses: list[dict[str, Any]] = field(default_factory=list)

    def to_coco_dict(self) -> dict[str, Any]:
        """Export as COCO JSON structure."""
        return {
            "info": self.info,
            "licenses": self.licenses,
            "images": self.images,
            "annotations": self.annotations,
            "categories": self.categories,
        }
