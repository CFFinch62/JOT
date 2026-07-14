"""Live preview panel: renders HTML/CSS/JS and converted Markdown via QWebEngineView.

QWebEngineView must be imported at module level (not lazily inside a
function) so the import happens before QApplication is constructed in
main.py — Qt requires QtWebEngineWidgets to be imported before the
QApplication instance exists.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from PyQt6.QtCore import QUrl, pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWebEngineCore import QWebEnginePage
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWidgets import QVBoxLayout, QWidget


class _ErrorCapturingPage(QWebEnginePage):
    """QWebEnginePage that forwards JS errors (uncaught exceptions and
    console.error calls) to js_error — Chromium reports both the same way,
    via javaScriptConsoleMessage with ErrorMessageLevel. console.log/warn are
    intentionally not forwarded to keep the console free of routine noise;
    only errors are surfaced, similar to a DevTools console badge.
    """

    js_error = pyqtSignal(str)

    def javaScriptConsoleMessage(self, level, message, lineNumber, sourceID):
        if level != QWebEnginePage.JavaScriptConsoleMessageLevel.ErrorMessageLevel:
            return
        # sourceID is the base directory URL passed to setHtml(), not the
        # edited file itself (JOT previews unsaved editor text, not the file
        # on disk) — showing it would misleadingly look like a filename.
        suffix = f" (line {lineNumber})" if lineNumber else ""
        self.js_error.emit(f"[JS Error] {message}{suffix}")


class PreviewPanel(QWidget):
    """Displays a rendered preview of web/markdown content in a QWebEngineView."""

    js_error = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.web_view = QWebEngineView(self)
        self._page = _ErrorCapturingPage(self.web_view)
        self._page.js_error.connect(self.js_error)
        self.web_view.setPage(self._page)
        layout.addWidget(self.web_view)

    def apply_theme(self, theme) -> None:
        """Background shown behind blank/transparent preview content — new
        tabs, the "no preview" message, and clear(). Pages with their own
        background CSS (i.e. any real rendered HTML/Markdown) render that
        instead and are unaffected; this only fills in when nothing does.
        """
        self._page.setBackgroundColor(QColor(theme.editor_background))

    def set_html_content(self, html: str, base_path: Optional[Path] = None) -> None:
        """Display HTML, resolving relative assets against base_path's directory."""
        if base_path is not None:
            base_url = QUrl.fromLocalFile(str(base_path.resolve().parent) + "/")
            self.web_view.setHtml(html, base_url)
        else:
            self.web_view.setHtml(html)

    def clear(self) -> None:
        self.web_view.setHtml("")
