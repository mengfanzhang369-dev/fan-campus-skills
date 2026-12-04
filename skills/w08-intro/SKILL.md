---
name: introduction-and-related-work-writing
description: Write or revise the introduction and related-work sections of a paper. Use when a case asks to build research background from a real problem, group and compare related work by route, derive a gap from cited limitations, and state contributions that map one-to-one to the paper's actual method, figures and results — with every citation traceable to a reference record.
---

# 引言与相关工作写作（Introduction & Related Work）

目标：写出「立得住、分得清、说得实、对得上」的引言与相关工作，避免空转铺垫与逐篇罗列，且每条引用都能回到来源、每条贡献都能回到正文证据。

## 工作方式（先读）

**直接产出 + 脚本必跑核验。** 三步：

1. 读材料，写出结构化引言 → `/app/output/intro.json`
2. 写出汇总结果 → `/app/output/result.json`
3. **写完必跑** `/skills/weekly-skill/scripts/check_intro.py --intro /app/output/intro.json --out /app/output`：核验四要素齐全、背景论断有 citation/basis、贡献有 evidence、引用有元数据、无悬空引用、空白有 derivation；**缺什么回补什么，补完再查一遍**，直到报告无缺口或缺口已显式列入 `uncertainty`。

脚本跑不起来才按下面各节规则手工核对，不影响主产出。

## 一、读输入，定边界

- 读 `/input/case.json`（事实底稿、本文方法与结果、目标期刊/文体、引用制式）和 `/input/task.md`。
- 明确：新写还是改写？引用制式（数字 `[n]` / 作者-年份）？篇幅约束？
- 材料里有的引用元数据（作者/年份/来源）如实写；没有的标 `verified: false`，不编造。

## 二、研究背景（立得住）

- 从**领域脉络、具体问题、技术约束**入手，交代"为什么这个问题现在值得做"。
- 避免"近年来受到广泛关注"式空转；每个背景论断要么带引用（`citation`），要么明确标 `basis: "author_judgment"`。

## 三、相关工作组织（分得清）

- 按**问题、方法或技术路线**分组（`group`），不是逐篇摘要拼接，也不是按时间罗列。
- 每个分组写明比较**维度**（问题设定 / 方法路线 / 数据与评价方式），在同一维度上比较各工作的取舍。
- 每条工作：`work`、`summary`（准确转述结论）、`limitation`（适用条件与局限）、`citation`。

## 四、研究空白（说得实）

- 空白从**已引工作的共同限制、未覆盖场景或相互冲突的结论**中推导，写清 `derivation`（由哪几条引用推出）。
- 说明本文如何填补该空白（`how_filled`）；断言有证据，否则标 `basis: "author_judgment"`。

## 五、贡献表述（对得上）

- 把方法、实验、结论压缩成**可核对的贡献条目**，每条 `claim` 都带 `evidence`（正文章节/段落/图/表）。
- 不夸大适用范围；每条贡献都能在正文图表/结果中找到对应证据，找不到就标 `evidence: null` 并追问。

## 六、引用覆盖（可核验）

- 引用列表 `references[]` 逐条给 `id`、`authors`、`title`、`year`、`venue`、`verified`（元数据是否来自材料）。
- **论断与引用一一对应**：正文里的每个 `[n]` 都能在 `references` 里找到；覆盖关键工作、代表性工作与近期进展。
- 转述他人工作要与其结论一致，不夸大、不曲解。

## 七、输出格式（扁平，照这个写）

写 `/app/output/intro.json`：

```json
{
  "case_id": "<case.json 的 case_id>",
  "status": "success",
  "draft": "<引言与相关工作正文（Markdown）>",
  "background": {
    "text": "...",
    "claims": [
      {"text": "metformin 广泛用于 2 型糖尿病", "citation": "[1]", "basis": "cited"}
    ]
  },
  "related_work": [
    {
      "group": "基于饮食控制的方法",
      "dimension": "方法路线",
      "entries": [
        {"work": "Smith et al. 2023", "summary": "结论转述",
         "limitation": "适用条件/局限", "citation": "[1]"}
      ]
    }
  ],
  "gap": {
    "text": "...",
    "derivation": ["[1] 与 [3] 都未覆盖 XX 场景"],
    "how_filled": "本文提出 YY",
    "basis": "derived"
  },
  "contributions": [
    {"id": "c1", "claim": "提出 XX 方法",
     "evidence": {"section": "Methods", "paragraph": 2, "figure": "Fig. 1"}}
  ],
  "references": [
    {"id": "[1]", "authors": ["Smith", "Jones"], "title": "...", "year": 2023,
     "venue": "Journal X", "verified": true}
  ]
}
```

字段说明：

| 字段 | 含义 |
| --- | --- |
| `case_id` / `status` | 案例编号；`success`/`partial`/`failed` |
| `draft` | 可直接进入论文的正文（四部分承接） |
| `background` | 背景 + 每条论断的引用/判断标记 |
| `related_work[]` | 分组（group + dimension）+ 各工作转述/局限/引用 |
| `gap` | 空白 + 推导依据 + 本文如何填补 + 证据/判断 |
| `contributions[]` | 贡献条目 + 正文证据定位 |
| `references[]` | 引用元数据（作者/年份/来源/是否核实） |

`basis` 取值：`cited`（有引用）/ `derived`（从引用推导）/ `author_judgment`（作者判断）。

## 八、result.json（照这个写）

写 `/app/output/result.json`：

