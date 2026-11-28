---
name: nanopublication-extraction
description: Extract a paper's claims into machine-readable nanopublications (assertion + minimal evidence + provenance). Use this skill when the task is to decompose scientific conclusions into individually verifiable assertions, bind each to its supporting evidence with source positions, and export a structured, program-parsable format with complete provenance.
---

# Nanopublication 构建 Skill

目标：把论文关键结论拆成**可机器读取、可独立验证**的纳米出版单元（断言 + 证据 + 来源），做到"拆得细、对得上、追得回、读得懂"。

## 一、读输入，定边界

1. 读取 `/input/case.json`（材料、目标断言范围、`output_contract` 字段与序列化形态）和 `task.md`。
2. 明确输出 schema：字段名、类型、序列化格式（JSON-LD / JSON / RDF）必须与约定一致。
3. 以论文实际内容为准，聚焦"关键结论"。

## 二、断言拆解（拆得细）

1. 把段落拆成**单一、可判断真假的断言**，一条断言只表达一个命题。
2. 保留条件和限定范围（如"在 X 条件下"、"当 n≥Y 时"）。
3. 复合句中的并列、因果、让步结构要拆开，各自成断言，不整段塞进一个字段。

## 三、证据绑定（对得上）

1. 每条断言绑定**最小充分证据片段** + 原文位置（段落/句子/图表/页码）。
2. 区分**直接证据**（原文直接陈述）与**间接推论**（由原文推导），显式标注。
3. 证据不足、无法判断的断言，标 `evidence: insufficient` 并说明，不硬凑。

## 四、来源元数据（追得回）

每条 nanopublication 记录完整链路：论文标识（DOI/title）、作者、年份、版本、数据来源、标识符，支持回溯与去重。断言→证据→论文→作者→年份→版本的链路必须完整。

## 五、质量检查与导出（读得懂）

1. 自检：断言是否过宽？证据是否充足？关系类型是否错误？主体是否混淆？来源是否缺失？
2. 每条判定给出**可复现依据**（哪段原文、为何这么拆）。
3. 导出结构符合约定字段与序列化形态，下游程序可直接解析，无需人工清洗。

## 六、结构化输出（result.json）

写入 `/app/output/result.json`：覆盖 `output_contract` 全部字段 + `case_id`；含 `status`、`sources`、`uncertainties`、`change_log`，并附导出的 nanopublication 集合。

## 七、自检清单

- 断言是否单一、可验证、含条件？
- 每条是否有最小证据片段 + 位置？
- 直接证据/间接推论是否区分？
- 来源链路是否完整？
- 导出是否可被程序直接解析？

## 八、最小调用示例（示例，非正式答案）

输入论文结论段 → 输出：若干条断言，每条含 assertion / evidence / source 定位 / provenance，导出为约定 schema。
