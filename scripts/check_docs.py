#!/usr/bin/env python3
"""Check repository documentation: relative links, anchors, and index coverage.

The repository has no third-party documentation linter, so this script is the
documentation gate. It enforces three things that a reviewer cannot cheaply check
by hand:

* local destinations in single-line Markdown links, images, and reference
  definitions resolve, with exact
  filename case so a tree that passes on a case-insensitive host still passes on
  Linux CI;
* Markdown fragments (``path#anchor``) match an ATX heading slug or an
  explicit ``{#id}``/``<a id=...>`` anchor in the target file;
* ``docs/documentation-index.md`` lists every long-lived document under ``docs/``.

``Archived versions/`` is immutable historical evidence and is not checked: its
relative links cannot be repaired without rewriting the archive.
"""

from __future__ import annotations

import json
import os
import re
import sys
import unicodedata
from html import unescape
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "docs" / "documentation-index.md"
ARCHIVE = "Archived versions"
GENERATED_OUTPUT = ("docs", "manuscript", "output")
SKIP_DIRS = {
    ".git", ".venv", "venv", "env", "__pycache__", "node_modules",
    ".pytest_cache", ".mypy_cache", ".ruff_cache", ".tox", ".nox",
    "site-packages", "build", "dist",
}

FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
INLINE_CODE = re.compile(r"(?<!`)(`+)(?!`)([^\n]*?)(?<!`)\1(?!`)")
LABEL_CHAR = r"(?:\\.|[^\\\]\n])"
DESTINATION_CHAR = r"(?:\\[^\n]|[^\\\s()<>])"
BALANCED_DESTINATION_CHAR = DESTINATION_CHAR
# CommonMark requires at least three levels of nested parentheses in destinations.
for _ in range(3):
    BALANCED_DESTINATION_CHAR = rf"(?:{DESTINATION_CHAR}|\({BALANCED_DESTINATION_CHAR}*\))"
DESTINATION = rf"(?:<(?:\\.|[^<>\\\n])*>|{BALANCED_DESTINATION_CHAR}+)"
TITLE = r"""(?:"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|\((?:\\.|[^()\\\n])*\))"""
LINK = re.compile(rf"(?<!\\)!?\[{LABEL_CHAR}*\]\([ \t]*({DESTINATION})(?:[ \t]+{TITLE})?[ \t]*\)")
DEFINITION = re.compile(rf"^ {{0,3}}\[{LABEL_CHAR}+\]:[ \t]*({DESTINATION})(?:[ \t]+{TITLE})?[ \t]*$")
HEADING = re.compile(r"^ {0,3}#{1,6}[ \t]+(.*?)(?:[ \t]+#+)?[ \t]*$")
EXPLICIT_ID = re.compile(r"\{#([^}\s]+)\}")
HTML_ANCHOR = re.compile(r"<a\s[^>]*?(?<!\S)(?:id|name)\s*=\s*(['\"])(.*?)\1", re.IGNORECASE)
INLINE_TOKEN = re.compile(rf"{INLINE_CODE.pattern}|<!--.*?(?:-->|$)")
ESCAPED_PUNCTUATION = re.compile(r"\\([!-/:-@\[-`{-~])")
SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
SLUG_DROP = re.compile(r"[^\w\- ]", re.UNICODE)
UNDERSCORE_EMPHASIS = re.compile(r"(?<!\w)(_{1,3})(?=\S)(.*?)(?<=\S)\1(?!\w)")


