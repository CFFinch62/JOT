"""Content conversion for the preview panel and terminal validation output.

Only .html and .md get a live visual preview (see WebLanguageProvider.handle_preview_request
in app/language.py) — standalone .css/.js/.json/.xml files aren't renderable on
their own; CSS/JS are previewed by linking them from an .html file, and
JSON/XML get validated to the terminal instead (see validate_json/validate_xml).
"""

from __future__ import annotations

import json
import xml.dom.minidom
import xml.parsers.expat
from pathlib import Path
from typing import Optional

import markdown as markdown_lib

_MARKDOWN_CSS = """
body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
       line-height: 1.6; max-width: 860px; margin: 2rem auto; padding: 0 1.5rem;
       color: #24292f; background: #ffffff; }
pre { background: #f6f8fa; padding: 0.75rem 1rem; overflow-x: auto; border-radius: 6px; }
code { background: #f6f8fa; padding: 0.15em 0.4em; border-radius: 4px; font-size: 0.9em; }
pre code { background: none; padding: 0; }
blockquote { border-left: 4px solid #d0d7de; margin: 0; padding: 0 1rem; color: #57606a; }
table { border-collapse: collapse; }
th, td { border: 1px solid #d0d7de; padding: 0.4rem 0.8rem; }
img { max-width: 100%; }
"""


def markdown_to_html(markdown_text: str) -> str:
    """Convert markdown to a complete, readable HTML document."""
    body = markdown_lib.markdown(markdown_text, extensions=["tables", "fenced_code"])
    return wrap_html(f"<style>{_MARKDOWN_CSS}</style>\n{body}", title="Markdown Preview")


def html_with_base(html: str, file_path: Optional[Path]) -> str:
    """Inject a <base href> tag into HTML's <head> so relative asset URLs resolve.

    PreviewPanel.set_html_content() also passes a base URL directly to
    QWebEngineView.setHtml(), which is the primary resolution mechanism;
    this textual injection is a belt-and-suspenders fallback for content
    that gets serialized/rendered without that base URL argument.
    """
    if file_path is None:
        return wrap_html(html)
    base_href = file_path.resolve().parent.as_uri() + "/"
    base_tag = f'<base href="{base_href}">'
    if "<head" in html.lower():
        head_end = html.lower().index("<head")
        insert_at = html.index(">", head_end) + 1
        return html[:insert_at] + base_tag + html[insert_at:]
    return wrap_html(html, extra_head=base_tag)


def wrap_html(content: str, title: str = "Preview", extra_head: str = "") -> str:
    """Wrap raw HTML in a minimal <html> document if it isn't one already."""
    if "<html" in content.lower():
        return content
    return (
        "<!DOCTYPE html>\n<html><head>"
        f'<meta charset="utf-8"><title>{title}</title>{extra_head}'
        f"</head><body>\n{content}\n</body></html>"
    )


def validate_json(text: str) -> str:
    """Validate JSON text; return pretty-printed JSON or a formatted error message."""
    if not text.strip():
        return "(empty file)"
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError as exc:
        return f"JSON error: {exc.msg} at line {exc.lineno}, column {exc.colno}"
    return json.dumps(parsed, indent=2)


def validate_xml(text: str) -> str:
    """Validate XML text; return pretty-printed XML or a formatted error message."""
    if not text.strip():
        return "(empty file)"
    try:
        parsed = xml.dom.minidom.parseString(text)
    except xml.parsers.expat.ExpatError as exc:
        return f"XML error: {exc}"
    return parsed.toprettyxml(indent="  ")
