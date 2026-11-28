---
name: verifiable-scientific-pdf-parser
description: Parse scientific PDF papers into complete, structured and source-verifiable results. Use when a task requires PDF text extraction, section/heading recovery, multi-column reading order, tables, figure captions, formulas, references, OCR, or evidence-grounded answers from a paper. Provides a Poppler-based layout audit script and strict provenance/completeness checks for single-column, multi-column, cross-page and scanned documents.
---

# 可复核的科研 PDF 解析

目标不是生成“像全文”的文本，而是交付**可用、完整、能逐段回到原文**的结构化结果，并直接回答案例问题。遵循四条标准：提得全、排得对、拆得清、核得回。

## 1. 输入、边界与交付优先级

1. 先读 `/input/case.json`、同目录材料清单和 `task.md`，列出：案例 ID、实际 PDF 路径、页码/章节范围、目标语言、需要回答的问题、`output_contract` 中所有字段及要求的文件。
2. **以实际文件和题面为唯一事实依据**。不得根据文件名、领域标签或常识补造论文内容。PDF 解析案例通常直接提供原 PDF，不要假定已有文字答案层。
3. 工作文件放 `/app/work`，最终文件放 `/app/output`。先尽早写一份诚实的 `result.json` 和已有产物，再逐步补全；部分完成标 `partial` 并说明缺口，禁止为求完整而编造。
4. 最终 `result.json` 必须含原 `output_contract` **全部字段及 `case_id`**，不得只交审计报告。若案例含问答、提取或比较任务，主结果必须先逐项回答这些问题，再附结构化解析与证据。
5. 若题面指定文件名、字段或格式，严格覆盖本 Skill 的默认命名；不要额外要求用户做手工步骤。

## 2. 环境与最小调用

优先使用已预装的 Poppler 工具与 Python 标准库，避免为每个案例临时安装重型依赖。先在 `run.log` 记录实际工具版本与命令，不虚构版本。

```bash
which python3 pdfinfo pdftotext pdftoppm
python3 /skills/weekly-skill/scripts/pdf_layout_audit.py \
  /path/to/input.pdf /app/work/layout-audit --render-pages 1
```

脚本仅依赖 Python 3.10+、Poppler 的 `pdfinfo`/`pdftotext`；`pdftoppm` 仅用于可选预览。脚本会在输出目录生成：

- `pdfinfo.txt`：页数、加密等真实文件元数据；
- `layout.txt` 与 `plain.txt`：两种提取文本，用于交叉核对；
- `blocks.jsonl`：区块 ID、PDF 页码、坐标、栏位、初步阅读顺序与待复核标记；
- `audit.json`：页覆盖、区块统计、命令、耗时、工具版本、警告与限制；
- `previews/`：指定页 PNG 预览（传入 `--render-pages` 时）。

**脚本不保证自动阅读顺序，也不推断表格单元格或公式语义。** 坐标和顺序是定位辅助；最终文本须与原 PDF 渲染页、`plain.txt`、`layout.txt` 对照。

## 3. 可复核的解析流程

### 3.1 先做文件与页覆盖检查

- 用 `pdfinfo` 确认页数、加密、页面尺寸；对 `/input` 中所有指定材料逐一清点。
- `audit.json` 中 `parsed_pages` 必须等于 `declared_pages`。不一致时标为失败或部分完成，不可悄悄漏页。
- 区分 `pdf_page`（从 1 开始的物理页）与论文印刷页码；印刷页码读不出就写 `null`，不猜测。
- 每页均须处理。范围若被题面限定，则记录“题面限定范围”及未处理页，不把范围外内容当作遗漏。

### 3.2 判断文字层并选择路线

- **可靠文字层**：结合 `plain.txt`、`layout.txt` 和区块坐标处理。
- **文字稀疏、乱码或字体映射异常**：抽查渲染页；与视觉内容不符的文本不得直接采用，标为待 OCR/人工确认。
- **扫描件或无文字层**：用 `pdftoppm` 渲染，再调用环境提供的 OCR 工具；OCR 后校对断词、数字/字母混淆和上下标。没有 OCR 工具时明确标为 `unable` 或 `partial`，不得生成看似合理的内容。
- **加密 PDF**：记录 `pdfinfo` 与实际报错；能提取多少就交付多少，并说明未能处理部分。

### 3.3 阅读顺序与跨页续接

- 不以提取器原始输出顺序为当然正确顺序。利用 `blocks.jsonl` 的页码、坐标和栏位，先识别通栏标题/摘要，再按左栏→右栏处理正文，最后处理下方通栏内容。
- 对跨栏区块、浮动图注、页首/页尾候选区块及所有 `needs_visual_review=true` 区块，渲染对应页核对；复杂版式不能盲信中点分栏。
- 跨页段落只有在句法与版面均支持时才续接；保留两页各自的来源记录。不得把同栏相邻但独立的段落拼成一段。
- 页眉、页脚、页码、边注单独标为对应角色，**先保留后分类**，不得静默删除。重复页眉页脚用重复页列表记录。