def normalize(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def slugify(heading: str) -> str:
    text = EXPLICIT_ID.sub("", heading)
    parts = []
    start = 0
    for code in INLINE_CODE.finditer(text):
        parts.extend((unformat_heading(text[start:code.start()]), code[2]))
        start = code.end()
    parts.append(unformat_heading(text[start:]))
    text = "".join(parts)
    text = normalize(unescape(text)).strip().lower()
    return SLUG_DROP.sub("", text).replace(" ", "-")


def unformat_heading(text: str) -> str:
    return UNDERSCORE_EMPHASIS.sub(r"\2", text).replace("*", "")


def markdown_files() -> list[Path]:
    files = []
    for directory, names, filenames in os.walk(ROOT, followlinks=False):
        current = Path(directory)
        names[:] = sorted(
            name for name in names
            if name not in SKIP_DIRS
            and not (current == ROOT and name == ARCHIVE)
            and not (current / name).is_symlink()
        )
        files.extend(
            current / name for name in sorted(filenames)
            if name.endswith(".md") and not (current / name).is_symlink()
        )
    return sorted(files)


def strip_code(text: str, *, inline: bool = True) -> str:
    """Blank fences and comments, and optionally hide inline code spans."""

    lines = []
    fence = ""
    in_comment = False
    for line in text.splitlines():
        match = FENCE.match(line) if not in_comment else None
        if fence:
            if (
                match and match[1][0] == fence[0]
                and len(match[1]) >= len(fence) and not match[2].strip()
            ):
                fence = ""
            lines.append("")
        elif match:
            fence = match[1]
            lines.append("")
        else:
            if in_comment:
                _, closing, line = line.partition("-->")
                in_comment = not closing
            parts = []
            start = 0
            for token in INLINE_TOKEN.finditer(line):
                parts.append(line[start:token.start()])
                if token[1]:
                    if not inline:
                        parts.append(token[0])
                else:
                    in_comment = not token[0].endswith("-->")
                start = token.end()
            parts.append(line[start:])
            lines.append("".join(parts))
    return "\n".join(lines)


def anchors(path: Path) -> set[str]:
    try:
        text = strip_code(path.read_text(encoding="utf-8"), inline=False)
    except (OSError, UnicodeDecodeError):
        return set()
    found = set()
    for line in text.splitlines():
        anchor_text = INLINE_CODE.sub("", line)
        found.update(EXPLICIT_ID.findall(anchor_text))
        found.update(match[2] for match in HTML_ANCHOR.finditer(anchor_text))
        match = HEADING.match(line)
        if match:
            slug = slugify(match.group(1))
            if slug:
                seen = 1
                candidate = slug
                while candidate in found:
                    candidate = f"{slug}-{seen}"
                    seen += 1
                found.add(candidate)
    return found


def link_path(path: Path, raw_path: str) -> Path | None:
    """Resolve a local Markdown destination with exact filename case."""

    decoded = unquote(raw_path)
    if decoded.startswith("/"):
        relative = Path(decoded.lstrip("/"))
    else:
        relative = path.parent.relative_to(ROOT) / decoded
    current = ROOT
    for part in relative.parts:
        if part in ("", "."):
            continue
        if part == "..":
            if current == ROOT:
                return None
            current = current.parent
            continue
        try:
            entries = {entry.name: entry for entry in current.iterdir()}
        except OSError:
            return None
        entry = entries.get(part)
        if entry is None:
            canonical = normalize(part)
            entry = next((item for name, item in entries.items() if normalize(name) == canonical), None)
        if entry is None:
            return None
        current = entry
    try:
        destination = current.resolve(strict=True)
    except (OSError, RuntimeError, ValueError):
        return None
    return destination if destination.is_relative_to(ROOT) else None


def targets(text: str) -> list[tuple[int, str]]:
    found = []
    for number, line in enumerate(text.splitlines(), start=1):
        definition = DEFINITION.match(line)
        if definition:
            found.append((number, definition[1]))
            continue
        found.extend((number, match[1]) for match in LINK.finditer(line))
    return [
        (number, unescape(ESCAPED_PUNCTUATION.sub(r"\1", target.removeprefix("<").removesuffix(">"))))
        for number, target in found
    ]


def check(path: Path, cache: dict[Path, set[str]]) -> tuple[list[tuple[int, str]], list[str]]:
    problems = []
    try:
        links = targets(strip_code(path.read_text(encoding="utf-8")))
    except (OSError, UnicodeDecodeError) as exc:
        return [], [f"{path.relative_to(ROOT)}: unreadable: {exc}"]
    for number, target in links:
        if not target or SCHEME.match(target):
            continue
        location = f"{path.relative_to(ROOT)}:{number}"
        if target.startswith("//"):
            continue
        raw_path, _, fragment = target.partition("#")
        raw_path = raw_path.split("?", 1)[0]
        if not raw_path:
            destination = path
        else:
            destination = link_path(path, raw_path)
            if destination is None:
                problems.append(f"{location}: unresolved link target {target!r}")
                continue
        if not fragment:
            continue
        if destination.suffix.lower() != ".md":
            continue
        if destination not in cache:
            cache[destination] = anchors(destination)
        if unquote(fragment) not in cache[destination]:
            problems.append(f"{location}: missing anchor #{fragment} in {raw_path!r}")
    return links, problems


def index_coverage(files: list[Path], links: list[tuple[int, str]] | None) -> list[str]:
    if links is None:
        return ["docs/documentation-index.md is missing"]
    listed = set()
    for _, target in links:
        if SCHEME.match(target) or target.startswith("//"):
            continue
        raw_path = target.partition("#")[0].split("?", 1)[0]
        if not raw_path:
            continue
        destination = link_path(INDEX, raw_path)
        if destination is not None:
            listed.add(destination.relative_to(ROOT).as_posix())
    missing = []
    for path in files:
        relative = path.relative_to(ROOT).as_posix()
        if not relative.startswith("docs/"):
            continue
        if relative.startswith("/".join(GENERATED_OUTPUT) + "/"):
            continue
        # The manuscript is an ordered section set indexed by its own hub page.
        if relative.startswith("docs/manuscript/") and relative != "docs/manuscript/README.md":
            continue
        if relative not in listed:
            missing.append(relative)
    return [f"docs/documentation-index.md does not list {item}" for item in sorted(missing)]


def main() -> int:
    as_json = "--json" in sys.argv[1:]
    files = markdown_files()
    cache: dict[Path, set[str]] = {}
    problems: list[str] = []
    index_links = None
    links = 0
    for path in files:
        document_links, errors = check(path, cache)
        links += len(document_links)
        problems.extend(errors)
        if path == INDEX:
            index_links = document_links
    problems.extend(index_coverage(files, index_links))
    if as_json:
        print(
            json.dumps(
                {
                    "documents": len(files),
                    "links": links,
                    "problems": problems,
                    "skipped": f"{ARCHIVE}/",
                },
                indent=2,
                sort_keys=True,
            )
        )
        return 1 if problems else 0
    for problem in problems:
        print(f"ERROR {problem}")
    print(
        f"checked {len(files)} Markdown files, {links} links, "
        f"{len(problems)} problem(s); skipped immutable '{ARCHIVE}/'"
    )
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
