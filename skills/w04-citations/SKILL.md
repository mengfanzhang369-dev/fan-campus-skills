---
name: citation-and-reference-management
description: Manage citations and reference lists in an academic manuscript. Use this skill when the task is to insert/position citations, renumber after edits, deduplicate references across variants, convert between BibTeX/RIS/EndNote/CNKI and target styles (GB/T 7714, APA), or verify that each citation matches the claim it supports.
---

# 参考文献与引用管理 Skill

目标：让引用"挂得对、编得顺、收得净、对得上"，正文编号与文末列表始终一致且可逐条核验。

## 一、读输入，定边界

1. 读取 `/input/case.json`（稿件、文献库、目标格式规范、`output_contract` 字段）和 `task.md`。
2. 明确引用制式：顺序编码制 / 著者—出版年制 / 脚注；目标规范（GB/T 7714—2015 / APA 指定版本等）。

## 二、引用插入与定位（挂得对）

1. 识别稿件中**真正需要来源支撑的论断句**，把引用插到那一句（或紧邻处），不是整段末尾或图表注附近。
2. 处理一句多引、多句一引，选择合适的引用形式与位置。

## 三、编号更新与交叉引用（编得顺）

1. 插入、删除、调序、合并章节后**重排编号**，同步正文标记、文末列表序号、图表注与附录引用。
2. 保证编号连续、上标/括号样式统一、交叉引用正确。

## 四、文献去重与归并（收得净）

1. 同一文献以中英文题名、预印本与正式版、期刊与会议版、不同数据库导出等形式重复出现时，**合并成一条**并给出合并判据。
2. 避免误合并同名作者的不同文献；无法确定时保留为独立条目并标注。

## 五、格式转换与字段补齐（编得全）

1. 在 BibTeX / RIS / EndNote / CNKI 导出与目标规范之间转换。
2. 保留 DOI、卷期页、文献类型标识等关键字段，处理中英文混排与标点差异。

## 六、来源核验与一致性（对得上）

1. 通过 DOI、数据库检索或原文比对核验条目真实性，检出编造条目与元数据错配。
2. 逐句判定正文论断与所引文献主题/结论是否对应，证据不足的句子显式标记。

## 七、结构化输出（result.json）

写入 `/app/output/result.json`：覆盖 `output_contract` 全部字段 + `case_id`；含 `status`、修订后的正文+文献列表、去重/合并记录、核验清单（每条文献真实性与对应关系）、`uncertainties`、`change_log`。

## 八、自检清单

- 引用是否插到正确论断位置？
- 增删调序后编号是否连续、交叉引用是否同步？
- 重复文献是否合并且说明依据？
- 每条文献是否真实、元数据准确、与论断对应？

## 九、最小调用示例（示例，非正式答案）

输入稿件 + 文献库 → 输出：插入引用后的正文、重排后的文末列表（含去重记录）、逐条核验清单。
