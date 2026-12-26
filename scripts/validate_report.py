#!/usr/bin/env python3
"""Validate the observable contract of a market research Markdown report."""

from __future__ import annotations

import argparse
import calendar
import json
import re
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path


SECTION_GROUPS = {
    "executive summary": {"executive summary", "执行摘要"},
    "method and coverage": {
        "method, coverage & limitations",
        "method, coverage and limitations",
        "方法、覆盖与限制",
    },
    "market definition": {"market definition & map", "market definition and map", "市场定义与地图"},
    "competitor universe": {"competitor universe", "竞品全集"},
    "comparison matrix": {"comparison matrix", "对比矩阵"},
    "competitor profiles": {"competitor profiles", "竞品档案"},
    "recent developments": {"recent three-month developments", "最近三个月动态"},
    "customer voice": {"customer & user voice", "customer and user voice", "客户与用户声音"},
    "strategic analysis": {"strategic analysis", "战略分析"},
    "recommendations": {"recommendations", "建议"},
    "unknowns": {"unknowns & next research actions", "unknowns and next research actions", "未知与后续研究行动"},
    "evidence ledger": {"evidence ledger", "证据台账"},
    "sources": {"sources", "来源"},
}

SOURCE_STATUSES = {
    "ok",
    "partial",
    "no-results",
    "blocked",
    "rate-limited",
    "auth-failed",
    "timeout",
    "skipped-unconfigured",
    "not-requested",
    "error",
}

METADATA_FIELDS = {
    "mode": ("Mode", "模式"),
    "as-of date": ("As-of date", "截止日期"),
    "recent window": ("Recent window", "近期窗口"),
    "timezone": ("Timezone", "时区"),
    "geography and segment": ("Geography / segment", "Geography and segment", "地域 / 细分", "地域与细分"),
    "decision and audience": ("Decision / audience", "Decision and audience", "决策 / 读者", "决策与读者"),
    "scope and exclusions": ("Scope / exclusions", "Scope and exclusions", "范围 / 排除项", "范围与排除项"),
}

COVERAGE_COLUMNS = (
    ("Source lane", "来源通道"),
    ("Capability", "能力"),
    ("Status", "状态"),
    ("Coverage", "覆盖"),
    ("Limitation", "限制"),
    ("Fix hint", "修复提示"),
)

LEDGER_COLUMNS = (
    ("ID", "编号"),
    ("Claim IDs", "主张编号"),
    ("Type", "类型"),
    ("Source", "来源"),
    ("Publisher", "发布者"),
    ("URL / Local Ref", "URL / 本地引用"),
    ("Published", "发布日期"),
    ("Event Date", "事件日期"),
    ("Retrieved", "检索日期"),
    ("Window", "窗口归类"),
    ("Date Confidence", "日期置信度"),
    ("First-party / Independent", "一方 / 独立"),
    ("Observation", "观察"),
    ("Limitations", "限制"),
)

RECENCY_DISABLED = re.compile(
    r"not[- ]requested|not in scope|disabled|未请求|不在范围|未启用",
    re.IGNORECASE,
)


@dataclass
class Result:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def valid(self) -> bool:
        return not self.errors


