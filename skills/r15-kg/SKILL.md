---
name: literature-knowledge-graph
description: Build a queryable knowledge graph from scientific papers. Use this skill when the task is to extract entities and relations from one or more papers, align aliases, bind each node/edge to source evidence, support real queries, and export a readable graph file. It enforces evidence-backed extraction and avoids hallucinated concepts.
---

# 文献知识图谱构建 Skill

目标：从论文抽取实体与关系，构建**有证据支撑、可查询、可回溯**的知识图谱，做到"抽得准、连得对、对得齐、查得到回得去"。

## 一、读输入，定边界

1. 读取 `/input/case.json`（材料、图谱主题范围、`output_contract` 字段与导出格式）和 `task.md`。
2. 明确：单篇还是多篇？主题边界？导出格式（GraphML/JSON/RDF/表格）？
3. 以论文实际内容为准。

## 二、实体识别（抽得准）

1. 抽取论文里**真实出现**的科研对象：研究者、材料、方法、任务、指标、结论等，不靠模型常识补全。
2. 每个实体保留原文表述与位置，区分**作者自述**与**他人转述**。

## 三、实体对齐（对得齐）

1. 处理别名、缩写、全称/简称、大小写、同名实体。
2. 给出合并依据（同一论文同一对象 / 同一指标 / 同名不同对象），避免重复节点与错误合并。
3. 无法确定是否同义时，保留为独立节点并标注"待对齐"。

## 四、关系抽取（连得对）

1. 只建立**有证据支持**的关系，明确关系类型（使用、比较、优于、支持、矛盾等）、方向和适用条件。
2. 不把共现、综述转述、推测当成直接证据；转述与推测单独标注证据强度。

## 五、来源绑定与查询（查得到、回得去）

1. 每个节点、每条边都保留可回查证据，字段固定为三件套：`source_id`（属于哪篇论文，两篇各用各的，不得套用第一篇元数据）、`paragraph_id`（JATS 段落 ID，**不是 PDF 页码**，不得自建页码）、`quote`（原文短引，逐字），并标注证据强度（直接/间接）。
2. 提供至少 3 个真实查询（建议 4 个，覆盖不同问题类型），每个都要有结果子图、支撑证据、以及**无法确定的关系**；无结果的查询要说明原因，不能只给空表。
3. 增量更新：新论文加入时保留既有节点与编号，说明新增、合并、冲突的处置。

## 六、结构化输出（result.json）

写入 `/app/output/result.json`：覆盖 `output_contract` 全部字段 + `case_id`；含 `status`、`sources`、`uncertainties`、`change_log`，附可读的图谱导出文件。

## 七、自检清单

- 实体是否都来自论文、无补全概念？
- 关系类型/方向/条件是否与原文一致？
- 别名/同名是否正确处理？
- 节点边是否都能回查原文？
- 查询是否有结果子图 + 证据？

## 八、最小调用示例（示例，非正式答案）

输入 2 篇同主题论文 → 输出：实体表 + 关系表（含来源与证据强度）+ 至少 3 条查询及结果 + 可读图谱文件。
