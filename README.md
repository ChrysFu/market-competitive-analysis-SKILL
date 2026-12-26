<a id="readme-top"></a>

# market-competitive-analysis-SKILL

Evidence-led Chinese market research and competitive analysis for Agent Skills hosts.

[![Validate](https://github.com/ChrysFu/market-competitive-analysis-SKILL/actions/workflows/validate.yml/badge.svg)](https://github.com/ChrysFu/market-competitive-analysis-SKILL/actions/workflows/validate.yml)
![Built with Python](https://img.shields.io/badge/Built%20with-Python-0EA5E9?style=flat-square)
![Tests included](https://img.shields.io/badge/Tests-included-14B8A6?style=flat-square)

<div align="right"><a href="#简体中文">简体中文</a> | <a href="#english">English</a></div>

## Table of Contents

- [简体中文](#简体中文)
  - [概览](#zh-overview)
  - [核心能力](#zh-capabilities)
  - [报告预览](#zh-report-preview)
  - [安装](#zh-installation)
  - [使用](#zh-usage)
  - [报告契约](#zh-report-contract)
  - [工作流](#zh-workflow)
  - [验证与打包](#zh-validation)
  - [项目结构](#zh-structure)
  - [设计来源](#zh-credits)
- [English](#english)
  - [Overview](#en-overview)
  - [Capabilities](#en-capabilities)
  - [Report preview](#en-report-preview)
  - [Installation](#en-installation)
  - [Usage](#en-usage)
  - [Report contract](#en-report-contract)
  - [Workflow](#en-workflow)
  - [Validation and packaging](#en-validation)
  - [Repository structure](#en-structure)
  - [Design sources](#en-credits)
- [License / 许可](#license)

<a id="简体中文"></a>

## 简体中文

<a id="zh-overview"></a>

### 概览

`market-competitive-analysis-SKILL` 是一个面向创业、产品、市场、增长与战略决策的中文 Agent Skill，内部调用标识为 `$market-competitive-analysis-skill`。它把市场调研组织为“决策问题 → 来源路由 → 证据台账 → 分析 → Markdown 报告”，避免把搜索结果直接拼成结论。

Skill 默认启用最近三个自然月的竞争情报，并将准确起止日期、时区、事件日期与发布日期写入报告。用户也可以明确排除近期模块，此时报告会记录为`未请求`，而不是暗示已经完成检索。

<a id="zh-capabilities"></a>

### 核心能力

- **两种研究模式：** 标准模式用于形成支持决策的市场与竞品概览；深度模式增加更强的三角验证、反证、历史基线，以及适用时的规模、监管、生态、护城河和情景分析。
- **按主张类型选源：** 产品、定价、监管、融资、市场规模、用户声音、设计和近期战略分别使用对应的优先证据。
- **工具可降级：** 支持本地资料、结构化 API、网页搜索、浏览器、社区来源和图片搜索；可选通道不可用时继续执行，并记录状态与限制。
- **证据分层：** 重要结论明确标为`事实`、`推断`或`未知`；缺失数据不会自动记为零分。
- **近期性控制：** 最近窗口按三个自然月计算，不使用固定 90 天；旧事件的近期转载仍归入历史基线。
- **可验证输出：** 自带标准库 Python 校验器，检查报告章节、元数据、时间窗、证据编号、来源状态和未替换占位符。正文可多次引用同一证据；台账中每个编号只能定义一次，重复时会显示首次和重复出现的数据行号。

<a id="zh-report-preview"></a>

### 报告预览

[![真实前向测试报告的摘要预览](assets/readme/report-preview.png)](assets/readme/report-preview.png)

该图来自本项目的真实前向测试报告，展示执行摘要、关键比较、证据编号和最近三个自然月窗口。它是报告第一页风格的摘要预览，不替代完整证据台账、来源与限制说明。

<a id="zh-installation"></a>

### 安装

#### 从 GitHub Releases 安装

下载最新的 `.skill` 资产：

```bash
curl -L https://github.com/ChrysFu/market-competitive-analysis-SKILL/releases/latest/download/market-competitive-analysis-skill.skill \
  -o market-competitive-analysis-skill.skill
```

安装到 Codex：

```bash
mkdir -p "${CODEX_HOME:-$HOME/.codex}/skills"
unzip -q market-competitive-analysis-skill.skill -d "${CODEX_HOME:-$HOME/.codex}/skills"
```

安装到 Claude Code 的用户级 skills 目录：

```bash
mkdir -p "$HOME/.claude/skills"
unzip -q market-competitive-analysis-skill.skill -d "$HOME/.claude/skills"
```

安装后开启一个新的 Agent 对话，让宿主重新发现 skill。CI 会把 Release 结构的归档解压到临时 `.codex/skills` 目录并验证已安装 Skill 的结构；实际发现行为仍以 Codex 当前版本为准。Claude Code 使用相同的 Agent Skills 目录结构，但本项目未自动验证其发现行为。

#### 从源码安装

```bash
git clone https://github.com/ChrysFu/market-competitive-analysis-SKILL.git
cp -R market-competitive-analysis-SKILL "${CODEX_HOME:-$HOME/.codex}/skills/market-competitive-analysis-skill"
```

<a id="zh-usage"></a>

### 使用

标准模式示例：

```text
使用 $market-competitive-analysis-skill，以标准模式研究中国中小团队知识协作市场，
比较 Notion、飞书知识库和语雀，并输出带证据台账的 Markdown 报告。
```

深度模式示例：

```text
使用 $market-competitive-analysis-skill，以深度模式分析中国 AI 客服 SaaS 市场，
允许自动发现竞品，覆盖商业模式、监管、生态、护城河、最近三个自然月动态和情景分析。
```

对本地或内部资料有保密要求时，应在请求中明确指出。Skill 默认不把内部资料发送给外部服务，除非用户明确授权。

<a id="zh-report-contract"></a>

### 报告契约

默认输出一份新的 Markdown 文件，不覆盖用户提供的源文件。报告包含 13 个一级章节：

1. 执行摘要
2. 方法、覆盖与限制
3. 市场定义与地图
4. 竞品全集
5. 对比矩阵
6. 竞品档案
7. 最近三个月动态
8. 客户与用户声音
9. 战略分析
10. 建议
11. 未知与后续研究行动
12. 证据台账
13. 来源

重要事实使用 `E001` 等稳定编号。来源通道会记录 `ok`、`partial`、`no-results`、`blocked`、`rate-limited`、`auth-failed`、`timeout`、`skipped-unconfigured`、`not-requested` 或 `error`。

<a id="zh-workflow"></a>

### 工作流

[![证据驱动的市场与竞品研究流程](assets/readme/research-workflow-zh.drawio.png)](assets/readme/research-workflow-zh.drawio.png)

流程从决策问题和研究模式开始，经能力盘点、来源路由、有界检索和证据台账进入比较与战略分析。交付门槛未通过时，只对高影响缺口执行定向验证，而不是无限扩展检索。

可编辑源文件：[research-workflow-zh.drawio](assets/readme/research-workflow-zh.drawio)

研究循环会在新查询不再增加重要主张、来源或矛盾时停止。标准模式进行一轮压力测试，深度模式最多进行两轮；剩余缺口会进入“未知与后续研究行动”。

<a id="zh-validation"></a>

### 验证与打包

验证一份研究报告：

```bash
python3 scripts/validate_report.py REPORT.md --json
```

运行仓库测试：

```bash
python3 -m unittest discover -s tests -v
```

验证 Skill 与双语 README：

```bash
python3 scripts/validate_skill.py .
python3 scripts/validate_readme.py --bilingual README.md
```

生成确定性的 `.skill` 资产：

```bash
python3 scripts/package_skill.py --output dist/market-competitive-analysis-skill.skill
unzip -t dist/market-competitive-analysis-skill.skill
```

这些脚本只使用 Python 标准库。

<a id="zh-structure"></a>

### 项目结构

```text
market-competitive-analysis-SKILL/
├── SKILL.md
├── agents/openai.yaml
├── assets/report-template.md
├── assets/readme/
│   ├── report-preview.png
│   ├── research-workflow-zh.drawio
│   ├── research-workflow-zh.drawio.png
│   ├── research-workflow-en.drawio
│   └── research-workflow-en.drawio.png
├── references/
│   ├── analysis-frameworks.md
│   ├── evidence-policy.md
│   ├── report-contract.md
│   ├── source-routing.md
│   └── workflow.md
├── scripts/
│   ├── package_skill.py
│   ├── validate_readme.py
│   ├── validate_skill.py
│   └── validate_report.py
└── tests/test_package_and_validator.py
```

<a id="zh-credits"></a>

### 设计来源

本项目采用独立措辞与实现，设计研究参考了：

- [`mvanhorn/last30days-skill`](https://github.com/mvanhorn/last30days-skill)：能力检测、来源结果、消歧、规范化和近期证据处理。
- [`Moumoon1/AI-Auto-Competitive-Analysis-SKILL`](https://github.com/Moumoon1/AI-Auto-Competitive-Analysis-SKILL)：当前默认分支实际是 App 体验走查工具；仅参考其有界观察与证据循环思想。
- [`zaynzayn-au/market-research-cn-skill`](https://github.com/zaynzayn-au/market-research-cn-skill)：多维采集、双语检索和有界战略压力测试。
- 用户提供的竞品设计调研 PDF：参考了需求澄清、视觉证据、来源溯源和本地化原则；原 PDF 不随仓库分发。

<p align="right"><a href="#readme-top">返回顶部</a></p>

<a id="english"></a>

## English

<a id="en-overview"></a>

### Overview

`market-competitive-analysis-SKILL` is a Chinese Agent Skill for startup, product, market, growth, and strategy decisions. Its internal invocation name is `$market-competitive-analysis-skill`. It turns research into a controlled sequence: decision question, source routing, evidence ledger, analysis, and a Markdown report.

Recent intelligence is enabled by default and uses the exact three-calendar-month interval ending on the as-of date. Publication dates and event dates remain separate. A user can explicitly exclude the recent module, in which case the report records `not requested` instead of implying that retrieval occurred.

<a id="en-capabilities"></a>

### Capabilities

- **Two research modes:** Standard produces a decision-ready overview. Deep adds stronger triangulation, counter-evidence, historical baselines, and relevant sizing, regulatory, ecosystem, moat, and scenario work.
- **Claim-specific routing:** Product, pricing, regulation, funding, market size, customer voice, design, and recent strategy use different preferred evidence lanes.
- **Graceful degradation:** Local documents, structured APIs, web search, browsers, community sources, and image search are optional capabilities with explicit outcome states.
- **Evidence layers:** Material conclusions are labeled as `Fact`, `Inference`, or `Unknown`; missing data is not converted into a zero score.
- **Recency discipline:** The recent window is three calendar months, not a fixed 90 days. Recent republication does not turn an old event into a recent event.
- **Validated output:** A standard-library Python CLI checks report sections, metadata, date windows, evidence IDs, source outcomes, and unresolved placeholders. The report may cite an ID repeatedly, but the ledger must define it once. Duplicate definitions report both data row numbers.

<a id="en-report-preview"></a>

### Report preview

[![Summary preview of a real forward-test report](assets/readme/report-preview.png)](assets/readme/report-preview.png)

This image comes from the project's real forward-test report and shows its executive findings, decision matrix, evidence IDs, and three-calendar-month window. It is a first-page-style summary preview, not a substitute for the full evidence ledger, sources, and limitations.

<a id="en-installation"></a>

### Installation

#### Install from GitHub Releases

Download the latest `.skill` asset:

```bash
curl -L https://github.com/ChrysFu/market-competitive-analysis-SKILL/releases/latest/download/market-competitive-analysis-skill.skill \
  -o market-competitive-analysis-skill.skill
```

Install for Codex:

```bash
mkdir -p "${CODEX_HOME:-$HOME/.codex}/skills"
unzip -q market-competitive-analysis-skill.skill -d "${CODEX_HOME:-$HOME/.codex}/skills"
```

Install in Claude Code's user-level skills directory:

```bash
mkdir -p "$HOME/.claude/skills"
unzip -q market-competitive-analysis-skill.skill -d "$HOME/.claude/skills"
```

Start a new agent conversation after installation so the host can rediscover skills. CI extracts the release-shaped archive into a temporary `.codex/skills` directory and validates the installed Skill structure; actual discovery still depends on the current Codex version. Claude Code uses the same Agent Skills folder structure, but this project does not automatically verify its discovery behavior.

#### Install from source

```bash
git clone https://github.com/ChrysFu/market-competitive-analysis-SKILL.git
cp -R market-competitive-analysis-SKILL "${CODEX_HOME:-$HOME/.codex}/skills/market-competitive-analysis-skill"
```

<a id="en-usage"></a>

### Usage

Standard-mode example:

```text
Use $market-competitive-analysis-skill in standard mode to study China's knowledge collaboration market
for small and midsize teams. Compare Notion, Feishu Wiki, and Yuque, and produce a Markdown report
with an evidence ledger.
```

Deep-mode example:

```text
Use $market-competitive-analysis-skill in deep mode to analyze China's AI customer-service SaaS market.
Discover competitors and cover business models, regulation, ecosystems, moats, the latest three
calendar months, and scenario analysis.
```

State confidentiality restrictions when supplying local or internal documents. The skill does not send internal material to external services without explicit authorization.

<a id="en-report-contract"></a>

### Report contract

The default output is a new Markdown file; user-provided source files remain unchanged. It contains 13 top-level sections:

1. Executive Summary
2. Method, Coverage & Limitations
3. Market Definition & Map
4. Competitor Universe
5. Comparison Matrix
6. Competitor Profiles
7. Recent Three-Month Developments
8. Customer & User Voice
9. Strategic Analysis
10. Recommendations
11. Unknowns & Next Research Actions
12. Evidence Ledger
13. Sources

Material facts use stable IDs such as `E001`. Source lanes report `ok`, `partial`, `no-results`, `blocked`, `rate-limited`, `auth-failed`, `timeout`, `skipped-unconfigured`, `not-requested`, or `error`.

<a id="en-workflow"></a>

### Workflow

[![Evidence-led market and competitive research workflow](assets/readme/research-workflow-en.drawio.png)](assets/readme/research-workflow-en.drawio.png)

The workflow starts with the decision question and research mode, then moves through capability inventory, source routing, bounded retrieval, and the evidence ledger into comparative and strategic analysis. A failed delivery gate triggers targeted validation of high-impact gaps rather than unbounded retrieval.

Editable source: [research-workflow-en.drawio](assets/readme/research-workflow-en.drawio)

The research loop stops when another query family no longer adds a material claim, source, or contradiction. Standard mode runs one stress pass; deep mode runs no more than two. Remaining gaps become explicit unknowns and next research actions.

<a id="en-validation"></a>

### Validation and packaging

Validate a research report:

```bash
python3 scripts/validate_report.py REPORT.md --json
```

Run repository tests:

```bash
python3 -m unittest discover -s tests -v
```

Validate the Skill and bilingual README:

```bash
python3 scripts/validate_skill.py .
python3 scripts/validate_readme.py --bilingual README.md
```

Build a deterministic `.skill` asset:

```bash
python3 scripts/package_skill.py --output dist/market-competitive-analysis-skill.skill
unzip -t dist/market-competitive-analysis-skill.skill
```

These scripts use only the Python standard library.

<a id="en-structure"></a>

### Repository structure

```text
market-competitive-analysis-SKILL/
├── SKILL.md
├── agents/openai.yaml
├── assets/report-template.md
├── assets/readme/
│   ├── report-preview.png
│   ├── research-workflow-zh.drawio
│   ├── research-workflow-zh.drawio.png
│   ├── research-workflow-en.drawio
│   └── research-workflow-en.drawio.png
├── references/
│   ├── analysis-frameworks.md
│   ├── evidence-policy.md
│   ├── report-contract.md
│   ├── source-routing.md
│   └── workflow.md
├── scripts/
│   ├── package_skill.py
│   ├── validate_readme.py
│   ├── validate_skill.py
│   └── validate_report.py
└── tests/test_package_and_validator.py
```

<a id="en-credits"></a>

### Design sources

This repository uses original wording and implementation. Its design research considered:

- [`mvanhorn/last30days-skill`](https://github.com/mvanhorn/last30days-skill) for capability detection, source outcomes, disambiguation, normalization, and recent evidence handling.
- [`Moumoon1/AI-Auto-Competitive-Analysis-SKILL`](https://github.com/Moumoon1/AI-Auto-Competitive-Analysis-SKILL), whose current default branch is an app-experience walkthrough tool; only its bounded observation and evidence-loop concepts informed this project.
- [`zaynzayn-au/market-research-cn-skill`](https://github.com/zaynzayn-au/market-research-cn-skill) for multidimensional collection, bilingual search, and bounded strategic stress-testing.
- A user-provided competitive design research PDF for intake, visual evidence, provenance, and localization principles. The original PDF is not redistributed.

<p align="right"><a href="#readme-top">Back to top</a></p>

<a id="license"></a>

## License / 许可

本仓库当前未附带开源许可证。除非另有明确许可，默认版权规则适用。公开使用、修改或再分发前，请先获得仓库所有者授权。

This repository currently has no open-source license. Default copyright rules apply. Obtain authorization from the repository owner before public use, modification, or redistribution unless explicit permission has already been granted.
