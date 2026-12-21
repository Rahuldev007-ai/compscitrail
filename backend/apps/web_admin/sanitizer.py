"""Pure-Python HTML sanitizer to prevent XSS in Markdown/HTML content."""

from html import escape
from html.parser import HTMLParser
import re

ALLOWED_TAGS = {
    "p", "br", "strong", "b", "em", "i", "code", "pre",
    "h1", "h2", "h3", "h4", "ul", "ol", "li", "blockquote", "a",
}
VOID_TAGS = {"br"}
SAFE_URL_RE = re.compile(r"^(https?://|/|#)", re.I)


class _SafeHTMLParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.out = []
        self.skip_depth = 0

    def handle_starttag(self, tag, attrs):
        t = tag.lower()
        if t in ("script", "style", "iframe", "object", "embed"):
            self.skip_depth += 1
            return
        if self.skip_depth or t not in ALLOWED_TAGS:
            return
        safe_attrs = []
        if t == "a":
            for k, v in attrs:
                if k.lower() == "href" and v and SAFE_URL_RE.match(v.strip()):
                    safe_attrs.append(f'href="{escape(v.strip(), quote=True)}"')
        attr_str = (" " + " ".join(safe_attrs)) if safe_attrs else ""
        self.out.append(f"<{t}{attr_str}>")

    def handle_endtag(self, tag):
        t = tag.lower()
        if t in ("script", "style", "iframe", "object", "embed"):
            if self.skip_depth > 0:
                self.skip_depth -= 1
            return
        if self.skip_depth or t not in ALLOWED_TAGS or t in VOID_TAGS:
            return
        self.out.append(f"</{t}>")

    def handle_data(self, data):
        if not self.skip_depth:
            self.out.append(escape(data, quote=False))

    def handle_entityref(self, name):
        if not self.skip_depth:
            self.out.append(f"&{name};")

    def handle_charref(self, name):
        if not self.skip_depth:
            self.out.append(f"&#{name};")


def sanitize_html(raw: str) -> str:
    """Strip unsafe tags, event handlers, and javascript: URLs."""
    parser = _SafeHTMLParser()
    parser.feed(raw or "")
    parser.close()
    return "".join(parser.out)
