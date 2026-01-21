"""Main application window for the PDF editor."""

import os
import tempfile

from PyQt5.QtWidgets import (
    QMainWindow, QFileDialog, QMessageBox, QStatusBar
)
from PyQt5.QtCore import Qt

from core.pdf_document import PDFDocument
from core.annotation import TextAnnotation, SignatureAnnotation
from ui.toolbar import PDFToolbar, Tool
from ui.pdf_viewer import PDFViewer
from ui.dialogs.text_dialog import TextInputDialog
from ui.dialogs.signature_dialog import SignatureDialog


class MainWindow(QMainWindow):
    """Main application window."""

    def __init__(self):
        super().__init__()

        self.setWindowTitle("PDF Editor")
        self.setMinimumSize(800, 600)
        self.resize(1200, 800)

        self._document = PDFDocument()
        self._temp_dir = tempfile.mkdtemp(prefix="pdfsigner_")
        self._pending_click_pos = None
        self._has_unsaved_changes = False

        self._setup_ui()
        self._connect_signals()

    def _setup_ui(self):
        """Set up the user interface."""
        # Toolbar
        self.toolbar = PDFToolbar(self)
        self.addToolBar(self.toolbar)

        # PDF Viewer (central widget)
        self.viewer = PDFViewer(self)
        self.setCentralWidget(self.viewer)

        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready. Open a PDF file to begin.")

    def _connect_signals(self):
        """Connect all signals."""
        # Toolbar file actions
        self.toolbar.open_action.triggered.connect(self._open_pdf)
        self.toolbar.save_action.triggered.connect(self._save_pdf)
        self.toolbar.exit_action.triggered.connect(self.close)

        # Tool selection
        self.toolbar.tool_changed.connect(self._on_tool_changed)

        # Navigation
        self.toolbar.navigation_requested.connect(self._navigate)

        # Zoom
        self.toolbar.zoom_changed.connect(self._on_zoom_changed)

        # Viewer signals
        self.viewer.page_clicked.connect(self._on_page_clicked)
        self.viewer.annotation_deleted.connect(self._on_annotation_deleted)
        self.viewer.text_edit_requested.connect(self._on_text_edit_requested)
        self.viewer.open_requested.connect(self._open_pdf)

    def _open_pdf(self):
        """Open a PDF file."""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Open PDF", "", "PDF Files (*.pdf)"
        )
        if not file_path:
            return

        if self._document.open(file_path):
            self.viewer.set_document(self._document)
            self._update_page_info()
            self.status_bar.showMessage(f"Opened: {os.path.basename(file_path)}")
        else:
            QMessageBox.critical(self, "Error", "Failed to open PDF file.")

    def _save_pdf(self):
        """Save PDF with merged annotations."""
        if not self._document.is_open():
            QMessageBox.warning(self, "Warning", "No PDF document is open.")
            return

        # Prepare signature image files for PDF saving
        sig_bytes = self.viewer.get_signature_bytes()
        for annotation in self._document.annotation_manager.annotations.values():
            if isinstance(annotation, SignatureAnnotation):
                if annotation.id in sig_bytes:
                    temp_path = os.path.join(self._temp_dir, f"{annotation.id}.png")
                    with open(temp_path, 'wb') as f:
                        f.write(sig_bytes[annotation.id])
                    annotation.image_path = temp_path

        file_path, _ = QFileDialog.getSaveFileName(
            self, "Save PDF", "", "PDF Files (*.pdf)"
        )
        if not file_path:
            return

        if not file_path.endswith('.pdf'):
            file_path += '.pdf'

        if self._document.save_pdf(file_path):
            self.status_bar.showMessage(f"Saved: {os.path.basename(file_path)}")
        else:
            QMessageBox.critical(self, "Error", "Failed to save PDF file.")

    def _navigate(self, direction: str):
        """Navigate between pages."""
        if not self._document.is_open():
            return

        if direction == 'prev':
            self._document.previous_page()
        elif direction == 'next':
            self._document.next_page()
        elif direction == 'first':
            self._document.go_to_page(0)
        elif direction == 'last':
            self._document.go_to_page(self._document.page_count - 1)

        self.viewer.refresh_page()
        self._update_page_info()

    def _update_page_info(self):
        """Update the page indicator in toolbar."""
        if self._document.is_open():
            self.toolbar.update_page_label(
                self._document.current_page,
                self._document.page_count
            )

    def _on_tool_changed(self, tool: Tool):
        """Handle tool change."""
        self.viewer.set_tool(tool)

        tool_names = {
            Tool.SELECT: "Select tool active",
            Tool.TEXT: "Click on PDF to add text",
            Tool.SIGNATURE: "Click on PDF to add signature",
        }
        self.status_bar.showMessage(tool_names.get(tool, ""))

    def _on_zoom_changed(self, zoom_percent: int):
        """Handle zoom change."""
        self.viewer.set_zoom(zoom_percent)

    def _on_page_clicked(self, x: float, y: float):
        """Handle click on PDF page."""
        tool = self.toolbar.get_current_tool()

        if tool == Tool.TEXT:
            self._add_text_at(x, y)
        elif tool == Tool.SIGNATURE:
            self._add_signature_at(x, y)

    def _add_text_at(self, x: float, y: float):
        """Add text annotation at position."""
        dialog = TextInputDialog(self)
        if dialog.exec_() != dialog.Accepted:
            return

        text = dialog.get_text()
        if not text:
            return

        annotation = TextAnnotation(
            x=x,
            y=y,
            text=text,
            font_size=dialog.get_font_size(),
            font_family=dialog.get_font_family(),
            color=dialog.get_color()
        )

        self.viewer.add_text_annotation(annotation)
        self.toolbar.set_tool(Tool.SELECT)
        self.status_bar.showMessage("Text added")

    def _add_signature_at(self, x: float, y: float):
        """Add signature annotation at position."""
        dialog = SignatureDialog(self)
        if dialog.exec_() != dialog.Accepted:
            return

        pixmap = dialog.get_signature_pixmap()
        sig_bytes = dialog.get_signature_bytes()

        if not pixmap or not sig_bytes:
            return

        annotation = SignatureAnnotation(
            x=x,
            y=y,
            width=pixmap.width(),
            height=pixmap.height()
        )

        self.viewer.add_signature_annotation(annotation, pixmap, sig_bytes)
        self.toolbar.set_tool(Tool.SELECT)
        self.status_bar.showMessage("Signature added")

    def _on_annotation_deleted(self, annotation_id: str):
        """Handle annotation deletion."""
        self._document.annotation_manager.remove(annotation_id)
        self.status_bar.showMessage("Annotation deleted")

    def _on_text_edit_requested(self, annotation_id: str):
        """Handle text annotation edit request."""
        annotation = self._document.annotation_manager.get(annotation_id)
        if not annotation or not isinstance(annotation, TextAnnotation):
            return

        dialog = TextInputDialog(
            self,
            text=annotation.text,
            font_size=annotation.font_size,
            font_family=annotation.font_family,
            color=annotation.color,
            edit_mode=True
        )

        if dialog.exec_() != dialog.Accepted:
            return

        new_text = dialog.get_text()
        if not new_text:
            return

        # Update the annotation data
        annotation.text = new_text
        annotation.font_size = dialog.get_font_size()
        annotation.font_family = dialog.get_font_family()
        annotation.color = dialog.get_color()

        # Refresh the display
        self.viewer.update_text_annotation(annotation_id)
        self.status_bar.showMessage("Text updated")

    def closeEvent(self, event):
        """Clean up on close with confirmation."""
        # Ask for confirmation
        reply = QMessageBox.question(
            self,
            "Confirm Exit",
            "Are you sure you want to exit? Any unsaved changes will be lost.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if reply == QMessageBox.No:
            event.ignore()
            return

        # Clean up temp directory
        import shutil
        try:
            shutil.rmtree(self._temp_dir)
        except:
            pass

        self._document.close()
        event.accept()
