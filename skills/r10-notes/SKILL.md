---
name: scientific-paper-structured-notes
description: Produce structured, reusable reading notes for a scientific paper. Use when a case asks to summarize a paper, extract knowledge points, or build a paper card / literature note that follows the paper's own section order and keeps every key note anchored to a section, paragraph, page or figure/table.
---

# 科研文献总结与结构化笔记（Structured Reading Notes）

目标：把论文整理成**保留研究结构、关键证据和限制条件、可继续复用**的结构化笔记，做到「对得上、留得住、找得回、用得上」。

## 工作方式（先读）

**脚本是主路径，手工是兜底。** 运行顺序：

```bash
S=/skills/weekly-skill/scripts
# 1) 你读论文，按第三～五节写 notes.json
# 2) 用脚本核对锚点：存在 + 能解析回原文
python3 $S/check_anchors.py --notes /app/output/notes.json \
  --material /input/<论文文件> --out /app/output
# 3) 读 anchor_report.json 的 anchor_verified，把 unresolved 逐条改掉后重跑
# 4) 收敛后写 result.json（counts 里的 anchored_notes/anchor_verified 取自报告，不手填）
```

- `check_anchors.py` 做两级核对：**存在**（每条 outline/card 字段/note 都有非空锚点）与**解析**（锚点的 section 在论文里真实存在、paragraph 序号在范围内、PDF 的 page 在页码内）。
- 收敛判据不是自评：`anchor_verified = 1.0` 且 `missing_card_fields` 为空，才算锚点部分通过。
- **脚本失败不影响手工产出**：材料读不了、脚本崩了时，写 honest 的 `partial`，`uncertainty` 注明 `anchor_check_unavailable` 与原因；不得因为脚本不可用就跳过锚点核对这一环节。
- 笔记本身仍由你写；脚本只核对锚点，不代写内容、不核对文风。

## 一、读输入，定边界

- 读 `/input/case.json` 和 `/input/task.md`；论文是 `/input` 下的 PDF 或 `.txt/.md`。
- PDF 用 `pdftotext -layout` 提取（保留分栏顺序）；标题/作者/年份/DOI **只从 case.json 取**，缺失留空。
- 先识别论文自身的**章节骨架**（Abstract / Introduction / Methods / Results / Discussion / Conclusion），笔记按这个顺序走，不套通用摘要模板。
- 明确输出形态：章节总结 / 论文卡片 / 知识点条目 / 三者结合（默认三者都给）。

## 二、章节对齐（对得上）

- `outline[]` 逐节记录：节名、该节目的、要点（1–3 条）、锚点。
- 保留章节之间的承接关系（如 Methods 的某个设置在 Results 中被检验），不要把整篇压成一段摘要。
- 只记论文真有的章节；没有的节不要编。

## 三、论文卡片字段（留得住）

`card` 必须覆盖六项，每项都带锚点：

1. `research_question`：研究问题/假设；
2. `data`：数据来源、规模、划分、预处理；
3. `methods`：方法、关键参数、前提假设；
4. `findings[]`：主要发现（数值、效应量、方向）；
5. `limitations[]`：局限与**让结论成立的前提条件**（最重要，不能省）；
6. `conclusions`：作者结论与适用范围。

## 四、锚点回链（找得回）

每个锚点写清 `section` + `paragraph` + `page`，有图表再加 `figure`/`table`：

```json
{"section": "Results", "paragraph": 3, "page": 5, "table": "Table 2"}
```

- 结论级笔记 → 锚到表格/图；论断级笔记 → 锚到段落/句子。
- 找不到具体位置 → `anchor: {"section": "...", "page": null, "paragraph": null}` 并在 `uncertainty` 说明，不编页码。

## 五、知识点条目（用得上）

- `notes[]` 把重要概念、变量、方法、结论拆成可检索条目：`type`（concept/variable/method/result/limitation）、`term`、`content`、`anchor`。
- 处理术语、缩写、同义表述：同一概念统一 `term`，缩写首现给全称；避免条目重复或互相矛盾。
- 标注哪些字段可由机器判定（有明确锚点）、哪些需人工确认（无锚点/歧义）。

## 六、输出格式（扁平，照这个写）

写 `/app/output/notes.json`：

