---
name: citation-integrity-manager
description: Manage references and in-text citations in a manuscript and deliver an editable cited manuscript plus a synchronized reference list. Use when a case supplies a manuscript plus a bibliography and asks for citation insertion, numbering, deduplication, format conversion (GB/T 7714-2015 or APA 7) or source verification. Runs a deterministic pipeline and leaves source-mapping evidence for every change.
---

# 参考文献与引用管理（可编辑稿件交付）

目标：从一份真实稿件和一份真实文献库出发，产出**改好引用的可编辑稿件** + **同步参考文献表** + **能逐条回溯的证据**。四条标准：挂得对、编得顺、收得净、对得上。

- **挂得对**：每个引用标记落到一条真实、可定位的文献记录；落不上的标 `missing`，不静默保留。
- **编得顺**：插入/删除/合并后，数字编号按首次出现重排，参考文献表按同样顺序重建。
- **收得净**：同一文献的 DOI 重复、中英文题名、预印本/正式版、不同数据库导出按明确依据合并，写清原因。
- **对得上**：每条引用保留所在句子与目标记录；元数据缺口、非法 DOI、论断与文献弱匹配都列出来复核。

## 工作方式（先读）

**用一条命令跑确定性流水线，产出全部交付物。** 编号重排、去重、格式化是机械操作，必须用脚本保证可复现，不靠手写。

1. 运行 `scripts/run_case.py`，它一次完成抽取→去重→匹配→重编号→格式化→导出；
2. 检查交付物齐全、`result.json` 契约字段齐全；缺了才手工补。

**脚本跑不起来才走「手工兜底」**，不要一开始就手写。

## 运行（一条命令）

```bash
python3 /skills/weekly-skill/scripts/run_case.py \
  --case /input/case.json --out /app/output \
  --style numeric --target-style gbt
```

- `--style`：`numeric`（顺序编码）或 `author_year`（著者-出版年）；`--target-style`：`gbt`（GB/T 7714—2015）或 `apa`（APA 7）。
- 材料路径不用猜：脚本自动从 `/input/case.json` 与 `/input` 目录找稿件和文献库。
- 稿件支持 `.docx/.pdf/.tex/.md/.txt`；文献库支持 `.bib/.ris/.enw/.nbib/.json`；无独立文献库时自动用正文末尾 `References/参考文献` 段兜底。
- 任何一步失败都会留一份 `status: failed` 的 `result.json`，不会交空目录。

## 交付物（按写作优先级）

| 优先级 | 文件 | 内容 |
| --- | --- | --- |
| 主产物 | `manuscript_cited.md` / `manuscript_cited.docx` | 改好引用的**可编辑稿件**：重编号正文 + 同步参考文献表 |
| 主产物 | `manuscript_cited.pdf` + `report_preview-*.png` | 渲染预览，供直接检视 |
| 主产物 | `reference_list_gbt.txt` / `reference_list_apa.txt` | 同步参考文献表（按目标规范） |
| 证据 | `result.json` | `case_id` + 全部 `output_contract` 字段 + 来源映射 + 修改记录 |
| 证据 | `citation_map.txt` / `dedupe_report.txt` / `issues.txt` | 每条引用的匹配依据、去重原因、异常清单 |

`result.json` 是证据层，不是主产物：必须含 `output_contract` 声明的**每个字段**及 `case_id`，字段名以 `/input/case.json` 里的契约为准；没有就写 `null` 并在 `uncertainty` 说明。

## 校验清单（跑完逐条过）

- **读 `validation_report.json`**：`unresolved`/`ambiguous` 引用、编号不连续、非法 DOI 这些 hard error 必须修到 0，或显式写入 `uncertainty` 并保留 `partial`；
- `manuscript_cited.md` / `.docx` 存在，且正文编号从 1 连续、与文献表顺序一致？
- `reference_list_gbt.txt`（或 `_apa.txt`）与正文引用一一对应、无缺号漏号？
- `result.json` 的 `output_contract` 字段是否全覆盖、`status` 是否诚实？
- `citation_map.txt` 是否每条引用都有 `sentence + target + status`？

## 手工兜底（仅脚本跑不通时）

按下面规则手写，产出同样的交付物（`manuscript_cited.md` + 文献表 + `result.json`）：

- **抽引用**：逐段抽出 `[n]`、`\cite{key}`、`(作者, 年)` 标记，记原文标记、所在段落、所在句子。
- **去重**（按序，满足一条即合并并写原因）：归一化 DOI 相同 → `doi_exact`；归一化标题+年份相同 → `title_year_exact`；标题相似≥0.90、第一作者姓相同、年份差≤2 → `title_author_year`；标题相似≥0.85、姓相同、至少一条是预印本 → `preprint_published`。**不**只按作者或年份合并；中英文题名不能仅凭翻译合并。
- **匹配**：数字标记用原始序号映射；`\cite{key}` 用 key；作者-年份用姓+年份。
- **重编号**：数字编号按正文首次出现从 1 连续重排；合并记录取首次出现编号；`[4]` 与 `[6]` 指向同一记录时改成同一新号。
- **格式化**：GB/T `作者. 题名[J]. 刊名, 年, 卷(期): 页码.`；APA `Author, A. A. (Year). Title. Journal, Volume(Issue), pages.`；缺字段用 `[缺：字段名]` 占位，不编造。
- **result.json**：`case_id`、`status`、改后稿件、引用映射、参考文献表、编号记录、去重记录、校验结果、`uncertainty`、`output_contract`。

## 异常与兜底

- 无文献库 → 用正文末尾 References 段，标 `embedded_reference_list`。
- `.docx` 生成失败 → 至少交 `manuscript_cited.md`；预览失败 → 至少交 Markdown。
- 文献字段缺失 → 可见占位符 + flag，不补造 DOI/作者/年份。
- 引用落不到记录 → `status: missing`，不硬塞。
- 时间紧 → 先跑脚本拿全部交付物，再按校验清单核对；脚本失败才手工，诚实的 `partial` 好过空手。

## 最小示例（示意，非正式案例结果）

```bash
python3 /skills/weekly-skill/scripts/run_case.py \
  --case examples/case.json --out /tmp/cite-demo \
  --manuscript examples/manuscript.md --library examples/library.txt
```

预期：8 条输入记录 → 6 条 canonical、2 个去重簇；12 个引用标记全部 `matched`；5 条被引记录、编号连续 1–5；`[4]` 与 `[6]` 合并为同一记录。这是合成示例，不是正式案例答案。
