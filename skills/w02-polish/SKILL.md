---
name: academic-language-polishing
description: Polish academic prose while preserving meaning, scope and citations. Use this skill when the task is to fix grammar/syntax/register in a paper, abstract, proposal or review reply, unify terminology, or convert Chinglish to idiomatic academic English. It enforces minimal editing, keeps qualifiers/numbers/units/citations unchanged, and records every change with type and reason.
---

# 学术语言润色 Skill

目标：把学术文本润色得**正确、地道、不失真**，做到"改得对、说得像、没改坏、讲得清"。

## 工作方式（先读）

**直接产出 + 脚本必跑核验。** 三步：

1. 逐段润色，写润色稿 + `edits` 修订记录（原文/改文/类型/理由）→ `/app/output/result.json`
2. **写完必跑** `/skills/weekly-skill/scripts/check_preservation.py --original <原文文件> --revised <润色稿文件> --out /app/output`：核验数字、引用编号 `[n]`、图表指向（Fig./Table）、限定词（may/might/suggest）、否定词（not/unless/only）是否原样保留
3. 报告里有丢失就回补，直到通过或把无法保留的项显式列入 `uncertainty`

脚本跑不起来才按下面各节手工核对，不影响主产出。

## 一、读输入，定边界

1. 读取 `/input/case.json`（底稿、目标文体与语域、`output_contract` 字段）和 `task.md`。
2. 明确文体：期刊论文 / 学位论文 / 基金申请书 / 审稿回复 / 英文摘要？目标语言中→英还是英→英？
3. 读事实底稿与约束，先识别"必须保留"的信息（数据、单位、引用、图表指向）。

## 二、语法与句法修正（改得对）

1. 修正主谓一致、时态语态、冠词介词、单复数、悬垂修饰、标点、长句切分。
2. **消除硬错误，不改变句式承载的信息**；不为了通顺而改写专业含义。

## 三、术语与全篇一致（说得像）

1. 建立术语表，统一同一概念的中英文写法、缩写首现形式、大小写、连字符。
2. 处理同义混用与跨章节漂移。
3. 符合目标文体语域，读起来像同行写的学术文本，消除口语化、宣传化、绝对化、人称误用。

## 四、语义保持与最小编辑（没改坏）

1. **守住限定词强度**：may/might/suggest 不能被改成 demonstrate/prove；相关关系不能改成因果。
2. 否定范围、条件句、量词、数据、单位、引用编号、图表指向**原样保留**。
3. 避免过度同义替换造成专业含义偏移；只改需要改的，不为了改写而改写。

## 五、修改记录（讲得清）

每处修改记录：`原文 → 改文 | 修改类型（语法/搭配/语域/术语/冗余）| 理由`，输出为可追溯的修订表，他人据此判断该处该不该改。

## 六、中英文表达质量

处理中式英语、直译腔、冗余名词化、逻辑连接词滥用；中译英时重排主语与信息重心。

## 七、结构化输出（result.json）

写入 `/app/output/result.json`：覆盖 `output_contract` 全部字段 + `case_id`；含 `status`、修改记录（逐条原文/改文/类型/理由）、`uncertainties`（拿不准、需人工确认处）、`change_log`。不编造原文没有的信息。

## 八、自检清单

- 语法/句法/搭配/标点错误是否真改掉？
- 术语是否全篇统一、语域是否恰当？
- 数据/单位/引用/限定强度是否原样？
- 每处修改是否有记录与理由？

## 九、最小调用示例（示例，非正式答案）

输入一段中式英语摘要 → 输出：润色后文本 + 逐条修订记录（原文/改文/类型/理由）。
