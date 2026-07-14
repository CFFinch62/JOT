# JOT IDE - Implementation Plan

## Project Overview

**JOT** is a specialized web IDE for editing and previewing HTML, CSS, JavaScript, XML, JSON, and Markdown files. It extends the BASE IDE framework with live preview capabilities using PyQt6's QWebEngineView and integrates a markdown renderer for document preview.

**Target User**: Web developers, content creators editing markdown, config file editors needing validation
**Key Feature**: Split-pane editor with live preview panel showing rendered HTML/CSS/JS and formatted markdown

---

## Architecture Overview

### Technology Stack
- **Framework**: PyQt6 (6.7.0+) — extends BASE IDE
- **Preview Engine**: QWebEngineView (Chromium-based) — ⚠️ **NOT** bundled with PyQt6; requires the separate `PyQt6-WebEngine` package (verified: `import PyQt6.QtWebEngineWidgets` fails on a plain PyQt6 install in this environment). Must be added to `requirements.txt` explicitly.
- **Markdown**: `markdown` library (PyPI)
- **JSON/XML validation**: Python stdlib (`json`, `xml.dom.minidom`) — no extra dependency
- **Base**: BASE IDE framework (fork/extend existing codebase)

### Key Design Decisions

1. **Single Language Provider** — All file types handled by one `WebLanguageProvider` class
   - Detects file type by extension (`.html`, `.css`, `.js`, `.json`, `.xml`, `.md`)
   - Routes rendering logic based on extension

2. **Preview Panel Architecture**
   - Split the main editor area vertically: left = source, right = preview
   - Preview auto-refreshes on editor change (with 500ms debounce to reduce flicker)
   - Toggle preview on/off via menu (View → Toggle Preview)
   - Preview state persisted in settings

3. **Syntax Highlighting**
   - Regex-based highlighters extending `RuleBasedHighlighter` from BASE
   - One highlighter per language (HTML, CSS, JS, JSON, XML, Markdown)
   - Reuse BASE's theme system

4. **Live Reload Strategy**
   - Connect `CodeEditor.textChanged` signal to a debounced slot
   - Debounce prevents excessive re-rendering
   - For HTML files: inject `<base>` tag to resolve relative URLs correctly
   - For Markdown: convert to HTML and display in QWebEngineView

