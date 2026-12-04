---
name: verifiable-scientific-pdf-parser
description: Parse scientific PDF papers into complete, structured and source-verifiable results. Use when a task requires PDF text extraction, section/heading recovery, multi-column reading order, tables, figure captions, formulas, references, OCR, or evidence-grounded answers from a paper. Provides a Poppler-based layout audit script and strict provenance/completeness checks for single-column, multi-column, cross-page and scanned documents.
---

# 可复核的科研 PDF 解析

目标不是生成「像全文」的文本，而是交付**可用、完整、能逐段回到原文**的结构化结果，并直接回答案例问题。四条标准：提得全、排得对、拆得清、核得回。

## 工作方式（先读）

**先用审计脚本拿确定性布局证据，再对照它产出结构化结果。** 三步：

1. 运行 `/skills/weekly-skill/scripts/pdf_layout_audit.py <pdf> /app/work/layout-audit`，生成 `blocks.jsonl`（区块 id/页码/坐标/栏位）与 `audit.json`（页覆盖/工具版本/命令/耗时）；
2. 用 `pdftotext -layout` 文本 + `blocks.jsonl` + 渲染页三者对照，按页/栏/章节解析，写出 `result.json` 与 `document.md`；
3. 每个结构化单元的 `block_id` 尽量直接取自 `blocks.jsonl`，或经渲染页核对；这就是「核得回」的证据，不是自述。

**脚本跑不起来才手工兜底**：直接用 `pdftotext -layout` + 渲染页，`source_excerpt` 逐字抄原文片段，`bbox` 写 `null` 并在 `uncertainties` 注明「未经坐标审计」。

## 一、读输入，定边界

- 先读 `/input/case.json`、材料清单和 `task.md`，列出：案例 ID、实际 PDF 路径、页码/章节范围、目标语言、要回答的问题、`output_contract` 全部字段。
- **以实际文件和题面为唯一事实依据**，不得按文件名、领域标签或常识补造论文内容。
- 先写一份诚实的 `result.json` 再逐步补全；部分完成标 `partial` 并说明缺口，禁止为求完整而编造。
- 最终 `result.json` 必须含 `output_contract` **全部字段及 `case_id`**。若案例含问答/提取/比较任务，主结果先逐项回答这些问题，再附结构化解析与证据。

## 二、先做页覆盖与文字层判断

- 用 `pdfinfo`（或 Python 标准库）确认页数、加密、页面尺寸；`declared_pages` 与实际处理页数必须一致，漏页即 `partial` 或 `failed`，不得悄悄跳页。
- 区分 `pdf_page`（从 1 开始的物理页）与论文印刷页码；印刷页码读不出写 `null`，不猜测。
- **可靠文字层**：`pdftotext -layout` 与 `pdftotext` 两种提取交叉核对。
- **扫描件/无文字层**：渲染后用环境提供的 OCR；OCR 后校对断词、数字/字母混淆、上下标。无 OCR 工具就标 `unable`/`partial`，不得生成看似合理的内容。
- **加密/残缺**：记录实际报错，能提取多少交付多少，说明未处理部分。

## 三、阅读顺序与跨页续接

- 不以提取器原始顺序为当然正确。按「通栏标题/摘要 → 左栏正文 → 右栏正文 → 下方通栏」处理。
- 对跨栏、浮动图注、页首/页尾候选区块，渲染对应页核对；复杂版式不能盲信中点分栏。
- 跨页段落只在句法与版面均支持时续接；保留两页各自来源。不得把同栏相邻但独立的段落拼成一段。
- 页眉、页脚、页码、边注先保留后分类，**不得静默删除**；重复页眉页脚记重复页列表。

## 四、拆结构：章节、表格、公式、参考文献

- 输出标题、作者与单位、摘要、关键词、章节层级、正文段落、图表题注、公式与编号、参考文献、脚注。
- 章节层级优先依据显式编号、字体/间距和渲染页；没有依据就标 `level: null`，不杜撰。
- **表格**：先识别行、列、表头、合并单元格、跨页续表，再生成 Markdown/HTML/JSON；合并单元格用 `rowspan`/`colspan` 或单元格记录，不确定标 `uncertain_cell`。
- **公式**：保留原始文本/符号、编号、来源位置；上下标/希腊字母无法可靠恢复就标注，不「修」成漂亮的错误公式。
- **图表题注**与图本体分开，保留 Fig./Table 编号和页码。
- **参考文献**逐条保留原始编号与文本，不擅自规范化。

## 五、输出格式（扁平，照这个写）

