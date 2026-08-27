#!/usr/bin/env python3
"""Validate this repository's bilingual README structure and local links."""

from __future__ import annotations

import argparse
import re
from pathlib import Path


def slugify(value: str) -> str:
    value = re.sub(r"<[^>]+>", "", value).strip().lower()
    value = re.sub(r"[^\w\- ]", "", value, flags=re.UNICODE)
    return re.sub(r"[\s-]+", "-", value).strip("-")


def validate(path: Path, bilingual: bool) -> list[str]:
    errors: list[str] = []
    text = path.read_text(encoding="utf-8")
    explicit_anchors = set(re.findall(r"<a\s+id=[\"']([^\"']+)[\"']\s*></a>", text, re.IGNORECASE))
    heading_anchors = {slugify(value) for value in re.findall(r"^#{1,6}\s+(.+?)\s*$", text, re.MULTILINE)}
    anchors = explicit_anchors | heading_anchors
    for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", text):
        if target.startswith("#"):
            if target[1:] not in anchors:
                errors.append(f"unresolved anchor: {target}")
            continue
        if re.match(r"^(?:https?://|mailto:)", target):
            continue
        local = target.split("#", 1)[0]
        if local and not (path.parent / local).exists():
            errors.append(f"missing local link: {local}")
    if re.search(r"\bTODO\b|example\.com|\{\{[^{}]+\}\}", text, re.IGNORECASE):
        errors.append("README contains a template placeholder")
    if bilingual:
        required = ('id="简体中文"', 'id="english"', 'href="#简体中文"', 'href="#english"')
        for token in required:
            if token not in text:
                errors.append(f"missing bilingual navigation token: {token}")
        if text.find('id="简体中文"') > text.find('id="english"'):
            errors.append("Chinese content must appear before English content")
        if "README.zh-CN.md" in text:
            errors.append("obsolete split-language README link found")
    return sorted(set(errors))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bilingual", action="store_true")
    parser.add_argument("readme", type=Path)
    args = parser.parse_args()
    try:
        errors = validate(args.readme.resolve(), args.bilingual)
    except (OSError, UnicodeDecodeError) as exc:
        errors = [str(exc)]
    for error in errors:
        print(f"ERROR: {error}")
    print("VALID" if not errors else "INVALID")
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
