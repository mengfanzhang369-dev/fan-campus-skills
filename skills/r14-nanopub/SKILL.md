---
name: nanopub-assertions
description: Turn a scientific paper into nanopublications: split the text into atomic, independently verifiable assertions, bind each to a minimal quoted evidence span with page and paragraph location, record source metadata and provenance, run mechanical quality checks, and export machine-readable JSON, RDF TriG, a flat table and an editable evidence report. Use when a case supplies a paper PDF or text plus a task asking to extract, decompose, verify or structure claims with traceable evidence.
---

# nanopub-assertions

This Skill reads a paper and produces a **nanopublication set**: the smallest
publishable units of a claim, each with its assertion (subject–predicate–object),
the exact evidence span that supports it, where that span is in the paper, and
provenance/publication metadata. The output is machine-readable and can be
checked item by item back to the source.

It never invents a fact, a number, an author, a DOI or an evidence quote. If the
source does not state something, the assertion is marked `unverifiable` or the
gap is reported instead of being filled.

## 工作方式（先读这一节）

本 Skill 有两条等价路径，**保证任何情况下都有产出**：

- **自动路径（可选）**：`/skills/weekly-skill/scripts/run_case.py` 一键完成
  “抽取 → 校验 → 质检 → 导出”。脚本内部使用自身绝对路径，与当前工作目录无关。
- **手工路径（保底）**：如果脚本不存在、无法执行或中途报错，**不要停下**——
  直接按下面各节规则手工完成，并把结果写入 `/app/output/result.json`。

无论走哪条路径，最终都必须产出 `/app/output/result.json`：覆盖 `case.json` 的
`output_contract` 全部字段，并带上 `case_id`、`status`、`sources`、
`uncertainty`、`change_log`。断言本体写入 `/app/output/nanopublications.json`。

## Inputs

`/input/case.json` 和 `/input/task.md` 在运行时提供。论文是一个 PDF（通常有文本层）
或 `/input` 下的 `.txt`/`.md`/`.tex` 文件。case 里的键只是提示；要读实际文件。
把中间文件放在 `/app/work`，最终产物放在 `/app/output`。

## Step 1 — 抽取原文（先做）

读论文，得到：

- 全文 `paper_text.md`；
- 按页、按段落、按句的结构（`page`、`paragraph`、`sentence_index`、字符偏移、`text`）；
- 论文元数据（标题/作者/年份/DOI/版本，**只来自 case.json**，缺失就留空）。

自动路径（可选）：

```bash
python3 /skills/weekly-skill/scripts/extract.py --case /input/case.json --out /app/output
python3 /skills/weekly-skill/scripts/seed.py --extraction /app/output/extraction --out /app/output
```

产物在 `/app/output/extraction/`：`pages.json`、`paragraphs.json`、`sentences.json`、
`paper_text.md`、`metadata.json`、`candidates.json`。

若 PDF 无文本层（`text_layer: false`），读渲染页图片（如有），在 `uncertainty` 里写
`OCR_required`，不要臆造文字。

## Step 2 — 产出 assertions.json（手工路径的核心）

手工路径：读 `paper_text.md` 和 `sentences.json`，把断言列表写到
`/app/work/assertions.json`。每条断言是下面的形状：

```json
{
  "id": "a1",
  "status": "accepted",
  "assertion": {
    "subject":  {"text": "Metformin", "type": "entity", "iri": null},
    "predicate": {"text": "reduced", "relation": "decreases", "iri": null},
    "object":   {"text": "HbA1c by 0.9%", "type": "value", "iri": null},
    "qualifiers": [
      {"predicate": "population", "object": "patients with type 2 diabetes"},
      {"predicate": "condition", "object": "over 24 weeks"}
    ],
    "polarity": "positive",
    "modality": "reported",
    "confidence": {"level": "high", "basis": "direct quote states the effect size and direction"}
  },
  "evidence": [
    {
      "span": "metformin reduced HbA1c by 0.9%",
      "page": 3,
      "paragraph": 2,
      "start_char": 140,
      "end_char": 175,
      "sentence_index": 4,
      "evidence_type": "direct",
      "sufficiency": "minimal_sufficient",
      "rationale": "the quoted clause states both the direction and the magnitude"
    }
  ],
  "provenance": {"method": "deepseek", "derived_from": ["p3.2.s4"]},
  "flags": []
}
```

字段规则：

- `id` — 唯一、稳定（`a1`, `a2`, …）。
- `status` — `accepted`（有证据）、`needs_review`（不确定）、`unverifiable`（原文未说）。
- `subject.text` / `object.text` — 完整名词短语，不要用代词（`it/this/they`），代词要还原成实体。
- `predicate.relation` — 从 `reference/relations.txt` 里选最接近的标签；都不合适用 `related_to` 并加 `unmapped_relation` 标记。
- `polarity` — `positive` 或 `negative`。
- `modality` — `asserted` / `reported` / `hypothesized` / `predicted` / `recommended` / `unknown`。
- `confidence.basis` — 一句话说明证据为何支持该断言。
- `evidence[].span` — **逐字复制原文**，必须能在 `pages.json` 里原样找到。
- `evidence[].page` / `paragraph` / `sentence_index` — 来自 `sentences.json`/`paragraphs.json`；`start_char`/`end_char` 是该页文本内的偏移。