写 `/app/output/result.json`：

```json
{
  "case_id": "<case.json 的 case_id>",
  "status": "success | partial | unable",
  "paper": {"title": "…", "authors": [], "affiliations": [],
            "abstract": "…", "keywords": [], "print_page_range": null},
  "structure": [
    {"block_id": "b001", "kind": "heading", "level": 1,
     "pdf_page": 1, "bbox": [72, 100, 540, 130],
     "source_excerpt": "Introduction", "text": "Introduction"}
  ],
  "reading_order": ["b001", "b002", "…"],
  "tables": [{"table_id": "t1", "caption": "…", "pages": [2],
              "cells": [], "uncertain": []}],
  "formulas": [{"formula_id": "f1", "raw": "E = mc^2", "pdf_page": 3}],
  "references": [{"ref_id": "r1", "number": 1, "text": "…", "pdf_page": 8}],
  "coverage": {"declared_pages": 10, "parsed_pages": 10, "missing_pages": []},
  "qa": {"<题面问题1>": "<基于原文的回答>"},
  "uncertainties": [{"block_id": "b014", "page": 3, "reason": "合并单元格归属待人工确认"}],
  "change_log": ["<实际做过的提取与核验>"],
  "output_contract": {"<case 声明的字段名>": "<值>"}
}
```

字段说明：

| 字段 | 含义 |
| --- | --- |
| `case_id` / `status` | 案例编号；`success`/`partial`/`unable` |
| `paper` | 标题、作者、单位、摘要、关键词；读不出的写 `null` |
| `structure[]` | 每个结构化单元：`block_id`、`kind`、`level`、`pdf_page`、`bbox`、`source_excerpt`（原文短片段）、`text` |
| `reading_order[]` | 按核对后的阅读顺序排列的 `block_id` |
| `tables[]` / `formulas[]` / `references[]` | 表格/公式/参考文献，各带来源页与编号 |
| `coverage` | 页覆盖；`parsed_pages` 必须等于 `declared_pages` |
| `qa` | 逐项回答案例问题，先答问题再附结构 |
| `uncertainties[]` | 具体位置 + 原因 + 建议人工接管点 |
| `change_log` | 只记录实际做过的提取、核验、修正 |
| `output_contract` | 覆盖 case.json 声明的每个字段 |

另写 `/app/output/document.md`：核对后的阅读顺序全文，保留章节、题注、公式编号、参考文献和来源锚点（`[b001·p1]`）。

## 六、质量自检（写完逐条过）

- 页覆盖：`parsed_pages == declared_pages`，没有未解释的跳页、空段、空表？
- 每个结构化单元都有 `block_id + pdf_page + source_excerpt`，能逐条回查原文？
- 阅读顺序：跨栏/跨页/浮动区块是否已核对或列入 `uncertainties`？
- 表格/公式是否无错位、漏号？参考文献编号是否与原文一致？
- `source_excerpt` 是否真的是原文片段（不是改写）？——这就是「核得回」的证据。
- 题面问题是否逐条回答（`qa`），`output_contract` 字段是否全覆盖？
- `status` 是否诚实？JSON 是否可解析、文件路径是否真实存在？

## 七、异常与兜底

- 无文字层/扫描件 → `status: partial` 或 `unable`，`uncertainties` 写 `OCR_required`，读不出的标 `[无法识别]`。
- 加密/残缺 → 记录 `pdfinfo` 报错，交付可提取部分。
- 合并单元格/图片公式无法归属 → 标 `uncertain_cell`/`image_formula`，不靠上下文填值。
- 印刷页码读不出 → 写 `null`，不猜。
- 时间紧 → 先做页覆盖 + 正文段落 + 题面问题并落盘，再补表格/公式/参考文献；诚实的 `partial` 好过空手。

## 八、审计脚本与产出的证据

`scripts/pdf_layout_audit.py` 用 Poppler 生成 `pdfinfo.txt`、`layout.txt`、`plain.txt`、`blocks.jsonl`、`audit.json` 与预览页：

- `blocks.jsonl`：每行一个区块的 `block_id`、PDF 页码、坐标、栏位、初步阅读顺序与 `needs_visual_review` 标记；
- `audit.json`：`parsed_pages`、区块统计、真实命令、耗时、工具版本与警告。

脚本**不保证阅读顺序、不推断表格单元格或公式语义**——坐标和顺序是定位辅助，最终文本须与渲染页、`plain.txt`、`layout.txt` 对照。结构化结果的 `block_id` 应取自 `blocks.jsonl` 或在渲染页核对后自编并注明。
