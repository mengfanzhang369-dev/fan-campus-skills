---
name: scientific-paper-structured-notes
description: Produce structured, reusable reading notes for a scientific paper. Use this skill when the task is to summarize a paper, extract knowledge points, or build a paper card / literature note that preserves the paper's own structure, key evidence and limitations, with every note source-anchored to a section/paragraph/page/figure.
---

# 科研文献总结与结构化笔记 Skill

目标：把论文整理成**保留研究结构、关键证据和限制条件、可继续复用**的结构化笔记，做到"对得上、留得住、找得回、用得上"。

## 一、读输入，定边界

1. 读取 `/input/case.json`（材料、笔记目标形态、`output_contract` 字段）和 `task.md`。
2. 明确输出形态：章节总结 / 论文卡片 / 知识点条目 / 三者结合？
3. 以论文实际内容为准，先识别论文的章节骨架。

## 二、按论文自身结构总结（对得上）

1. 笔记骨架**严格对齐论文章节与论证顺序**，不套用通用摘要模板。
2. 逐节提炼：目的、方法、结果、结论，保留节与节之间的承接关系。
3. 不把整篇压成一段通篇摘要；保留原文的论证链条。

## 三、关键信息不遗漏（留得住）

记录并区分：
- 研究问题与假设；
- 数据（来源、规模、划分）；
- 方法条件（关键参数、前提假设）；
- 主要发现（数值、效应量）；
- **局限与让结论成立的前提条件**（尤其重要，不要省略）。

## 四、来源回链（找得回）

1. 每条关键笔记都标注**具体出处**：章节、段落、页码、图表编号，不只给笼统出处。
2. 锚点粒度与可核验性匹配：结论级笔记回到表格/图，论断级笔记回到段落/句子。

## 五、结构化与复用（用得上）

1. 用统一字段组织（如：`问题/方法/数据/发现/局限/来源`），使多篇论文可并排比较。
2. 知识点条目化：重要概念、变量、方法、结论拆成可检索条目，处理术语、缩写、同义表述，避免条目重复或互相矛盾。
3. 明确标注：哪些字段可由机器判定、哪些必须人工确认。

## 六、结构化输出（result.json）

写入 `/app/output/result.json`：覆盖 `output_contract` 全部字段 + `case_id`；含 `status`、`sources`（每条笔记的定位）、`uncertainties`（材料缺失/无法判断项）、`change_log`。诚实标注，不编造未报告的数据。

## 七、自检清单

- 笔记骨架是否与论文章节一一对应？
- 研究问题/数据/方法条件/发现/局限是否都记录？
- 每条关键笔记能否指回具体位置？
- 条目是否可检索、可比较、无重复矛盾？

## 八、最小调用示例（示例，非正式答案）

输入一篇论文 → 输出：章节级总结 + 论文卡片字段表 + 知识点条目（每条带来源定位）+ 局限与人工确认清单。
