#!/usr/bin/env python3
"""Check that every relative Markdown link in the package points at an existing file and, for Markdown targets, heading.

External links (http, https, mailto) are not fetched: the check runs offline.
Usage: python3 tools/check_links.py
"""
import html
import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")


def visible_lines(text):
    """Leave fenced examples out of both heading and link checks."""
    fence = None
    for line in text.splitlines():
        match = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
        if fence:
            if match and match[1][0] == fence[0] and len(match[1]) >= len(fence) \
                    and not line[match.end():].strip():
                fence = None
            yield ""
        elif match:
            fence = match[1]
            yield ""
        else:
            yield line


def heading_anchors(text):
    """GitHub-style slugs for ATX and Setext headings, including duplicates.

    See GitHub Docs' basic-writing-and-formatting-syntax section-links rules.
    This remains a small offline Markdown check, not a full Markdown renderer.
    """
    anchors, previous = set(), ""
    for line in visible_lines(text):
        match = re.match(r"^ {0,3}#{1,6}\s+(.+?)\s*#*\s*$", line)
        heading = match[1] if match else None
        if heading is None and previous and re.fullmatch(r" {0,3}(?:=+|-+)\s*", line):
            heading = previous.strip()
        previous = line if heading is None else ""
        if heading is None:
            continue
        heading = re.sub(r"<[^>]+>", "", heading)
        heading = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", heading)
        # Preserve underscores inside code while removing emphasis delimiters.
        code = []
        def save_code(match):
            code.append(match[1])
            return f"\0{len(code) - 1}\0"
        heading = re.sub(r"`+([^`]+)`+", save_code, heading)
        heading = re.sub(r"(?<!\w)_+(\S(?:.*?\S)?)_+(?!\w)", r"\1", heading)
        for index, value in enumerate(code):
            heading = heading.replace(f"\0{index}\0", value)
        plain = html.unescape(heading).strip().lower()
        base = "".join(c for c in plain if c.isalnum() or c in "_- ").replace(" ", "-")
        slug, suffix = base, 0
        while slug in anchors:
            suffix += 1
            slug = f"{base}-{suffix}"
        anchors.add(slug)
    return anchors


def main():
    bad, count, anchors = [], 0, {}
    for md in sorted(ROOT.rglob("*.md")):
        if ".git" in md.parts:
            continue
        text = md.read_text(encoding="utf-8")
        text = "\n".join(visible_lines(text))
        for target in LINK_RE.findall(text):
            if re.match(r"^(https?:|mailto:)", target):
                continue
            count += 1
            file, separator, fragment = target.partition("#")
            path = (md.parent / unquote(file)).resolve() if file else md.resolve()
            if not path.exists():
                bad.append(f"{md.relative_to(ROOT).as_posix()}: broken link {target}")
            elif separator and fragment and path.suffix.lower() == ".md":
                if path not in anchors:
                    anchors[path] = heading_anchors(path.read_text(encoding="utf-8"))
                if unquote(fragment) not in anchors[path]:
                    bad.append(f"{md.relative_to(ROOT).as_posix()}: broken anchor {target}")
    for b in bad:
        print(f"FAIL {b}")
    print(f"{count} relative links checked, {len(bad)} broken")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
