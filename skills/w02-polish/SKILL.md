---
name: academic-language-polishing
description: Polish academic prose while preserving meaning, hedging strength and citations, and return the full polished text plus a per-edit record of original, revised, edit type and reason. Use when a case asks to fix grammar/syntax/register, unify terminology, remove Chinglish, or align a paper, abstract, proposal or reviewer reply to a target venue's style.
---

# 学术语言润色（Academic Language Polishing）

目标：把学术文本润色得**正确、地道、不失真**，交付**润色后的完整文本 + 逐句修改说明**（不是写作建议，也不是整段重写）。做到「改得对、说得像、没改坏、讲得清」。

## 工作方式（先读）

**直接产出，不要依赖脚本。** 核心就是两步：

1. 逐段润色，写出 `polished_text` + `edits` 数组 → `/app/output/polished.json`
2. 写出汇总结果 → `/app/output/result.json`

（可选）`scripts/check_preservation.py` 可校验数字/引用/限定词是否保留，绝对路径 `/skills/weekly-skill/scripts/check_preservation.py`；**跑不起来就跳过，按下面规则手工核对，不影响主产出。**

## 一、读输入，定边界

- 读 `/input/case.json` 和 `/input/task.md`；材料是 `/input` 下的 PDF 或 `.txt/.md`。
- PDF 用 `pdftotext -layout` 提取，按段保留原文（不要先改写再润色）。
- 确认三件事：**文体**（期刊论文 / 学位论文 / 基金申请书 / 审稿回复 / 英文摘要）、**语言方向**（中→英 / 英→英 / 英→中）、**处理区间**（全文 / 指定章节）。
- 先列出**必须原样保留**的信息：数据、单位、引用编号 `[n]`、图表指向（Fig./Table）、限定词（may/might/could/suggest/possibly）、否定范围（not/only/unless/except）、条件句。
- 只改要求处理的区间，不擅自扩写、删段或合并段落。

## 二、最小编辑原则（没改坏）

- 只改**有错误或不合语域**的地方，不为了改写而改写；说不清"为什么必须改"就不改。
- **绝不改**：限定强度（may 不能变 will；suggest 不能变 prove；相关不能变因果）、数字/单位、引用编号、图表指向、否定范围、条件句、量词。
- **可以改**：语法错误、搭配错误、标点、冗余、语域（口语/宣传化/绝对化）、术语不一致、中式英语。
- 每处修改都要能在 `edits` 里给出原文、改文、类型、理由，以及保留了哪些不可变项。

## 三、改得对（语法与句法）

主谓一致、时态语态、冠词介词、单复数、悬垂修饰、标点、长句切分、平行结构。目标是消除硬错误，**不改变句子承载的信息**；不把"改对"变成"换一种说法"。

## 四、说得像（术语、语域、中式英语）

- **术语表**：同一概念全篇统一写法；缩写首次出现给"中文全称（缩写）"，此后只用缩写；大小写、连字符与领域惯例一致。跨章节漂移要回扫统一。
- **语域**：期刊论文避免口语化（very、a lot of、huge）、宣传化（novel、breakthrough、revolutionary）、绝对化（always、never、prove）；审稿回复要礼貌而明确；基金申请要讲意义与可行性。
- **中式英语**：删冗余名词化（the conduct of → conduct）、空主语（it was found that）、直译腔（in order to → to；due to the fact that → because）；中译英时重排主语与信息重心。

## 五、输出格式（扁平，照这个写）

写 `/app/output/polished.json`：

```json
{
  "case_id": "<case.json 的 case_id>",
  "status": "success",
  "language": "en",
  "register": "journal article",
  "polished_text": "<润色后的完整文本，保留段落结构>",
  "edits": [
    {
      "id": "e1",
      "location": "Abstract ¶1 s.1",
      "original": "In order to evaluate the efficacy of metformin",
      "revised": "To evaluate the efficacy of metformin",
      "type": "redundancy",
      "reason": "in order to 冗余，to 即可，含义不变",
      "preserved": []
    }
  ],
  "terms": [
    {"source": "metformin", "target": "metformin", "first_use": "Abstract", "note": "全篇小写"}
  ],
  "checks": {
    "numbers_unchanged": true,
    "units_unchanged": true,
    "citations_unchanged": true,
    "hedges_preserved": true,
    "terminology_consistent": true,
    "coverage_complete": true
  }
}
```

字段说明：

| 字段 | 含义 |
| --- | --- |
| `case_id` / `status` | 案例编号；`success`/`partial`/`failed` |
| `language` / `register` | 目标语言；目标文体 |
| `polished_text` | 润色后的**完整文本**（保留段落/章节结构） |
| `edits[].id` | 修改编号（`e1`, `e2`, …） |
| `edits[].location` | 位置（章节/段/句，如 `Abstract ¶1 s.1`） |
| `edits[].original` / `revised` | 原文片段 / 改文片段（逐字，便于对照） |
| `edits[].type` | 修改类型，见下表 |
| `edits[].reason` | 为什么必须改（一句话） |
| `edits[].preserved` | 该处保留的不可变项（数字、引用、限定词等） |
| `terms` | 术语表：原文、统一译名、首现位置、备注 |
| `checks` | 六项保留/一致性检查是否通过 |

