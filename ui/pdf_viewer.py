"""PDF viewing widget using QGraphicsView."""

from PyQt5.QtWidgets import (
    QGraphicsView, QGraphicsScene, QGraphicsPixmapItem,
    QGraphicsSceneMouseEvent, QWidget, QVBoxLayout, QLabel, QPushButton,
    QStackedWidget, QHBoxLayout
)
from PyQt5.QtGui import QPainter, QPixmap, QCursor, QImage, QFont
from PyQt5.QtCore import Qt, pyqtSignal, QPointF

from core.pdf_document import PDFDocument
from core.annotation import TextAnnotation, SignatureAnnotation
from widgets.annotation_item import (
    TextAnnotationItem, SignatureAnnotationItem, BaseAnnotationItem
)
from ui.toolbar import Tool


class ZeroStateWidget(QWidget):
    """Widget shown when no PDF is loaded."""

    open_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        """Set up the zero state UI."""
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)

        # Container for centered content
        container = QWidget()
        container_layout = QVBoxLayout(container)
        container_layout.setAlignment(Qt.AlignCenter)
        container_layout.setSpacing(24)

        # Icon/title label
        title_label = QLabel("PDF Editor")
        title_font = QFont()
        title_font.setPointSize(28)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("color: #ffffff;")
        container_layout.addWidget(title_label)

        # Instruction text
        instruction_label = QLabel("Open a PDF file to get started")
        instruction_font = QFont()
        instruction_font.setPointSize(14)
        instruction_label.setFont(instruction_font)
        instruction_label.setAlignment(Qt.AlignCenter)
        instruction_label.setStyleSheet("color: #a0a0a0;")
        container_layout.addWidget(instruction_label)

        # Open button - sleek dark style
        open_button = QPushButton("Open PDF")
        open_button.setMinimumSize(160, 44)
        open_button.setFont(QFont("", 12))
        open_button.setStyleSheet("""
            QPushButton {
                background-color: #2a2a2a;
                color: #ffffff;
                border: 1px solid #404040;
                border-radius: 8px;
                padding: 12px 24px;
            }
            QPushButton:hover {
                background-color: #3a3a3a;
                border-color: #505050;
            }
            QPushButton:pressed {
                background-color: #1a1a1a;
            }
        """)
        open_button.clicked.connect(self.open_requested.emit)

        # Center the button
        button_container = QWidget()
        button_layout = QHBoxLayout(button_container)
        button_layout.setAlignment(Qt.AlignCenter)
        button_layout.addWidget(open_button)
        container_layout.addWidget(button_container)

        layout.addWidget(container)

        # Set dark background
        self.setStyleSheet("background-color: #0a0a0a;")


