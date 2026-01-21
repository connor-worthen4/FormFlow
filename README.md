# FormFlow

A desktop PDF editor application for adding text annotations and signatures to PDF documents.

## Features

### Core Functionality
- **Open PDF Documents**: Load and view PDF files with multi-page support
- **Save Annotated PDFs**: Export PDFs with all annotations permanently merged
- **Page Navigation**: Browse through multi-page PDF documents
- **Welcome Screen**: Zero state screen with prominent Open button when no PDF is loaded
- **Exit Confirmation**: Prompts before closing to prevent accidental data loss

### Text Annotations
- Add text anywhere on the PDF page
- Customize font family (Helvetica, Times New Roman, Courier, Arial)
- Adjust font size (6-72pt)
- Choose text color with color picker
- Live preview while editing
- **Right-click to edit**: Modify text content, size, font, and color after placement
- Drag to reposition text
- Resize text boxes (font scales proportionally)
- Delete via right-click context menu or Delete/Backspace keys

### Signature Annotations
- Draw signatures using mouse or trackpad
- Choose pen color and line width
- Clear and redraw as needed
- Drag to reposition after placement
- Resize signatures while maintaining aspect ratio
- Delete via right-click context menu or Delete/Backspace keys

### View Controls
- Zoom in/out (25% - 500%)
- Ctrl+scroll wheel for quick zooming
- Selection tool for moving and resizing annotations
- Visual selection handles on selected items

## Requirements

- Python 3.9+
- PyQt5 >= 5.15.0
- PyMuPDF >= 1.23.0
- Pillow >= 9.0.0

## Installation

1. Clone or download this repository

2. Create a virtual environment (recommended):
   ```bash
   python -m venv venv
   source venv/bin/activate  # On macOS/Linux
   # or
   venv\Scripts\activate  # On Windows
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Running the Application

```bash
python main.py
```

## Usage

### Opening a PDF
1. When the application starts, you'll see a welcome screen with an **Open PDF** button
2. Click the button, or click **Open** in the toolbar, or press `Ctrl+O`
3. Select a PDF file from the file dialog

### Adding Text
1. Click the **Text** tool in the toolbar (or press `T`)
2. Click anywhere on the PDF page
3. In the dialog that appears:
   - Enter your text
   - Select font family and size
   - Choose a color
4. Click **OK** to place the text

### Editing Text
1. Right-click on any existing text annotation
2. Select **Edit** from the context menu
3. Modify text, font, size, or color in the dialog
4. Click **OK** to apply changes

### Adding a Signature
1. Click the **Sign** tool in the toolbar (or press `S`)
2. Click anywhere on the PDF page
3. In the signature dialog:
   - Draw your signature with the mouse
   - Adjust pen color and width if desired
   - Use **Clear** to start over
4. Click **OK** to place the signature

### Moving and Resizing Annotations
1. Click the **Select** tool in the toolbar
2. Click on an annotation to select it (shown with dashed border and handles)
3. Drag to move the annotation
4. Drag corner handles to resize

### Deleting Annotations
- Right-click on an annotation and select **Delete**, or
- Select an annotation and press `Delete` or `Backspace`

### Navigating Pages
- Use the **<** and **>** buttons in the toolbar
- Page indicator shows current page and total pages

### Zooming
- Use the zoom spinner in the toolbar (25% - 500%)
- Click **+** and **-** buttons (or `Ctrl++` / `Ctrl+-`)
- Hold `Ctrl` and scroll the mouse wheel

### Saving
1. Click **Save PDF** in the toolbar or press `Ctrl+S`
2. Choose a location and filename
3. The PDF will be saved with all annotations permanently embedded

### Exiting
- Click **Exit** in the toolbar (far right) or press `Ctrl+Q`
- A confirmation dialog will appear to prevent accidental data loss
- Click **Yes** to exit or **No** to return to the application

## Future Enhancements

- PDF Encryption & Password Protection
- Text Redaction
- Highlighting, Underlining & Strikethrough
- Interactive Checkboxes
- PDF/A Compliance
- Page Rotation
- Edit Existing PDF Text

## What's Not Supported

- Form filling (interactive form fields)
- Digital signatures (cryptographic signing)
- PDF encryption/password protection
- OCR (optical character recognition)
- Redaction
- Highlighting, underlining, or strikethrough
- Freehand drawing (other than signatures)
- Shape annotations (rectangles, circles, arrows)
- Stamp annotations
- Audio/video attachments
- PDF/A compliance
- Rotating pages
- Merging/splitting PDFs
- Editing existing PDF text content

## Platforms

- **macOS**: Fully supported
- **Linux**: Supported (requires Qt5 libraries)
- **Windows**: Supported

## Technology Stack

### Languages
- Python 3

### GUI Framework
- **PyQt5**: Cross-platform Qt bindings for Python
  - Uses Fusion style for consistent look across platforms
  - High DPI scaling support

### PDF Processing
- **PyMuPDF (fitz)**: PDF rendering and manipulation
  - Page rendering to images
  - Text insertion
  - Image embedding for signatures
  - PDF creation and saving

### Image Processing
- **Pillow**: Image handling for signature capture

### Architecture

```
FormFlow/
├── main.py                 # Application entry point
├── requirements.txt        # Python dependencies
├── core/
│   ├── __init__.py
│   ├── annotation.py       # Annotation data models (Text, Signature)
│   └── pdf_document.py     # PDF loading, rendering, and saving
├── ui/
│   ├── __init__.py
│   ├── main_window.py      # Main application window
│   ├── toolbar.py          # Toolbar with tools and navigation
│   ├── pdf_viewer.py       # PDF viewing and annotation display
│   └── dialogs/
│       ├── __init__.py
│       ├── text_dialog.py      # Text input/edit dialog
│       └── signature_dialog.py # Signature drawing dialog
└── widgets/
    ├── __init__.py
    ├── annotation_item.py  # Draggable annotation graphics items
    └── drawing_canvas.py   # Canvas for signature drawing
```

### Key Design Patterns
- **MVC-inspired**: Separation of data models (core/), views (ui/), and widgets
- **Signals and Slots**: Qt's event system for loose coupling between components
- **Dataclasses**: Python dataclasses for clean annotation data models

## License

This project is provided as-is for educational and personal use.
