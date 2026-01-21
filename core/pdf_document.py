"""PDF document wrapper for opening, rendering, and saving PDFs."""

import fitz  # PyMuPDF
from typing import Optional
import os

from PyQt5.QtGui import QImage, QPixmap

from .annotation import AnnotationManager, TextAnnotation, SignatureAnnotation


class PDFDocument:
    """Wrapper for PDF document operations using PyMuPDF."""

    def __init__(self):
        self.doc: Optional[fitz.Document] = None
        self.file_path: Optional[str] = None
        self.page_count: int = 0
        self.current_page: int = 0
        self.zoom: float = 1.0
        self.annotation_manager = AnnotationManager()

    def open(self, file_path: str) -> bool:
        """Open a PDF file."""
        try:
            self.close()
            self.doc = fitz.open(file_path)
            self.file_path = file_path
            self.page_count = len(self.doc)
            self.current_page = 0
            return True
        except Exception as e:
            print(f"Error opening PDF: {e}")
            return False

    def close(self):
        """Close the current document."""
        if self.doc:
            self.doc.close()
            self.doc = None
        self.file_path = None
        self.page_count = 0
        self.current_page = 0
        self.annotation_manager.clear()

    def is_open(self) -> bool:
        """Check if a document is open."""
        return self.doc is not None

    def get_page_size(self, page_number: Optional[int] = None) -> tuple[float, float]:
        """Get the size of a page in points."""
        if not self.doc:
            return (0, 0)
        page_num = page_number if page_number is not None else self.current_page
        page = self.doc[page_num]
        rect = page.rect
        return (rect.width, rect.height)

    def render_page(self, page_number: Optional[int] = None, zoom: Optional[float] = None) -> Optional[QPixmap]:
        """Render a page to QPixmap."""
        if not self.doc:
            return None

        page_num = page_number if page_number is not None else self.current_page
        zoom_level = zoom if zoom is not None else self.zoom

        if page_num < 0 or page_num >= self.page_count:
            return None

        page = self.doc[page_num]
        mat = fitz.Matrix(zoom_level, zoom_level)
        pix = page.get_pixmap(matrix=mat, alpha=False)

        # Convert to QImage then QPixmap
        img = QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format_RGB888)
        return QPixmap.fromImage(img)

    def go_to_page(self, page_number: int) -> bool:
        """Navigate to a specific page."""
        if not self.doc or page_number < 0 or page_number >= self.page_count:
            return False
        self.current_page = page_number
        return True

    def next_page(self) -> bool:
        """Go to the next page."""
        return self.go_to_page(self.current_page + 1)

    def previous_page(self) -> bool:
        """Go to the previous page."""
        return self.go_to_page(self.current_page - 1)

    def set_zoom(self, zoom: float):
        """Set the zoom level."""
        self.zoom = max(0.1, min(5.0, zoom))

    def save_pdf(self, output_path: str) -> bool:
        """Save PDF with annotations merged."""
        if not self.doc:
            return False

        try:
            # Create a copy of the document
            output_doc = fitz.open()
            output_doc.insert_pdf(self.doc)

            # Apply all annotations
            for annotation in self.annotation_manager.annotations.values():
                page = output_doc[annotation.page_number]

                if isinstance(annotation, TextAnnotation):
                    self._apply_text_annotation(page, annotation)
                elif isinstance(annotation, SignatureAnnotation):
                    self._apply_signature_annotation(page, annotation)

            output_doc.save(output_path)
            output_doc.close()
            return True
        except Exception as e:
            print(f"Error saving PDF: {e}")
            return False

    def _apply_text_annotation(self, page: fitz.Page, annotation: TextAnnotation):
        """Apply a text annotation to a page."""
        # Convert color from hex to RGB tuple (0-1 range)
        color_hex = annotation.color.lstrip('#')
        r = int(color_hex[0:2], 16) / 255.0
        g = int(color_hex[2:4], 16) / 255.0
        b = int(color_hex[4:6], 16) / 255.0

        # Insert text at position
        page.insert_text(
            point=(annotation.x, annotation.y + annotation.font_size),
            text=annotation.text,
            fontsize=annotation.font_size,
            fontname="helv",  # Helvetica
            color=(r, g, b)
        )

    def _apply_signature_annotation(self, page: fitz.Page, annotation: SignatureAnnotation):
        """Apply a signature annotation to a page."""
        if not annotation.image_path or not os.path.exists(annotation.image_path):
            return

        rect = fitz.Rect(
            annotation.x,
            annotation.y,
            annotation.x + annotation.width,
            annotation.y + annotation.height
        )

        page.insert_image(rect, filename=annotation.image_path, overlay=True)