class _PDFGraphicsView(QGraphicsView):
    """Internal graphics view for PDF rendering."""

    page_clicked = pyqtSignal(float, float)  # PDF coordinates
    annotation_deleted = pyqtSignal(str)  # annotation id
    text_edit_requested = pyqtSignal(str)  # annotation id for text editing

    def __init__(self, parent=None):
        super().__init__(parent)

        self._scene = QGraphicsScene(self)
        self.setScene(self._scene)

        self._pdf_item: QGraphicsPixmapItem = None
        self._document: PDFDocument = None
        self._current_tool = Tool.SELECT
        self._zoom = 1.0

        # Store annotation items and their pixmaps
        self._annotation_items: dict[str, BaseAnnotationItem] = {}
        self._signature_pixmaps: dict[str, QPixmap] = {}
        self._signature_bytes: dict[str, bytes] = {}

        self._setup_view()

    def _setup_view(self):
        """Configure the view."""
        self.setRenderHint(QPainter.Antialiasing, True)
        self.setRenderHint(QPainter.SmoothPixmapTransform, True)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.AnchorUnderMouse)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setBackgroundBrush(Qt.gray)

    def set_document(self, document: PDFDocument):
        """Set the PDF document to display."""
        self._document = document
        self._annotation_items.clear()
        self.refresh_page()

    def set_tool(self, tool: Tool):
        """Set the current editing tool."""
        self._current_tool = tool

        if tool == Tool.SELECT:
            self.setDragMode(QGraphicsView.RubberBandDrag)
            self.setCursor(Qt.ArrowCursor)
        else:
            self.setDragMode(QGraphicsView.NoDrag)
            self.setCursor(Qt.CrossCursor)

    def set_zoom(self, zoom_percent: int):
        """Set the zoom level."""
        self._zoom = zoom_percent / 100.0
        if self._document:
            self._document.set_zoom(self._zoom)
        self.refresh_page()

    def refresh_page(self):
        """Refresh the current page display."""
        if not self._document or not self._document.is_open():
            return

        # Render the PDF page
        pixmap = self._document.render_page()
        if not pixmap:
            return

        # Clear scene and add PDF
        self._scene.clear()
        self._pdf_item = self._scene.addPixmap(pixmap)
        self._scene.setSceneRect(self._pdf_item.boundingRect())

        # Re-add annotation items for current page
        self._annotation_items.clear()
        for annotation in self._document.annotation_manager.get_for_page(
            self._document.current_page
        ):
            self._add_annotation_item(annotation)

    def _add_annotation_item(self, annotation):
        """Add an annotation item to the scene."""
        if isinstance(annotation, TextAnnotation):
            item = TextAnnotationItem(annotation, self._zoom)
        elif isinstance(annotation, SignatureAnnotation):
            # Get the pixmap for this signature
            pixmap = self._signature_pixmaps.get(annotation.id)
            if not pixmap:
                return
            item = SignatureAnnotationItem(annotation, pixmap, self._zoom)
        else:
            return

        # Connect signals
        item.signals.position_changed.connect(self._on_annotation_moved)
        item.signals.size_changed.connect(self._on_annotation_resized)
        item.signals.deleted.connect(self._on_annotation_deleted)

        # Connect edit signal for text annotations
        if isinstance(annotation, TextAnnotation):
            item.signals.edit_requested.connect(self._on_text_edit_requested)

        self._scene.addItem(item)
        self._annotation_items[annotation.id] = item

    def _on_annotation_moved(self, annotation_id: str, x: float, y: float):
        """Handle annotation position change."""
        if self._document:
            self._document.annotation_manager.update_position(annotation_id, x, y)

    def _on_annotation_resized(self, annotation_id: str, width: float, height: float):
        """Handle annotation size change."""
        if self._document:
            self._document.annotation_manager.update_size(annotation_id, width, height)

    def _on_annotation_deleted(self, annotation_id: str):
        """Handle annotation deletion."""
        if annotation_id in self._annotation_items:
            item = self._annotation_items.pop(annotation_id)
            self._scene.removeItem(item)

        if annotation_id in self._signature_pixmaps:
            del self._signature_pixmaps[annotation_id]

        if annotation_id in self._signature_bytes:
            del self._signature_bytes[annotation_id]

        self.annotation_deleted.emit(annotation_id)

    def _on_text_edit_requested(self, annotation_id: str):
        """Handle text annotation edit request."""
        self.text_edit_requested.emit(annotation_id)

    def update_text_annotation(self, annotation_id: str):
        """Update the display of a text annotation after editing."""
        if annotation_id in self._annotation_items:
            item = self._annotation_items[annotation_id]
            if hasattr(item, 'refresh_display'):
                item.refresh_display()

    def mousePressEvent(self, event):
        """Handle mouse press for tool actions."""
        if event.button() == Qt.LeftButton and self._current_tool != Tool.SELECT:
            # Convert to scene coordinates
            scene_pos = self.mapToScene(event.pos())

            # Check if click is on the PDF
            if self._pdf_item and self._pdf_item.contains(scene_pos):
                # Convert to PDF coordinates
                pdf_x = scene_pos.x() / self._zoom
                pdf_y = scene_pos.y() / self._zoom
                self.page_clicked.emit(pdf_x, pdf_y)
                event.accept()
                return

        super().mousePressEvent(event)

    def add_text_annotation(self, annotation: TextAnnotation):
        """Add a text annotation to the current page."""
        if not self._document:
            return

        annotation.page_number = self._document.current_page
        self._document.annotation_manager.add(annotation)
        self._add_annotation_item(annotation)

    def add_signature_annotation(
        self, annotation: SignatureAnnotation, pixmap: QPixmap, image_bytes: bytes
    ):
        """Add a signature annotation to the current page."""
        if not self._document:
            return

        annotation.page_number = self._document.current_page

        # Store pixmap and bytes
        self._signature_pixmaps[annotation.id] = pixmap
        self._signature_bytes[annotation.id] = image_bytes

        self._document.annotation_manager.add(annotation)
        self._add_annotation_item(annotation)

    def get_signature_bytes(self) -> dict[str, bytes]:
        """Get all signature image bytes for PDF saving."""
        return self._signature_bytes.copy()

    def wheelEvent(self, event):
        """Handle mouse wheel for zooming."""
        if event.modifiers() & Qt.ControlModifier:
            delta = event.angleDelta().y()
            if delta > 0:
                new_zoom = min(500, int(self._zoom * 100) + 10)
            else:
                new_zoom = max(25, int(self._zoom * 100) - 10)

            self._zoom = new_zoom / 100.0
            if self._document:
                self._document.set_zoom(self._zoom)
            self.refresh_page()
            event.accept()
        else:
            super().wheelEvent(event)


