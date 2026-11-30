---
name: literature-knowledge-graph
description: Build a queryable knowledge graph from two scientific papers, with each node and edge bound to its own source_id, paragraph_id and short quote. Use when a case supplies primary and secondary papers (with corpus manifest) and asks to extract entities/relations, align aliases across papers without over-merging, and answer at least three real queries with evidence.
---

# 文献知识图谱构建（Literature Knowledge Graph）

目标：从论文抽取实体与关系，构建**有证据支撑、可查询、可回溯**的知识图谱，做到「抽得准、连得对、对得齐、查得到回得去」。

## 工作方式（先读）

**直接产出，不要依赖脚本。** 核心就是两步：

1. 读两篇论文，写出实体/关系/合并/冲突 → `/app/output/graph.json`
2. 写出汇总结果 → `/app/output/result.json`

（可选）`scripts/check_graph.py` 可核对节点/边证据字段与查询覆盖，绝对路径 `/skills/weekly-skill/scripts/check_graph.py`；**跑不起来就跳过，按下面规则手工核对，不影响主产出。**

## 一、读输入，定边界（关键契约）

本题输入是**两篇独立论文**，不是同一篇的两种格式：

- `/input/corpus-manifest.json`：各论文的 DOI、作者、来源哈希、许可证；
- `/input/material.json`：两篇正文段落的汇总索引；
- `/input/primary-material.json`：第一篇论文（根 DOI/title/authors **只属于这篇**）；
- `/input/secondary-material.json`：第二篇（独立作者与来源，**不得套第一篇的元数据**）。

必须遵守：

1. **位置用 `paragraph_id`（JATS 段落 ID），不是 PDF 页码**。本包没有 PDF 页码，不得自建"第 1 页"当作原 PDF 页码；行内公式/上下标已线性化，`secondary-publisher.xml` 留供核对。
2. 每个实质节点/边用**独立的 `source_id`**（`primary-material.json` 或 `secondary-material.json`）+ `paragraph_id` + **原文短引 `quote`**。
3. **同一篇的多种文件格式不算跨篇证据**；不提供图像像素、补充附件、底层临床/实验数据，不推断其中数值。
4. 未报告与源内冲突**明确保留**，不要合并或补造。

## 二、实体识别（抽得准）

- 抽取论文里**真实出现**的科研对象，类型：`researcher`（研究者）、`material`（材料/化合物）、`method`（方法）、`task`（任务）、`metric`（指标）、`conclusion`（结论）。
- 每个实体保留原文表述 `label` + `quote`，并标注 `attribution`：`author_stated`（作者自述）或 `reported`（转述他人工作）。
- 不靠模型常识补全概念；不在材料里就不写。

## 三、实体对齐（对得齐）

- 处理别名、缩写、大小写、全称/简称、同名实体。
- **跨篇候选合并**写进 `merges[]`：给合并依据（同指对象 / 同一指标），`status` 为 `merged` 或 `kept_separate`。
- **不得合并**的冲突写进 `conflicts[]`：同名不同对象、跨篇不同条件/样本/数值，注明原因。
- 关键规则：**相同通用方法/材料术语 ≠ 两篇用了相同物理样品、模型实例、数据集或实验条件**；不能强迫每个别名都合并，也不能把两篇的条件、样本、数值合成一个结论。无法确定同义时保留独立节点并标"待对齐"。

## 四、关系抽取（连得对）

- 只建立**有证据支持**的关系，明确 `relation` 类型、`direction`（source → target）、`condition`（适用条件）。
- `relation` 常用词：`uses`、`compares`、`outperforms`、`supports`、`contradicts`、`treats`、`increases`、`decreases`、`associated_with`、`related_to`。
- 不把共现、综述转述、推测当成直接证据；转述与推测标注 `evidence_strength`。

## 五、来源绑定（回得去）

每个节点、每条边都带四个字段：

```json
{"source_id": "primary-material.json", "paragraph_id": "p1_sec3_par2",
 "quote": "metformin reduced HbA1c", "evidence_strength": "direct"}
```

- `source_id`：属于哪篇论文（独立，不得混用）；
- `paragraph_id`：JATS 段落 ID；
- `quote`：原文短引（逐字）；
- `evidence_strength`：`direct`（直接陈述）/ `indirect`（间接）/ `reported`（转述）/ `inferred`（推导）。

## 六、图谱查询（查得到）

- 至少给出 **3 个实际执行的查询** `queries[]`，每个含 `question`、`results`（结果子图节点/边）、`evidence`（支撑关系/实体 ID）、`unresolved`（无法确定的关系）。
- 查询要真实：如"metformin 影响哪些指标？""两篇论文是否研究同一数据集？""哪些关系是转述而非直接证据？"。

