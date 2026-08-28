from PyQt6.QtGui import QColor, QFont
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QPlainTextEdit, QToolButton, QVBoxLayout, QWidget


class TerminalPane(QWidget):
    """Read-only console output panel with a header bar (label + clear button)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._theme = None
        self._fg_override = ""
        self._bg_override = ""

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.header = QWidget()
        self.header.setObjectName("consoleHeader")
        header_layout = QHBoxLayout(self.header)
        header_layout.setContentsMargins(6, 3, 6, 3)
        header_layout.setSpacing(4)

        self.label = QLabel("CONSOLE")
        header_layout.addWidget(self.label)
        header_layout.addStretch(1)

        self.clear_button = QToolButton()
        self.clear_button.setText("Clear")
        self.clear_button.setAutoRaise(True)
        self.clear_button.setToolTip("Clear console output")
        self.clear_button.clicked.connect(self.clear)
        header_layout.addWidget(self.clear_button)

        layout.addWidget(self.header)

        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.output.setFont(QFont("JetBrains Mono", 10))
        layout.addWidget(self.output, stretch=1)

    def apply_settings(self, settings) -> None:
        """Apply an app.settings.TerminalSettings to this console pane."""
        font = QFont(settings.font_family, settings.font_size)
        self.output.setFont(font)
        self._fg_override = settings.foreground_color
        self._bg_override = settings.background_color
        if self._theme is not None:
            self.apply_theme(self._theme)

    def write(self, text: str) -> None:
        self.output.appendPlainText(text)

    def clear(self) -> None:
        self.output.clear()

    def apply_theme(self, theme) -> None:
        self._theme = theme
        bg = self._bg_override or theme.terminal_background
        fg = self._fg_override or theme.terminal_foreground
        self.setStyleSheet(
            f"QWidget {{ background-color: {bg}; color: {fg}; }}"
            f"#consoleHeader {{ background-color: {theme.panel_background}; border-bottom: 1px solid {theme.panel_border}; }}"
            f"#consoleHeader QLabel {{ background: transparent; color: {theme.foreground}; font-weight: bold; }}"
            f"QToolButton {{ background-color: transparent; color: {theme.foreground}; border: none; padding: 2px 6px; }}"
            f"QToolButton:hover {{ background-color: {theme.button_hover}; border-radius: 3px; }}"
            f"QPlainTextEdit {{ background-color: {bg}; color: {fg}; border: 1px solid {theme.panel_border}; }}"
        )
        palette = self.output.palette()
        palette.setColor(self.output.backgroundRole(), QColor(bg))
        palette.setColor(self.output.foregroundRole(), QColor(fg))
        self.output.setPalette(palette)
