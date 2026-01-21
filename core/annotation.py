"""Annotation data models for PDF editor."""

from dataclasses import dataclass, field, asdict
from typing import Optional
from enum import Enum
import uuid


class AnnotationType(Enum):
    TEXT = "text"
    SIGNATURE = "signature"


@dataclass
class Annotation:
    """Base annotation data model."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    page_number: int = 0
    x: float = 0.0
    y: float = 0.0
    width: float = 0.0
    height: float = 0.0
    annotation_type: AnnotationType = AnnotationType.TEXT

    def to_dict(self) -> dict:
        """Convert annotation to dictionary for serialization."""
        data = asdict(self)
        data['annotation_type'] = self.annotation_type.value
        return data

    @classmethod
    def from_dict(cls, data: dict) -> 'Annotation':
        """Create annotation from dictionary."""
        data = data.copy()
        data['annotation_type'] = AnnotationType(data['annotation_type'])
        return cls(**data)


@dataclass
class TextAnnotation(Annotation):
    """Text annotation with content and styling."""
    text: str = ""
    font_size: int = 12
    font_family: str = "Helvetica"
    color: str = "#000000"

    def __post_init__(self):
        self.annotation_type = AnnotationType.TEXT

    def to_dict(self) -> dict:
        data = super().to_dict()
        data['text'] = self.text
        data['font_size'] = self.font_size
        data['font_family'] = self.font_family
        data['color'] = self.color
        return data

    @classmethod
    def from_dict(cls, data: dict) -> 'TextAnnotation':
        data = data.copy()
        data['annotation_type'] = AnnotationType(data['annotation_type'])
        return cls(**data)


@dataclass
class SignatureAnnotation(Annotation):
    """Signature annotation with image reference."""
    image_path: str = ""
    signature_name: str = ""

    def __post_init__(self):
        self.annotation_type = AnnotationType.SIGNATURE

    def to_dict(self) -> dict:
        data = super().to_dict()
        data['image_path'] = self.image_path
        data['signature_name'] = self.signature_name
        return data

    @classmethod
    def from_dict(cls, data: dict) -> 'SignatureAnnotation':
        data = data.copy()
        data['annotation_type'] = AnnotationType(data['annotation_type'])
        return cls(**data)


class AnnotationManager:
    """Manages all annotations for a document."""

    def __init__(self):
        self.annotations: dict[str, Annotation] = {}

    def add(self, annotation: Annotation) -> str:
        """Add an annotation and return its ID."""
        self.annotations[annotation.id] = annotation
        return annotation.id

    def remove(self, annotation_id: str) -> Optional[Annotation]:
        """Remove and return an annotation by ID."""
        return self.annotations.pop(annotation_id, None)

    def get(self, annotation_id: str) -> Optional[Annotation]:
        """Get an annotation by ID."""
        return self.annotations.get(annotation_id)

    def get_for_page(self, page_number: int) -> list[Annotation]:
        """Get all annotations for a specific page."""
        return [a for a in self.annotations.values() if a.page_number == page_number]

    def update_position(self, annotation_id: str, x: float, y: float):
        """Update the position of an annotation."""
        if annotation_id in self.annotations:
            self.annotations[annotation_id].x = x
            self.annotations[annotation_id].y = y

    def update_size(self, annotation_id: str, width: float, height: float):
        """Update the size of an annotation."""
        if annotation_id in self.annotations:
            self.annotations[annotation_id].width = width
            self.annotations[annotation_id].height = height

    def clear(self):
        """Clear all annotations."""
        self.annotations.clear()
