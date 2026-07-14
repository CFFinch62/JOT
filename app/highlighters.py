"""Syntax highlighters for JOT's six supported formats.

Each class is a thin configuration of HighlightRules driven by the active
theme's SyntaxColors — see app/syntax.py for the RuleBasedHighlighter and
BlockCommentHighlighter machinery these build on.
"""

from __future__ import annotations

import re

from PyQt6.QtGui import QTextDocument

from app.syntax import BlockCommentHighlighter, HighlightRule, RuleBasedHighlighter, keyword_rule
from app.themes import SyntaxColors


class HTMLHighlighter(BlockCommentHighlighter):
    def __init__(self, document: QTextDocument, syntax_colors: SyntaxColors):
        rules = [
            HighlightRule(re.compile(r"<!DOCTYPE[^>]*>", re.IGNORECASE), "literal"),
            HighlightRule(re.compile(r"</?[a-zA-Z][\w:-]*"), "keyword", bold=True),
            HighlightRule(re.compile(r"\b[a-zA-Z-]+(?==)"), "builtin"),
            HighlightRule(re.compile(r'"[^"]*"|\'[^\']*\''), "string"),
            HighlightRule(re.compile(r"&[a-zA-Z#][a-zA-Z0-9]*;"), "literal"),
            HighlightRule(re.compile(r"[<>/=]"), "operator"),
        ]
        super().__init__(document, syntax_colors, rules, comment_start=r"<!--", comment_end=r"-->")


class CSSHighlighter(BlockCommentHighlighter):
    def __init__(self, document: QTextDocument, syntax_colors: SyntaxColors):
        rules = [
            HighlightRule(re.compile(r'"[^"]*"|\'[^\']*\''), "string"),
            HighlightRule(re.compile(r"@[a-zA-Z-]+"), "keyword", bold=True),
            HighlightRule(re.compile(r"[.#]?[a-zA-Z_-][\w-]*(?=\s*[{,])"), "keyword"),
            HighlightRule(re.compile(r"[a-zA-Z-]+(?=\s*:)"), "builtin"),
            HighlightRule(re.compile(r"#[0-9a-fA-F]{3,8}\b"), "literal"),
            HighlightRule(re.compile(r"\b\d+\.?\d*(px|em|rem|%|vh|vw|vmin|vmax|s|ms|deg)?\b"), "number"),
            HighlightRule(re.compile(r"[{}:;,]"), "operator"),
        ]
        super().__init__(document, syntax_colors, rules, comment_start=r"/\*", comment_end=r"\*/")


class JavaScriptHighlighter(BlockCommentHighlighter):
    _KEYWORDS = [
        "var", "let", "const", "function", "return", "if", "else", "for", "while", "do",
        "switch", "case", "break", "continue", "class", "extends", "new", "this", "super",
        "typeof", "instanceof", "in", "of", "try", "catch", "finally", "throw", "async",
        "await", "yield", "import", "export", "default", "from", "as", "static", "get", "set",
        "void", "delete",
    ]
    _LITERALS = ["true", "false", "null", "undefined", "NaN"]

    def __init__(self, document: QTextDocument, syntax_colors: SyntaxColors):
        rules = [
            HighlightRule(re.compile(r'"(?:[^"\\]|\\.)*"'), "string"),
            HighlightRule(re.compile(r"'(?:[^'\\]|\\.)*'"), "string"),
            HighlightRule(re.compile(r"`(?:[^`\\]|\\.)*`"), "string"),
            HighlightRule(re.compile(r"//.*"), "comment"),
            keyword_rule(self._KEYWORDS, color_attr="keyword"),
            keyword_rule(self._LITERALS, color_attr="literal"),
            HighlightRule(re.compile(r"\b\d+\.?\d*(?:[eE][+-]?\d+)?\b"), "number"),
            HighlightRule(re.compile(r"\b[a-zA-Z_$][\w$]*(?=\()"), "builtin"),
            HighlightRule(re.compile(r"[+\-*/%=<>!&|^~?:]"), "operator"),
        ]
        super().__init__(document, syntax_colors, rules, comment_start=r"/\*", comment_end=r"\*/")


class JSONHighlighter(RuleBasedHighlighter):
    def __init__(self, document: QTextDocument, syntax_colors: SyntaxColors):
        rules = [
            HighlightRule(re.compile(r'"(?:[^"\\]|\\.)*"'), "string"),
            HighlightRule(re.compile(r'"(?:[^"\\]|\\.)*"(?=\s*:)'), "builtin"),
            keyword_rule(["true", "false", "null"], color_attr="literal"),
            HighlightRule(re.compile(r"-?\b\d+\.?\d*(?:[eE][+-]?\d+)?\b"), "number"),
            HighlightRule(re.compile(r"[{}\[\]:,]"), "operator"),
        ]
        super().__init__(document, syntax_colors, rules)


class XMLHighlighter(BlockCommentHighlighter):
    def __init__(self, document: QTextDocument, syntax_colors: SyntaxColors):
        rules = [
            HighlightRule(re.compile(r"<\?[a-zA-Z][\w-]*.*?\?>"), "literal"),
            # CDATA sections spanning multiple lines are not tracked (each
            # highlightBlock call only sees one line) — known limitation,
            # single-line CDATA highlights correctly.
            HighlightRule(re.compile(r"<!\[CDATA\[.*?\]\]>"), "literal"),
            HighlightRule(re.compile(r"</?[a-zA-Z_][\w:.-]*"), "keyword", bold=True),
            HighlightRule(re.compile(r"\b[a-zA-Z_:][\w:.-]*(?==)"), "builtin"),
            HighlightRule(re.compile(r'"[^"]*"|\'[^\']*\''), "string"),
            HighlightRule(re.compile(r"[<>/=?]"), "operator"),
        ]
        super().__init__(document, syntax_colors, rules, comment_start=r"<!--", comment_end=r"-->")


class MarkdownHighlighter(RuleBasedHighlighter):
    def __init__(self, document: QTextDocument, syntax_colors: SyntaxColors):
        rules = [
            HighlightRule(re.compile(r"^#{1,6}\s.*"), "keyword", bold=True),
            HighlightRule(re.compile(r"^>\s?.*"), "comment"),
            HighlightRule(re.compile(r"^```.*$"), "comment"),
            HighlightRule(re.compile(r"`[^`]+`"), "string"),
            HighlightRule(re.compile(r"\*\*[^*]+\*\*|__[^_]+__"), "literal", bold=True),
            HighlightRule(re.compile(r"(?<!\*)\*[^*]+\*(?!\*)|(?<!_)_[^_]+_(?!_)"), "literal"),
            HighlightRule(re.compile(r"!?\[[^\]]*\]\([^)]*\)"), "builtin"),
            HighlightRule(re.compile(r"^\s*[-*+]\s|^\s*\d+\.\s"), "operator"),
            HighlightRule(re.compile(r"^(-{3,}|\*{3,}|_{3,})\s*$"), "comment"),
        ]
        super().__init__(document, syntax_colors, rules)
