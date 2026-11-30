---
name: nanopub-assertions
description: Extract a paper's key conclusions into machine-readable nanopublications. Split conclusions into single, independently verifiable assertions; bind each to a verbatim evidence quote with page and paragraph; record qualifiers, polarity, modality, confidence basis and source metadata; and export a JSON assertion set plus result.json. Use when a case supplies a paper PDF or text and asks to decompose, verify or structure claims with traceable evidence.
---

# 论文断言抽取与证据绑定（Nanopublication）

目标：把论文关键结论拆成**一条条可独立判断真假**的断言，每条绑定**逐字证据片段 + 原文位置 + 置信度依据**，输出可机器读取的 JSON，并能逐条回到原文。做到「拆得细、对得上、追得回、读得懂」。

## 工作方式（先读）

**直接产出，不要依赖脚本。** 核心就是两步：

1. 读论文，写出断言数组 → `/app/output/nanopublications.json`
2. 写出汇总结果 → `/app/output/result.json`

（可选）本 Skill 附带了校验/导出脚本，路径是绝对路径 `/skills/weekly-skill/scripts/*.py`；**如果脚本跑不起来，就跳过，按下面规则手工写，不影响主产出。**

## 一、读输入与规划覆盖

- 读 `/input/case.json` 和 `/input/task.md`；论文是 `/input` 下的 PDF 或 `.txt/.md` 文本。
- PDF 用 `pdftotext -layout` 提取文本（若没有，用 `python3 -c "import pypdf"` 或读已提供的文本层）。
- **先通读全文**，列出 Results / Discussion 中的主要结论句，规划覆盖范围：完整论文通常 **15–25 条**断言，短摘要 **8–12 条**；每条主要结论至少一条断言，不要只挑前两句。
- 元数据（标题/作者/年份/DOI/PMID/版本）**只从 case.json 取**，缺失就留空，不要猜。

## 二、拆断言（拆得细）

- 一条断言 = 一个可独立判断真假的命题。
- 并列、因果、让步的复合句**拆成多条**。例："X 降低 A 并增加 B" → 两条断言，不要合成一条。
- 条件、人群、剂量、时间、对照写进 `qualifiers`（如 `"adults with type 2 diabetes; 24 weeks; vs placebo"`），不要丢掉。
- 代词要还原成实体：`it/this/they` → 具体主体，不要保留代词。
- 数字、百分比、p 值、效应方向**逐字复制**，不四舍五入、不转述。
- 不要把整段摘要塞进一个 `object`；`object` 只放被作用的对象/结果。

## 三、绑证据（对得上）

- 每条断言给一个**逐字复制**的证据片段（`evidence`），必须能在原文里原样找到。
- 用**最小充分**片段：一个从句够用就不要引整段。
- 记录位置：`evidence_page`（页码）、`evidence_paragraph`（段落序号）。
- `evidence_type`：`direct`（原文直接陈述）或 `inference`（由多个片段/原文推导，需在 `confidence_basis` 说明推导依据）。
- 找不到支撑片段 → `status: "unverifiable"`、`evidence: ""`，**绝不编造引用**。

## 四、记来源（追得回）

每条断言的 `provenance` 记录：方法（`method`）、来源文件、页码。论文级元数据（title/authors/year/doi/pmid/version）只来自 case.json，写入 `result.json.sources`。

## 五、断言格式（扁平，照这个写）

写 `/app/output/nanopublications.json`，一个 JSON 数组：

