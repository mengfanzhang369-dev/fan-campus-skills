---
name: introduction-and-related-work-writing
description: Write or revise the introduction and related-work sections of a paper. Use this skill when the task is to build a research background from a real problem, group and compare related work, derive a research gap from cited limitations, and state contributions that map one-to-one to the paper's actual method, figures and results.
---

# 引言与相关工作写作 Skill

目标：写出"立得住、分得清、说得实、对得上"的引言与相关工作，避免空转铺垫与逐篇罗列。

## 一、读输入，定边界

1. 读取 `/input/case.json`（事实底稿、本文方法与结果、目标期刊/文体、`output_contract` 字段）和 `task.md`。
2. 明确：这是新写还是改写？引用制式？篇幅约束？

## 二、研究背景（立得住）

1. 从领域脉络、具体问题、技术约束入手，交代"为什么这个问题现在值得做"。
2. 避免"近年来受到广泛关注"式空转；每个背景断言要么有引用，要么明确标为作者判断。

## 三、相关工作组织（分得清）

1. 按**问题、方法或技术路线**分组比较，不是逐篇摘要拼接，也不是按时间罗列。
2. 建立统一比较维度（问题设定、方法路线、数据与评价方式），在同一维度上比较各工作的取舍，准确转述其结论、适用条件与局限。

## 四、研究空白（说得实）

1. 空白从**已引工作的共同限制、未覆盖场景或相互冲突的结论**中推导。
2. 说明本文工作如何填补该空白；断言处有证据或标注为判断。

## 五、贡献表述（对得上）

1. 把方法、实验、结论压缩成**可核对的贡献条目**，每条贡献都能在正文图表/结果中找到对应证据。
2. 不夸大适用范围；引用覆盖关键、代表性、近期进展，元数据准确、格式统一。

## 六、结构化输出（result.json）

写入 `/app/output/result.json`：覆盖 `output_contract` 全部字段 + `case_id`；含 `status`、产出正文、引用列表、贡献条目与证据对应表、`uncertainties`（材料不足处）、`change_log`。

## 七、自检清单

- 背景是否指向具体问题与未解决点？
- 相关工作是否分组比较、准确转述局限？
- 空白是否由已引文献缺口推出？
- 贡献是否与本文图表结果一一对应、不夸大？

## 八、最小调用示例（示例，非正式答案）

输入本文方法与若干相关工作 → 输出：背景段 + 分组比较的相关工作 + 空白推导 + 可核对贡献条目 + 引用列表。
