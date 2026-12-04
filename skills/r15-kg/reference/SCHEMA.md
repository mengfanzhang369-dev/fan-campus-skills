# 字段字典（Schema Reference）

本文件定义 `graph.json` / `result.json` 的每个字段。输出必须是**扁平 JSON**（节点列表 + 边列表），下游程序无需清洗即可解析。

## 顶层

| 字段 | 类型 | 必填 | 说明 |
|-|-|-|-|
| `case_id` | string | 是 | 来自 `case.json.case_id` |
| `status` | string | 是 | `success` / `partial` / `failed` |
| `papers` | list | 是 | 各论文独立元数据（见下） |
| `entities` | list | 是 | 实体列表 |
| `relations` | list | 是 | 关系列表 |
| `merges` | list | 否 | 跨篇合并记录 |
| `conflicts` | list | 否 | 不得合并的冲突记录 |
| `queries` | list | 是 | 至少 3 条查询 |
| `counts` | object | result.json 用 | 各列表长度汇总 |
| `uncertainty` | list | 是 | 未报告/冲突/无法确定项 |
| `change_log` | list | 是 | 做了什么的记录 |
| `output_contract` | object | 是 | case.json 声明的字段名 → 值 |

## papers[]

| 字段 | 类型 | 说明 |
|-|-|-|
| `source_id` | string | 本篇论文的唯一标识（与实体/边证据字段对应） |
| `doi` | string \| null | 来自材料，无则 `null` 并在 uncertainty 注明 |
| `title` | string \| null | 来自材料 |
| `authors` | list | 来自材料，无则 `[]` |
| `role` | string | `primary` / `secondary` / `tertiary`… 按 case 顺序 |

## entities[]

| 字段 | 类型 | 说明 |
|-|-|-|
| `id` | string | 唯一，如 `E1` |
| `label` | string | 原文表述 |
| `type` | string | `researcher`/`material`/`method`/`task`/`metric`/`conclusion` |
| `aliases` | list | 别名/缩写/全称，无则 `[]` |
| `source_id` | string | 属于哪篇论文 |
| `paragraph_id` | string | JATS 段落 ID |
| `quote` | string | 原文短引，逐字 |
| `evidence_strength` | string | `direct`/`indirect`/`reported`/`inferred` |
| `attribution` | string | `author_stated`/`reported` |

`evidence_strength` 口径：

- `direct`：作者直接陈述；
- `indirect`：需结合上下文才能成立；
- `reported`：作者转述他人工作；
- `inferred`：从材料推导，非原文直接给出。

## relations[]

| 字段 | 类型 | 说明 |
|-|-|-|
| `id` | string | 唯一，如 `R1` |
| `source` | string | 起始实体 id |
| `relation` | string | 关系类型（见下） |
| `target` | string | 目标实体 id |
| `direction` | string | `"<source> -> <target>"` |
| `condition` | string \| null | 适用条件，无则 `null` |
| `source_id` | string | 证据所在论文 |
| `paragraph_id` | string | JATS 段落 ID |
| `quote` | string | 原文短引，逐字 |
| `evidence_strength` | string | 同实体口径 |

关系类型（允许但不限于）：

`uses` `compares` `outperforms` `supports` `contradicts` `treats`
`increases` `decreases` `associated_with` `related_to`

## merges[]

| 字段 | 类型 | 说明 |
|-|-|-|
| `id` | string | 唯一 |
| `entity_a` / `entity_b` | string | 候选合并的两个实体 id |
| `merged_into` | string | 保留的实体 id |
| `basis` | string | 合并依据 |
| `status` | string | `merged` 或 `kept_separate` |

## conflicts[]

| 字段 | 类型 | 说明 |
|-|-|-|
| `id` | string | 唯一 |
| `entity_a` / `entity_b` | string | 冲突的两个实体 id |
| `issue` | string | 冲突点（同名不同对象、条件不同、数值不同…） |
| `reason` | string | 为什么不得合并 |

## queries[]

| 字段 | 类型 | 说明 |
|-|-|-|
| `id` | string | 唯一，如 `Q1` |
| `question` | string | 自然语言查询 |
| `results` | list | 结果子图（引用实体/关系 id） |
| `evidence` | list | 支撑的 relation/entity id |
| `unresolved` | list | 无法确定的关系 |

无结果的查询：`results: []` + `question` 下说明原因，不能只给空表。

## counts（result.json）

```json
{"entities": 8, "relations": 6, "merges": 1, "conflicts": 1, "queries": 3}
```