`type` 取值：`grammar`（语法）、`collocation`（搭配）、`register`（语域）、`terminology`（术语）、`redundancy`（冗余）、`logic`（逻辑连接）、`punctuation`（标点）、`chinglish`（中式英语）。

## 六、result.json（照这个写）

写 `/app/output/result.json`：

```json
{
  "case_id": "<case.json 的 case_id>",
  "status": "success | partial | failed",
  "language": "en",
  "register": "journal article",
  "polished_text": "<同 polished.json>",
  "edits": [ "<同 polished.json>" ],
  "terms": [ "<同 polished.json>" ],
  "checks": {"numbers_unchanged": true, "units_unchanged": true,
             "citations_unchanged": true, "hedges_preserved": true,
             "terminology_consistent": true, "coverage_complete": true},
  "counts": {"edits": 4, "terms": 1, "sections": 2},
  "sources": {"file": "paper.pdf", "sections_processed": ["Abstract", "Introduction"]},
  "uncertainty": ["<未解决项：术语冲突、文体不明、需人工确认处>"],
  "change_log": ["<做了什么：分段润色、统一术语、保留校验>"],
  "output_contract": {"<case 声明的字段名>": "<值>", "...": "..."}
}
```

- `status`：指定区间逐段处理完、六项 checks 通过 → `success`；部分完成 → `partial`；无材料/无法处理 → `failed`。
- `output_contract` 覆盖 `case.json.output_contract` 声明的**每个**字段；没有就写 `null` 并在 `uncertainty` 说明。
- 不新增原文没有的事实；不确定就写 `uncertainty`，不把猜测写进 `polished_text`。

## 七、完整示例（4 处修改，照格式写）

原文（合成示例，仅示意）：

> In order to evaluate the efficacy of metformin, the data was collected from 120 patients which were diagnosed with diabetes. It was found that metformin decreased HbA1c by 0.9% (p<0.001).

润色后 `polished_text`：

> To evaluate the efficacy of metformin, data were collected from 120 patients who were diagnosed with diabetes. Metformin decreased HbA1c by 0.9% (p<0.001).

对应 `edits`：

```json
[
  {"id": "e1", "location": "¶1 s.1", "original": "In order to evaluate",
   "revised": "To evaluate", "type": "redundancy",
   "reason": "in order to 冗余，to 即可，含义不变", "preserved": []},
  {"id": "e2", "location": "¶1 s.1", "original": "the data was collected",
   "revised": "data were collected", "type": "grammar",
   "reason": "data 作复数，主谓一致", "preserved": ["120"]},
  {"id": "e3", "location": "¶1 s.1", "original": "patients which were diagnosed",
   "revised": "patients who were diagnosed", "type": "grammar",
   "reason": "指人用 who，不用 which", "preserved": ["120"]},
  {"id": "e4", "location": "¶1 s.2", "original": "It was found that metformin decreased",
   "revised": "Metformin decreased", "type": "chinglish",
   "reason": "删空主语 it was found that，直接陈述结果", "preserved": ["0.9%", "p<0.001"]}
]
```

注意：`decreased`、`0.9%`、`p<0.001`、`120` 全部原样保留；没有把相关改成因果，也没有加强或削弱结论。

## 八、质量自检（写完逐条过）

- 指定区间是否**逐段**处理，`polished_text` 是否完整、可直接使用？
- 每处修改是否有 `original`/`revised`/`type`/`reason`，第三人能否据此判断该不该改？
- 数字、单位、引用编号、图表指向是否与原文**逐字一致**？
- 限定词强度（may/suggest/possibly）、否定范围、条件句是否**没有被加强或削弱**？
- 相关关系是否被误改成因果？
- 术语是否全篇一致、缩写首现是否统一？
- `checks` 六项是否都真的通过？`result.json` 是否覆盖 `output_contract` + `case_id`？

## 九、异常与兜底

- 超长输入 → 按章节分批润色，先落盘再续，不整体截断。
- 编码混乱 / 中英日混排 → 保留原字符，`uncertainty` 标注。
- 公式与引用混杂 → 公式、`[n]`、Fig./Table 原样保留，不重排编号。
- 术语表内部冲突 / 目标文体不明 → `status: partial`，`uncertainty` 写清冲突项，默认按期刊论文处理并注明。
- 扫描件无文字层 → `uncertainty` 写 `OCR_required`，不臆造原文。

## 十、可选脚本（时间紧就忽略）

```bash
python3 /skills/weekly-skill/scripts/check_preservation.py \
  --original /app/work/original.txt --revised /app/work/polished.txt --out /app/output
```

脚本只做**保留性核对**（数字/引用/限定词是否在改文中仍在），输出 `preservation_report.json`；润色本身仍需你按上面规则完成。脚本失败不影响手工产出。
