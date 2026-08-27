#!/usr/bin/env python3
"""Validate the portable public contract of an Agent Skill directory."""

from __future__ import annotations

import argparse
import re
from pathlib import Path


ALLOWED_KEYS = {"name", "description", "license", "allowed-tools", "metadata"}


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    match = re.match(r"^---\n(.*?)\n---(?:\n|$)", text, re.DOTALL)
    if not match:
        raise ValueError("SKILL.md must start with YAML frontmatter")
    fields: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if not line.strip() or line.startswith((" ", "\t")):
            continue
        key, separator, value = line.partition(":")
        if not separator:
            raise ValueError(f"invalid frontmatter line: {line}")
        fields[key.strip()] = value.strip().strip("\"'")
    return fields, text[match.end() :]


def validate(root: Path) -> list[str]:
    errors: list[str] = []
    skill_file = root / "SKILL.md"
    if not skill_file.is_file():
        return ["SKILL.md not found"]
    try:
        fields, body = parse_frontmatter(skill_file.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        return [str(exc)]
    unexpected = sorted(set(fields) - ALLOWED_KEYS)
    if unexpected:
        errors.append("unexpected frontmatter keys: " + ", ".join(unexpected))
    name = fields.get("name", "")
    description = fields.get("description", "")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name) or len(name) > 64:
        errors.append("name must be 1-64 characters of lowercase hyphen-case")
    if not description or len(description) > 1024 or "<" in description or ">" in description:
        errors.append("description must be non-empty, at most 1024 characters, and contain no angle brackets")
    if re.search(r"^\s*\[TODO:[^\n]*\]\s*$", body, flags=re.MULTILINE):
        errors.append("skill instructions contain an unfinished TODO placeholder")
    for match in re.finditer(r"\[[^\]]+\]\(([^)]+)\)", body):
        target = match.group(1).split("#", 1)[0]
        if target and not re.match(r"^[a-z]+://", target) and not (root / target).is_file():
            errors.append(f"missing local link target: {target}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skill_directory", type=Path)
    args = parser.parse_args()
    errors = validate(args.skill_directory.resolve())
    for error in errors:
        print(f"ERROR: {error}")
    print("VALID" if not errors else "INVALID")
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
