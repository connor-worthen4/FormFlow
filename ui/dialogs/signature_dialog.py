"""Signature creation dialog for drawing or typing signatures."""

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTabWidget, QWidget, QComboBox, QFrame
)
from PyQt5.QtGui import QImage, QPixmap, QFont, QPainter, QColor
from PyQt5.QtCore import Qt, QBuffer, QIODevice

from widgets.drawing_canvas import DrawingCanvas


class SignatureDialog(QDialog):
    """Dialog for creating signatures by drawing or typing."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Create Signature")
        self.setMinimumSize(500, 350)

        self._signature_image: QImage = None
        self._signature_bytes: bytes = None

        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        # Tab widget for draw/type options
        self.tabs = QTabWidget()

        # Draw tab
        draw_widget = QWidget()
        draw_layout = QVBoxLayout(draw_widget)

        draw_label = QLabel("Draw your signature below:")
        self.drawing_canvas = DrawingCanvas()
        clear_btn = QPushButton("Clear")
        clear_btn.clicked.connect(self.drawing_canvas.clear)

        draw_layout.addWidget(draw_label)
        draw_layout.addWidget(self.drawing_canvas)
        draw_layout.addWidget(clear_btn)

        self.tabs.addTab(draw_widget, "Draw")

        # Type tab
        type_widget = QWidget()
        type_layout = QVBoxLayout(type_widget)

        name_layout = QHBoxLayout()
        name_label = QLabel("Your name:")
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Type your name...")
        self.name_edit.textChanged.connect(self._update_typed_preview)
        name_layout.addWidget(name_label)
        name_layout.addWidget(self.name_edit)

        font_layout = QHBoxLayout()
        font_label = QLabel("Signature style:")
        self.style_combo = QComboBox()
        self.style_combo.addItems([
            "Script", "Formal", "Casual", "Bold"
        ])
        self.style_combo.currentTextChanged.connect(self._update_typed_preview)
        font_layout.addWidget(font_label)
        font_layout.addWidget(self.style_combo)

        preview_label = QLabel("Preview:")
        self.typed_preview = QLabel()
        self.typed_preview.setAlignment(Qt.AlignCenter)
        self.typed_preview.setStyleSheet(
            "background-color: white; border: 1px solid #ccc; min-height: 100px;"
        )
        self.typed_preview.setMinimumHeight(100)

        type_layout.addLayout(name_layout)
        type_layout.addLayout(font_layout)
        type_layout.addWidget(preview_label)
        type_layout.addWidget(self.typed_preview)
        type_layout.addStretch()

        self.tabs.addTab(type_widget, "Type")

        layout.addWidget(self.tabs)

        # Buttons
        button_layout = QHBoxLayout()
        self.ok_btn = QPushButton("Use Signature")
        self.ok_btn.setDefault(True)
        self.cancel_btn = QPushButton("Cancel")
        self.ok_btn.clicked.connect(self._accept_signature)
        self.cancel_btn.clicked.connect(self.reject)
        button_layout.addStretch()
        button_layout.addWidget(self.ok_btn)
        button_layout.addWidget(self.cancel_btn)
        layout.addLayout(button_layout)

    def _get_font_for_style(self, style: str) -> QFont:
        """Get a font for the given signature style."""
        fonts = {
            "Script": ("Brush Script MT", 36, True),
            "Formal": ("Times New Roman", 32, True),
            "Casual": ("Comic Sans MS", 30, False),
            "Bold": ("Arial Black", 34, False),
        }

        font_name, size, italic = fonts.get(style, ("Arial", 32, False))
        font = QFont(font_name, size)
        font.setItalic(italic)
        return font

    def _update_typed_preview(self):
        """Update the typed signature preview."""
        text = self.name_edit.text()
        if not text:
            self.typed_preview.clear()
            return

        style = self.style_combo.currentText()
        font = self._get_font_for_style(style)
        self.typed_preview.setFont(font)
        self.typed_preview.setText(text)

    def _render_typed_signature(self) -> QImage:
        """Render the typed signature to an image."""
        text = self.name_edit.text()
        if not text:
            return None

        style = self.style_combo.currentText()
        font = self._get_font_for_style(style)

        # Calculate required size
        from PyQt5.QtGui import QFontMetrics
        metrics = QFontMetrics(font)
        text_rect = metrics.boundingRect(text)

        # Add padding
        padding = 20
        width = text_rect.width() + padding * 2
        height = text_rect.height() + padding * 2

        # Create transparent image
        image = QImage(width, height, QImage.Format_ARGB32)
        image.fill(Qt.transparent)

        painter = QPainter(image)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.TextAntialiasing, True)
        painter.setFont(font)
        painter.setPen(QColor(0, 0, 0))
        painter.drawText(
            padding,
            padding + metrics.ascent(),
            text
        )
        painter.end()

        return image

    def _accept_signature(self):
        """Process the signature and accept the dialog."""
        if self.tabs.currentIndex() == 0:
            # Draw tab
            if self.drawing_canvas.is_empty():
                return
            self._signature_image = self.drawing_canvas.to_image(transparent_bg=True)
            self._signature_bytes = self.drawing_canvas.to_bytes()
        else:
            # Type tab
            if not self.name_edit.text():
                return
            self._signature_image = self._render_typed_signature()
            if self._signature_image:
                buffer = QBuffer()
                buffer.open(QIODevice.WriteOnly)
                self._signature_image.save(buffer, "PNG")
                self._signature_bytes = bytes(buffer.data())

        if self._signature_image:
            self.accept()

    def get_signature_image(self) -> QImage:
        """Get the created signature as QImage."""
        return self._signature_image

    def get_signature_pixmap(self) -> QPixmap:
        """Get the created signature as QPixmap."""
        if self._signature_image:
            return QPixmap.fromImage(self._signature_image)
        return None

    def get_signature_bytes(self) -> bytes:
        """Get the signature as PNG bytes."""
        return self._signature_bytes
