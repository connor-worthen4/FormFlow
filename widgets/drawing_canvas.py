"""Drawing canvas widget for capturing signatures."""

from PyQt5.QtWidgets import QWidget
from PyQt5.QtGui import QPainter, QPen, QPainterPath, QColor, QImage, QPixmap
from PyQt5.QtCore import Qt, QPoint, QPointF, pyqtSignal


class DrawingCanvas(QWidget):
    """Canvas widget for drawing signatures with smooth bezier curves."""

    signature_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(400, 200)
        self.setStyleSheet("background-color: white; border: 1px solid #ccc;")

        self._paths: list[QPainterPath] = []
        self._current_path: QPainterPath = None
        self._last_point: QPointF = None
        self._pen_color = QColor(0, 0, 0)
        self._pen_width = 3
        self._drawing = False

    def set_pen_color(self, color: QColor):
        """Set the pen color."""
        self._pen_color = color
        self.update()

    def set_pen_width(self, width: int):
        """Set the pen width."""
        self._pen_width = max(1, min(10, width))
        self.update()

    def clear(self):
        """Clear the canvas."""
        self._paths.clear()
        self._current_path = None
        self._last_point = None
        self.update()
        self.signature_changed.emit()

    def is_empty(self) -> bool:
        """Check if canvas is empty."""
        return len(self._paths) == 0

    def mousePressEvent(self, event):
        """Start drawing on mouse press."""
        if event.button() == Qt.LeftButton:
            self._drawing = True
            self._current_path = QPainterPath()
            self._last_point = QPointF(event.pos())
            self._current_path.moveTo(self._last_point)

    def mouseMoveEvent(self, event):
        """Continue drawing on mouse move with smooth curves."""
        if self._drawing and self._current_path is not None:
            current_point = QPointF(event.pos())

            # Use quadratic bezier for smoother curves
            mid_point = QPointF(
                (self._last_point.x() + current_point.x()) / 2,
                (self._last_point.y() + current_point.y()) / 2
            )

            self._current_path.quadTo(self._last_point, mid_point)
            self._last_point = current_point
            self.update()

    def mouseReleaseEvent(self, event):
        """Finish drawing on mouse release."""
        if event.button() == Qt.LeftButton and self._drawing:
            self._drawing = False
            if self._current_path is not None:
                # Add final point
                self._current_path.lineTo(QPointF(event.pos()))
                self._paths.append(self._current_path)
                self._current_path = None
                self.signature_changed.emit()
            self.update()

    def paintEvent(self, event):
        """Paint the canvas with all paths."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)

        # Fill background
        painter.fillRect(self.rect(), Qt.white)

        # Set pen
        pen = QPen(self._pen_color, self._pen_width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
        painter.setPen(pen)

        # Draw all completed paths
        for path in self._paths:
            painter.drawPath(path)

        # Draw current path
        if self._current_path is not None:
            painter.drawPath(self._current_path)

    def to_image(self, transparent_bg: bool = True) -> QImage:
        """Convert the drawing to a QImage with optional transparent background."""
        # Create image with transparent background
        if transparent_bg:
            image = QImage(self.size(), QImage.Format_ARGB32)
            image.fill(Qt.transparent)
        else:
            image = QImage(self.size(), QImage.Format_RGB32)
            image.fill(Qt.white)

        painter = QPainter(image)
        painter.setRenderHint(QPainter.Antialiasing, True)

        pen = QPen(self._pen_color, self._pen_width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
        painter.setPen(pen)

        for path in self._paths:
            painter.drawPath(path)

        painter.end()

        return self._crop_to_content(image)

    def _crop_to_content(self, image: QImage) -> QImage:
        """Crop image to content with some padding."""
        # Find bounding box of non-transparent pixels
        min_x = image.width()
        min_y = image.height()
        max_x = 0
        max_y = 0

        for y in range(image.height()):
            for x in range(image.width()):
                pixel = image.pixel(x, y)
                alpha = (pixel >> 24) & 0xFF
                if alpha > 0:
                    min_x = min(min_x, x)
                    min_y = min(min_y, y)
                    max_x = max(max_x, x)
                    max_y = max(max_y, y)

        if max_x < min_x or max_y < min_y:
            return image  # No content found

        # Add padding
        padding = 10
        min_x = max(0, min_x - padding)
        min_y = max(0, min_y - padding)
        max_x = min(image.width() - 1, max_x + padding)
        max_y = min(image.height() - 1, max_y + padding)

        return image.copy(min_x, min_y, max_x - min_x + 1, max_y - min_y + 1)

    def to_bytes(self) -> bytes:
        """Convert the drawing to PNG bytes."""
        from PyQt5.QtCore import QBuffer, QIODevice

        image = self.to_image(transparent_bg=True)
        buffer = QBuffer()
        buffer.open(QIODevice.WriteOnly)
        image.save(buffer, "PNG")
        return bytes(buffer.data())
