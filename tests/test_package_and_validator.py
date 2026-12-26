from __future__ import annotations

import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VALIDATOR = ROOT / "scripts" / "validate_report.py"
PACKAGER = ROOT / "scripts" / "package_skill.py"
SKILL_VALIDATOR = ROOT / "scripts" / "validate_skill.py"
README_VALIDATOR = ROOT / "scripts" / "validate_readme.py"


VALID_REPORT = """# 示例

- **模式：** 标准
- **截止日期：** 2026-08-27
- **近期窗口：** 2026-05-27 至 2026-08-27，包含首尾
- **时区：** Asia/Shanghai
- **地域 / 细分：** 中国 / 中小企业
- **决策 / 读者：** 定位 / 创业者
- **范围 / 排除项：** 协作工具 / 排除财务尽调

## 执行摘要
[事实] 已验证事实 [E001]。[推断 - 中] 解释 [E001]。[未知] 缺口。
## 方法、覆盖与限制
| 来源通道 | 能力 | 状态 | 覆盖 | 限制 | 修复提示 |
|---|---|---|---|---|---|
| 网页 | 浏览器 | ok | 官网 | 无 | 无 |
## 市场定义与地图
正文。
## 竞品全集
正文。
## 对比矩阵
正文。
## 竞品档案
正文。
## 最近三个月动态
验证窗口：2026-05-27 至 2026-08-27，包含首尾。
## 客户与用户声音
正文。
## 战略分析
正文。
## 建议
正文。
## 未知与后续研究行动
正文。
## 证据台账
| 编号 | 主张编号 | 类型 | 来源 | 发布者 | URL / 本地引用 | 发布日期 | 事件日期 | 检索日期 | 窗口归类 | 日期置信度 | 一方 / 独立 | 观察 | 限制 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| E001 | C001 | 身份 | 产品说明 | 团队 | 本地资料：产品说明 | 2026-08-01 | 2026-08-01 | 2026-08-27 | 近期 | 高 | 一方 | 观察 | 内部来源 |
## 来源
- 本地资料：产品说明
"""


class PublicInterfaceTests(unittest.TestCase):
    def run_validator(self, report: str) -> subprocess.CompletedProcess[str]:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "report.md"
            path.write_text(report, encoding="utf-8")
            return subprocess.run(
                ["python3", str(VALIDATOR), str(path), "--json"],
                check=False,
                capture_output=True,
                text=True,
            )

    def test_valid_chinese_report_passes(self) -> None:
        completed = self.run_validator(VALID_REPORT)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertIn('"valid": true', completed.stdout)

    def test_duplicate_evidence_definition_identifies_both_rows(self) -> None:
        row = next(line for line in VALID_REPORT.splitlines() if line.startswith("| E001 |"))
        other = row.replace("产品说明", "另一份资料")
        completed = self.run_validator(VALID_REPORT.replace(row, row + "\n" + other))
        self.assertEqual(completed.returncode, 1)
        self.assertIn("Duplicate evidence ID E001 in ledger rows 1 and 2", completed.stdout)

    def test_invalid_calendar_window_fails(self) -> None:
        completed = self.run_validator(VALID_REPORT.replace("2026-05-27 至 2026-08-27", "2026-05-28 至 2026-08-27"))
        self.assertEqual(completed.returncode, 1)
        self.assertIn("not exactly three calendar months", completed.stdout)

    def test_metadata_must_be_in_the_top_block(self) -> None:
        lines = VALID_REPORT.splitlines()
        metadata = [line for line in lines if line.startswith("- **")]
        moved = "\n".join(line for line in lines if not line.startswith("- **"))
        moved += "\n\n## 附录\n" + "\n".join(metadata) + "\n"
        completed = self.run_validator(moved)
        self.assertEqual(completed.returncode, 1)
        self.assertIn("Missing required metadata", completed.stdout)

    def test_evidence_rows_require_content_and_external_references(self) -> None:
        empty_row = "| E001 |  |  |  |  |  |  |  |  |  |  |  |  |  |"
        invalid = VALID_REPORT.replace(
            "[事实] 已验证事实 [E001]。[推断 - 中] 解释 [E001]。[未知] 缺口。",
            "[事实] 未提供证据。[推断 - 中] 无证据解释。[未知] 缺口。",
        )
        invalid = invalid.replace(
            "| E001 | C001 | 身份 | 产品说明 | 团队 | 本地资料：产品说明 | 2026-08-01 | 2026-08-01 | 2026-08-27 | 近期 | 高 | 一方 | 观察 | 内部来源 |",
            empty_row,
        )
        completed = self.run_validator(invalid)
        self.assertEqual(completed.returncode, 1)
        self.assertIn("empty required cells", completed.stdout)
        self.assertIn("not referenced outside the evidence ledger", completed.stdout)

    def test_archive_contains_skill_root_and_no_cache(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "skill.skill"
            completed = subprocess.run(
                ["python3", str(PACKAGER), "--output", str(output)],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
            with zipfile.ZipFile(output) as archive:
                names = archive.namelist()
                modes = {(entry.external_attr >> 16) & 0o777 for entry in archive.infolist()}
            self.assertIn("market-competitive-analysis-skill/SKILL.md", names)
            self.assertFalse(any("__pycache__" in name or name.endswith(".pyc") for name in names))
            self.assertFalse(any("/assets/readme/" in name for name in names))
            self.assertEqual(modes, {0o644})

    def test_repository_skill_and_readme_contracts(self) -> None:
        for command in (
            ["python3", str(SKILL_VALIDATOR), str(ROOT)],
            ["python3", str(README_VALIDATOR), "--bilingual", str(ROOT / "README.md")],
        ):
            completed = subprocess.run(command, check=False, capture_output=True, text=True)
            self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)

    def test_release_archive_installs_into_a_codex_skills_root(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temp_root = Path(directory)
            archive = temp_root / "skill.skill"
            subprocess.run(
                ["python3", str(PACKAGER), "--output", str(archive)],
                check=True,
                capture_output=True,
                text=True,
            )
            codex_skills = temp_root / ".codex" / "skills"
            with zipfile.ZipFile(archive) as bundle:
                bundle.extractall(codex_skills)
            installed = codex_skills / "market-competitive-analysis-skill"
            completed = subprocess.run(
                ["python3", str(SKILL_VALIDATOR), str(installed)],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)


if __name__ == "__main__":
    unittest.main()