### 拆得细（原子性）

- 一条断言 = 一个可独立判断真假的命题。
- 并列从句拆开："X increased A and decreased B" → 两条。
- 条件/人群/单位放进 `qualifier`，不要单独造一条空泛断言。
- 数字、百分比、p 值、效应方向**逐字复制**，不四舍五入、不转述。
- 不要把整段摘要或整段塞进一个 `object`。

### 对得上（证据绑定）

- 引用**最小充分**证据片段；一个从句够用就不要引整句。
- `evidence_type`：`direct`（片段直接陈述该断言）、`inference`（由多个片段联合推出——列出每个片段，联合成立才设 `sufficiency: sufficient`）、`context`（背景）。
- 找不到支撑片段就 `status: unverifiable` 且 `evidence: []`，绝不编造引用。
- 不要把 "may/could/suggests" 写成定论；保留限定词并相应设置 `modality`。

## Step 3 — 校验与质检

自动路径（可选）：

```bash
python3 /skills/weekly-skill/scripts/validate.py --assertions /app/work/assertions.json \
  --extraction /app/output/extraction --out /app/output
python3 /skills/weekly-skill/scripts/quality.py --assertions /app/work/assertions.json \
  --metadata /app/output/extraction/metadata.json --out /app/output
```

手工路径：自己逐条核对——每条 `evidence.span` 是否在原文逐字出现？`id` 是否唯一？
字段是否齐全？主体/关系方向是否准确？把发现写进 `result.json` 的 `uncertainty` 与 `change_log`。

`validate.py` 检查 schema、唯一性、证据片段逐字命中。读 `validation_report.json`，
修掉所有 `errors` 再跑；`warnings` 是复核提示，不是失败。

## Step 4 — 导出与 result.json

自动路径（可选）：

```bash
python3 /skills/weekly-skill/scripts/run_case.py --case /input/case.json --task /input/task.md \
  --out /app/output --assertions /app/work/assertions.json
```

这会写入 `/app/output`：`result.json`、`nanopublications.json`、
`nanopublications.trig`（RDF TriG：assertion/provenance/pubinfo/head 四张命名图）、
`assertions.tsv`（扁平表）、`evidence_report.md`、`validation_report.json`、`quality_report.json`。

手工路径：如果脚本跑不起来，至少自己写入下面两个文件：

1. `/app/output/nanopublications.json` — 断言数组（同 Step 2 的 schema）。
2. `/app/output/result.json` — 如下结构：

```json
{
  "case_id": "<case.json 的 case_id>",
  "status": "success | partial | failed",
  "paper": {"title": "...", "authors": ["..."], "year": 2020, "doi": "..."},
  "assertions": [ "<断言数组>", "..." ],
  "summary": {"total": 20, "accepted": 18, "needs_review": 2, "unverifiable": 0},
  "sources": {"file": "paper.pdf", "page_range": [1, 8]},
  "uncertainty": ["<未解决/缺失/需人工确认项>"],
  "change_log": ["<记录做了什么>"],
  "output_contract": {"<原字段名>": "<值>", "...": "..."}
}
```

`output_contract` 必须覆盖 `case.json.output_contract` 声明的每个字段；找不到对应就写
`null` 并在 `uncertainty` 说明。不新增材料外事实。

## Budget 与失败处理

- **先存后改**：写出前 10–15 条断言就先落盘 `assertions.json`，再续；时间不够就定稿现有部分，诚实的 partial 好过空手。
- 按页/按节分批，不要整篇重来。
- 扫描版无文本层 → `OCR_required` + `partial`，不编造。
- 断言歧义或来源冲突 → `needs_review`，原因写进 `flags` 和 `uncertainty`。
- 元数据缺失 → 留空 + 记 `uncertainty`，不猜 DOI/作者。

## Status

- `success` — 有文本层、至少一条 `accepted` 断言、零校验错误。
- `partial` — 有部分断言但存在校验错误、质检标记或文本层缺失。
- `failed` — 没找到论文、没有断言或导出失败。

## Minimal example

```bash
python3 /skills/weekly-skill/scripts/run_case.py --case examples/case.json --out /tmp/np_example
cat /tmp/np_example/result.json
```

示例是合成的，已标注 EXAMPLE；`examples/example_output/` 里的文本产物仅为示意，不是正式案例答案。运行期的 `assertions.tsv` 与 `nanopublications.trig` 分别以 `assertions.txt`、`nanopublications_trig.txt` 作为打包示例（平台资源只允许 `.md/.txt/.json/.py`）。

## Dependencies

Python 3.9+ 标准库；`pdftotext`、`pdfinfo`、`pdftoppm` 处理 PDF；可选 `python-docx`
和 LibreOffice 生成 DOCX 报告与预览。脚本本身不联网、不调用模型。

## Limits

- 断言拆解由调用方模型按上述规则完成；脚本只强制结构与证据，不做语义判断。
- 外部实体 IRI（基因 ID、本体术语）只在论文或 case 提供时填写，否则用本地 IRI，不编造。
- 无文本层的扫描 PDF 无法被脚本可靠校验，标记 `partial` + `OCR_required`。