```json
[
  {
    "id": "a1",
    "status": "accepted",
    "assertion": "Metformin reduced HbA1c by 0.9 percentage points at 24 weeks versus placebo in 1,204 adults with type 2 diabetes",
    "subject": "Metformin",
    "predicate": "reduced",
    "object": "HbA1c by 0.9 percentage points",
    "relation": "decreases",
    "qualifiers": "1,204 adults with type 2 diabetes; 24 weeks; vs placebo",
    "polarity": "positive",
    "modality": "reported",
    "confidence": "high",
    "confidence_basis": "原文直接给出效应量 0.9、时间 24 周与对照，方向和数值都明确",
    "evidence": "metformin reduced HbA1c by 0.9 percentage points at 24 weeks compared with placebo",
    "evidence_page": 3,
    "evidence_paragraph": 2,
    "evidence_type": "direct",
    "provenance": {"method": "model", "source": "paper.pdf", "page": 3}
  }
]
```

字段说明（**每个字段都要填**，这是完整性的关键）：

| 字段 | 含义与取值 |
| --- | --- |
| `id` | 唯一、稳定（`a1`, `a2`, …） |
| `status` | `accepted`（有证据）/ `needs_review`（不确定）/ `unverifiable`（原文未说） |
| `assertion` | 完整断言句（含条件/人群/单位） |
| `subject` / `predicate` / `object` | 主体、谓语、对象（代词已还原） |
| `relation` | 受控关系词，见下表；拿不准用 `related_to` |
| `qualifiers` | 人群/条件/剂量/时间/对照，`;` 分隔；没有则 `""` |
| `polarity` | `positive`（肯定）或 `negative`（否定） |
| `modality` | `asserted`（断言）/ `reported`（报告）/ `hypothesized`（推测）/ `predicted` / `unknown` |
| `confidence` | `high` / `medium` / `low` |
| `confidence_basis` | 一句话说明证据为何支持该断言（含推论的推导依据） |
| `evidence` | 逐字复制的证据片段 |
| `evidence_page` / `evidence_paragraph` | 原文位置 |
| `evidence_type` | `direct` 或 `inference` |
| `provenance` | 方法 + 来源文件 + 页码 |

`relation` 常用词：`increases`、`decreases`、`causes`、`prevents`、`is_a`、`expresses`、`has_part`、`regulates`、`treats`、`improves`、`worsens`、`associated_with`、`related_to`。

## 六、result.json（照这个写）

写 `/app/output/result.json`：

```json
{
  "case_id": "<case.json 的 case_id>",
  "status": "success | partial | failed",
  "assertions": [ "<同 nanopublications.json 的数组>" ],
  "counts": {"total": 3, "accepted": 2, "needs_review": 1, "unverifiable": 0},
  "sources": {
    "file": "paper.pdf",
    "title": null,
    "authors": [],
    "year": null,
    "doi": null,
    "pmid": null,
    "version": null
  },
  "uncertainty": ["<未解决项，例如：图 2 的数值需人工复核>"],
  "change_log": ["<做了什么：抽取、拆分、绑定证据>"],
  "output_contract": {"<case 声明的字段名>": "<值>", "...": "..."}
}
```

- `status`：有文本层、至少一条 `accepted`、证据都能在原文找到 → `success`；否则 `partial`；没找到论文/没断言 → `failed`。
- `output_contract` 必须覆盖 `case.json.output_contract` 声明的**每个**字段；找不到对应就写 `null` 并在 `uncertainty` 说明。
- `sources` 里的 DOI/PMID/年份只填 case.json 里真实提供的值，没有就 `null`。
- 不新增材料外事实；不确定就写 `needs_review` 或 `uncertainty`。

## 七、完整示例（3 条，覆盖 direct / 对冲 / 数值对比）

原文（合成示例，仅示意）：

> In the randomized trial of 1,204 adults with type 2 diabetes, metformin reduced HbA1c by 0.9 percentage points at 24 weeks compared with placebo (p<0.001). Gastrointestinal events were more frequent with metformin (18% vs 9%). The authors suggest that the benefit may be attenuated in patients with renal impairment.

输出 `nanopublications.json`：

