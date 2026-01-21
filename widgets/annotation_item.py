"""Draggable annotation graphics items for the PDF viewer."""

from PyQt5.QtWidgets import (
    QGraphicsItem, QGraphicsRectItem, QGraphicsPixmapItem,
    QGraphicsTextItem, QGraphicsSceneMouseEvent, QStyleOptionGraphicsItem,
    QWidget, QMenu
)
from PyQt5.QtGui import QPainter, QPen, QColor, QFont, QPixmap, QCursor, QImage
from PyQt5.QtCore import Qt, QRectF, QPointF, pyqtSignal, QObject

from core.annotation import Annotation, TextAnnotation, SignatureAnnotation


class AnnotationSignals(QObject):
    """Signals for annotation items."""
    position_changed = pyqtSignal(str, float, float)  # id, x, y
    size_changed = pyqtSignal(str, float, float)  # id, width, height
    deleted = pyqtSignal(str)  # id
    selected = pyqtSignal(str)  # id
    edit_requested = pyqtSignal(str)  # id - for text annotations only


class BaseAnnotationItem(QGraphicsRectItem):
    """Base class for draggable annotation items with resize handles."""

    HANDLE_SIZE = 8

    def __init__(self, annotation: Annotation, zoom: float = 1.0):
        super().__init__()
        self.annotation = annotation
        self.zoom = zoom
        self.signals = AnnotationSignals()

        self._resizing = False
        self._resize_handle = None
        self._drag_start_pos = None

        self.setFlag(QGraphicsItem.ItemIsMovable, True)
        self.setFlag(QGraphicsItem.ItemIsSelectable, True)
        self.setFlag(QGraphicsItem.ItemSendsGeometryChanges, True)
        self.setAcceptHoverEvents(True)

        # Set initial position and size
        self.setPos(annotation.x * zoom, annotation.y * zoom)
        self.setRect(0, 0, annotation.width * zoom, annotation.height * zoom)

        # Styling
        self.setPen(QPen(Qt.transparent))
        self.setBrush(Qt.transparent)

    def get_handle_at(self, pos: QPointF) -> str:
        """Get which resize handle is at the given position."""
        rect = self.rect()
        hs = self.HANDLE_SIZE

        handles = {
            'top_left': QRectF(0, 0, hs, hs),
            'top_right': QRectF(rect.width() - hs, 0, hs, hs),
            'bottom_left': QRectF(0, rect.height() - hs, hs, hs),
            'bottom_right': QRectF(rect.width() - hs, rect.height() - hs, hs, hs),
        }

        for name, handle_rect in handles.items():
            if handle_rect.contains(pos):
                return name
        return None

    def hoverMoveEvent(self, event: QGraphicsSceneMouseEvent):
        """Update cursor based on position."""
        handle = self.get_handle_at(event.pos())
        if handle:
            if handle in ('top_left', 'bottom_right'):
                self.setCursor(Qt.SizeFDiagCursor)
            else:
                self.setCursor(Qt.SizeBDiagCursor)
        else:
            self.setCursor(Qt.OpenHandCursor)
        super().hoverMoveEvent(event)

    def hoverLeaveEvent(self, event):
        """Reset cursor on leave."""
        self.setCursor(Qt.ArrowCursor)
        super().hoverLeaveEvent(event)

    def mousePressEvent(self, event: QGraphicsSceneMouseEvent):
        """Handle mouse press for dragging or resizing."""
        if event.button() == Qt.LeftButton:
            self._resize_handle = self.get_handle_at(event.pos())
            if self._resize_handle:
                self._resizing = True
                self._drag_start_pos = event.pos()
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QGraphicsSceneMouseEvent):
        """Handle mouse move for resizing."""
        if self._resizing and self._resize_handle:
            delta = event.pos() - self._drag_start_pos
            rect = self.rect()
            min_size = 20

            if self._resize_handle == 'bottom_right':
                new_width = max(min_size, rect.width() + delta.x())
                new_height = max(min_size, rect.height() + delta.y())
                self.setRect(0, 0, new_width, new_height)
            elif self._resize_handle == 'top_left':
                new_width = max(min_size, rect.width() - delta.x())
                new_height = max(min_size, rect.height() - delta.y())
                if new_width > min_size:
                    self.setPos(self.pos().x() + delta.x(), self.pos().y())
                if new_height > min_size:
                    self.setPos(self.pos().x(), self.pos().y() + delta.y())
                self.setRect(0, 0, new_width, new_height)
            elif self._resize_handle == 'top_right':
                new_width = max(min_size, rect.width() + delta.x())
                new_height = max(min_size, rect.height() - delta.y())
                if new_height > min_size:
                    self.setPos(self.pos().x(), self.pos().y() + delta.y())
                self.setRect(0, 0, new_width, new_height)
            elif self._resize_handle == 'bottom_left':
                new_width = max(min_size, rect.width() - delta.x())
                new_height = max(min_size, rect.height() + delta.y())
                if new_width > min_size:
                    self.setPos(self.pos().x() + delta.x(), self.pos().y())
                self.setRect(0, 0, new_width, new_height)

            self._drag_start_pos = event.pos()
            self.update_annotation()
            event.accept()
            return

        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QGraphicsSceneMouseEvent):
        """Handle mouse release."""
        if self._resizing:
            self._resizing = False
            self._resize_handle = None
            self.update_annotation()
            self.signals.size_changed.emit(
                self.annotation.id,
                self.rect().width() / self.zoom,
                self.rect().height() / self.zoom
            )
        else:
            self.update_annotation()
            self.signals.position_changed.emit(
                self.annotation.id,
                self.pos().x() / self.zoom,
                self.pos().y() / self.zoom
            )
        super().mouseReleaseEvent(event)

    def update_annotation(self):
        """Update the annotation data from current position/size."""
        self.annotation.x = self.pos().x() / self.zoom
        self.annotation.y = self.pos().y() / self.zoom
        self.annotation.width = self.rect().width() / self.zoom
        self.annotation.height = self.rect().height() / self.zoom

    def paint(self, painter: QPainter, option: QStyleOptionGraphicsItem, widget: QWidget = None):
        """Paint the annotation with selection handles."""
        super().paint(painter, option, widget)

        if self.isSelected():
            # Draw selection border
            painter.setPen(QPen(QColor(0, 120, 215), 2, Qt.DashLine))
            painter.setBrush(Qt.transparent)
            painter.drawRect(self.rect())

            # Draw resize handles
            painter.setPen(QPen(QColor(0, 120, 215), 1))
            painter.setBrush(QColor(255, 255, 255))
            hs = self.HANDLE_SIZE
            rect = self.rect()

            handles = [
                QRectF(0, 0, hs, hs),
                QRectF(rect.width() - hs, 0, hs, hs),
                QRectF(0, rect.height() - hs, hs, hs),
                QRectF(rect.width() - hs, rect.height() - hs, hs, hs),
            ]
            for handle in handles:
                painter.drawRect(handle)

    def keyPressEvent(self, event):
        """Handle delete key to remove annotation."""
        if event.key() in (Qt.Key_Delete, Qt.Key_Backspace):
            self.signals.deleted.emit(self.annotation.id)
            event.accept()
        else:
            super().keyPressEvent(event)

    def contextMenuEvent(self, event):
        """Show context menu with delete option."""
        menu = QMenu()
        delete_action = menu.addAction("Delete")
        action = menu.exec_(event.screenPos())
        if action == delete_action:
            self.signals.deleted.emit(self.annotation.id)


