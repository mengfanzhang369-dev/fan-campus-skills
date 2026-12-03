---
name: nanopub-assertions
description: Extract a paper's key conclusions into machine-readable nanopublications. Split conclusions into single, independently verifiable assertions; bind each to a verbatim evidence quote with page and paragraph; record source metadata; and export a JSON assertion set plus result.json. Use when a case supplies a paper PDF or text and asks to decompose, verify or structure claims with traceable evidence.
---

# 论文断言抽取与证据绑定（Nanopublication）

目标：把论文关键结论拆成**一条条可独立判断真假**的断言，每条绑定**逐字证据片段 + 原文位置**，输出可机器读取的 JSON，并能逐条回到原文。做到「拆得细、对得上、追得回、读得懂」。

## 工作方式（先读）

**直接产出，不要依赖脚本。** 核心就是两步：

1. 读论文，写出断言数组 → `/app/output/nanopublications.json`
2. 写出汇总结果 → `/app/output/result.json`

（可选）本 Skill 附带了校验/导出脚本，路径是绝对路径 `/skills/weekly-skill/scripts/*.py`；**如果脚本跑不起来，就跳过，按下面规则手工写，不影响主产出。**

## 一、读输入

- 读 `/input/case.json` 和 `/input/task.md`；论文是 `/input` 下的 PDF 或 `.txt/.md` 文本。
- PDF 用 `pdftotext -layout` 提取文本（若没有 `pdftotext`，用 `python3 -c "import pypdf"` 或读已提供的文本层）。
- 元数据（标题/作者/年份/DOI/版本）**只从 case.json 取**，缺失就留空，不要猜。

## 二、拆断言（拆得细）

- 一条断言 = 一个可独立判断真假的命题。
- 并列、因果、让步的复合句要**拆成多条**。
- 条件、人群、单位保留在断言文本里，不要丢掉。
- 数字、百分比、p 值、效应方向**逐字复制**，不四舍五入、不转述。
- **覆盖要全**：把论文 Results / Discussion 里每条主要结论都抽成断言，不要只抽开头两句或示例里的 2 条；完整论文通常十几条、短摘要至少 8 条。

## 三、绑证据（对得上）

- 每条断言给一个**逐字复制**的证据片段（`evidence`），必须能在原文里原样找到。
- 记录位置：`evidence_page`（页码）、`evidence_paragraph`（段落序号）。
- `evidence_type`：`direct`（原文直接陈述该断言）或 `inference`（由原文推导）。

## 四、记来源（追得回）

每条断言的 `provenance` 记录：方法（`method`）、来源文件、页码。论文级元数据只来自 case.json。

## 五、断言数组格式（照这个写）

写 `/app/output/nanopublications.json`，一个 JSON 数组：

```json
[
  {
    "id": "a1",
    "status": "accepted",
    "assertion": "Metformin reduced HbA1c by 0.9% in patients with type 2 diabetes over 24 weeks",
    "subject": "Metformin",
    "predicate": "reduced",
    "object": "HbA1c by 0.9%",
    "relation": "decreases",
    "evidence": "metformin reduced HbA1c by 0.9%",
    "evidence_page": 3,
    "evidence_paragraph": 2,
    "evidence_type": "direct",
    "provenance": {"method": "model", "source": "paper.pdf", "page": 3}
  }
]
```

字段说明：

| 字段 | 含义 |
| --- | --- |
| `id` | 唯一、稳定（`a1`, `a2`, …） |
| `status` | `accepted`（有证据）/ `needs_review`（不确定）/ `unverifiable`（原文未说） |
| `assertion` | 完整断言句（含条件/人群/单位） |
| `subject` / `predicate` / `object` | 主体、谓语、对象 |
| `relation` | 受控关系词，见下表；拿不准用 `related_to` |
| `evidence` | 逐字复制的证据片段 |
| `evidence_page` / `evidence_paragraph` | 原文位置 |
| `evidence_type` | `direct` 或 `inference` |
| `provenance` | 方法 + 来源文件 + 页码 |

