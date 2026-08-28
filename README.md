# JOT IDE

A lightweight, web-focused IDE for editing and previewing HTML, CSS, JavaScript, XML, JSON, and Markdown files with live preview capabilities.

## Features

- **Multi-format editing**: HTML, CSS, JavaScript, JSON, XML, Markdown
- **Live preview**: Split-pane view with real-time rendering of HTML/CSS/JS and formatted markdown
- **Syntax highlighting**: Color-coded syntax for all supported formats
- **File browser**: Navigate and open files with ease
- **Find/Replace**: Search across active file
- **Theme support**: Dark/light themes with custom color schemes (inherited from BASE IDE)
- **Persisted state**: Window size, splitter layout, theme preference saved across restarts

## Built On

JOT extends the [BASE IDE](../BASE/README.md) framework, inheriting its clean architecture and extensibility.

## Quick Start

```bash
cd /path/to/JOT
./run.sh
```

`run.sh` creates `venv/` and installs requirements automatically on first run, then launches the app.

## Building a Standalone Binary

```bash
source venv/bin/activate
python build.py
```

Produces a self-contained app in `dist/JOT/` via PyInstaller.

## Project Structure

```
JOT/
├── app/
│   ├── main_window.py        # Main IDE window with preview panel integration
│   ├── editor.py             # Core text editor widget (passes file_path to the highlighter)
│   ├── file_browser.py       # File navigation
│   ├── find_replace.py       # Search dialog
│   ├── language.py           # WebLanguageProvider handles all formats
│   ├── preview_panel.py      # QWebEngineView wrapper for rendering
│   ├── highlighters.py       # Syntax highlighters for each format
│   ├── renderers.py          # Content conversion (Markdown→HTML, JSON/XML validation, etc.)
│   ├── syntax.py             # Base syntax highlighter class (BASE)
│   ├── themes.py             # Theme system (BASE)
│   └── terminal.py           # Console panel (BASE)
├── images/                   # jot_icon.svg, jot_banner.svg (window icon, About dialog)
├── examples/                 # Sample .html/.css/.js/.json/.xml/.md files for manual testing
├── IMPLEMENTATION_PLAN.md    # Detailed build instructions for agents
├── README.md                 # This file
├── LICENSE                   # MIT
├── requirements.txt          # Dependencies: PyQt6, PyQt6-WebEngine, markdown
├── run.sh                    # Launch script
├── setup.sh                  # Environment setup
├── build.py                  # PyInstaller build config
└── main.py                   # Entry point
```

## Usage Examples

### Editing an HTML file with live preview
1. File → Open (or drag file into browser)
2. Open an `.html` file
3. Preview panel appears on right
4. Edit HTML; preview updates automatically
5. Link CSS/JS files normally; they render in preview

### Markdown documentation
1. Create or open a `.md` file
2. Preview shows formatted markdown (headings, lists, emphasis, links, code blocks)
3. Edit in left pane, see formatted output in right pane

### JSON/XML validation
1. Open `.json` or `.xml` file
2. Syntax highlighting shows structure
3. Errors printed to console/terminal

## Dependencies

- Python 3.8+
- PyQt6 (6.7.0+) — provides the base GUI toolkit
- PyQt6-WebEngine (6.7.0+) — provides `QWebEngineView`; **not** bundled with PyQt6, must be installed separately
- markdown (3.4.0+) — renders markdown to HTML
- pyinstaller (6.0.0+) — builds standalone binary
- `json` / `xml.dom.minidom` (Python stdlib) — JSON/XML validation, no extra install

All installed via `run.sh` → `setup.sh` → `pip install -r requirements.txt`

## Architecture Notes

### Language Provider
All file types are handled by a single `WebLanguageProvider` class that:
- Detects file type by extension
- Routes to appropriate syntax highlighter
- Delegates preview rendering to `PreviewPanel`

### Preview Panel
A single shared `PreviewPanel` sits beside the tab area (not one per tab) and
always reflects the currently active tab — switching tabs refreshes it rather
than each tab owning its own `QWebEngineView`. Uses `QWebEngineView`
(Chromium-based) to render:
- HTML with CSS and JavaScript execution
- Markdown converted to HTML
- Proper handling of relative asset paths via `<base>` tag injection

### Debounced Updates
Preview updates are debounced (500ms) to prevent flicker during rapid typing.

## Customization

### Adding a new file type

1. **Highlighter**: Add a new class to `app/highlighters.py` extending `RuleBasedHighlighter`
2. **Renderer**: Add conversion logic to `app/renderers.py` if needed
3. **Language Provider**: Update `WebLanguageProvider.file_extensions` and routing logic

### Changing theme colors

Themes are JSON files in `themes/`, picked from the Theme menu or Edit →
Preferences → Theme — not hardcoded in `app/themes.py` anymore. Drop your
own `<name>.json` into `~/.config/jot_ide/themes/` to add a custom one;
any color field you don't specify falls back to the Dark theme's value.

## Limitations & Known Issues

- JavaScript execution is sandboxed (Chromium security model) — local file imports may require workarounds
- Very large files (>1MB) may show lag in live preview
- External resource loading (CDNs) works; local file imports need proper base path handling

## License

MIT — see [LICENSE](LICENSE).

## For Developers

See [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md) for detailed build and architecture documentation.