## 七、输出格式（扁平，照这个写）

写 `/app/output/graph.json`：

```json
{
  "case_id": "<case.json 的 case_id>",
  "status": "success",
  "papers": [
    {"source_id": "primary-material.json", "doi": "<来自 manifest>", "title": "...",
     "authors": [], "role": "primary"},
    {"source_id": "secondary-material.json", "doi": "<来自 manifest>", "title": "...",
     "authors": [], "role": "secondary"}
  ],
  "entities": [
    {"id": "E1", "label": "metformin", "type": "material", "aliases": ["Metformin"],
     "source_id": "primary-material.json", "paragraph_id": "p1_sec3_par2",
     "quote": "metformin reduced HbA1c", "evidence_strength": "direct",
     "attribution": "author_stated"}
  ],
  "relations": [
    {"id": "R1", "source": "E1", "relation": "treats", "target": "E2",
     "direction": "E1 -> E2", "condition": "adults with type 2 diabetes",
     "source_id": "primary-material.json", "paragraph_id": "p1_sec3_par2",
     "quote": "metformin reduced HbA1c", "evidence_strength": "direct"}
  ],
  "merges": [
    {"id": "M1", "entity_a": "E1", "entity_b": "E5", "merged_into": "E1",
     "basis": "两篇均指同一化合物 metformin", "status": "merged"}
  ],
  "conflicts": [
    {"id": "C1", "entity_a": "E3", "entity_b": "E7", "issue": "同名数据集，不同版本",
     "reason": "样本与划分不同，不得合并"}
  ],
  "queries": [
    {"id": "Q1", "question": "metformin 影响哪些指标？",
     "results": [{"source": "E1", "relation": "treats", "target": "E2"}],
     "evidence": [{"relation": "R1"}], "unresolved": []}
  ]
}
```

字段说明：

| 字段 | 含义 |
| --- | --- |
| `case_id` / `status` | 案例编号；`success`/`partial`/`failed` |
| `papers[]` | 两篇论文的独立元数据与 `source_id` |
| `entities[]` | 实体：label/type/aliases/source_id/paragraph_id/quote/evidence_strength/attribution |
| `relations[]` | 关系：source/relation/target/direction/condition + 四个证据字段 |
| `merges[]` | 跨篇合并：entity_a/entity_b/merged_into/basis/status |
| `conflicts[]` | 不得合并：entity_a/entity_b/issue/reason |
| `queries[]` | 查询：question/results/evidence/unresolved |

## 八、result.json（照这个写）

写 `/app/output/result.json`：

```json
{
  "case_id": "<case.json 的 case_id>",
  "status": "success | partial | failed",
  "papers": [ "..." ],
  "entities": [ "..." ], "relations": [ "..." ],
  "merges": [ "..." ], "conflicts": [ "..." ], "queries": [ "..." ],
  "counts": {"entities": 8, "relations": 6, "merges": 1, "conflicts": 1, "queries": 3},
  "uncertainty": ["<未报告、源内冲突、无法确定同义项>"],
  "change_log": ["<做了什么：抽实体、抽关系、对齐、绑定证据、执行查询>"],
  "output_contract": {"<case 声明的字段名>": "<值>", "...": "..."}
}
```

- `status`：两篇都覆盖、节点边都有 `source_id`+`paragraph_id`+`quote`、≥3 查询 → `success`；有缺口 → `partial`；无材料 → `failed`。
- `output_contract` 覆盖 `case.json.output_contract` 声明的**每个**字段；没有就写 `null` 并注明。
- 不补造材料外事实；未报告与冲突写 `uncertainty`。

## 九、完整示例（合成两篇论文，仅示意）

合成材料（两篇均示意）：

> primary-material.json（p1_sec3_par2）："metformin reduced HbA1c by 0.9 percentage points in adults with type 2 diabetes."
> secondary-material.json（p2_sec4_par1）："Metformin also lowered fasting glucose in our cohort."

对应 `graph.json`（节选）：

