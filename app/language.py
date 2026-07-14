"""Plugin surface a language-specific IDE implements to hook into Base IDE.

To add a language: subclass LanguageProvider, then in MainWindow.__init__
replace `self.language_provider = PlainTextLanguageProvider()` with an
instance of your subclass.

JOT-specific change from BASE: create_highlighter() and run() both gain an
optional `file_path` parameter. BASE only ever hosts one language per fork,
so its LanguageProvider never needed to know which file was active. JOT's
WebLanguageProvider handles six file types through a single provider, so it
needs the extension to route to the right highlighter/validator.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import TYPE_CHECKING, List, Optional

from PyQt6.QtGui import QSyntaxHighlighter, QTextDocument
from PyQt6.QtWidgets import QWidget

from app.highlighters import (
    CSSHighlighter,
    HTMLHighlighter,
    JavaScriptHighlighter,
    JSONHighlighter,
    MarkdownHighlighter,
    XMLHighlighter,
)
from app.renderers import html_with_base, markdown_to_html, validate_json, validate_xml
from app.themes import SyntaxColors

if TYPE_CHECKING:
    from app.terminal import TerminalPane


class LanguageProvider(ABC):
    """Base class for plugging a language into the Base IDE shell."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Display name, e.g. 'Python'. Shown as the editor's language label."""

    @property
    def file_extensions(self) -> List[str]:
        """File extensions this provider handles, e.g. ['.py']. Empty means no association."""
        return []

    def create_highlighter(
        self, document: QTextDocument, syntax_colors: SyntaxColors, file_path: Optional[Path] = None
    ) -> Optional[QSyntaxHighlighter]:
        """Return a QSyntaxHighlighter attached to `document`, or None for plain text."""
        return None

    def create_toolbar_widget(self, parent: QWidget) -> Optional[QWidget]:
        """Return an optional widget added to the toolbar (e.g. a runtime/backend picker)."""
        return None

    @abstractmethod
    def run(self, source: str, terminal: "TerminalPane", file_path: Optional[Path] = None) -> None:
        """Execute `source` (the active editor's full text), writing output to `terminal`."""


class PlainTextLanguageProvider(LanguageProvider):
    """Default provider used by the unmodified skeleton: no execution, no highlighting."""

    @property
    def name(self) -> str:
        return "Plain Text"

    def run(self, source: str, terminal: "TerminalPane", file_path: Optional[Path] = None) -> None:
        terminal.write(source)
        terminal.write("\n[Execution placeholder: implement LanguageProvider.run() for your language]\n")


class WebLanguageProvider(LanguageProvider):
    """Handles HTML, CSS, JavaScript, JSON, XML, and Markdown files.

    Routes by file extension to the matching highlighter and, for .html/.md,
    to a live preview; .css/.js are highlighted only (they're previewed by
    linking them from an .html file); .json/.xml are validated to the
    terminal via the Validate action rather than rendered.
    """

    _HIGHLIGHTERS = {
        ".html": HTMLHighlighter,
        ".htm": HTMLHighlighter,
        ".css": CSSHighlighter,
        ".js": JavaScriptHighlighter,
        ".json": JSONHighlighter,
        ".xml": XMLHighlighter,
        ".md": MarkdownHighlighter,
    }

    @property
    def name(self) -> str:
        return "Web Language"

    @property
    def file_extensions(self) -> List[str]:
        return [".html", ".htm", ".css", ".js", ".json", ".xml", ".md"]

    def create_highlighter(
        self, document: QTextDocument, syntax_colors: SyntaxColors, file_path: Optional[Path] = None
    ) -> Optional[QSyntaxHighlighter]:
        ext = file_path.suffix.lower() if file_path else ".html"
        highlighter_cls = self._HIGHLIGHTERS.get(ext, HTMLHighlighter)
        return highlighter_cls(document, syntax_colors)

    def run(self, source: str, terminal: "TerminalPane", file_path: Optional[Path] = None) -> None:
        """Validate the active file. Only reachable for .json/.xml — MainWindow
        hides the Validate toolbar action for every other extension, since
        HTML/CSS/JS/Markdown have no validation step (they're checked live via
        the preview panel instead).
        """
        if file_path is None:
            terminal.write("Save this file with a .json or .xml extension first.")
            return
        ext = file_path.suffix.lower()
        if ext == ".json":
            terminal.write(validate_json(source))
        elif ext == ".xml":
            terminal.write(validate_xml(source))
        else:
            terminal.write(f"No validator for {ext} files.")

    def handle_preview_request(self, source: str, file_path: Optional[Path]) -> Optional[str]:
        """Custom method (not part of the LanguageProvider ABC) called directly by
        MainWindow when editor content changes. Returns an HTML string for
        PreviewPanel.set_html_content(), or None if this file type has no preview.
        """
        ext = file_path.suffix.lower() if file_path else None
        if ext in (".html", ".htm") or ext is None:
            return html_with_base(source, file_path)
        if ext == ".md":
            return markdown_to_html(source)
        return None
