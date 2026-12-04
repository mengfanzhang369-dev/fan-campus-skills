---
name: literature-knowledge-graph
description: Build a queryable, evidence-backed knowledge graph from one or more scientific papers. Use when the task is to extract entities and relations from papers, align aliases across papers without over-merging, bind every node and edge to a source_id + paragraph_id + verbatim quote, answer real queries with result subgraphs, and export a readable graph file. The skill enforces evidence-backed extraction and refuses to invent concepts that are not in the material.
---

# 文献知识图谱构建（Literature Knowledge Graph）

目标：从论文抽取实体与关系，构建**有证据支撑、可查询、可回溯**的知识图谱，做到「抽得准、连得对、对得齐、查得到回得去」。

## 工作方式

以论文实际内容为唯一事实来源。产出分两步：

1. 抽取实体/关系/合并/冲突，写 `/app/output/graph.json`；
2. 汇总到 `/app/output/result.json`，覆盖 `output_contract` 全部字段 + `case_id`。

字段字典见 `reference/SCHEMA.md`，对齐与冲突判据见 `reference/ALIGNMENT.md`，完整示例见 `examples/`。三者是本 Skill 的规范，不是可选项。

## 一、读输入，定边界

1. 读 `/input/case.json`：从中拿到材料文件清单（可能是单篇或多篇，路径以 case.json 为准，**不要假设固定文件名**）、图谱主题范围、`output_contract` 字段名与导出格式。
2. 读 `task.md` 确认任务边界：单篇还是多篇、要哪些实体/关系类型、导出格式。
3. 论文材料是 `/input` 下的 `.txt/.md/.json` 或 PDF；PDF 用 `pdftotext -layout` 提取，无文字层按异常处理。
4. 以论文实际内容为准；case.json 里错误的领域标签不能变成补造数据的理由。

## 二、实体识别（抽得准）

抽取论文里**真实出现**的科研对象，类型固定为：

| type | 含义 | 示例 |
|-|-|-|
| `researcher` | 研究者/机构 | a group, the authors |
| `material` | 材料/化合物/药物/试剂 | metformin |
| `method` | 方法/算法/流程 | randomized trial |
| `task` | 任务/问题设定 | glucose control |
| `metric` | 指标/测量 | HbA1c, fasting glucose |
| `conclusion` | 结论/发现 | HbA1c reduced by 0.9 pp |

- 每个实体保留原文表述 `label` + `aliases` + 证据四件套（见第五节）。
- `attribution`：`author_stated`（作者自述）或 `reported`（转述他人工作）。
- 不靠模型常识补全；材料里没有的就不写。

## 三、实体对齐（对得齐）

- 处理别名、缩写、全称/简称、大小写、同名实体。
- **跨篇候选合并**写 `merges[]`：`entity_a`/`entity_b`/`merged_into`/`basis`/`status`（`merged` 或 `kept_separate`）。
- **不得合并**的冲突写 `conflicts[]`：同名不同对象、跨篇不同条件/样本/数值，注明原因。
- 关键规则：相同通用术语 ≠ 两篇用了相同的物理样品、模型实例、数据集或实验条件；不强迫每个别名都合并，也不把两篇的条件、样本、数值合成一个结论。无法确定时保留独立节点，`status: kept_separate` 并注明。
- 详细判据见 `reference/ALIGNMENT.md`。

## 四、关系抽取（连得对）

- 只建立**有证据支撑**的关系，明确 `relation` 类型、`direction`（source → target）、`condition`（适用条件）。
- 常用关系词：`uses`、`compares`、`outperforms`、`supports`、`contradicts`、`treats`、`increases`、`decreases`、`associated_with`、`related_to`。
- 不把共现、综述转述、推测当直接证据；`evidence_strength` 标 `direct`/`indirect`/`reported`/`inferred`。

## 五、来源绑定（回得去）

每个节点、每条边都带四个证据字段：

```json
{"source_id": "<这篇论文的标识，多篇时各自独立>",
 "paragraph_id": "<JATS 段落 ID，不是 PDF 页码>",
 "quote": "<原文短引，逐字>",
 "evidence_strength": "direct"}
```