def subtract_calendar_months(value: date, months: int) -> date:
    month_index = value.year * 12 + value.month - 1 - months
    year, zero_based_month = divmod(month_index, 12)
    month = zero_based_month + 1
    day = min(value.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def normalize_metadata_key(value: str) -> str:
    value = value.strip().strip("*` ")
    return re.sub(r"[\s/_&\-、]+", "", value.lower())


def extract_metadata_line(preamble: str, aliases: tuple[str, ...]) -> str | None:
    expected = {normalize_metadata_key(alias) for alias in aliases}
    for line in preamble.splitlines():
        match = re.match(r"^\s*(?:[-*+]\s+)?(?:\*\*)?(.+?)(?:\*\*)?\s*[:：]\s*(.+?)\s*$", line)
        if match and normalize_metadata_key(match.group(1)) in expected and match.group(2).strip("* "):
            return line
    return None


def parse_iso_dates(line: str | None) -> list[date]:
    if not line:
        return []
    values = re.findall(r"\b\d{4}-\d{2}-\d{2}\b", line)
    parsed: list[date] = []
    for value in values:
        try:
            parsed.append(date.fromisoformat(value))
        except ValueError:
            pass
    return parsed


def normalize_heading(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())


def section_body(text: str, aliases: set[str]) -> str | None:
    matches = list(re.finditer(r"^##\s+(.+?)\s*$", text, flags=re.MULTILINE))
    for index, match in enumerate(matches):
        if normalize_heading(match.group(1)) in aliases:
            end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
            return text[match.end() : end].strip()
    return None


def normalize_cell(value: str) -> str:
    return re.sub(r"[\s/_&\-、]+", "", value.strip().lower())


def has_table_header(section: str, required_columns: tuple[tuple[str, ...], ...]) -> bool:
    expected = [{normalize_cell(alias) for alias in aliases} for aliases in required_columns]
    for line in section.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = {normalize_cell(cell) for cell in line.strip().strip("|").split("|")}
        if all(cells.intersection(aliases) for aliases in expected):
            return True
    return False


def parse_markdown_table(
    section: str, required_columns: tuple[tuple[str, ...], ...]
) -> tuple[list[str], list[list[str]]] | None:
    expected = [{normalize_cell(alias) for alias in aliases} for aliases in required_columns]
    lines = [line.strip() for line in section.splitlines() if line.strip().startswith("|")]
    for index, line in enumerate(lines):
        header = [cell.strip() for cell in line.strip("|").split("|")]
        normalized = [normalize_cell(cell) for cell in header]
        if not all(any(cell in aliases for cell in normalized) for aliases in expected):
            continue
        rows: list[list[str]] = []
        for row_line in lines[index + 1 :]:
            cells = [cell.strip() for cell in row_line.strip("|").split("|")]
            if all(re.fullmatch(r":?-{3,}:?", cell.replace(" ", "")) for cell in cells):
                continue
            if len(cells) == len(header):
                rows.append(cells)
        return header, rows
    return None


def validate(text: str) -> Result:
    result = Result()
    first_section = re.search(r"^##\s+", text, flags=re.MULTILINE)
    preamble = text[: first_section.start()] if first_section else text
    headings = {
        normalize_heading(match.group(1))
        for match in re.finditer(r"^##\s+(.+?)\s*$", text, flags=re.MULTILINE)
    }

    bodies: dict[str, str] = {}
    for label, aliases in SECTION_GROUPS.items():
        body = section_body(text, aliases)
        if not headings.intersection(aliases) or body is None:
            result.errors.append(f"Missing required section: {label}")
        elif not body.strip():
            result.errors.append(f"Required section is empty: {label}")
        else:
            bodies[label] = body

    placeholders = sorted(set(re.findall(r"\{\{[^{}]+\}\}", text)))
    if placeholders:
        preview = ", ".join(placeholders[:5])
        result.errors.append(f"Unresolved template placeholders: {preview}")

    metadata: dict[str, str | None] = {}
    for label, aliases in METADATA_FIELDS.items():
        metadata[label] = extract_metadata_line(preamble, aliases)
        if not metadata[label]:
            result.errors.append(f"Missing required metadata: {label}")

    as_of_line = metadata["as-of date"]
    recent_line = metadata["recent window"]
    timezone_line = metadata["timezone"]
    mode_line = metadata["mode"]

    as_of_dates = parse_iso_dates(as_of_line)
    recent_dates = parse_iso_dates(recent_line)
    recency_disabled = bool(recent_line and RECENCY_DISABLED.search(recent_line))
    if len(as_of_dates) != 1:
        result.errors.append("As-of metadata must contain exactly one valid ISO date")
    if recency_disabled:
        if recent_dates:
            result.errors.append("A disabled recent window must not contain dates")
        recent_body = bodies.get("recent developments", "")
        if not RECENCY_DISABLED.search(recent_body):
            result.errors.append("Recent section must state that recency was not requested")
    elif len(recent_dates) != 2:
        result.errors.append("Recent-window metadata must contain exactly two valid ISO dates")
    elif recent_dates[0] > recent_dates[1]:
        result.errors.append("Recent-window start is after its end")
    else:
        expected_start = subtract_calendar_months(recent_dates[1], 3)
        if recent_dates[0] != expected_start:
            result.errors.append(
                "Recent window is not exactly three calendar months: "
                f"expected {expected_start.isoformat()} to {recent_dates[1].isoformat()}"
            )
        if as_of_dates and recent_dates[1] != as_of_dates[0]:
            result.errors.append("Recent-window end must equal the as-of date")
        recent_body_dates = parse_iso_dates(bodies.get("recent developments"))
        if recent_body_dates[:2] != recent_dates:
            result.errors.append("Recent section must repeat the exact metadata window")

    if not timezone_line or "{{" in timezone_line:
        result.errors.append("Timezone metadata is missing or unresolved")
    if not mode_line or not re.search(r"\b(standard|deep)\b|标准|深度", mode_line, re.IGNORECASE):
        result.errors.append("Mode metadata must identify standard/deep or 标准/深度")

    label_groups = {
        "Fact/事实": (r"\[Fact\]", r"\[事实\]"),
        "Inference/推断": (r"\[Inference(?:\s*-\s*[^\]]+)?\]", r"\[推断(?:\s*-\s*[^\]]+)?\]"),
        "Unknown/未知": (r"\[Unknown\]", r"\[未知\]"),
    }
    for label, patterns in label_groups.items():
        if not any(re.search(pattern, text, re.IGNORECASE) for pattern in patterns):
            result.errors.append(f"Missing visible claim label: {label}")

    coverage_body = bodies.get("method and coverage", "")
    if coverage_body and not has_table_header(coverage_body, COVERAGE_COLUMNS):
        result.errors.append("Capability coverage table is missing required columns")

    ledger_body = bodies.get("evidence ledger", "")
    ledger_table = parse_markdown_table(ledger_body, LEDGER_COLUMNS) if ledger_body else None
    if ledger_body and ledger_table is None:
        result.errors.append("Evidence ledger table is missing required columns")

    first_rows: dict[str, int] = {}
    if ledger_table:
        header, rows = ledger_table
        normalized_header = [normalize_cell(cell) for cell in header]
        id_aliases = {normalize_cell(alias) for alias in LEDGER_COLUMNS[0]}
        id_index = next(index for index, cell in enumerate(normalized_header) if cell in id_aliases)
        for row_number, row in enumerate(rows, start=1):
            evidence_id = row[id_index]
            if not re.fullmatch(r"E\d{3,}", evidence_id):
                result.errors.append(f"Evidence ledger row {row_number} has an invalid evidence ID")
                continue
            first_row = first_rows.setdefault(evidence_id, row_number)
            if first_row != row_number:
                result.errors.append(
                    f"Duplicate evidence ID {evidence_id} in ledger rows {first_row} and {row_number}"
                )
            empty_columns = [header[index] for index, cell in enumerate(row) if not cell.strip()]
            if empty_columns:
                result.errors.append(
                    f"Evidence ledger row {evidence_id} has empty required cells: " + ", ".join(empty_columns)
                )

    defined_ids = first_rows.keys()
    if not defined_ids:
        result.errors.append("Evidence ledger defines no IDs such as E001")
    report_without_ledger = text.replace(ledger_body, "", 1) if ledger_body else text
    referenced_ids = set(re.findall(r"\bE\d{3,}\b", report_without_ledger))
    undefined = sorted(referenced_ids - defined_ids)
    if undefined:
        result.errors.append("Evidence IDs used but not defined in the ledger: " + ", ".join(undefined))
    unreferenced = sorted(defined_ids - referenced_ids)
    if unreferenced:
        result.errors.append(
            "Evidence IDs defined but not referenced outside the evidence ledger: " + ", ".join(unreferenced)
        )

    status_pattern = r"\b(?:" + "|".join(re.escape(status) for status in SOURCE_STATUSES) + r")\b"
    if not re.search(status_pattern, coverage_body):
        result.errors.append("Capability coverage contains no recognized source-lane status")

    if not re.search(r"https?://|\b(local|internal|本地|内部)[^|\n]*", text, re.IGNORECASE):
        result.warnings.append("No web URL or explicit local/internal source reference was found")

    if "90 days" in text.lower() or "90天" in text:
        result.warnings.append("Report mentions 90 days; verify it does not replace the calendar-month window")

    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, help="Markdown report to validate")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable results")
    args = parser.parse_args()

    if not args.report.is_file():
        print(f"error: report not found: {args.report}", file=sys.stderr)
        return 2

    try:
        text = args.report.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        print("error: report must be UTF-8 text", file=sys.stderr)
        return 2

    result = validate(text)
    payload = {"valid": result.valid, "errors": result.errors, "warnings": result.warnings}
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        for message in result.errors:
            print(f"ERROR: {message}")
        for message in result.warnings:
            print(f"WARNING: {message}")
        print("VALID" if result.valid else "INVALID")

    return 0 if result.valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