```json
{
  "case_id": "<case.json 的 case_id>",
  "status": "success",
  "paper": {
    "title": "<来自 case.json>", "authors": [], "year": null, "doi": null,
    "sections_detected": ["Abstract", "Introduction", "Methods", "Results", "Discussion"]
  },
  "outline": [
    {"id": "o1", "section": "Introduction", "purpose": "提出研究问题",
     "key_points": ["..."], "anchor": {"section": "Introduction", "paragraph": 1, "page": 1}}
  ],
  "card": {
    "research_question": {"text": "...", "anchor": {"section": "Introduction", "paragraph": 2, "page": 1}},
    "data": {"text": "...", "anchor": {"section": "Methods", "paragraph": 1, "page": 2}},
    "methods": {"text": "...", "anchor": {"section": "Methods", "paragraph": 2, "page": 2}},
    "findings": [
      {"text": "Metformin reduced HbA1c by 0.9% (p<0.001)", "anchor": {"section": "Results", "paragraph": 1, "page": 3, "table": "Table 1"}}
    ],
    "conclusions": {"text": "...", "anchor": {"section": "Discussion", "paragraph": 1, "page": 4}},
    "limitations": [
      {"text": "single-center, 24 weeks only", "anchor": {"section": "Discussion", "paragraph": 2, "page": 4}}
    ]
  },
  "notes": [
    {"id": "n1", "type": "result", "term": "HbA1c reduction",
     "content": "Metformin reduced HbA1c by 0.9 percentage points at 24 weeks",
     "anchor": {"section": "Results", "paragraph": 1, "page": 3, "table": "Table 1"}}
  ]
}
```

字段说明：

| 字段 | 含义 |
| --- | --- |
| `case_id` / `status` | 案例编号；`success`/`partial`/`failed` |
| `paper` | 元数据（只来自 case.json）+ 检测到的章节 |
| `outline[]` | 逐节总结：节名/目的/要点/锚点 |
| `card` | 六项卡片字段，每项带锚点 |
| `notes[]` | 知识点：类型/术语/内容/锚点 |

## 七、result.json（照这个写）

写 `/app/output/result.json`：

```json
{
  "case_id": "<case.json 的 case_id>",
  "status": "success | partial | failed",
  "paper": { "...": "..." },
  "outline": [ "..." ],
  "card": { "...": "..." },
  "notes": [ "..." ],
  "counts": {"sections": 5, "notes": 12, "anchored_notes": 12, "unanchored": 0,
             "anchor_verified": 1.0},
  "sources": {"file": "paper.pdf", "pages": [1, 8]},
  "uncertainty": ["<未报告/无法判断/材料冲突项>"],
  "change_log": ["<做了什么：识别章节、逐节总结、建卡片、抽知识点、锚点校验>"],
  "output_contract": {"<case 声明的字段名>": "<值>", "...": "..."}
}
```

- `status`：主要章节都覆盖、卡片六项齐全、`anchor_verified = 1.0` → `success`；有缺口 → `partial`；无材料 → `failed`。
- `counts.anchor_verified` 取自 `anchor_report.json`，不是估算；脚本未运行时写 `null` 并在 `uncertainty` 说明。
- `output_contract` 覆盖 `case.json.output_contract` 声明的**每个**字段；没有就写 `null` 并注明。
- 不编造论文未报告的数据；找不到锚点就标 `null` + `uncertainty`。

## 八、完整示例（合成论文，仅示意）

原文（合成示例）分四节：Introduction 提出"metformin 是否降低 2 型糖尿病患者的 HbA1c"；Methods 写 1,204 名患者、24 周、随机对照；Results 报告 HbA1c 降 0.9 个百分点（p<0.001，Table 1）；Discussion 结论为有效，但限单中心、仅 24 周。

对应 `notes.json`（节选）：