### 3.4 章节与内容结构

- 输出标题、作者与单位、摘要、关键词、章节层级、正文段落、图表及题注、公式与编号、参考文献、脚注等案例要求元素。
- 章节层级优先依据显式编号、字体/间距和渲染页共同判断；没有足够依据就标 `level: null` 或 `uncertain`，不杜撰层级。
- 每个结构化单元携带稳定 `block_id`，并保留 `pdf_page`、`bbox`/`region`、`source_excerpt`。正文的 `source_excerpt` 应是实际原文短片段。

### 3.5 表格

- 先通过坐标、线框和渲染页识别行、列、表头、合并单元格及跨页续表，再生成 Markdown、HTML 或题面要求的 JSON。
- Markdown 无法表达合并单元格时，用 HTML 的 `rowspan`/`colspan` 或明确的单元格记录；不要把多个单元格塞入一格。
- 跨页续表保留相同表头与来源页列表；若无法确定单元格归属，标 `uncertain_cell`，不得靠上下文填值。
- 每个表含 `table_id`、题注、页码、来源区块、结构化内容与不确定项。

### 3.6 公式、图表与参考文献

- 公式同时保留原始文本/符号、公式编号和来源位置；上下标、希腊字母及特殊符号无法可靠恢复时明确标注，不“修”成看似漂亮的错误公式。
- 图片型公式、表格或图表只报告可观察结构与位置；若题面只要解析结构，不解释科学含义。无法读出的内容用明确的不可读标记。
- 图表题注与图本体分开记录，保留 Fig./Table 编号和页码。
- 参考文献逐条保留原始编号与文本，不擅自规范化为新内容。

## 4. 输出契约

若案例无更具体格式，默认可交付以下文件；有 `output_contract` 时以案例为准：

- `/app/output/result.json`：包含 `case_id`、全部契约字段、`status`（`success`/`partial`/`unable`）、主解析/问答结果、`sources`、`uncertainties`、`change_log`；
- `/app/output/document.md`：经核对的阅读顺序文本，保留章节、题注、公式编号、参考文献和来源锚点；
- `/app/output/structure.jsonl`：每行一个带来源定位的结构化区块；
- `/app/output/tables.json`：存在表格时给出；无表格则明确记录空集合；
- `/app/output/qa_report.json`：页覆盖、元素计数、异常与自检结论。

状态必须真实：关键要求未完成不能写 `success`；`uncertainties` 给出具体位置、原因与建议人工接管点；`change_log` 只记录实际做过的提取、核验和修正。

## 5. 质检：在交付前执行并记录结果

1. **覆盖**：已处理页数、每页区块数与案例范围一致；没有未解释的跳页、空段或空表。
2. **文本**：逐页抽样将输出与渲染页对照，重点检查首末段、跨栏、跨页、题注和参考文献；不得只看文本是否通顺。
3. **顺序**：所有 `needs_visual_review` 区块均已复核，或列入不确定项；表格及公式无错位、漏号。
4. **证据**：每个关键结论、段落、表格均可由 `block_id + pdf_page + region/source_excerpt` 回查。
5. **任务**：逐条核对案例要求的问题和 `output_contract`，防止“解析了全文却没有回答题目”。
6. **效率证据**：使用 `audit.json` 的真实命令、耗时、页数和警告说明运行过程；不编造与基础 Agent 的对照或分数，对照由平台生成。

若仍有时间，优先修正会导致事实错误的阅读顺序、数字、表格归属和公式符号，再处理排版美化。最终一次完整读取 `result.json`，验证 JSON 可解析、路径有效、文件确实存在。

## 6. 适用范围与限制

适用于科研 PDF 的版式提取、结构化与证据定位。本 Skill 不替代科学内容评估，也不保证无训练数据支持的 OCR 完美恢复。扫描质量差、字体映射损坏、复杂合并单元格、图片公式及加密/残缺文件可能需要人工确认。不得把不可读内容写成确定事实。

## 7. 最小调用示例（示意，非正式案例结果）

```bash
python3 /skills/weekly-skill/scripts/pdf_layout_audit.py \
  /input/paper.pdf /app/work/layout-audit --render-pages 1,3
```

示意流程：读取案例契约 → 对指定 PDF 生成版式审计 → 渲染并复核第 1、3 页的跨栏/表格区块 → 写结构化正文与证据 → 回答问题并生成 `result.json`、`qa_report.json`。示意输出应类似 `{ "case_id": "demo-only", "status": "partial", "uncertainties": ["示意：p.3 合并单元格待人工确认"] }`，它不是任何正式测试案例的答案或成绩。
