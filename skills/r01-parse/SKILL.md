---
name: scientific-pdf-parsing
description: Parse scientific PDF papers into faithful, structured text. Use this skill whenever the task is to extract text, tables, formulas, section hierarchy or reading order from a research PDF (single- or multi-column, including scanned pages). It enforces verbatim extraction, correct column/page reading order, table/heading structure recovery, and source-anchored (page/block) traceability.
---

# 科研文献 PDF 解析 Skill

目标：把科研 PDF 解析成**可复核、可继续处理**的结构化文本，做到"提得全、排得对、拆得清、核得回"。

## 一、读输入，定边界

1. 读取 `/input/case.json`（材料路径、解析范围、`output_contract` 字段）和 `task.md`。
2. 明确解析范围：整篇 / 指定页 / 指定章节？输出目标形态：纯文本 / Markdown / 结构化 JSON / 表格 HTML？
3. 以实际 PDF 文件为准，不要用文件名或领域标签臆测内容。先判断是否有文字层。

## 二、逐字提取，不漏不混（提得全）

1. 正文、图表题注、脚注、参考文献**逐字提取**，不漏行、不丢段。
2. 页眉页脚、页码、边注要单独标记（如 `[页眉]`、`[脚注]`），不要混进正文。
3. 参考文献条目原样保留编号与格式，不做改写。

## 三、还原阅读顺序（排得对）

1. 双栏/多栏论文按**版面阅读顺序**（先左栏再右栏，跨栏按视觉顺序）输出，不串栏、不错行。
2. 跨页续接的内容要接续到上一段，不把相邻段落拼成一句。
3. 输出时每段标注来源定位：`p.3 左栏 ¶2`，便于复核。

## 四、结构识别（拆得清）

1. 识别标题、摘要、章节、小节、段落、参考文献的**多级层级与编号**，输出对应层级。
2. 表格按行列还原：跨行跨列、合并单元格、多层表头、跨页续表都要正确处理，优先输出 Markdown 或 HTML 表格。
3. 公式保留原样（LaTeX 或 Unicode），上下标、希腊字母、特殊符号不失真，公式编号单独标注。

## 五、异常与 OCR（核得回）

1. **有文字层**：直接提取并核对；读不出的字符标注 `[?]`，不靠猜补齐。
2. **扫描版/无文字层**：用渲染 + OCR 提取，OCR 后做后处理校验（常见错字、断词、数字字母混淆），仍不确定处标 `[OCR不确定]`。
3. 公式/表格为图片时，保留图片引用并标注"图片，未转写"，不虚构内容。

## 六、结构化输出（result.json）

写入 `/app/output/result.json`：覆盖 `output_contract` 全部字段 + `case_id`；含 `status`（success/partial/unable）、`sources`（页码/区块定位）、`uncertainties`（读不出/OCR 不确定项）、`change_log`。诚实标注缺失与失败原因，不编造。

## 七、自检清单

- 是否逐字提取、无漏行丢段？
- 多栏顺序是否正确、无串栏错行？
- 表格行列/合并单元格/表头是否还原？
- 公式上下标/希腊字母是否保真？
- 每段是否可指回页码/区块？
- 读不出的部分是否如实标注？

## 八、最小调用示例（示例，非正式答案）

输入某双栏论文指定页 → 输出：按阅读顺序的段落文本 + 表格 Markdown + 公式 + 每段页码定位 + OCR 不确定项清单。