```json
{
  "case_id": "<case.json 的 case_id>",
  "status": "success | partial | failed",
  "draft": "<同 intro.json>",
  "background": { "...": "..." },
  "related_work": [ "..." ], "gap": { "...": "..." },
  "contributions": [ "..." ], "references": [ "..." ],
  "counts": {"related_work_groups": 2, "references": 5, "contributions": 3,
             "unverified_refs": 1, "unmapped_contributions": 0},
  "uncertainty": ["<材料不足、引用查不到、空白缺依据、需人工确认项>"],
  "change_log": ["<做了什么：写背景、分组相关工作、推空白、列贡献、核引用>"],
  "output_contract": {"<case 声明的字段名>": "<值>", "...": "..."}
}
```

- `status`：四部分齐全、引用与论断一一对应、贡献都有证据 → `success`；有缺口 → `partial`；无材料 → `failed`。
- `output_contract` 覆盖 `case.json.output_contract` 声明的**每个**字段；没有就写 `null` 并注明。
- 不编造材料外事实；引用查不到原文就标 `verified: false` + `uncertainty`。

## 九、完整示例（合成材料，仅示意）

合成材料：本文提出"联合饮食控制与 metformin 的 HbA1c 管理方法"；相关工作有 Smith 2023（饮食控制，单因素）、Li 2022（药物治疗，未考虑饮食联合）。

对应 `intro.json`（节选）：

```json
{
  "case_id": "demo-intro-001",
  "status": "success",
  "draft": "## Introduction\nMetformin is widely used in type 2 diabetes [1]. However, ...\n\n## Related Work\n...",
  "background": {
    "text": "2 型糖尿病的血糖管理仍有未满足需求",
    "claims": [
      {"text": "metformin 广泛用于 2 型糖尿病", "citation": "[1]", "basis": "cited"},
      {"text": "单独饮食控制常难以达标", "citation": "[2]", "basis": "cited"}
    ]
  },
  "related_work": [
    {"group": "基于饮食控制的方法", "dimension": "方法路线",
     "entries": [
       {"work": "Smith et al. 2023", "summary": "仅控制饮食可使部分患者达标",
        "limitation": "单因素，未联合药物", "citation": "[2]"}
     ]},
    {"group": "基于药物治疗的方法", "dimension": "方法路线",
     "entries": [
       {"work": "Li et al. 2022", "summary": "metformin 单药有效",
        "limitation": "未评估与饮食控制联合", "citation": "[1]"}
     ]}
  ],
  "gap": {
    "text": "现有工作分别研究饮食或药物，缺少两者联合的评估",
    "derivation": ["[2] 单因素饮食", "[1] 单药 metformin，均未联合"],
    "how_filled": "本文提出联合饮食控制与 metformin 的方案",
    "basis": "derived"
  },
  "contributions": [
    {"id": "c1", "claim": "提出联合饮食与 metformin 的 HbA1c 管理方法",
     "evidence": {"section": "Methods", "paragraph": 2, "figure": "Fig. 1"}},
    {"id": "c2", "claim": "联合方案比单药进一步降低 HbA1c",
     "evidence": {"section": "Results", "paragraph": 1, "table": "Table 1"}}
  ],
  "references": [
    {"id": "[1]", "authors": ["Li", "Wang"], "title": "Metformin monotherapy",
     "year": 2022, "venue": "Journal X", "verified": true},
    {"id": "[2]", "authors": ["Smith"], "title": "Dietary control in T2D",
     "year": 2023, "venue": "Journal Y", "verified": true}
  ]
}
```

注意：两条贡献分别锚到 Methods/Fig.1 和 Results/Table 1；空白从 `[2]` 单因素与 `[1]` 单药推出；引用元数据都有 `verified`。

## 十、质量自检（写完逐条过）

- 四部分（背景/相关工作/空白/贡献）是否齐全且彼此承接？
- 每个背景论断是否有引用或 `author_judgment` 标记？
- 相关工作是否分组比较、同维度、准确转述结论与局限？
- 空白是否由已引文献缺口推出（`derivation` 非空）？
- 每条贡献是否有正文证据（章节/图/表）？
- 每个 `[n]` 是否能在 `references` 里找到、元数据是否真实？
- `status` 是否诚实？`result.json` 是否覆盖 `output_contract` + `case_id`？

## 十一、异常与兜底

- 文献库为空/引用查不到原文 → `verified: false` + `uncertainty`，不编元数据。
- 空白缺依据 → `basis: "author_judgment"` 并注明"需作者确认"。
- 目标期刊格式未知 → 默认数字引用 `[n]`，`uncertainty` 注明。
- 材料不足/语言切换 → 可写的部分先落盘，其余标缺口。
- 时间紧 → 先写 `background` + `gap` + `contributions`，再补 `related_work` 与 `references`；诚实的 `partial` 好过空手。

## 十二、核验脚本（写完必跑）

```bash
python3 /skills/weekly-skill/scripts/check_intro.py --intro /app/output/intro.json --out /app/output
```

脚本做**四要素、引用绑定与贡献证据核对**：`missing_elements`、`claims_without_citation_or_basis`、`contributions_without_evidence`、`references_without_metadata`、`dangling_citations`、`gap_without_derivation`，输出 `intro_report.json`。报告里的每个缺口要么回补，要么显式写进 `result.json` 的 `uncertainty` 并保留 `status: partial`。正文仍需你按上面规则写，脚本失败才手工核对。
