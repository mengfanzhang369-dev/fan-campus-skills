---
name: scientific-paper-translation
description: Translate a research paper into a verifiable bilingual (source-target) result. Use when a case supplies an English paper or section and asks for a Chinese translation, a bilingual paragraph table, terminology consistency, or a source-anchored translation with numbers, formulas and citations preserved.
---

# 科研文献翻译（Bilingual Translation）

目标：把论文（或指定段落区间）翻成**可核验的双语对照结果**，做到「术语稳、段落全、关系准、可复核」——不是只给大意，也不是改写。

## 工作方式（先读）

**直接产出，不要依赖脚本。** 核心就是两步：

1. 读论文，按段翻译，写出 `segments` 数组 → `/app/output/translation.json`
2. 写出汇总结果 → `/app/output/result.json`

（可选）本 Skill 目录附带了抽取/校验/导出脚本，绝对路径 `/skills/weekly-skill/scripts/*.py`；**如果脚本跑不起来，就跳过，按下面规则手工写，不影响主产出。**

## 一、读输入，定边界

- 读 `/input/case.json` 和 `/input/task.md`；材料是 `/input` 下的 PDF 或 `.txt/.md` 文本。
- PDF 用 `pdftotext -layout` 提取（保留分栏/表格的列结构）；没有文字层就按“异常处理”执行。
- 先确认三件事：**翻什么**（全文/摘要/指定章节/图表题注/表格）、**语言方向**（通常英→中，以题面为准）、**输出契约**（`output_contract` 的字段名 + `case_id`）。
- 只翻要求的区间，不擅自扩大或缩小；页眉页脚、参考文献条目不混进正文。

## 二、先建术语表（术语稳）

- 通读时抽取领域术语、专有名词、缩写、化合物/材料/基因/算法名，建立 `glossary`。
- 每个术语：`source`（原文）、`target`（统一译名）、`page`（首次出现页）。
- 全篇强制同一译名：标题、摘要、正文、图注、结论必须一致。
- 缩写首次出现给“中文全称（缩写）”，此后只用缩写；大小写、连字符保持原样。
- 术语表是**可执行约束**：翻译每段时对照它，译名不一致就改译文或改表，二者必须统一。
- **术语表一旦建立即锁定**：全篇同一个 `source` 只允许一个 `target`；中途改译名必须改表并回头统一前面已译段落，不能新旧译名并存。

## 三、按语义边界分段翻译（段落全）

- 按**段/节/句群**切分，不按固定字数硬切。
- 每段记录 `page`、`paragraph`，做到译文段与原文段一一对应。
- 跨页/跨栏/跨章节时携带上一段末尾与已定术语作上下文，避免漏段、重复、错位。
- 公式、图表编号、文献引用标记 `[n]`、上下标在译文中**原样保留**并紧贴对应文字。
- **完整性是硬指标**：段号 `s1, s2, …` 必须连续；漏一段、重一段、段号错位都是硬错误。交付前数一遍「译文段数 = 要求区间内的原文段数」，对不上就查漏，不能交缺段的结果。

## 四、译得准（关系与限定）

- 数字、单位、百分号、数量级**逐字保留**，不四舍五入、不改写。
- 指代（this/it/they）译成明确的指代对象，不保留模糊代词。
- 否定范围与限定词（only/unless/except）不得削弱或加强。
- 因果/让步（because/thus/although/however）逻辑关系保留，不改写成相反或更强。
- 译不准或有歧义 → 在 `issues` 标注 `[译注：原文模糊，待人工确认]`，不把猜测当译文。

保真对照（反例 → 正例）：

| 类型 | 反例（错） | 正例（对） |
| --- | --- | --- |
| 数字/单位 | 0.9 percentage points → 约 1 个百分点 | 0.9 percentage points → 0.9 个百分点 |
| 公式/引用 | Eq. (3) → 公式三 | Eq. (3) → 式 (3)（编号原样） |
| 指代 | This suggests … → 这表明… | This suggests … → 这一结果（二甲双胍降低 HbA1c）表明… |
| 否定/限定 | did not reduce → 降低 | did not reduce → 未降低 |
| 因果/让步 | although X, Y → 因为 X，所以 Y | although X, Y → 尽管 X，Y |

## 五、输出格式（扁平，照这个写）

写 `/app/output/translation.json`：

```json
{
  "case_id": "<case.json 的 case_id>",
  "status": "success",
  "source_lang": "en",
  "target_lang": "zh",
  "glossary": [
    {"source": "metformin", "target": "二甲双胍", "page": 1},
    {"source": "HbA1c", "target": "糖化血红蛋白（HbA1c）", "page": 1}
  ],
  "segments": [
    {
      "id": "s1",
      "page": 1,
      "paragraph": 1,
      "source": "Metformin reduced HbA1c by 0.9 percentage points at 24 weeks in 1,204 adults with type 2 diabetes (p<0.001).",
      "target": "二甲双胍使 1,204 名 2 型糖尿病成人患者在 24 周时 HbA1c 降低 0.9 个百分点（p<0.001）。",
      "terms_used": ["二甲双胍", "糖化血红蛋白（HbA1c）"],
      "issues": []
    }
  ],
  "checks": {
    "numbers_preserved": true,
    "formulas_preserved": true,
    "citations_preserved": true,
    "terms_consistent": true
  }
}
```

