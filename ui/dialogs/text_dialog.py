"""Text input dialog for text annotations."""

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QSpinBox, QComboBox, QPushButton, QColorDialog, QFrame
)
from PyQt5.QtGui import QColor, QFont
from PyQt5.QtCore import Qt


class TextInputDialog(QDialog):
    """Dialog for entering text annotation content and styling."""

    def __init__(self, parent=None, text: str = "", font_size: int = 12,
                 font_family: str = "Helvetica", color: str = "#000000",
                 edit_mode: bool = False):
        super().__init__(parent)
        self.setWindowTitle("Edit Text" if edit_mode else "Add Text")
        self.setMinimumWidth(400)

        self._text = text
        self._font_size = font_size
        self._font_family = font_family
        self._color = QColor(color)
        self._edit_mode = edit_mode

        self._setup_ui()

        # Set initial values if editing
        if edit_mode:
            self.text_edit.setText(text)
            index = self.font_combo.findText(font_family)
            if index >= 0:
                self.font_combo.setCurrentIndex(index)
            self.size_spin.setValue(font_size)
            self.color_preview.setStyleSheet(
                f"background-color: {color}; border: 1px solid #ccc;"
            )

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        # Text input
        text_label = QLabel("Text:")
        self.text_edit = QLineEdit()
        self.text_edit.setPlaceholderText("Enter your text here...")
        layout.addWidget(text_label)
        layout.addWidget(self.text_edit)

        # Font settings row
        font_layout = QHBoxLayout()

        # Font family
        font_label = QLabel("Font:")
        self.font_combo = QComboBox()
        self.font_combo.addItems([
            "Helvetica", "Times New Roman", "Courier", "Arial"
        ])
        font_layout.addWidget(font_label)
        font_layout.addWidget(self.font_combo)

        # Font size
        size_label = QLabel("Size:")
        self.size_spin = QSpinBox()
        self.size_spin.setRange(6, 72)
        self.size_spin.setValue(12)
        font_layout.addWidget(size_label)
        font_layout.addWidget(self.size_spin)

        layout.addLayout(font_layout)

        # Color picker
        color_layout = QHBoxLayout()
        color_label = QLabel("Color:")
        self.color_preview = QFrame()
        self.color_preview.setFixedSize(30, 30)
        self.color_preview.setStyleSheet("background-color: black; border: 1px solid #ccc;")
        self.color_btn = QPushButton("Choose...")
        self.color_btn.clicked.connect(self._choose_color)
        color_layout.addWidget(color_label)
        color_layout.addWidget(self.color_preview)
        color_layout.addWidget(self.color_btn)
        color_layout.addStretch()
        layout.addLayout(color_layout)

        # Preview
        preview_label = QLabel("Preview:")
        self.preview_text = QLabel("Sample Text")
        self.preview_text.setAlignment(Qt.AlignCenter)
        self.preview_text.setStyleSheet("background-color: white; padding: 10px; border: 1px solid #ccc;")
        self.preview_text.setMinimumHeight(50)
        layout.addWidget(preview_label)
        layout.addWidget(self.preview_text)

        # Connect signals for preview
        self.text_edit.textChanged.connect(self._update_preview)
        self.font_combo.currentTextChanged.connect(self._update_preview)
        self.size_spin.valueChanged.connect(self._update_preview)

        # Buttons
        button_layout = QHBoxLayout()
        self.ok_btn = QPushButton("OK")
        self.ok_btn.setDefault(True)
        self.cancel_btn = QPushButton("Cancel")
        self.ok_btn.clicked.connect(self.accept)
        self.cancel_btn.clicked.connect(self.reject)
        button_layout.addStretch()
        button_layout.addWidget(self.ok_btn)
        button_layout.addWidget(self.cancel_btn)
        layout.addLayout(button_layout)

        self._update_preview()

    def _choose_color(self):
        """Open color dialog."""
        color = QColorDialog.getColor(self._color, self, "Choose Text Color")
        if color.isValid():
            self._color = color
            self.color_preview.setStyleSheet(
                f"background-color: {color.name()}; border: 1px solid #ccc;"
            )
            self._update_preview()

    def _update_preview(self):
        """Update the preview text."""
        text = self.text_edit.text() or "Sample Text"
        font = QFont(self.font_combo.currentText(), self.size_spin.value())
        self.preview_text.setFont(font)
        self.preview_text.setText(text)
        self.preview_text.setStyleSheet(
            f"background-color: white; padding: 10px; border: 1px solid #ccc; "
            f"color: {self._color.name()};"
        )

    def get_text(self) -> str:
        """Get the entered text."""
        return self.text_edit.text()

    def get_font_size(self) -> int:
        """Get the selected font size."""
        return self.size_spin.value()

    def get_font_family(self) -> str:
        """Get the selected font family."""
        return self.font_combo.currentText()

    def get_color(self) -> str:
        """Get the color as hex string."""
        return self._color.name()
