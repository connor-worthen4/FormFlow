"""Toolbar with tools for the PDF editor."""

from PyQt5.QtWidgets import (
    QToolBar, QAction, QLabel, QSpinBox, QWidget, QHBoxLayout, QSizePolicy
)
from PyQt5.QtGui import QIcon
from PyQt5.QtCore import pyqtSignal, Qt
from enum import Enum, auto


class Tool(Enum):
    """Available tools."""
    SELECT = auto()
    TEXT = auto()
    SIGNATURE = auto()


class PDFToolbar(QToolBar):
    """Main toolbar with editing tools and navigation."""

    tool_changed = pyqtSignal(Tool)
    zoom_changed = pyqtSignal(int)
    navigation_requested = pyqtSignal(str)  # 'prev', 'next', 'first', 'last'

    def __init__(self, parent=None):
        super().__init__("Tools", parent)
        self.setMovable(False)

        self._current_tool = Tool.SELECT
        self._tool_actions: dict[Tool, QAction] = {}

        self._setup_actions()

    def _setup_actions(self):
        # File actions (will be connected by main window)
        self.open_action = QAction("Open", self)
        self.open_action.setShortcut("Ctrl+O")
        self.addAction(self.open_action)

        self.save_action = QAction("Save PDF", self)
        self.save_action.setShortcut("Ctrl+S")
        self.addAction(self.save_action)

        self.addSeparator()

        # Tool selection
        self.select_action = QAction("Select", self)
        self.select_action.setCheckable(True)
        self.select_action.setChecked(True)
        self.select_action.triggered.connect(lambda: self._set_tool(Tool.SELECT))
        self._tool_actions[Tool.SELECT] = self.select_action
        self.addAction(self.select_action)

        self.text_action = QAction("Text", self)
        self.text_action.setCheckable(True)
        self.text_action.setShortcut("T")
        self.text_action.triggered.connect(lambda: self._set_tool(Tool.TEXT))
        self._tool_actions[Tool.TEXT] = self.text_action
        self.addAction(self.text_action)

        self.sign_action = QAction("Sign", self)
        self.sign_action.setCheckable(True)
        self.sign_action.setShortcut("S")
        self.sign_action.triggered.connect(lambda: self._set_tool(Tool.SIGNATURE))
        self._tool_actions[Tool.SIGNATURE] = self.sign_action
        self.addAction(self.sign_action)

        self.addSeparator()

        # Navigation
        self.prev_action = QAction("<", self)
        self.prev_action.setToolTip("Previous Page")
        self.prev_action.triggered.connect(lambda: self.navigation_requested.emit('prev'))
        self.addAction(self.prev_action)

        # Page indicator
        self.page_label = QLabel(" Page 0/0 ")
        self.addWidget(self.page_label)

        self.next_action = QAction(">", self)
        self.next_action.setToolTip("Next Page")
        self.next_action.triggered.connect(lambda: self.navigation_requested.emit('next'))
        self.addAction(self.next_action)

        self.addSeparator()

        # Zoom controls
        zoom_label = QLabel(" Zoom: ")
        self.addWidget(zoom_label)

        self.zoom_spin = QSpinBox()
        self.zoom_spin.setRange(25, 500)
        self.zoom_spin.setValue(100)
        self.zoom_spin.setSuffix("%")
        self.zoom_spin.setSingleStep(25)
        self.zoom_spin.valueChanged.connect(self.zoom_changed.emit)
        self.addWidget(self.zoom_spin)

        self.zoom_in_action = QAction("+", self)
        self.zoom_in_action.setToolTip("Zoom In")
        self.zoom_in_action.setShortcut("Ctrl++")
        self.zoom_in_action.triggered.connect(self._zoom_in)
        self.addAction(self.zoom_in_action)

        self.zoom_out_action = QAction("-", self)
        self.zoom_out_action.setToolTip("Zoom Out")
        self.zoom_out_action.setShortcut("Ctrl+-")
        self.zoom_out_action.triggered.connect(self._zoom_out)
        self.addAction(self.zoom_out_action)

        # Spacer to push exit to far right
        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.addWidget(spacer)

        # Exit action (far right)
        self.exit_action = QAction("Exit", self)
        self.exit_action.setShortcut("Ctrl+Q")
        self.addAction(self.exit_action)

    def _set_tool(self, tool: Tool):
        """Set the current tool."""
        # Uncheck all tool actions
        for action in self._tool_actions.values():
            action.setChecked(False)

        # Check the selected tool
        self._tool_actions[tool].setChecked(True)
        self._current_tool = tool
        self.tool_changed.emit(tool)

    def get_current_tool(self) -> Tool:
        """Get the current tool."""
        return self._current_tool

    def set_tool(self, tool: Tool):
        """Set the current tool programmatically."""
        self._set_tool(tool)

    def _zoom_in(self):
        """Increase zoom level."""
        current = self.zoom_spin.value()
        self.zoom_spin.setValue(min(500, current + 25))

    def _zoom_out(self):
        """Decrease zoom level."""
        current = self.zoom_spin.value()
        self.zoom_spin.setValue(max(25, current - 25))

    def update_page_label(self, current: int, total: int):
        """Update the page indicator."""
        self.page_label.setText(f" Page {current + 1}/{total} ")

    def set_zoom(self, zoom_percent: int):
        """Set the zoom spin box value."""
        self.zoom_spin.blockSignals(True)
        self.zoom_spin.setValue(zoom_percent)
        self.zoom_spin.blockSignals(False)
