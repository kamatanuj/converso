"""Service for fetching URLs and extracting clean text for knowledge base ingestion.

Uses httpx (already available) + Python stdlib html.parser for zero-dependency
web text extraction. Falls back gracefully on malformed HTML.
"""

import re
from html.parser import HTMLParser
from urllib.parse import urlparse

import httpx
from loguru import logger

MAX_FETCH_SIZE = 5 * 1024 * 1024  # 5MB max page size
FETCH_TIMEOUT = 30.0  # seconds
USER_AGENT = "ConversoKB/1.0 (+https://76.13.246.122.sslip.io)"

# Tags whose text content we skip entirely
_SKIP_TAGS = frozenset({
    "script", "style", "noscript", "nav", "footer", "header",
    "svg", "form", "button", "select", "textarea",
    "iframe", "figure", "figcaption", "aside",
})

# Void elements that never have an end tag (HTML spec)
_VOID_TAGS = frozenset({
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
})

# Tags that introduce a block-level break (paragraph / section boundary)
_BLOCK_TAGS = frozenset({
    "p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6",
    "section", "article", "main", "td", "th", "blockquote", "pre", "hr",
    "ul", "ol", "table", "tbody", "thead", "dl", "dt", "dd",
})


class _TextExtractor(HTMLParser):
    """Lightweight HTML → text extractor using stdlib html.parser."""

    def __init__(self):
        super().__init__()
        self._pieces: list[str] = []
        self._skip_depth = 0
        self._title: str | None = None
        self._in_title = False

    def handle_starttag(self, tag: str, attrs):
        tag = tag.lower()
        # Void elements in skip set don't push depth (no end tag will come)
        if tag in _SKIP_TAGS and tag not in _VOID_TAGS:
            self._skip_depth += 1
        if tag == "title":
            self._in_title = True
        if tag in _BLOCK_TAGS and self._pieces:
            # Insert a paragraph break at block boundaries
            if self._pieces[-1] and not self._pieces[-1].endswith("\n\n"):
                self._pieces.append("\n\n")

    def handle_startendtag(self, tag: str, attrs):
        """Handle self-closing tags like <input/> — don't change skip depth."""
        pass

    def handle_endtag(self, tag: str):
        tag = tag.lower()
        if tag in _SKIP_TAGS and tag not in _VOID_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1
        if tag == "title":
            self._in_title = False
        if tag in _BLOCK_TAGS and self._pieces:
            if self._pieces[-1] and not self._pieces[-1].endswith("\n\n"):
                self._pieces.append("\n\n")

    def handle_data(self, data: str):
        if self._skip_depth > 0:
            return
        if self._in_title:
            self._title = data.strip()
            return
        text = data.strip()
        if text:
            self._pieces.append(text + " ")

    def get_text(self) -> str:
        raw = "".join(self._pieces)
        # Collapse runs of whitespace within paragraphs
        raw = re.sub(r"[ \t]+", " ", raw)
        # Collapse 3+ newlines to 2
        raw = re.sub(r"\n{3,}", "\n\n", raw)
        return raw.strip()

    def get_title(self) -> str | None:
        return self._title


def _generate_filename(url: str, title: str | None) -> str:
    """Generate a readable .txt filename from the URL or page title."""
    parsed = urlparse(url)
    domain = parsed.netloc.replace("www.", "")
    if title:
        # Sanitize title: keep alphanumerics, replace spaces with hyphens
        safe = re.sub(r"[^\w\s-]", "", title).strip()[:60].replace(" ", "-")
        if safe:
            return f"{domain}_{safe}.txt"
    # Fallback: use path
    path = parsed.path.strip("/").replace("/", "-")[:60] or "index"
    return f"{domain}_{path}.txt"


async def fetch_url_content(url: str) -> tuple[str, str, str]:
    """Fetch a URL and extract clean text content.

    Args:
        url: The webpage URL to fetch.

    Returns:
        Tuple of (extracted_text, generated_filename, content_type).

    Raises:
        ValueError: If the URL is invalid or the response is not HTML.
        httpx.HTTPError: On network / HTTP failures.
    """
    # Basic URL validation
    parsed = urlparse(url)
    if not parsed.scheme or not parsed.netloc:
        raise ValueError(f"Invalid URL: {url}")
    if parsed.scheme not in ("http", "https"):
        raise ValueError(f"Unsupported URL scheme: {parsed.scheme}")

    logger.info(f"Fetching URL for knowledge base: {url}")

    async with httpx.AsyncClient(
        timeout=httpx.Timeout(FETCH_TIMEOUT),
        follow_redirects=True,
        max_redirects=5,
    ) as client:
        response = await client.get(
            url,
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "text/html,application/xhtml+xml,text/plain,*/*;q=0.8",
            },
        )
        response.raise_for_status()

        # Check content type
        content_type = response.headers.get("content-type", "").lower()
        if "text/html" not in content_type and "text/plain" not in content_type and "application/xhtml" not in content_type:
            raise ValueError(
                f"URL returned unsupported content type: {content_type}. "
                f"Only HTML and text pages are supported."
            )

        # Check size
        content_bytes = response.content
        if len(content_bytes) > MAX_FETCH_SIZE:
            raise ValueError(
                f"Page too large: {len(content_bytes) / 1024 / 1024:.1f}MB "
                f"(max {MAX_FETCH_SIZE / 1024 / 1024:.0f}MB)"
            )

        # Decode HTML
        html_text = content_bytes.decode(response.encoding or "utf-8", errors="replace")

    # Extract text using stdlib parser
    extractor = _TextExtractor()
    extractor.feed(html_text)
    extractor.close()

    text = extractor.get_text()
    title = extractor.get_title()
    filename = _generate_filename(url, title)

    if not text or len(text) < 50:
        raise ValueError(
            "Could not extract meaningful text from the page. "
            "The page may be JavaScript-rendered or empty."
        )

    logger.info(
        f"Extracted {len(text)} chars from {url}, filename={filename}"
    )

    return text, filename, content_type