```json
[
  {
    "id": "a1",
    "status": "accepted",
    "assertion": "Metformin reduced HbA1c by 0.9 percentage points at 24 weeks versus placebo in 1,204 adults with type 2 diabetes",
    "subject": "Metformin",
    "predicate": "reduced",
    "object": "HbA1c by 0.9 percentage points",
    "relation": "decreases",
    "qualifiers": "1,204 adults with type 2 diabetes; 24 weeks; vs placebo",
    "polarity": "positive",
    "modality": "reported",
    "confidence": "high",
    "confidence_basis": "原文直接给出效应量 0.9、时间 24 周与对照，方向和数值都明确",
    "evidence": "metformin reduced HbA1c by 0.9 percentage points at 24 weeks compared with placebo",
    "evidence_page": 1,
    "evidence_paragraph": 1,
    "evidence_type": "direct",
    "provenance": {"method": "model", "source": "paper.txt", "page": 1}
  },
  {
    "id": "a2",
    "status": "accepted",
    "assertion": "Gastrointestinal events were more frequent with metformin than with placebo",
    "subject": "Metformin",
    "predicate": "increased",
    "object": "gastrointestinal event frequency",
    "relation": "increases",
    "qualifiers": "18% vs 9%; same trial",
    "polarity": "positive",
    "modality": "reported",
    "confidence": "high",
    "confidence_basis": "原文给出两组百分比 18% vs 9%，方向一致",
    "evidence": "Gastrointestinal events were more frequent with metformin (18% vs 9%)",
    "evidence_page": 1,
    "evidence_paragraph": 1,
    "evidence_type": "direct",
    "provenance": {"method": "model", "source": "paper.txt", "page": 1}
  },
  {
    "id": "a3",
    "status": "needs_review",
    "assertion": "The glycemic benefit of metformin may be attenuated in patients with renal impairment",
    "subject": "Metformin",
    "predicate": "may be attenuated in",
    "object": "patients with renal impairment",
    "relation": "decreases",
    "qualifiers": "renal impairment; suggestion, not measured",
    "polarity": "negative",
    "modality": "hypothesized",
    "confidence": "low",
    "confidence_basis": "原文用 suggest/may，属于作者推测，未给出该亚组的效应量",
    "evidence": "the benefit may be attenuated in patients with renal impairment",
    "evidence_page": 1,
    "evidence_paragraph": 1,
    "evidence_type": "direct",
    "provenance": {"method": "model", "source": "paper.txt", "page": 1}
  }
]
```

## 八、质量自检（写完逐条过）

- 每条断言是否**单一**命题？含 `and` 连接两个独立结果 → 拆开。
- `evidence` 是否能在原文**逐字**找到？找不到 → 改 `unverifiable`，不要编。
- `subject`/`object` 是否还有代词？有就还原。
- 关系方向是否与原文一致（增/减、正/负）？`polarity` 与 `relation` 是否自洽？
- 对冲词（may/could/suggests）是否保留为 `modality: hypothesized`，而不是写成 `asserted`？
- `confidence_basis` 是否说清了"为什么这条证据够用"？
- 覆盖是否足够（15–25 条 / 8–12 条）？`result.json` 是否覆盖 `output_contract` + `case_id`？

## 九、异常与兜底

- 无文本层 PDF（扫描件）→ `status: partial`，`uncertainty` 写 `OCR_required`，不臆造文字。
- 证据跨图表/找不到 → `unverifiable`。
- 材料冲突/歧义 → `needs_review` + 说明。
- 时间紧 → 先写 10 条断言落盘，再继续补；诚实的 `partial` 好过空手。

## 十、可选资源（时间紧就忽略）

本 Skill 目录附带了校验/导出脚本（`scripts/`），它们使用**更详细的嵌套 schema**（含 qualifiers、字符偏移），可做逐字证据校验和 RDF TriG 导出，适合追求机器可读性更强的场景。**如果你走第五～七节的手工路径，忽略脚本即可——第五节的扁平 JSON 就是最终交付物，不必两者混用。**
