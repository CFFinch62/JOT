from pathlib import Path
from typing import Optional

from PyQt6.QtCore import QSettings, Qt, QTimer
from PyQt6.QtGui import QKeySequence
from PyQt6.QtWidgets import (
    QFileDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QSplitter,
    QStatusBar,
    QTabWidget,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from app.editor import CodeEditor
from app.file_browser import FileBrowserWidget
from app.find_replace import FindReplaceDialog
from app.language import LanguageProvider, WebLanguageProvider
from app.preview_panel import PreviewPanel
from app.settings import SettingsManager
from app.settings_dialog import SettingsDialog
from app.terminal import TerminalPane
from app.themes import ThemeManager

_NO_PREVIEW_HTML = (
    "<body style='font-family:sans-serif;color:#888;padding:2rem;'>"
    "<p>No live preview for this file type.</p>"
    "<p>Link .css/.js files from an .html file to preview them together.</p>"
    "</body>"
)

_VALIDATABLE_EXTENSIONS = {".json", ".xml"}


class MainWindow(QMainWindow):
    """Generic IDE shell with menu, toolbar, file browser, editors, and console."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("JOT")
        self.theme_manager = ThemeManager(self)
        self.language_provider: LanguageProvider = WebLanguageProvider()
        self._settings = QSettings("JOT", "JOT")
        self.settings_manager = SettingsManager()
        self._setup_ui()
        self._setup_menus()
        self._setup_toolbar()
        self._setup_statusbar()
        self._setup_connections()
        self._apply_theme(self.theme_manager.current_theme_name())
        self._create_new_tab()
        self.resize(1400, 900)
        self._restore_window_state()

    def _setup_ui(self) -> None:
        central = QWidget(self)
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        layout.addWidget(self.splitter)

        self.file_browser = FileBrowserWidget(self, self.settings_manager)
        self.file_browser.setMinimumWidth(260)
        self.file_browser.request_open.connect(self._open_file_path)
        self.splitter.addWidget(self.file_browser)

        self.tabs = QTabWidget(self)
        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(True)
        self.tabs.tabCloseRequested.connect(self._close_tab)
        self.tabs.currentChanged.connect(self._on_tab_changed)

        self.terminal = TerminalPane(self)
        self.terminal.setMinimumHeight(160)
        self.terminal.apply_settings(self.settings_manager.settings.terminal)
        self.terminal.hide()  # Hidden until Validate is used or a JS error occurs.

        # Editor above its console — console is only ever as wide as the
        # editor, never the full window (that's the preview pane's job).
        self.editor_terminal_splitter = QSplitter(Qt.Orientation.Vertical)
        self.editor_terminal_splitter.setChildrenCollapsible(False)
        self.editor_terminal_splitter.addWidget(self.tabs)
        self.editor_terminal_splitter.addWidget(self.terminal)
        self.editor_terminal_splitter.setStretchFactor(0, 1)
        self.editor_terminal_splitter.setStretchFactor(1, 0)

        self.preview_panel = PreviewPanel(self)
        self.preview_panel.js_error.connect(self._on_js_error)

        # Preview runs the full height of the window, beside the editor+console column.
        self.content_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.content_splitter.setChildrenCollapsible(False)
        self.content_splitter.addWidget(self.editor_terminal_splitter)
        self.content_splitter.addWidget(self.preview_panel)
        self.content_splitter.setStretchFactor(0, 1)
        self.content_splitter.setStretchFactor(1, 1)

        self.splitter.addWidget(self.content_splitter)
        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)

        self.find_replace_dialog = FindReplaceDialog(self)

        self._preview_timer = QTimer(self)
        self._preview_timer.setSingleShot(True)
        self._preview_timer.setInterval(500)
        self._preview_timer.timeout.connect(self._update_preview)

    def _setup_menus(self) -> None:
        menubar = self.menuBar()

        file_menu = menubar.addMenu("&File")
        new_action = file_menu.addAction("&New")
        new_action.setShortcut(QKeySequence.StandardKey.New)
        new_action.triggered.connect(self._create_new_tab)

        open_action = file_menu.addAction("&Open...")
        open_action.setShortcut(QKeySequence.StandardKey.Open)
        open_action.triggered.connect(self._open_file_dialog)

        save_action = file_menu.addAction("&Save")
        save_action.setShortcut(QKeySequence.StandardKey.Save)
        save_action.triggered.connect(self._save_current_file)

        save_as_action = file_menu.addAction("Save &As...")
        save_as_action.setShortcut(QKeySequence.StandardKey.SaveAs)
        save_as_action.triggered.connect(self._save_current_file_as)

        file_menu.addSeparator()
        exit_action = file_menu.addAction("E&xit")
        exit_action.setShortcut(QKeySequence.StandardKey.Quit)
        exit_action.triggered.connect(self.close)

        edit_menu = menubar.addMenu("&Edit")

        undo_action = edit_menu.addAction("&Undo")
        undo_action.setShortcut(QKeySequence.StandardKey.Undo)
        undo_action.triggered.connect(self._undo)

        redo_action = edit_menu.addAction("&Redo")
        redo_action.setShortcut(QKeySequence.StandardKey.Redo)
        redo_action.triggered.connect(self._redo)

        edit_menu.addSeparator()

        cut_action = edit_menu.addAction("Cu&t")
        cut_action.setShortcut(QKeySequence.StandardKey.Cut)
        cut_action.triggered.connect(self._cut)

        copy_action = edit_menu.addAction("&Copy")
        copy_action.setShortcut(QKeySequence.StandardKey.Copy)
        copy_action.triggered.connect(self._copy)

        paste_action = edit_menu.addAction("&Paste")
        paste_action.setShortcut(QKeySequence.StandardKey.Paste)
        paste_action.triggered.connect(self._paste)

        edit_menu.addSeparator()

        find_action = edit_menu.addAction("&Find / Replace...")
        find_action.setShortcut(QKeySequence.StandardKey.Find)
        find_action.triggered.connect(self._open_find_replace)

        edit_menu.addSeparator()

        indent_action = edit_menu.addAction("&Indent Selection")
        indent_action.setShortcut("Ctrl+]")
        indent_action.triggered.connect(self._indent_selection)

        dedent_action = edit_menu.addAction("&Dedent Selection")
        dedent_action.setShortcut("Ctrl+[")
        dedent_action.triggered.connect(self._dedent_selection)

        comment_action = edit_menu.addAction("Co&mment Selection")
        comment_action.setShortcut("Ctrl+/")
        comment_action.triggered.connect(self._comment_selection)

        edit_menu.addSeparator()

        prefs_action = edit_menu.addAction("&Preferences...")
        prefs_action.setShortcut("Ctrl+,")
        prefs_action.triggered.connect(self._show_preferences)

        view_menu = menubar.addMenu("&View")
        self.toggle_browser_action = view_menu.addAction("Toggle File Browser")
        self.toggle_browser_action.setCheckable(True)
        self.toggle_browser_action.setChecked(True)
        self.toggle_browser_action.toggled.connect(self.file_browser.setVisible)

        self.toggle_terminal_action = view_menu.addAction("Toggle Console")
        self.toggle_terminal_action.setCheckable(True)
        self.toggle_terminal_action.setChecked(False)
        self.toggle_terminal_action.toggled.connect(self.terminal.setVisible)

        self.toggle_preview_action = view_menu.addAction("Toggle Preview")
        self.toggle_preview_action.setCheckable(True)
        self.toggle_preview_action.setChecked(True)
        self.toggle_preview_action.setShortcut(QKeySequence("Ctrl+Shift+P"))
        self.toggle_preview_action.toggled.connect(self._set_preview_visible)

        theme_menu = menubar.addMenu("&Theme")
        self.theme_actions = {}
        for theme_name in self.theme_manager.available_themes():
            action = theme_menu.addAction(theme_name.replace("_", " ").title())
            action.setCheckable(True)
            action.triggered.connect(lambda checked, name=theme_name: self._set_theme(name))
            self.theme_actions[theme_name] = action
        self._update_theme_menu_selection()

        help_menu = menubar.addMenu("&Help")
        about_action = help_menu.addAction("&About")
        about_action.triggered.connect(self._show_about)

    def _setup_toolbar(self) -> None:
        toolbar = QToolBar("Main")
        toolbar.setMovable(False)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, toolbar)

        toolbar.addAction("New", self._create_new_tab)
        toolbar.addAction("Open", self._open_file_dialog)
        toolbar.addAction("Save", self._save_current_file)
        toolbar.addSeparator()
        self.validate_action = toolbar.addAction("Validate", self._run_code)
        self.validate_action.setVisible(False)  # Only shown for .json/.xml — see _update_validate_action_visibility()

        extra_widget = self.language_provider.create_toolbar_widget(toolbar)
        if extra_widget is not None:
            toolbar.addSeparator()
            toolbar.addWidget(extra_widget)

    def _setup_statusbar(self) -> None:
        self.status = QStatusBar(self)
        self.setStatusBar(self.status)
        self.status.showMessage("Ready")
        self.cursor_position_label = QLabel("")
        self.status.addPermanentWidget(self.cursor_position_label)

    def _setup_connections(self) -> None:
        self.theme_manager.theme_changed.connect(self._apply_theme)

    def _create_new_tab(self) -> None:
        editor = CodeEditor(self)
        self._apply_theme_to_widget(editor)
        editor.set_language_provider(self.language_provider)
        editor.apply_settings(self.settings_manager.settings.editor)
        editor.cursorPositionChanged.connect(self._update_cursor_position)
        editor.textChanged.connect(self._schedule_preview_update)
        editor.set_initial_text("")
        index = self.tabs.addTab(editor, "untitled.html")
        self.tabs.setCurrentIndex(index)
        self._update_title()

    def _current_editor(self) -> Optional[CodeEditor]:
        widget = self.tabs.currentWidget()
        return widget if isinstance(widget, CodeEditor) else None

    def _open_file_path(self, path: str) -> None:
        file_path = Path(path)
        if file_path.exists() and file_path.is_file():
            self._open_file(file_path)

    def _open_file_dialog(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Open File")
        if path:
            self._open_file(Path(path))

    def _open_file(self, path: Path) -> None:
        for index in range(self.tabs.count()):
            editor = self.tabs.widget(index)
            if isinstance(editor, CodeEditor) and editor.file_path == path:
                self.tabs.setCurrentIndex(index)
                return

        editor = CodeEditor(self, file_path=path)
        self._apply_theme_to_widget(editor)
        editor.set_language_provider(self.language_provider)
        editor.apply_settings(self.settings_manager.settings.editor)
        editor.cursorPositionChanged.connect(self._update_cursor_position)
        editor.textChanged.connect(self._schedule_preview_update)
        try:
            editor.load_from_file(path)
        except OSError as exc:
            QMessageBox.critical(self, "Open File", f"Could not open {path}:\n{exc}")
            editor.deleteLater()
            return
        name = path.name or "untitled"
        self.tabs.addTab(editor, name)
        self.tabs.setCurrentIndex(self.tabs.count() - 1)
        self._update_title()

    def _save_current_file(self) -> None:
        editor = self._current_editor()
        if editor is None:
            return
        if editor.file_path is None:
            self._save_current_file_as()
            return
        try:
            editor.save_to_file(editor.file_path)
        except OSError as exc:
            QMessageBox.critical(self, "Save File", f"Could not save {editor.file_path}:\n{exc}")
            return
        self.tabs.setTabText(self.tabs.currentIndex(), editor.file_path.name)
        self.status.showMessage(f"Saved {editor.file_path}")

    def _save_current_file_as(self) -> None:
        editor = self._current_editor()
        if editor is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save File")
        if not path:
            return
        try:
            editor.save_to_file(Path(path))
        except OSError as exc:
            QMessageBox.critical(self, "Save File", f"Could not save {path}:\n{exc}")
            return
        self.tabs.setTabText(self.tabs.currentIndex(), Path(path).name)
        self.status.showMessage(f"Saved {path}")
        # Extension may have changed (e.g. untitled -> foo.md) — re-detect language.
        editor.set_language_provider(self.language_provider)
        self._update_preview()
        self._update_validate_action_visibility()

    def _close_tab(self, index: int) -> None:
        widget = self.tabs.widget(index)
        if widget is None:
            return
        if isinstance(widget, CodeEditor) and widget.is_dirty():
            reply = QMessageBox.question(
                self,
                "Unsaved changes",
                "Close this tab without saving?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reply != QMessageBox.StandardButton.Yes:
                return
        self.tabs.removeTab(index)
        widget.deleteLater()
        self._update_title()

    def _on_tab_changed(self, index: int) -> None:
        self._update_title()
        self._update_cursor_position()
        self.find_replace_dialog.set_editor(self._current_editor())
        self._preview_timer.stop()
        self._update_preview()
        self._update_validate_action_visibility()

    def _update_cursor_position(self) -> None:
        editor = self._current_editor()
        if editor is None:
            self.cursor_position_label.setText("")
            return
        cursor = editor.textCursor()
        self.cursor_position_label.setText(f"Ln {cursor.blockNumber() + 1}, Col {cursor.columnNumber() + 1}")

    def _open_find_replace(self) -> None:
        self.find_replace_dialog.open_for_editor(self._current_editor())

    def _undo(self) -> None:
        editor = self._current_editor()
        if editor is not None:
            editor.undo()

    def _redo(self) -> None:
        editor = self._current_editor()
        if editor is not None:
            editor.redo()

    def _cut(self) -> None:
        editor = self._current_editor()
        if editor is not None:
            editor.cut()

    def _copy(self) -> None:
        editor = self._current_editor()
        if editor is not None:
            editor.copy()

    def _paste(self) -> None:
        editor = self._current_editor()
        if editor is not None:
            editor.paste()

    def _indent_selection(self) -> None:
        editor = self._current_editor()
        if editor is not None:
            editor.indent_selection()

    def _dedent_selection(self) -> None:
        editor = self._current_editor()
        if editor is not None:
            editor.dedent_selection()

    def _comment_selection(self) -> None:
        editor = self._current_editor()
        if editor is not None:
            editor.comment_selection()

    def _show_preferences(self) -> None:
        dialog = SettingsDialog(self.settings_manager, self.theme_manager, self)
        dialog.settings_applied.connect(self._apply_settings_to_open_widgets)
        dialog.exec()

    def _apply_settings_to_open_widgets(self) -> None:
        editor_settings = self.settings_manager.settings.editor
        for index in range(self.tabs.count()):
            widget = self.tabs.widget(index)
            if isinstance(widget, CodeEditor):
                widget.apply_settings(editor_settings)
        self.terminal.apply_settings(self.settings_manager.settings.terminal)

    def _show_about(self) -> None:
        about_box = QMessageBox(self)
        about_box.setWindowTitle("About JOT")
        about_box.setTextFormat(Qt.TextFormat.RichText)
        about_box.setText(
            "<h3>JOT — Web &amp; Markup IDE</h3>"
            "<p><b>Version 0.1.0</b></p>"
            "<p>A lightweight editor with live preview for HTML, CSS, JavaScript, JSON, XML, and Markdown.</p>"
            "<p>© 2026 Chuck Finch — Fragillidae Software</p>"
        )
        icon = self.windowIcon()
        if not icon.isNull():
            about_box.setIconPixmap(icon.pixmap(96, 96))
        about_box.setStandardButtons(QMessageBox.StandardButton.Ok)
        about_box.exec()

    def _update_title(self) -> None:
        editor = self._current_editor()
        if editor is None:
            self.setWindowTitle("JOT")
            return
        path_text = editor.file_path.name if editor.file_path else "untitled"
        dirty = "*" if editor.is_dirty() else ""
        self.setWindowTitle(f"JOT - {path_text}{dirty}")

    def _set_theme(self, name: str) -> None:
        self.theme_manager.set_theme(name)
        self._update_theme_menu_selection()

    def _update_theme_menu_selection(self) -> None:
        current = self.theme_manager.current_theme_name()
        for theme_name, action in self.theme_actions.items():
            action.setChecked(theme_name == current)

    def _apply_theme(self, theme_name: str) -> None:
        self._apply_theme_to_widget(self)
        self._apply_theme_to_widget(self.centralWidget())
        self._apply_theme_to_widget(self.file_browser)
        self._apply_theme_to_widget(self.terminal)
        self._apply_theme_to_widget(self.preview_panel)
        for index in range(self.tabs.count()):
            widget = self.tabs.widget(index)
            if isinstance(widget, CodeEditor):
                self._apply_theme_to_widget(widget)
        self._update_theme_menu_selection()

    def _apply_theme_to_widget(self, widget) -> None:
        self.theme_manager.apply_to_widget(widget)

    def _run_code(self) -> None:
        editor = self._current_editor()
        if editor is None:
            return
        self.toggle_terminal_action.setChecked(True)
        self.terminal.write(f"\n> Validate ({self.language_provider.name})")
        self.language_provider.run(editor.toPlainText(), self.terminal, editor.file_path)
        self.status.showMessage("Validated")

    def _update_validate_action_visibility(self) -> None:
        editor = self._current_editor()
        ext = editor.file_path.suffix.lower() if editor and editor.file_path else None
        self.validate_action.setVisible(ext in _VALIDATABLE_EXTENSIONS)

    def _on_js_error(self, message: str) -> None:
        self.toggle_terminal_action.setChecked(True)
        self.terminal.write(message)

    def _schedule_preview_update(self) -> None:
        self._preview_timer.start()

    def _update_preview(self) -> None:
        editor = self._current_editor()
        if editor is None:
            self.preview_panel.clear()
            return
        html = None
        handler = getattr(self.language_provider, "handle_preview_request", None)
        if handler is not None:
            html = handler(editor.toPlainText(), editor.file_path)
        if html:
            self.preview_panel.set_html_content(html, editor.file_path)
        else:
            self.preview_panel.set_html_content(_NO_PREVIEW_HTML)

    def _set_preview_visible(self, visible: bool) -> None:
        self.preview_panel.setVisible(visible)
        self._settings.setValue("preview/visible", visible)
        if visible:
            self._update_preview()

    def _restore_window_state(self) -> None:
        geometry = self._settings.value("window/geometry")
        if geometry is not None:
            self.restoreGeometry(geometry)
        splitter_state = self._settings.value("window/splitter")
        if splitter_state is not None:
            self.splitter.restoreState(splitter_state)
        content_splitter_state = self._settings.value("window/content_splitter")
        if content_splitter_state is not None:
            self.content_splitter.restoreState(content_splitter_state)
        editor_terminal_state = self._settings.value("window/editor_terminal_splitter")
        if editor_terminal_state is not None:
            self.editor_terminal_splitter.restoreState(editor_terminal_state)

        preview_visible = self._settings.value("preview/visible", True, type=bool)
        self.toggle_preview_action.setChecked(preview_visible)
        self.preview_panel.setVisible(preview_visible)

    def _save_window_state(self) -> None:
        self._settings.setValue("window/geometry", self.saveGeometry())
        self._settings.setValue("window/splitter", self.splitter.saveState())
        self._settings.setValue("window/content_splitter", self.content_splitter.saveState())
        self._settings.setValue("window/editor_terminal_splitter", self.editor_terminal_splitter.saveState())

    def closeEvent(self, event) -> None:
        for index in range(self.tabs.count()):
            widget = self.tabs.widget(index)
            if isinstance(widget, CodeEditor) and widget.is_dirty():
                self.tabs.setCurrentIndex(index)
                name = widget.file_path.name if widget.file_path else "untitled"
                reply = QMessageBox.question(
                    self,
                    "Unsaved changes",
                    f"'{name}' has unsaved changes. Close anyway?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                )
                if reply != QMessageBox.StandardButton.Yes:
                    event.ignore()
                    return
        self._save_window_state()
        event.accept()