`relation` 常用词：`increases`、`decreases`、`causes`、`prevents`、`is_a`、`expresses`、`has_part`、`regulates`、`treats`、`associated_with`、`related_to`。

找不到证据 → `status: "unverifiable"`、`evidence: ""`，**绝不编造引用**。

## 六、result.json（照这个写）

写 `/app/output/result.json`：

```json
{
  "case_id": "<case.json 的 case_id>",
  "status": "success | partial | failed",
  "assertions": [ "<同 nanopublications.json 的数组>" ],
  "counts": {"total": 2, "accepted": 1, "needs_review": 1, "unverifiable": 0},
  "sources": {"file": "paper.pdf", "title": null, "authors": [], "year": null, "doi": null},
  "uncertainty": ["<未解决项，例如：图 2 的数值需人工复核>"],
  "change_log": ["<做了什么：抽取、拆分、绑定证据>"],
  "output_contract": {"<case 声明的字段名>": "<值>", "...": "..."}
}
```

- `status`：有文本层、至少一条 `accepted`、证据都能在原文找到 → `success`；否则 `partial`；没找到论文/没断言 → `failed`。
- `output_contract` 必须覆盖 `case.json.output_contract` 声明的**每个**字段；找不到对应就写 `null` 并在 `uncertainty` 说明。
- 不新增材料外事实；不确定就写 `needs_review` 或 `uncertainty`。

## 七、完整最小示例（2 条，照格式写）

（本示例只展示 2 条的**格式**；实际任务要覆盖论文所有主要结论，不是只写 2 条。）

原文（合成示例，仅示意）：

> Metformin reduced HbA1c by 0.9% in patients with type 2 diabetes over 24 weeks. It also increased the risk of gastrointestinal events.

输出 `nanopublications.json`：

```json
[
  {
    "id": "a1",
    "status": "accepted",
    "assertion": "Metformin reduced HbA1c by 0.9% in patients with type 2 diabetes over 24 weeks",
    "subject": "Metformin",
    "predicate": "reduced",
    "object": "HbA1c by 0.9%",
    "relation": "decreases",
    "evidence": "Metformin reduced HbA1c by 0.9% in patients with type 2 diabetes over 24 weeks",
    "evidence_page": 1,
    "evidence_paragraph": 1,
    "evidence_type": "direct",
    "provenance": {"method": "model", "source": "paper.txt", "page": 1}
  },
  {
    "id": "a2",
    "status": "accepted",
    "assertion": "Metformin increased the risk of gastrointestinal events",
    "subject": "Metformin",
    "predicate": "increased",
    "object": "the risk of gastrointestinal events",
    "relation": "increases",
    "evidence": "It also increased the risk of gastrointestinal events",
    "evidence_page": 1,
    "evidence_paragraph": 1,
    "evidence_type": "direct",
    "provenance": {"method": "model", "source": "paper.txt", "page": 1}
  }
]
```

## 八、自检清单

- 每条断言是否单一、可验证、含条件？
- 证据片段是否逐字复制 + 有页码/段落？
- 主体/关系方向是否准确？
- 元数据是否来自 case.json（没编造 DOI/作者）？
- result.json 是否覆盖 output_contract + case_id？

## 九、异常与兜底

- 无文本层 PDF（扫描件）→ `status: partial`，`uncertainty` 写 `OCR_required`，不臆造文字。
- 证据跨图表/找不到 → `unverifiable`。
- 材料冲突/歧义 → `needs_review` + 说明。
- 时间紧 → 先写 10 条断言落盘，再继续补；诚实的 `partial` 好过空手。

## 十、可选资源（时间紧就忽略）

本 Skill 目录附带了校验/导出脚本（`scripts/`），它们使用**更详细的嵌套 schema**（含 qualifiers、字符偏移），可做逐字证据校验和 RDF TriG 导出，适合追求机器可读性更强的场景。**如果你走第五～七节的手工路径，忽略脚本即可——第五节的扁平 JSON 就是最终交付物，不必两者混用。**