5. **File-type-aware LanguageProvider (interface change from BASE)**
   - In BASE, `LanguageProvider.create_highlighter(document, syntax_colors)` and
     `run(source, terminal)` have no way to know which file is active — BASE only
     ever has one language per fork, so this was never needed.
   - JOT handles 6 file types through *one* provider, so it must know the
     extension. Since JOT owns its own forked copy of `app/language.py` and
     `app/editor.py` (this doesn't affect other IDE forks), **extend both method
     signatures with an optional `file_path` parameter**:
     - `create_highlighter(self, document, syntax_colors, file_path: Optional[Path] = None)`
     - `run(self, source: str, terminal, file_path: Optional[Path] = None)`
   - `app/editor.py`'s `CodeEditor.set_language_provider()` must pass `self.file_path`
     through to `create_highlighter`, and `app/main_window.py`'s `_run_code()` must
     pass `editor.file_path` through to `run()`. Both files move from "reuse as-is"
     to "modify" — see Project Structure below.

---

## Project Structure (Target)

```
JOT/
├── requirements.txt          # Add 'markdown' + 'PyQt6-WebEngine' to BASE's requirements
├── setup.sh                  # Reuse from BASE
├── run.sh                    # Reuse from BASE
├── build.py                  # MODIFY: APP_NAME="JOT", --icon/--add-data for images/
├── main.py                   # MODIFY: set window icon from images/jot_icon.svg
├── LICENSE                   # Reuse from BASE (MIT)
├── .gitignore                # Reuse from BASE
├── README.md                 # JOT-specific documentation (already present)
├── IMPLEMENTATION_PLAN.md    # This file (already present)
├── images/                   # Already present — jot_icon.svg, jot_banner.svg
├── examples/                 # NEW: sample .html/.css/.js/.json/.xml/.md for manual testing
└── app/
    ├── __init__.py
    ├── main_window.py        # MODIFY: Add preview panel, toggle UI, fix new-tab defaults
    ├── editor.py             # MODIFY: pass file_path through to create_highlighter()
    ├── file_browser.py       # Reuse from BASE
    ├── find_replace.py       # Reuse from BASE
    ├── terminal.py           # Reuse from BASE
    ├── themes.py             # Reuse from BASE
    ├── language.py           # MODIFY: add file_path param to ABC; add WebLanguageProvider
    ├── syntax.py             # Reuse from BASE
    ├── preview_panel.py      # NEW: QWebEngineView wrapper
    ├── highlighters.py       # NEW: HTML, CSS, JS, JSON, XML, MD highlighters
    └── renderers.py          # NEW: Conversion logic (MD→HTML, JS execution, etc.)
```

---

## Implementation Phases

### Phase 1: Project Setup (Foundational)

**Goal**: Fork BASE framework into JOT directory structure with dependencies

#### Tasks:

1. **Copy BASE Framework**
   - Copy all files from BASE directory to JOT (excluding `venv/`, `__pycache__/`, `build/`, `dist/`) — do **not** overwrite the `images/`, `README.md`, or `IMPLEMENTATION_PLAN.md` that already exist in JOT
   - Preserve directory structure
   - Update `build.py`: change `APP_NAME = "BaseIDE"` to `APP_NAME = "JOT"` (note: BASE's actual constant has no space — verify against the real file, not assumed text)
   - Update `app/main_window.py`: replace every "Base IDE" occurrence — window title (`__init__`), `_update_title()`, and the `_show_about()` title/body text (currently describes "a beginner-friendly IDE for learning and teaching Base" — rewrite for JOT's actual purpose)
   - Update `main.py`: `app.setApplicationName("JOT")`, `app.setOrganizationName(...)`, and set the window icon from `images/jot_icon.svg` (follow the pattern used by the sibling LUNA fork: `app.setWindowIcon(QIcon(str(icon_path)))` before `MainWindow()` is constructed)

2. **Update Dependencies**
   - Edit `requirements.txt`:
     ```
     PyQt6>=6.7.0
     PyQt6-WebEngine>=6.7.0
     pyinstaller>=6.0.0
     markdown>=3.4.0
     ```
   - `PyQt6-WebEngine` is required for `QWebEngineView` — it is a separate PyPI package from `PyQt6` and is not installed by default (confirmed by testing `import PyQt6.QtWebEngineWidgets` against the system PyQt6 install, which fails). Omitting it will make Phase 3 fail at import time.

3. **Icon & Packaging Wiring**
   - `images/jot_icon.svg` and `images/jot_banner.svg` already exist — only SVGs, no PNG/ICO. PyInstaller's `--icon` flag needs a `.ico` (Windows) or `.icns` (macOS); on Linux it's mostly cosmetic. Generate a PNG from the SVG (e.g. via `rsvg-convert`, `inkscape`, or Qt's own `QIcon`/`QPixmap` rendering) if a suitable converter is available, otherwise omit `--icon` for v1 and revisit later — don't let a missing icon file break the build.
   - Update `build.py`'s `get_args()`: add `"--add-data", f"images/jot_icon.svg{sep}images"` and the same for `jot_banner.svg` (paths differ from LUNA's convention, which keeps icons at the project root — JOT keeps them under `images/`, so adjust the runtime lookup path in `main.py` to match)

4. **Test BASE Functionality**
   - Run `./run.sh` to verify the forked skeleton still works in the JOT folder
   - Confirm venv creates, dependencies install (including `PyQt6-WebEngine`), and the app launches with a plain text editor and JOT's window title/icon

---

### Phase 2: Syntax Highlighters (Language Support)

**Goal**: Add regex-based syntax highlighting for all supported formats

#### New File: `app/highlighters.py`

Create syntax highlighter classes for each language:

```python
# HTMLHighlighter(RuleBasedHighlighter)
#   - Highlight tags, attributes, strings, comments
#   - Rules for: <, >, =, attribute names, quoted strings, <!-- -->
#
# CSSHighlighter(RuleBasedHighlighter)
#   - Highlight selectors, properties, values, units, comments
#   - Rules for: { }, :, ;, @, units, color hex, /* */
#
# JavaScriptHighlighter(RuleBasedHighlighter)
#   - Highlight keywords, functions, strings, comments
#   - Rules for: keywords (var, let, const, function, etc.), strings, //, /* */
#
# JSONHighlighter(RuleBasedHighlighter)
#   - Highlight keys, values, braces, brackets, colons
#   - Rules for: { }, [ ], :, "key", numbers, booleans, null
#
# XMLHighlighter(RuleBasedHighlighter)
#   - Similar to HTML but stricter XML rules
#   - Highlight tags, attributes, CDATA, processing instructions
#
# MarkdownHighlighter(RuleBasedHighlighter)
#   - Highlight headers, emphasis, links, code blocks, lists
#   - Rules for: #, *, **, ``, [link](), **bold**, *italic*
```

**Implementation Details:**
- Each class should have ~10-15 regex rules
- Use BASE's `HighlightRule` dataclass and `RuleBasedHighlighter` base
- Colors come from theme (SyntaxColors) — no hardcoding
- See BASE's syntax.py for pattern examples

---

### Phase 3: Preview Panel (Core Feature)

**Goal**: Add live preview rendering to the IDE

#### New File: `app/preview_panel.py`

Create `PreviewPanel` class extending `QWidget`:

```python
class PreviewPanel(QWidget):
    """
    Displays rendered preview of web/markdown content.
    - Uses QWebEngineView for HTML/CSS/JS
    - Auto-refreshes on content change (debounced)
    """
    
    def __init__(self, parent=None):
        # Layout: QWebEngineView (full)
        self.web_view = QWebEngineView()
        
    def set_html_content(self, html: str, base_path: str) -> None:
        """Display HTML with correct base path for relative resources."""
        # Inject <base href="file:///path/"> to resolve relative URLs
        
    def set_markdown_content(self, markdown_text: str) -> None:
        """Convert markdown to HTML and display."""
        # Use markdown library to convert
        # Wrap in minimal HTML shell
        
    def clear(self) -> None:
        """Clear preview."""
```

**Key Methods:**
- `set_html_content(html, base_path)` — Render HTML with base path for asset resolution
- `set_markdown_content(md_text)` — Convert MD to HTML and render
- `clear()` — Clear display

---

### Phase 4: Renderers (Conversion Logic)

**Goal**: Implement content transformation for preview

#### New File: `app/renderers.py`

```python
def markdown_to_html(markdown_text: str) -> str:
    """Convert markdown to HTML using markdown library."""
    # markdown.markdown(markdown_text, extensions=['tables', 'fenced_code'])
    
def html_with_base(html: str, file_path: Path) -> str:
    """Inject <base href> tag into HTML for relative asset resolution."""
    # Insert <base href="file:///path/to/file/"> into <head>
    # If file_path is None (unsaved buffer), skip injection — there's no
    # directory to resolve relative URLs against
    
def wrap_html(content: str, title: str = "Preview") -> str:
    """Wrap raw HTML/CSS/JS in minimal <html> shell if needed."""
    # If content is just <style> or <script>, wrap in full document

def validate_json(text: str) -> str:
    """Validate JSON with the stdlib `json` module; return a pretty-printed
    result or a formatted error message with line/column, for display in
    the terminal. No new dependency — json is stdlib."""

def validate_xml(text: str) -> str:
    """Validate XML with stdlib `xml.dom.minidom`; return a pretty-printed
    result or a formatted error message. No new dependency — xml is stdlib."""
```

---

### Phase 5: Language Provider (Main Integration)

**Goal**: Create unified WebLanguageProvider handling all file types

#### Modify File: `app/language.py`

**Prerequisite — widen the ABC first.** BASE's `LanguageProvider.create_highlighter(document, syntax_colors)`
and `run(source, terminal)` have no `file_path` parameter because BASE only ever
handles one language per fork. JOT handles 6 extensions through a single provider,
so it needs to know which file is active. Since JOT owns its own forked copy of
this file, widen both signatures on the ABC (and on `PlainTextLanguageProvider`,
which stays as the harmless do-nothing fallback):

```python
class LanguageProvider(ABC):
    def create_highlighter(
        self, document: QTextDocument, syntax_colors: SyntaxColors,
        file_path: Optional[Path] = None,
    ) -> Optional[QSyntaxHighlighter]:
        return None

    @abstractmethod
    def run(self, source: str, terminal: "TerminalPane", file_path: Optional[Path] = None) -> None:
        ...
```

This requires two call-site updates elsewhere (tracked in Phase 6 / editor.py):
- `app/editor.py`'s `CodeEditor.set_language_provider()` must call
  `provider.create_highlighter(self.document(), syntax_colors, self.file_path)`
- `app/main_window.py`'s `_run_code()` must call
  `self.language_provider.run(editor.toPlainText(), self.terminal, editor.file_path)`

Add new class `WebLanguageProvider(LanguageProvider)`:

```python
class WebLanguageProvider(LanguageProvider):
    """
    Handles HTML, CSS, JS, JSON, XML, Markdown files.
    - Detects type by extension (from file_path; falls back to HTML for
      unsaved/untitled buffers, since that's the most common starting point)
    - Routes to correct highlighter
    - Delegates preview rendering to PreviewPanel
    """
    
    @property
    def name(self) -> str:
        return "Web Language"
    
    @property
    def file_extensions(self) -> List[str]:
        return ['.html', '.css', '.js', '.json', '.xml', '.md']
    
    def create_highlighter(self, document, syntax_colors, file_path=None):
        # Look up file_path.suffix.lower() in a {ext: HighlighterClass} map
        # Default to HTMLHighlighter when file_path is None (new/untitled tab)
        
    def run(self, source: str, terminal, file_path=None):
        # For HTML/CSS/JS: no-op message (preview handles rendering)
        # For .json: validate_json(source) -> terminal.write(...)
        # For .xml: validate_xml(source) -> terminal.write(...)
        # For .md: output message "Markdown preview enabled"
        # file_path=None (untitled buffer): write a message asking the user
        # to save with an extension first, since type can't be inferred
        
    def handle_preview_request(self, source: str, file_path: Optional[Path]) -> str:
        # Custom method, NOT part of the LanguageProvider ABC — called directly
        # by MainWindow (not through the base interface) when content changes.
        # Routes to renderers based on file_path.suffix; returns HTML string
        # for PreviewPanel.set_html_content(), or None/"" if the type has no
        # preview (e.g. unrecognized extension) so MainWindow can hide the panel.
```

---

### Phase 6: Main Window Integration

**Goal**: Connect preview panel to editor, add UI controls

#### Modify File: `app/main_window.py`

1. **Add preview panel to layout — one global panel, not per-tab, full window height**
   - `self.tabs` is a single `QTabWidget` where each tab is one `CodeEditor`.
     JOT uses **one shared `PreviewPanel`** that always reflects the *currently
     active tab*, not a panel per tab — this matches the plan's own "Tab
     changed → update preview" signal wiring below, and avoids spinning up an
     expensive `QWebEngineView` (a full Chromium instance) per open file.
   - Final layout (revised after a manual pass — the console is low-value
     real estate and shouldn't eat into the preview's vertical space):
     the console sits **only below the editor**, not the full window width,
     and the preview pane runs the **full window height** beside it. There is
     no "console on the right" option — BASE's `_set_console_position()` /
     `console_below_action` / `console_right_action` are removed entirely,
     since a fixed position is the whole point here.
   - Structure: `self.editor_terminal_splitter` (`QSplitter`, vertical) holds
     `self.tabs` then `self.terminal`. `self.content_splitter` (`QSplitter`,
     horizontal — repurposed from BASE's vertical tabs+terminal splitter)
     holds `self.editor_terminal_splitter` then `self.preview_panel`. Both
     `window/content_splitter` and the new `window/editor_terminal_splitter`
     settings keys persist their sizes.
   - Terminal label text is "CONSOLE" (not BASE's "CONSOLE / TERMINAL" — JOT
     has no REPL/terminal semantics, it's purely a Run/validation output log).

2. **Add preview toggle**
   - Menu: View → Toggle Preview (Ctrl+Shift+P)
   - Saves state to QSettings
   - Toggling calls `self.preview_panel.setVisible(...)`, same pattern as the
     existing `toggle_browser_action`/`toggle_terminal_action` in `_setup_menus()`

3. **Connect signals**
   - In both `_create_new_tab()` and `_open_file()` (both places a `CodeEditor`
     is constructed), connect `editor.textChanged` to a debounced slot that
     restarts a single `QTimer.singleShot`-style timer targeting `_update_preview()`
   - `_on_tab_changed()` (already exists — currently updates title/cursor/find-replace)
     → also call `_update_preview()` immediately (no debounce) so switching tabs
     doesn't show stale content
   - Theme changed → `_apply_theme()` (already exists) → also refresh preview
     background if the preview wraps content in a themed HTML shell

4. **Fix new-tab defaults inherited from BASE**
   - `_create_new_tab()` currently hardcodes tab name `"untitled.py"` and initial
     text `"# Start typing here\n"` — both leftover from BASE's Python-flavored
     skeleton (verified in `BASE/app/main_window.py`). Change to something
     JOT-appropriate, e.g. tab name `"untitled.html"` and empty (or minimal HTML
     boilerplate) initial text — `# Start typing here` is a Python comment and
     isn't valid in any of JOT's 6 languages.

4. **Debounce logic**
   - Use `QTimer.singleShot(500ms)` to debounce preview updates
   - Prevents flicker on rapid typing

5. **Language provider initialization**
   - Replace `self.language_provider = PlainTextLanguageProvider()`
   - With: `self.language_provider = WebLanguageProvider()`

---

### Phase 7: Configuration & Persistence

**Goal**: Save preview state and settings across sessions

#### Modify File: `app/main_window.py` (continued)

1. **Settings keys**
   - `preview_visible` (bool) — default True
   - `preview_width_ratio` (float) — default 0.5
   - Persist splitter geometry via existing `QSettings`

2. **Restore on launch**
   - Load `preview_visible` setting
   - Restore splitter sizes from settings

---

### Phase 8: Testing & Polish

**Goal**: Validate all file types work end-to-end

#### Test Cases:

1. **HTML**
   - Create new `.html` file
   - Type `<h1>Hello</h1>`
   - Verify: preview shows heading rendered
   - Test: relative CSS/JS imports work

2. **CSS**
   - Create `.css` file
   - Type CSS rule
   - Verify: syntax highlighting works

3. **JavaScript**
   - Create `.js` file
   - Type `console.log("test")`
   - Verify: syntax highlighting, no execution errors

4. **JSON**
   - Create `.json` file
   - Type valid/invalid JSON
   - Verify: highlighting works, validation message in terminal

5. **XML**
   - Create `.xml` file
   - Type XML structure
   - Verify: syntax highlighting

6. **Markdown**
   - Create `.md` file
   - Type markdown: `# Title`, `**bold**`, `[link](url)`
   - Verify: preview renders formatted output

7. **Multi-file project**
   - Create `index.html` + `style.css` + `script.js`
   - Link CSS/JS from HTML
   - Verify: preview shows working page

---

## Implementation Checklist

### Phase 1: Setup
- [ ] Copy BASE to JOT
- [ ] Update build.py APP_NAME
- [ ] Update main_window.py title
- [ ] Update requirements.txt
- [ ] Verify `./run.sh` works

### Phase 2: Highlighters
- [ ] Create highlighters.py
- [ ] Implement HTMLHighlighter
- [ ] Implement CSSHighlighter
- [ ] Implement JavaScriptHighlighter
- [ ] Implement JSONHighlighter
- [ ] Implement XMLHighlighter
- [ ] Implement MarkdownHighlighter

### Phase 3: Preview Panel
- [ ] Create preview_panel.py
- [ ] Implement PreviewPanel class
- [ ] Implement set_html_content()
- [ ] Implement set_markdown_content()
- [ ] Implement clear()

### Phase 4: Renderers
- [ ] Create renderers.py
- [ ] Implement markdown_to_html()
- [ ] Implement html_with_base()
- [ ] Implement wrap_html()
- [ ] Implement validate_json()
- [ ] Implement validate_xml()

### Phase 5: Language Provider
- [ ] Widen `LanguageProvider.create_highlighter()` and `run()` ABC signatures with `file_path` param
- [ ] Add WebLanguageProvider to language.py
- [ ] Implement name property
- [ ] Implement file_extensions property
- [ ] Implement create_highlighter() (extension → highlighter map, default to HTML)
- [ ] Implement run() (JSON/XML validate, HTML/CSS/JS/MD messages)
- [ ] Implement handle_preview_request()

### Phase 6: Main Window
- [ ] Modify editor.py: pass `self.file_path` through `set_language_provider()`
- [ ] Modify main_window.py layout: nested horizontal splitter (tabs + preview_panel) inside content_splitter
- [ ] Add preview toggle menu item
- [ ] Implement debounced preview update
- [ ] Connect signals (textChanged per-editor, tabChanged, themeChanged)
- [ ] Fix `_create_new_tab()` defaults (tab name, initial text) — remove Python-specific leftovers
- [ ] Replace language provider initialization
- [ ] Update `_run_code()` to pass `editor.file_path` to `language_provider.run()`
- [ ] Replace all "Base IDE" strings in window title / About dialog with JOT text
- [ ] Set window icon from `images/jot_icon.svg` in main.py

### Phase 7: Settings
- [ ] Add preview_visible to QSettings
- [ ] Add preview_width_ratio to QSettings
- [ ] Persist/restore splitter state

### Phase 8: Testing
- [ ] Test HTML rendering
- [ ] Test CSS syntax highlighting
- [ ] Test JS syntax highlighting
- [ ] Test JSON validation
- [ ] Test XML syntax highlighting
- [ ] Test Markdown rendering
- [ ] Test multi-file projects
- [ ] Test preview toggle
- [ ] Test theme switching

---

## Key Dependencies & Imports

### New Imports Needed

```python
# In preview_panel.py
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWidgets import QWidget, QVBoxLayout

# In renderers.py
import markdown

# In language.py
from pathlib import Path
from typing import Optional
from app.highlighters import (
    HTMLHighlighter, CSSHighlighter, JavaScriptHighlighter,
    JSONHighlighter, XMLHighlighter, MarkdownHighlighter
)
from app.renderers import markdown_to_html, html_with_base, validate_json, validate_xml
# Note: language.py does NOT need to import preview_panel.py — MainWindow owns
# the PreviewPanel instance and calls WebLanguageProvider.handle_preview_request()
# directly; keeping PreviewPanel out of language.py avoids a needless import of
# the heavyweight QWebEngineView module into every code path that touches
# language.py (e.g. plain highlighter-only tests).

# In main_window.py
from PyQt6.QtCore import QTimer
from app.language import WebLanguageProvider
from app.preview_panel import PreviewPanel
```

---

## Known Constraints & Design Notes

1. **PyQt6-WebEngine is a separate package** — `QWebEngineView` lives in
   `PyQt6.QtWebEngineWidgets`, shipped by the `PyQt6-WebEngine` PyPI package,
   not `PyQt6` itself. Confirmed by testing in this environment: `PyQt6` 6.6.1
   is installed but `import PyQt6.QtWebEngineWidgets` raises `ModuleNotFoundError`.
   Must be in `requirements.txt` (see Phase 1).

2. **QtWebEngine must be imported before `QApplication` is constructed** — a
   well-known PyQt/PySide gotcha: `QtWebEngineWidgets` (or `QtWebEngineQuick`)
   has to be imported before the `QApplication` instance is created, or Qt
   raises a runtime error. `main.py` already imports `app.main_window` (which
   will transitively import `preview_panel.py`) at module level, *before*
   `QApplication(sys.argv)` is called inside `main()` — so this works as long
   as the `QWebEngineView` import stays at module level in `preview_panel.py`
   and isn't deferred into a function/method body. Don't lazy-import it.

3. **JavaScript Execution Context**
   - QWebEngineView runs JS in a sandboxed environment (Chromium)
   - File URLs may have CORS restrictions
   - External resources (CDNs) work fine
   - Local file imports need proper `<base>` tag handling

4. **Preview Performance**
   - Debounce prevents lag on rapid typing
   - Large HTML files (>1MB) may show lag in preview
   - Consider adding "Preview Enabled" toggle for performance-sensitive users

5. **Security**
   - QWebEngineView is sandboxed; malicious JS in edited files cannot escape
   - Safe for editing untrusted HTML/JS

6. **Platform Support**
   - Linux: Works fine (verified in this dev environment — a real X display is
     present and a plain `QApplication` launches successfully with the `xcb`
     platform plugin; PyQt6-WebEngine itself still needs to be installed and
     smoke-tested once added to the venv)
   - macOS: Should work (PyQt6 universal)
   - Windows: Should work (QWebEngineView available)
   - Chromium-based QtWebEngine can be picky about sandboxing when run as
     root or in restrictive containers — if the preview panel crashes on
     launch, try `QTWEBENGINE_DISABLE_SANDBOX=1` as a diagnostic (not a
     permanent fix; only for narrowing down the cause)

---

## Success Criteria

- ✅ All 6 file types (.html, .css, .js, .json, .xml, .md) can be opened and edited
- ✅ Syntax highlighting works for all types
- ✅ HTML/CSS/JS renders in live preview with 500ms debounce
- ✅ Markdown renders as formatted HTML in preview
- ✅ Preview toggle works via menu
- ✅ Settings persist across app restart
- ✅ No crashes on syntax errors in source files
- ✅ Multi-file projects work (CSS/JS linked in HTML render correctly)

---

## Estimated Effort Breakdown

| Phase | Task | Estimated Time |
|-------|------|-----------------|
| 1 | Project Setup (incl. `PyQt6-WebEngine` install + icon wiring) | 30 min |
| 2 | Syntax Highlighters | 1-2 hours |
| 3 | Preview Panel | 45 min |
| 4 | Renderers (incl. JSON/XML validation) | 45 min |
| 5 | Language Provider (incl. ABC signature widening) | 1-1.5 hours |
| 6 | Main Window Integration (incl. splitter wiring, new-tab defaults) | 2-3 hours |
| 7 | Settings & Persistence | 30 min |
| 8 | Testing & Polish | 1-2 hours |
| **Total** | | **7-11 hours** |

---

## Notes for Building Agent

**When implementing:**

1. Follow the phase order strictly — each phase depends on prior work
2. Test after each phase before moving to next
3. Use the existing BASE framework code as a template (syntax.py, language.py, main_window.py)
4. All new code should follow BASE's style: type hints, docstrings, clear structure
5. Do not break existing BASE functionality — treat it as a library
6. For regex patterns in highlighters, start simple and add complexity iteratively
7. File paths should always be `Path` objects, not strings
8. Use `QSettings` for all persistence (already set up in BASE)

**Common pitfalls to avoid:**

- Don't hardcode colors in highlighters — always get from `SyntaxColors`
- Don't forget the debounce delay on preview updates (500ms)
- Don't forget `<base>` tag injection for HTML file resolution
- Test on actual files, not just in-memory (path resolution issues are real)
- Check that preview panel clears when switching to non-web files
- Don't import `QWebEngineView` lazily inside a function — it must be a
  module-level import so it executes before `QApplication` is constructed
- Remember `create_highlighter()` and `run()` gain a `file_path` parameter on
  JOT's forked `LanguageProvider` ABC — update both `editor.py`'s call site
  and `main_window.py`'s `_run_code()` to actually pass it through, or the
  provider will never know which of the 6 languages is active
- `PyQt6-WebEngine` must be in `requirements.txt` — plain `PyQt6` does not
  include it

---

## References

- BASE IDE Framework: [BASE README](../BASE/README.md)
- PyQt6 QWebEngineView: https://doc.qt.io/qt-6/qwebengineview.html
- Markdown-py: https://python-markdown.github.io/
- PyQt6 Themes: [themes.py](../BASE/app/themes.py)
