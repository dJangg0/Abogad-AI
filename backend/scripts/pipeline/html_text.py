"""Convert a lawphil.net HTML page into plain text that parse.py understands."""

from __future__ import annotations

import html
import re


def html_to_text(page: str) -> str:
    """Turn an HTML law page into text with one paragraph per block, blank lines between paragraphs."""
    src = re.sub(r"(?is)<(script|style).*?</\1>", "", page)
    src = re.sub(r"(?s)<!--.*?-->", "", src)
    src = re.sub(r"(?i)<br\s*/?>", "\n", src)
    src = re.sub(r"(?i)</(p|div|h[1-6]|tr|li|center|blockquote)>", "\n", src)
    text = html.unescape(re.sub(r"<[^>]+>", "", src)).replace("\xa0", " ")

    out: list[str] = []
    previous_blank = False
    for line in text.splitlines():
        line = re.sub(r"[ \t]+", " ", line).strip()
        if line:
            out.append(line)
            previous_blank = False
        elif not previous_blank:
            out.append("")
            previous_blank = True
    return "\n".join(out)
