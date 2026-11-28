---
name: latex-writing-and-compilation
description: Write, fix and reproducibly compile LaTeX manuscripts. Use this skill when the task is to draft LaTeX source, adapt it to a journal/conference/thesis template, fix math/tables/cross-references/bibliography, or diagnose compilation errors to a specific file, line and root cause, and produce a reproducible build.
---

# LaTeX 写作与编译 Skill

目标：让源码"编译得通、改得对、交得可用、复现得了"，交付可继续编辑的源码而非截图。

## 一、读输入，定边界

1. 读取 `/input/case.json`（稿件内容、目标模板、`output_contract` 字段）和 `task.md`。
2. 明确：新写还是迁入模板？目标模板类型（期刊/会议/学位论文）与 TeX 发行版？

## 二、源码结构与宏包

1. 主文件/子文件划分清晰，导言区组织有序。
2. 宏包选择与加载顺序正确，命令与环境用法正确，避免"加一个宏包坏另一处"。

## 三、数学公式与表格（改得对）

1. 公式：多行对齐、编号与引用、符号上下标、单位与变量正斜体、定理证明环境，保证公式含义与正文一致。
2. 表格：宽表跨页、列宽对齐、合并单元格、图表标题与位置、三线表样式，避免溢出裁切、不靠缩放掩盖。
3. 交叉引用 `\cite/\ref` 解析与编号正确，`.bib` 条目与正文对应，多遍编译后收敛。

## 四、模板适配与编译（编译得通）

1. 迁入期刊/会议/学位模板时保持版式合规、必填项齐全。
2. 定位编译错误到**具体文件、行号与根因**，不停在第一条错误信息上。
3. 说明 TeX 发行版、宏包与字体版本依赖、编译命令与轮次，使构建可重复。

## 五、交付（交得可用）

1. 交付结构清楚、可继续编辑维护的**源码**，不把 PDF、截图或无法编译的片段当结果。
2. 同时给出编译成功的 PDF/PNG 预览以便检查。

## 六、结构化输出（result.json）

写入 `/app/output/result.json`：覆盖 `output_contract` 全部字段 + `case_id`；含 `status`、源码结构说明、编译命令与轮次、依赖版本、修复记录（文件/行号/根因/改法）、`uncertainties`、`change_log`。

## 七、自检清单

- 源码能否按预期轮次编译通过？
- 公式/表格/交叉引用/参考文献是否正确？
- 交付是否为可维护源码而非截图？
- 他人能否按记录复现同一份产物？

## 八、最小调用示例（示例，非正式答案）

输入一份迁入某模板报错的 `.tex` → 输出：修复后的源码 + 编译命令与依赖说明 + 修复记录（文件/行号/根因）。