字段说明：

| 字段 | 含义 |
| --- | --- |
| `case_id` / `status` | 案例编号；`success`/`partial`/`failed` |
| `source_lang` / `target_lang` | 语言方向（通常 `en`→`zh`） |
| `glossary` | 术语表：原文、统一译名、首次出现页 |
| `segments[].id` | 段号（`s1`, `s2`, …），唯一 |
| `segments[].page` / `paragraph` | 原文位置，可逐段回查 |
| `segments[].source` | 原文段落（逐字，不改写） |
| `segments[].target` | 对应译文（段落级） |
| `segments[].terms_used` | 本段用到的术语译名 |
| `segments[].issues` | 译注/待确认项；没有则 `[]` |
| `checks` | 数字/公式/引用/术语四项是否通过 |

## 六、result.json（照这个写）

写 `/app/output/result.json`：

```json
{
  "case_id": "<case.json 的 case_id>",
  "status": "success | partial | failed",
  "source_lang": "en",
  "target_lang": "zh",
  "glossary": [ "<同 translation.json>" ],
  "segments": [ "<同 translation.json>" ],
  "checks": {"numbers_preserved": true, "formulas_preserved": true,
             "citations_preserved": true, "terms_consistent": true},
  "counts": {"segments": 2, "glossary_terms": 2, "issues": 0},
  "sources": {"file": "paper.pdf", "pages": [1, 1]},
  "uncertainty": ["<未解决项>"],
  "change_log": ["<做了什么：抽取、建表、分段翻译、核验>"],
  "output_contract": {"<case 声明的字段名>": "<值>", "...": "..."}
}
```

- `status`：全文/指定区间都翻完且四项 checks 通过 → `success`；部分完成或有问题 → `partial`；无材料/无法翻译 → `failed`。
- `output_contract` 覆盖 `case.json.output_contract` 声明的**每个**字段；没有就写 `null` 并在 `uncertainty` 说明。
- 不新增原文没有的事实；不确定就写 `issues` 或 `uncertainty`。

## 七、完整示例（2 段，照格式写）

原文（合成示例，仅示意）：

> Metformin reduced HbA1c by 0.9 percentage points at 24 weeks in 1,204 adults with type 2 diabetes (p<0.001). Gastrointestinal events were more frequent with metformin (18% vs 9%).

输出 `translation.json`：

```json
{
  "case_id": "demo-001",
  "status": "success",
  "source_lang": "en",
  "target_lang": "zh",
  "glossary": [
    {"source": "metformin", "target": "二甲双胍", "page": 1},
    {"source": "HbA1c", "target": "糖化血红蛋白（HbA1c）", "page": 1},
    {"source": "gastrointestinal events", "target": "胃肠道事件", "page": 1}
  ],
  "segments": [
    {
      "id": "s1",
      "page": 1,
      "paragraph": 1,
      "source": "Metformin reduced HbA1c by 0.9 percentage points at 24 weeks in 1,204 adults with type 2 diabetes (p<0.001).",
      "target": "二甲双胍使 1,204 名 2 型糖尿病成人患者在 24 周时 HbA1c 降低 0.9 个百分点（p<0.001）。",
      "terms_used": ["二甲双胍", "糖化血红蛋白（HbA1c）"],
      "issues": []
    },
    {
      "id": "s2",
      "page": 1,
      "paragraph": 1,
      "source": "Gastrointestinal events were more frequent with metformin (18% vs 9%).",
      "target": "二甲双胍组的胃肠道事件更常见（18% vs 9%）。",
      "terms_used": ["二甲双胍", "胃肠道事件"],
      "issues": []
    }
  ],
  "checks": {"numbers_preserved": true, "formulas_preserved": true,
             "citations_preserved": true, "terms_consistent": true}
}
```

## 八、质量自检（写完逐条过）

- 每段是否有 `source` + `target` + `page` + `paragraph`，且一一对应？
- 术语表是否覆盖所有专业词，全篇译名是否一致（一个 `source` 只对应一个 `target`）？
- 数字/单位/百分号/数量级是否与原文逐字一致？
- 公式、图表编号、`[n]` 引用是否原样保留、没有错号漏号？
- 指代是否明确、否定范围/限定词是否保留、因果/让步是否没被改写？
- 段号是否连续、段数是否与要求区间一致？
- `status` 是否诚实？`result.json` 是否覆盖 `output_contract` + `case_id`？

## 九、异常与兜底

- 无文字层/扫描件 → `status: partial`，`uncertainty` 写 `OCR_required`，读不出的标 `[无法识别]`。
- 公式/表格是图片 → 保留原图并标“公式/表格为图片，未转写”，不虚构。
- 参考文献无法解析 → 原样保留 `[n]`，标“该文献元数据无法解析”。
- 原文残缺/语言混杂 → 记录残缺位置，翻译可翻部分，其余标 `[缺失]`。
- 时间紧 → 先译摘要/前几段并落盘，再续；诚实的 `partial` 好过空手。

## 十、可选资源（时间紧就忽略）

`scripts/` 下有抽取、术语候选、术语锁定、译文校验、导出脚本，使用更详细的内部格式（含列感知抽取与字符偏移），适合批量处理。**走第五～七节的手工路径时忽略脚本即可，第五节的扁平 JSON 就是最终交付物。**