```json
{
  "case_id": "demo-notes-001",
  "status": "success",
  "paper": {"title": "Metformin and HbA1c", "authors": [], "year": null, "doi": null,
            "sections_detected": ["Introduction", "Methods", "Results", "Discussion"]},
  "outline": [
    {"id": "o1", "section": "Introduction", "purpose": "提出 metformin 对 HbA1c 的效应问题",
     "key_points": ["研究问题：metformin 是否降低 HbA1c"],
     "anchor": {"section": "Introduction", "paragraph": 1, "page": 1}},
    {"id": "o2", "section": "Methods", "purpose": "描述随机对照设计",
     "key_points": ["1,204 名 2 型糖尿病患者", "24 周"],
     "anchor": {"section": "Methods", "paragraph": 1, "page": 2}},
    {"id": "o3", "section": "Results", "purpose": "报告主要疗效",
     "key_points": ["HbA1c 降低 0.9 个百分点，p<0.001"],
     "anchor": {"section": "Results", "paragraph": 1, "page": 3, "table": "Table 1"}}
  ],
  "card": {
    "research_question": {"text": "metformin 是否降低 2 型糖尿病患者的 HbA1c",
      "anchor": {"section": "Introduction", "paragraph": 1, "page": 1}},
    "data": {"text": "1,204 名 2 型糖尿病成人患者",
      "anchor": {"section": "Methods", "paragraph": 1, "page": 2}},
    "methods": {"text": "随机对照，24 周",
      "anchor": {"section": "Methods", "paragraph": 1, "page": 2}},
    "findings": [{"text": "HbA1c 降低 0.9 个百分点（p<0.001）",
      "anchor": {"section": "Results", "paragraph": 1, "page": 3, "table": "Table 1"}}],
    "conclusions": {"text": "metformin 可降低 HbA1c",
      "anchor": {"section": "Discussion", "paragraph": 1, "page": 4}},
    "limitations": [{"text": "单中心、仅 24 周",
      "anchor": {"section": "Discussion", "paragraph": 2, "page": 4}}]
  },
  "notes": [
    {"id": "n1", "type": "result", "term": "HbA1c reduction",
     "content": "metformin 使 HbA1c 降低 0.9 个百分点",
     "anchor": {"section": "Results", "paragraph": 1, "page": 3, "table": "Table 1"}},
    {"id": "n2", "type": "limitation", "term": "follow-up length",
     "content": "仅 24 周随访，长期效应未知",
     "anchor": {"section": "Discussion", "paragraph": 2, "page": 4}}
  ]
}
```

注意：卡片六项都带锚点；结论级发现锚到 Table 1；局限写的是"单中心、仅 24 周"这种具体前提，不是套话。

## 九、质量自检（写完逐条过）

- `outline` 是否与论文章节一一对应，是否保留了章节承接？
- 卡片六项（问题/数据/方法/发现/结论/局限）是否齐全，局限是否具体？
- 每条关键笔记是否有锚点（section/paragraph/page，必要时 figure/table）？
- `anchor_report.json` 的 `anchor_verified` 是否为 1.0？`unresolved` 是否逐条清零或注明原因？
- 论断、数值、变量、方法条件是否与原文一致？有没有编造未报告的数据？
- 知识点是否去重、术语是否统一、缩写首现是否给全称？
- `status` 是否诚实？`result.json` 是否覆盖 `output_contract` + `case_id`？

## 十、异常与兜底

- 扫描件/无文字层 → `status: partial`，`uncertainty` 写 `OCR_required`，不臆造文字。
- 双栏错序 → 按栏顺序重排后再抽取，`uncertainty` 注明。
- 图表公式缺失 → 保留编号并标"图表缺失，未能核验数值"。
- 超长文 → 按章节分批，先落盘 outline + card，再补 notes。
- 权限受限/打不开 → 记录 `uncertainty`，可写的部分先落盘。

## 十一、锚点核对脚本（主路径）

```bash
python3 /skills/weekly-skill/scripts/check_anchors.py \
  --notes /app/output/notes.json --material /input/<论文文件> --out /app/output
```

脚本做两级核对并输出 `anchor_report.json`：

- **存在核对**：每条 outline、卡片六项、每条 note 都有非空 `section`；
- **解析核对**（给 `--material` 时）：锚点的 section 能在论文里检测到、paragraph 序号在范围内、PDF 的 page 在页码内。

回查单条：

```bash
python3 /skills/weekly-skill/scripts/check_anchors.py \
  --notes /app/output/notes.json --material /input/<论文文件> --out /app/output --locate o3
```

`--locate` 打印某条 outline/note 锚点实际指向的原文段落，供人工核对「笔记是否真对得上那一处」。

- 给不出 `--material`（材料只有 PDF 且 pdftotext 不可用）→ 只做存在核对，`anchor_verified` 记 `null`，`uncertainty` 写 `anchor_check_degraded`。
- 脚本崩了 → 手工按第四、九节核对锚点，`uncertainty` 写 `anchor_check_unavailable`；不静默跳过。