class TextAnnotationItem(BaseAnnotationItem):
    """Graphics item for text annotations."""

    def __init__(self, annotation: TextAnnotation, zoom: float = 1.0):
        super().__init__(annotation, zoom)
        self.text_annotation = annotation

        # Create text item as child
        self.text_item = QGraphicsTextItem(self)
        self.text_item.setPlainText(annotation.text)
        font = QFont(annotation.font_family, int(annotation.font_size * zoom))
        self.text_item.setFont(font)
        self.text_item.setDefaultTextColor(QColor(annotation.color))

        # Adjust rect to fit text
        text_rect = self.text_item.boundingRect()
        self.setRect(0, 0, text_rect.width() + 10, text_rect.height() + 5)
        self.text_item.setPos(5, 0)

        # Store initial dimensions for proportional font scaling
        self._initial_font_size = annotation.font_size
        self._initial_width = self.rect().width()
        self._initial_height = self.rect().height()

        # Update annotation dimensions
        self.annotation.width = self.rect().width() / zoom
        self.annotation.height = self.rect().height() / zoom

    def update_annotation(self):
        """Update the annotation data and scale font size."""
        super().update_annotation()

        # Calculate scale factor based on rect size change
        current_width = self.rect().width()
        current_height = self.rect().height()
        scale_x = current_width / self._initial_width
        scale_y = current_height / self._initial_height
        scale = min(scale_x, scale_y)  # Use smaller scale to fit in bounds

        # Update font size proportionally
        new_font_size = max(8, int(self._initial_font_size * scale))
        self.text_annotation.font_size = new_font_size

        # Apply new font
        font = QFont(self.text_annotation.font_family, int(new_font_size * self.zoom))
        self.text_item.setFont(font)

    def refresh_display(self):
        """Refresh the text display after editing."""
        self.text_item.setPlainText(self.text_annotation.text)
        font = QFont(self.text_annotation.font_family, int(self.text_annotation.font_size * self.zoom))
        self.text_item.setFont(font)
        self.text_item.setDefaultTextColor(QColor(self.text_annotation.color))

        # Adjust rect to fit new text
        text_rect = self.text_item.boundingRect()
        self.setRect(0, 0, text_rect.width() + 10, text_rect.height() + 5)
        self.text_item.setPos(5, 0)

        # Update stored dimensions for proportional font scaling
        self._initial_font_size = self.text_annotation.font_size
        self._initial_width = self.rect().width()
        self._initial_height = self.rect().height()

        # Update annotation dimensions
        self.annotation.width = self.rect().width() / self.zoom
        self.annotation.height = self.rect().height() / self.zoom

    def contextMenuEvent(self, event):
        """Show context menu with Edit and Delete options for text annotations."""
        menu = QMenu()
        edit_action = menu.addAction("Edit")
        menu.addSeparator()
        delete_action = menu.addAction("Delete")

        action = menu.exec_(event.screenPos())
        if action == edit_action:
            self.signals.edit_requested.emit(self.annotation.id)
        elif action == delete_action:
            self.signals.deleted.emit(self.annotation.id)

    def paint(self, painter: QPainter, option: QStyleOptionGraphicsItem, widget: QWidget = None):
        """Paint with semi-transparent background when selected."""
        if self.isSelected():
            painter.fillRect(self.rect(), QColor(255, 255, 200, 100))
        super().paint(painter, option, widget)


class SignatureAnnotationItem(BaseAnnotationItem):
    """Graphics item for signature annotations."""

    def __init__(self, annotation: SignatureAnnotation, pixmap: QPixmap, zoom: float = 1.0):
        super().__init__(annotation, zoom)
        self.signature_annotation = annotation
        self.original_pixmap = pixmap

        # Set size based on pixmap if not specified
        if annotation.width == 0:
            annotation.width = pixmap.width()
            annotation.height = pixmap.height()

        self.setRect(0, 0, annotation.width * zoom, annotation.height * zoom)
        self.scaled_pixmap = pixmap.scaled(
            int(annotation.width * zoom),
            int(annotation.height * zoom),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )

    def paint(self, painter: QPainter, option: QStyleOptionGraphicsItem, widget: QWidget = None):
        """Paint the signature image."""
        # Scale pixmap to current rect size
        rect = self.rect()
        scaled = self.original_pixmap.scaled(
            int(rect.width()),
            int(rect.height()),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )

        # Center the pixmap in the rect
        x = (rect.width() - scaled.width()) / 2
        y = (rect.height() - scaled.height()) / 2
        painter.drawPixmap(int(x), int(y), scaled)

        super().paint(painter, option, widget)
