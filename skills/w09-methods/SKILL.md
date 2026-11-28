---
name: methods-and-experiments-writing
description: Write the methods and experiments section of a paper from scattered experiment records. Use this skill when the task is to turn experimental notes/configs/logs into an ordered, reproducible methods section with complete parameters, dataset splits, baselines and explicit limitations, keeping every number consistent with its source.
---

# 方法与实验章节写作 Skill

目标：把零散实验记录整理成**写得全、写得准、做得着、说得住**的方法与实验章节，让读者能复做实验。

## 一、读输入，定边界

1. 读取 `/input/case.json`（实验记录/配置/日志、`output_contract` 字段）和 `task.md`。
2. 明确：写方法还是实验？哪些材料是事实来源（配置、日志、代码）？

## 二、方法步骤（写得全）

1. 把零散记录整理成**有序、可执行的步骤序列**，写清每步的输入、操作、输出与判断条件。
2. 不把多步操作压成一句；关键步骤不省略。

## 三、实验设置（写得准）

1. 分开描述训练、验证、测试流程，避免条件串台。
2. 写清硬件、软件版本、运行环境、随机种子、重复次数。
3. 参数生成**参数表**（名称、取值、单位、作用对象、来源：配置/日志/作者确认），正文数值与表格对齐，不补出原文没有的数值。

## 四、数据集与划分

说明数据集名称、版本、规模、预处理、划分比例与随机方式、各子集用途，避免版本含混导致复现失败。

## 五、对照实验与可复现（做得着）

1. 写清基线对象与版本、对照条件是否同预算、评价指标与统计方式，使"与基线比较"成为可比结论。
2. 给出复现清单：代码版本、环境、命令、数据获取方式。

## 六、限制条件（说得住）

1. 材料缺口与不确定处**显式标出并交作者确认**。
2. 限制条件落到具体失效场景，不用套话。

## 七、结构化输出（result.json）

写入 `/app/output/result.json`：覆盖 `output_contract` 全部字段 + `case_id`；含 `status`、正文、参数表、复现清单、限制条件、`uncertainties`（需作者确认处）、`change_log`。

## 八、自检清单

- 关键步骤/参数/划分/对照是否写全？
- 数值是否与配置日志一致、无补造？
- 读者能否按步骤复做实验？
- 缺口与限制是否显式标注？

## 九、最小调用示例（示例，非正式答案）

输入实验配置与日志 → 输出：方法步骤 + 参数表（含来源）+ 数据集划分 + 复现清单 + 限制条件。
