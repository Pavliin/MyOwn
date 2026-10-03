"""Turning a raw mail into clean text for the extraction model.

Why this exists: the model was being fed whatever the mail's HTML happened
to contain once the tags were stripped. Real examples from the user's
mailbox:

- a parcel notice carried a 14 KB block of schema.org JSON-LD
  (`"expectedArrivalFrom": "2026-09-30T11:27:00+02:00"`, ...) that survived
  tag stripping. The model took the *hour* from that block and combined it
  with a wrong date for the task's due time, while the actual deadline
  ("RETRAIT JUSQU'AU 05/10") sat in plain text a few lines away;
- another newsletter reached the model as `SORTIE &Agrave; WALYGATOR` and
  `&nbsp;` entity soup, because entities were never decoded;
- tracking links of 100+ characters, zero-width padding characters and runs
  of blank lines, all of which cost tokens. Tokens are the scarce resource
  here: the mini PC's Ollama runs CPU-only (~3 tokens/s), and the 13 KB mails
  are the ones that take minutes.

So: drop everything that is not human-readable content (scripts, styles,
head, JSON-LD), decode entities, keep the block structure as line breaks,
drop link targets (the visible text stays), and normalise whitespace.

Deliberately NOT done: cutting "boilerplate" such as unsubscribe footers or
truncating long mails. Both risk removing the one line that matters (a
deadline in a footer is entirely plausible), and whether to cap length is
a trade-off to decide with measurements, not by guessing — `clean_text`
takes an optional `max_chars` for that, unused by default.

Pure functions, no network: `message_to_text` takes an already-parsed
`email.message.Message`, so everything here is unit-tested offline
(test_mail_text.py).
"""

import html
import re
from email.message import Message
from html.parser import HTMLParser

# Content that is markup or metadata, never something a person reads.
_SKIP_TAGS = {"script", "style", "head", "noscript", "template", "svg", "title"}
# Tags that end a visual block: a line break after them keeps the layout's
# structure (a newsletter's sections stay separate instead of fusing into one
# run-on sentence).
_BLOCK_TAGS = {
    "p", "div", "br", "tr", "li", "ul", "ol", "table", "section", "article",
    "header", "footer", "blockquote", "hr", "h1", "h2", "h3", "h4", "h5", "h6",
}
# Invisible padding newsletters use for preheaders, plus soft hyphens.
_INVISIBLES = dict.fromkeys(
    [0x00AD, 0x034F, 0x200B, 0x200C, 0x200D, 0x200E, 0x200F, 0x2060, 0xFEFF],
    None,
)
_SPACES = dict.fromkeys([0x00A0, 0x2007, 0x2009, 0x202F, 0x3000, 0x2002, 0x2003], " ")

# A URL this long carries a tracking token, not information.
_LONG_URL = re.compile(r"https?://\S{50,}")


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)  # decodes &agrave;, &#8203;, ...
        self._skip_depth = 0
        self.parts: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in _SKIP_TAGS:
            self._skip_depth += 1
        elif tag in _BLOCK_TAGS:
            self.parts.append("\n")
        elif tag in ("td", "th"):
            self.parts.append(" ")

    def handle_startendtag(self, tag, attrs):
        # <br/>, <hr/> arrive here and never get an end tag.
        if tag in _BLOCK_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in _SKIP_TAGS:
            self._skip_depth = max(0, self._skip_depth - 1)
        elif tag in _BLOCK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self._skip_depth:
            # HTML semantics: any run of whitespace, newlines included, is one
            # space. Without this, a paragraph wrapped over several lines in
            # the mail's *source* would reach the model as several lines and
            # split sentences (and dates) in the middle.
            self.parts.append(re.sub(r"\s+", " ", data))


def html_to_text(markup: str) -> str:
    """Visible text of an HTML document, block structure kept as newlines."""
    parser = _TextExtractor()
    parser.feed(markup)
    parser.close()
    # Adjacent blocks (`</div><div>`) each emit a line break; one is enough.
    return re.sub(r"[ ]*\n(?:[ ]*\n)+", "\n", "".join(parser.parts))


def clean_text(text: str, max_chars: int | None = None) -> str:
    """Normalise already-extracted text for the model (see module docstring)."""
    # Entities that arrive double-encoded (`&amp;agrave;`) survive the HTML
    # parser as literal `&agrave;`; one more pass catches them.
    text = html.unescape(text)
    text = text.translate(_INVISIBLES).translate(_SPACES)
    text = _LONG_URL.sub("[lien]", text)

    lines: list[str] = []
    for raw in text.splitlines():
        line = re.sub(r"[ \t\r\f\v]+", " ", raw).strip()
        if not re.search(r"\w", line):           # separators, bullets, empty
            line = ""
        if line == "" and (not lines or lines[-1] == ""):
            continue                              # at most one blank line in a row
        if line and lines and lines[-1] == line:
            continue                              # "En savoir +" repeated back to back
        lines.append(line)

    cleaned = "\n".join(lines).strip()
    if max_chars is not None and len(cleaned) > max_chars:
        cleaned = cleaned[:max_chars].rstrip() + "\n[… tronqué]"
    return cleaned


# A text/plain part shorter than this (in word characters) is almost always a
# stub ("your client doesn't support HTML") and the HTML part is the real mail.
_MIN_PLAIN_CHARS = 80


def _decode(part: Message) -> str:
    payload = part.get_payload(decode=True)
    if payload is None:
        return ""
    charset = part.get_content_charset() or "utf-8"
    try:
        return payload.decode(charset, errors="replace")
    except LookupError:                           # unknown charset label in the headers
        return payload.decode("utf-8", errors="replace")


def message_to_text(msg: Message, max_chars: int | None = None) -> str:
    """Clean text of a parsed mail: the text/plain part when it is substantial,
    otherwise the text/html part rendered to text."""
    plain = html_part = None
    for part in msg.walk():
        if part.get_content_maintype() == "multipart":
            continue
        ctype = part.get_content_type()
        if ctype == "text/plain" and plain is None:
            plain = _decode(part)
        elif ctype == "text/html" and html_part is None:
            html_part = _decode(part)

    plain_clean = clean_text(plain, max_chars) if plain else ""
    if len(re.findall(r"\w", plain_clean)) >= _MIN_PLAIN_CHARS:
        return plain_clean
    if html_part:
        return clean_text(html_to_text(html_part), max_chars)
    return plain_clean