- `source_id`：属于哪篇论文。多篇时各用各的，**不得把第一篇的元数据套到第二篇**。
- `paragraph_id`：JATS 段落 ID；材料没有页码时不得自建「第 N 页」冒充页码。
- `quote`：原文短引，逐字，不含改写。

## 六、图谱查询（查得到）

- 至少 **3 个实际执行的查询**（建议 4 个，覆盖不同问题类型），写 `queries[]`，每个含 `question`、`results`（结果子图）、`evidence`（支撑关系/实体 ID）、`unresolved`（无法确定的关系）。
- 查询要真实，如「metformin 影响哪些指标？」「两篇是否研究同一数据集？」「哪些关系是转述而非直接证据？」。
- 无结果的查询要说明原因，不能只给空表。

## 七、结构化输出（result.json）

写 `/app/output/graph.json` 与 `/app/output/result.json`，两者字段一致（result.json 是带 `counts`/`uncertainty`/`change_log` 的汇总）：

```json
{
  "case_id": "<case.json 的 case_id>",
  "status": "success | partial | failed",
  "papers": [{"source_id": "…", "doi": "…", "title": "…", "authors": [], "role": "primary"}],
  "entities": [
    {"id": "E1", "label": "metformin", "type": "material", "aliases": ["Metformin"],
     "source_id": "…", "paragraph_id": "…", "quote": "metformin reduced HbA1c",
     "evidence_strength": "direct", "attribution": "author_stated"}
  ],
  "relations": [
    {"id": "R1", "source": "E1", "relation": "treats", "target": "E2",
     "direction": "E1 -> E2", "condition": "adults with type 2 diabetes",
     "source_id": "…", "paragraph_id": "…", "quote": "…", "evidence_strength": "direct"}
  ],
  "merges": [{"id": "M1", "entity_a": "E1", "entity_b": "E5", "merged_into": "E1",
              "basis": "…", "status": "merged"}],
  "conflicts": [{"id": "C1", "entity_a": "E2", "entity_b": "E3", "issue": "…",
                 "reason": "…"}],
  "queries": [{"id": "Q1", "question": "…", "results": [], "evidence": [], "unresolved": []}],
  "counts": {"entities": 8, "relations": 6, "merges": 1, "conflicts": 1, "queries": 3},
  "uncertainty": ["<未报告、源内冲突、无法确定同义项>"],
  "change_log": ["<做了什么>"],
  "output_contract": {"<case 声明的字段名>": "<值>"}
}
```

- `status`：材料全部覆盖、节点边都有 `source_id`+`paragraph_id`+`quote`、≥3 查询 → `success`；有缺口 → `partial`；无材料/无法读入 → `failed`。
- `output_contract` 覆盖 case.json 声明的**每个**字段；没有就写 `null` 并在 `uncertainty` 说明。
- 不新增材料外事实；未报告与冲突写 `uncertainty`，不写成事实。

## 八、自检清单（交前逐条过）

- 实体都来自论文、无补全概念？
- 关系类型/方向/条件与原文一致，`evidence_strength` 标对？
- 别名/同名处理正确，合并有依据、冲突有原因？
- 每个节点、每条边都能用 `source_id`+`paragraph_id`+`quote` 回查原文？
- 查询有结果子图 + 证据 + 无法确定项，空查询说明了原因？
- `status` 诚实、`output_contract` 覆盖全部字段 + `case_id`？

## 九、异常与兜底

- 无文字层/扫描件 → `status: partial`，`uncertainty` 写 `OCR_required`，读不出的标 `[无法识别]`。
- 公式/表格为图片 → 保留位置并标「图片，未转写」，不虚构。
- 材料缺失/不可读 → `status: failed`，`uncertainty` 写清原因。
- 同名实体无法确定同义 → 保留独立节点，`status: kept_separate`。
- 时间紧 → 先抽实体/关系并落盘，再补对齐与查询；诚实的 `partial` 好过空手。

完整字段字典见 `reference/SCHEMA.md`，对齐判据见 `reference/ALIGNMENT.md`，合成示例见 `examples/`（仅示意，非正式答案）。