```json
{
  "case_id": "demo-kg-001",
  "status": "success",
  "papers": [
    {"source_id": "primary-material.json", "doi": "10.1000/p1", "title": "Metformin and HbA1c",
     "authors": ["Li"], "role": "primary"},
    {"source_id": "secondary-material.json", "doi": "10.1000/p2", "title": "Metformin and glucose",
     "authors": ["Wang"], "role": "secondary"}
  ],
  "entities": [
    {"id": "E1", "label": "metformin", "type": "material", "aliases": ["Metformin"],
     "source_id": "primary-material.json", "paragraph_id": "p1_sec3_par2",
     "quote": "metformin reduced HbA1c", "evidence_strength": "direct", "attribution": "author_stated"},
    {"id": "E2", "label": "HbA1c", "type": "metric", "aliases": [],
     "source_id": "primary-material.json", "paragraph_id": "p1_sec3_par2",
     "quote": "reduced HbA1c by 0.9 percentage points", "evidence_strength": "direct", "attribution": "author_stated"},
    {"id": "E3", "label": "fasting glucose", "type": "metric", "aliases": [],
     "source_id": "secondary-material.json", "paragraph_id": "p2_sec4_par1",
     "quote": "lowered fasting glucose", "evidence_strength": "direct", "attribution": "author_stated"}
  ],
  "relations": [
    {"id": "R1", "source": "E1", "relation": "treats", "target": "E2", "direction": "E1 -> E2",
     "condition": "adults with type 2 diabetes",
     "source_id": "primary-material.json", "paragraph_id": "p1_sec3_par2",
     "quote": "metformin reduced HbA1c", "evidence_strength": "direct"},
    {"id": "R2", "source": "E1", "relation": "decreases", "target": "E3", "direction": "E1 -> E3",
     "condition": "in their cohort",
     "source_id": "secondary-material.json", "paragraph_id": "p2_sec4_par1",
     "quote": "Metformin also lowered fasting glucose", "evidence_strength": "direct"}
  ],
  "merges": [
    {"id": "M1", "entity_a": "E1", "entity_b": "E5", "merged_into": "E1",
     "basis": "两篇均指同一化合物 metformin，可合并", "status": "merged"}
  ],
  "conflicts": [
    {"id": "C1", "entity_a": "E2", "entity_b": "E3", "issue": "HbA1c 与 fasting glucose 是不同指标",
     "reason": "指标不同，不得合并为同一结论"}
  ],
  "queries": [
    {"id": "Q1", "question": "metformin 影响哪些指标？",
     "results": [{"source": "E1", "relation": "treats", "target": "E2"},
                 {"source": "E1", "relation": "decreases", "target": "E3"}],
     "evidence": [{"relation": "R1"}, {"relation": "R2"}], "unresolved": []},
    {"id": "Q2", "question": "两篇论文是否报告同一指标？",
     "results": [], "evidence": [], "unresolved": ["E2 与 E3 为不同指标，未合并"]},
    {"id": "Q3", "question": "哪些结论只来自第二篇？",
     "results": [{"source": "E1", "relation": "decreases", "target": "E3"}],
     "evidence": [{"relation": "R2"}], "unresolved": []}
  ]
}
```

注意：两篇用独立 `source_id` 和 `paragraph_id`；位置是 JATS 段落 ID，不是 PDF 页码；"HbA1c"与"fasting glucose"被列为**不得合并**的冲突；三组查询都有结果与证据。

## 十、质量自检（写完逐条过）

- 每个节点/边是否有独立的 `source_id` + `paragraph_id` + `quote`？有没有误写 PDF 页码？
- 实体是否都来自论文，有无模型补全的概念？
- 关系类型/方向/条件是否与原文一致？转述/推测是否标 `evidence_strength`？
- 跨篇合并是否有 `basis`？同名不同对象是否写进 `conflicts`？
- 是否避免把两篇的条件/样本/数值合成一个结论？
- 是否给出 ≥3 个查询，且每个都有 results + evidence？
- `status` 是否诚实？`result.json` 是否覆盖 `output_contract` + `case_id`？

## 十一、异常与兜底

- PDF 无法解析 / 材料缺失 → `status: partial`，`uncertainty` 逐条列。
- 实体同名难辨 → 保留独立节点，`merges` 标 `kept_separate` 或写 `conflicts`。
- 关系证据冲突 → 保留两条并 `uncertainty` 注明，不强行取舍。
- 查询无结果 → `results: []` + `unresolved` 说明，不编造。
- 时间紧 → 先写 `entities` + `relations` 落盘，再补 `merges`/`conflicts`/`queries`。

## 十二、可选脚本（时间紧就忽略）

```bash
python3 /skills/weekly-skill/scripts/check_graph.py --graph /app/output/graph.json --out /app/output
```

脚本只做**证据字段与查询覆盖核对**（节点/边是否有 source_id/paragraph_id/quote、关系端点是否存在、是否有 ≥3 查询），输出 `graph_report.json`；图谱本身仍需你按上面规则写。脚本失败不影响手工产出。