class PDFViewer(QWidget):
    """Widget for viewing and annotating PDF pages with zero state support."""

    page_clicked = pyqtSignal(float, float)  # PDF coordinates
    annotation_deleted = pyqtSignal(str)  # annotation id
    text_edit_requested = pyqtSignal(str)  # annotation id for text editing
    open_requested = pyqtSignal()  # Request to open a file

    def __init__(self, parent=None):
        super().__init__(parent)

        self._setup_ui()
        self._connect_signals()

    def _setup_ui(self):
        """Set up the stacked widget with zero state and viewer."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Stacked widget to switch between zero state and viewer
        self._stack = QStackedWidget()

        # Zero state (shown when no document)
        self._zero_state = ZeroStateWidget()
        self._stack.addWidget(self._zero_state)

        # PDF graphics view
        self._graphics_view = _PDFGraphicsView()
        self._stack.addWidget(self._graphics_view)

        # Start with zero state
        self._stack.setCurrentWidget(self._zero_state)

        layout.addWidget(self._stack)

    def _connect_signals(self):
        """Connect internal signals."""
        self._zero_state.open_requested.connect(self.open_requested.emit)
        self._graphics_view.page_clicked.connect(self.page_clicked.emit)
        self._graphics_view.annotation_deleted.connect(self.annotation_deleted.emit)
        self._graphics_view.text_edit_requested.connect(self.text_edit_requested.emit)

    def set_document(self, document: PDFDocument):
        """Set the PDF document to display."""
        self._graphics_view.set_document(document)
        # Switch to viewer
        self._stack.setCurrentWidget(self._graphics_view)

    def set_tool(self, tool: Tool):
        """Set the current editing tool."""
        self._graphics_view.set_tool(tool)

    def set_zoom(self, zoom_percent: int):
        """Set the zoom level."""
        self._graphics_view.set_zoom(zoom_percent)

    def refresh_page(self):
        """Refresh the current page display."""
        self._graphics_view.refresh_page()

    def update_text_annotation(self, annotation_id: str):
        """Update the display of a text annotation after editing."""
        self._graphics_view.update_text_annotation(annotation_id)

    def add_text_annotation(self, annotation: TextAnnotation):
        """Add a text annotation to the current page."""
        self._graphics_view.add_text_annotation(annotation)

    def add_signature_annotation(
        self, annotation: SignatureAnnotation, pixmap: QPixmap, image_bytes: bytes
    ):
        """Add a signature annotation to the current page."""
        self._graphics_view.add_signature_annotation(annotation, pixmap, image_bytes)

    def get_signature_bytes(self) -> dict[str, bytes]:
        """Get all signature image bytes for PDF saving."""
        return self._graphics_view.get_signature_bytes()
