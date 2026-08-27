#!/usr/bin/env python3
"""Build a deterministic, independently installable Agent Skill archive."""

from __future__ import annotations

import argparse
import zipfile
from pathlib import Path


SKILL_NAME = "market-competitive-analysis-skill"
ROOT_FILES = ("SKILL.md", "VERSION")
RESOURCE_DIRS = ("agents", "assets", "references", "scripts")
SKIP_PARTS = {"__pycache__", ".readme-architect"}
SKIP_SUFFIXES = {".pyc", ".pyo"}
ARCHIVE_TIMESTAMP = (2026, 1, 1, 0, 0, 0)


def iter_skill_files(root: Path) -> list[Path]:
    paths = [root / name for name in ROOT_FILES if (root / name).is_file()]
    for directory in RESOURCE_DIRS:
        base = root / directory
        if not base.is_dir():
            continue
        for path in base.rglob("*"):
            relative = path.relative_to(root)
            if not path.is_file():
                continue
            if relative.parts[:2] == ("assets", "readme"):
                continue
            if SKIP_PARTS.intersection(relative.parts) or path.suffix in SKIP_SUFFIXES:
                continue
            paths.append(path)
    return sorted(paths, key=lambda path: path.relative_to(root).as_posix())


def build_archive(root: Path, output: Path) -> Path:
    root = root.resolve()
    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in iter_skill_files(root):
            relative = path.relative_to(root).as_posix()
            info = zipfile.ZipInfo(f"{SKILL_NAME}/{relative}", date_time=ARCHIVE_TIMESTAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, path.read_bytes())
    return output


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default=f"dist/{SKILL_NAME}.skill")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    print(build_archive(root, Path(args.output)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
