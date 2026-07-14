from PyQt6.QtGui import QColor, QFont
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QPlainTextEdit, QToolButton, QVBoxLayout, QWidget


class TerminalPane(QWidget):
    """Read-only console output panel with a header bar (label + clear button)."""

    def __init__(self, parent=None):
        super().__init__(parent)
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

    def write(self, text: str) -> None:
        self.output.appendPlainText(text)

    def clear(self) -> None:
        self.output.clear()

    def apply_theme(self, theme) -> None:
        self.setStyleSheet(
            f"QWidget {{ background-color: {theme.terminal_background}; color: {theme.terminal_foreground}; }}"
            f"#consoleHeader {{ background-color: {theme.panel_background}; border-bottom: 1px solid {theme.panel_border}; }}"
            f"#consoleHeader QLabel {{ background: transparent; color: {theme.foreground}; font-weight: bold; }}"
            f"QToolButton {{ background-color: transparent; color: {theme.foreground}; border: none; padding: 2px 6px; }}"
            f"QToolButton:hover {{ background-color: {theme.button_hover}; border-radius: 3px; }}"
            f"QPlainTextEdit {{ background-color: {theme.terminal_background}; color: {theme.terminal_foreground}; border: 1px solid {theme.panel_border}; }}"
        )
        palette = self.output.palette()
        palette.setColor(self.output.backgroundRole(), QColor(theme.terminal_background))
        palette.setColor(self.output.foregroundRole(), QColor(theme.terminal_foreground))
        self.output.setPalette(palette)
