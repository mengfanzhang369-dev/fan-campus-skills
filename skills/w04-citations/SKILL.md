---
name: citation-integrity-manager
description: Manage references and in-text citations in a manuscript: extract citation markers, parse BibTeX/RIS/JSON libraries, merge duplicate records with explicit criteria, resolve citations to records, renumber numeric citations by first appearance, reformat to GB/T 7714-2015 or APA 7, and report unresolved citations, metadata gaps and claim-level overlap. Use when a case supplies a manuscript plus a bibliography and asks for citation insertion, numbering, deduplication, format conversion or source verification.
---

# Citation integrity manager（参考文献与引用管理）

目标：把一份稿件和一份文献库整理成**正文引用与参考文献表完全同步、可回查**的结果，做到「挂得对、编得顺、收得净、对得上」。

- **挂得对**：正文每个引用标记都落到一条真实、可定位的文献记录；落不上的标 `missing`，不静默保留。
- **编得顺**：插入/删除/合并后，数字编号按首次出现重排，参考文献表按同样顺序重建。
- **收得净**：DOI、标题+年份、作者+年份、预印本/正式版四类重复按明确依据合并，写清合并原因。
- **对得上**：每条引用保留所在句子与目标记录；元数据缺口、DOI 非法、论断与文献弱匹配都列出来复核。

## 工作方式（先读）

**直接产出，不要依赖脚本。** 核心就是两步：

1. 读稿件与文献库，抽取引用、去重、匹配、重编号、格式化，写出结构化结果 → `/app/output/result.json`
2. 同时写出改后的稿件 `/app/output/manuscript_cited.md` 与同步的参考文献表 `/app/output/reference_list_gbt.txt`

（可选）本 Skill 目录附带了抽取/去重/匹配/重编号/格式化/校验/导出脚本，绝对路径 `/skills/weekly-skill/scripts/*.py`；**如果脚本跑不起来，就跳过，按下面规则手工做，不影响主产出。**

## 一、读输入，定边界

- 读 `/input/case.json` 和 `/input/task.md`；稿件是 `/input` 下的 `.docx/.md/.tex/.txt/.pdf`，文献库是 `.bib/.ris/.json/.txt`（BibTeX/RIS/JSON），路径以 case.json 为准，**不要假设固定文件名**。
- 稿件缺失文献库时，用正文末尾 `References/参考文献` 段的编号列表兜底，标 `embedded_reference_list`。
- `.docx` 无 python-docx 时直接读 `word/document.xml`；PDF 用 `pdftotext -layout`。
- 先确认：**引用风格**（`numeric` 还是 `author_year`）、**目标格式**（GB/T 7714—2015 还是 APA 7，默认 GB/T）、**输出契约**（`output_contract` 字段名 + `case_id`）。

引用风格：

- `numeric`：`[1]`、`[2,3]`、`[4-6]`、`\cite{key}`；
- `author_year`：`(Smith, 2020)`、`(Doe, 2019; Roe, 2021)`。

## 二、抽引用标记（挂得对）

- 逐段读正文，抽出每个引用点，记 `raw`（原文标记）、所在段落 `paragraph_id`、所在句子 `sentence`。
- 段落 id 用 `m001, m002, …`；引用 id 用 `c003.1`（第 3 段第 1 个引用点）。
- 数字编号、`\cite{key}`、作者-年份三种都要抽；抽出的总数要与原文引用点数一致，漏一个就补。

## 三、解析并去重文献库（收得净）

- 把 BibTeX/RIS/JSON 逐条解析成统一记录：`key`、`type`、`title`、`authors`、`year`、`journal`、`volume`、`issue`、`pages`、`doi`、`publisher`、`url`。
- 合并依据按顺序，满足一条就合并并写 `reason`：

  1. 归一化 DOI 相同 → `doi_exact`；
  2. 归一化标题 + 年份相同 → `title_year_exact`；
  3. 标题相似 ≥ 0.90、第一作者姓相同、年份差 ≤ 2 → `title_author_year`；
  4. 标题相似 ≥ 0.85、姓相同、至少一条是预印本 → `preprint_published`。

- **不**只因为作者或年份相同就合并；中英文标题对不能仅凭翻译合并，必须有 DOI 或其他标识；拿不准就保留独立记录并加复核注。
- 合并结果写 `duplicates[]`：`canonical_id`、`members`（成员 key）、`reason`、`title`。

## 四、匹配引用到记录（对得上）

- 数字标记用文献库原始序号映射（`index_map`），合并后的记录仍指向同一 canonical 记录。
- `\cite{key}` 匹配 BibTeX key 或合并成员 key。
- 作者-年份匹配第一作者姓 + 年份；多候选时用句子/标题重叠消歧，仍消不掉标 `ambiguous`。
- 每条引用记 `status`：`matched` / `missing` / `ambiguous`；`targets` 给 canonical 记录 id；保留引用句原文。

## 五、重编号与重建稿件（编得顺）

- 数字编号按**正文首次出现**顺序从 1 重排；合并的重复文献取首次出现的编号。
- `[4]` 和 `[6]` 若指向同一记录，都改成同一个新编号。
- 参考文献表只保留**被引用**的 canonical 记录，按新编号顺序排列。
- `author_year` 不印数字，参考文献表按第一作者姓、年份排序。

## 六、格式化参考文献

- GB/T 7714—2015（`gbt`）：`作者. 题名[J]. 刊名, 年, 卷(期): 页码.`
- APA 7（`apa`）：`Author, A. A. (Year). Title. Journal, Volume(Issue), pages.`
- 缺 title/author/year/journal 时用可见占位符 `[缺：字段名]` 并标 flag，**不编造**。
- DOI 只做语法检查，不做存在性外查；非法 DOI 标 `doi_invalid`。

## 七、输出格式（扁平，照这个写）

写 `/app/output/result.json`：

```json
{
  "case_id": "<case.json 的 case_id>",
  "status": "success | partial | failed",
  "paper": {"title": "…", "authors": [], "year": 2020, "doi": "…"},
  "manuscript": "<重编号后的正文>",
  "citations": [
    {"citation_id": "c003.1", "paragraph_id": "m003", "raw": "[1]",
     "status": "matched", "targets": ["r001"],
     "sentence": "Metformin is recommended as first-line therapy for type 2 diabetes [1]."}
  ],
  "references": [
    {"key": "smith2020", "type": "journal", "number": 1,
     "title": "…", "authors": [{"family": "Smith", "given": "John"}],
     "year": 2020, "journal": "…", "volume": "395", "pages": "123-130", "doi": "…",
     "gbt": "SMITH J, et al. …", "apa": "Smith, J., …"}
  ],
  "numbering": {"style": "numeric", "assigned": 5, "continuous": true,
                "order": ["r001", "r002", "r003", "r004", "r005"],
                "old_to_new": {"1": 1, "4": 1, "2": 2, "3": 3, "6": 4, "5": 4, "7": 5}},
  "duplicates": [
    {"canonical_id": "r001", "members": ["smith2020", "smith2020dup"],
     "reason": ["doi_exact"], "title": "…"}
  ],
  "quality": {"citations": 12, "matched": 12, "missing": 0, "ambiguous": 0,
              "references": 5, "duplicates_merged": 2, "numbering_continuous": true,
              "metadata_completeness": 1.0, "claim_support": 0.33},
  "uncertainty": ["<未解析引用/元数据缺口/弱匹配>"],
  "change_log": ["<做了什么：抽引用、去重、匹配、重编号、格式化>"],
  "output_contract": {"<case 声明的字段名>": "<值>"}
}
```

- `status`：所有标记 `matched`、编号连续、元数据完整度 ≥ 0.95 → `success`；有 missing/ambiguous/非法 DOI/元数据缺口 → `partial`；无稿件/不可读 → `failed`。
- `output_contract` 覆盖 case.json 声明的**每个**字段；没有就写 `null` 并注明。
- `uncertainty` 必须列 unresolved 引用、ambiguous 匹配、uncited 记录、元数据缺口、弱 claim 匹配；不新增文献库里没有的字段。

## 八、质量自检（写完逐条过）

- 每个引用点是否都有 `citation_id` + `paragraph_id` + `raw` + `sentence` + `status` + `targets`？
- 每个 `raw` 是否与原文逐字一致、总数是否等于原文引用点数？
- 去重是否都有 `reason`，有没有只按作者/年份误合并？
- 编号是否从 1 连续、`old_to_new` 是否覆盖全部旧编号？
- 参考文献表是否只含被引记录、顺序是否与编号一致、格式是否 GB/T 或 APA？
- `status` 是否诚实？`result.json` 是否覆盖 `output_contract` + `case_id`？

## 九、异常与兜底

- 无文献库 → 用正文末尾 References 段兜底，`embedded_reference_list` 注明。
- 扫描件/无文字层 → `status: partial`，`uncertainty` 写 `OCR_required`，不臆造。
- 文献元数据残缺 → 保留可见占位符 + flag，不补造 DOI/作者/年份。
- 引用落不到任何记录 → `status: missing`，不硬塞。
- 时间紧 → 先抽引用 + 匹配 + 编号并落盘，再补格式化；诚实的 `partial` 好过空手。

## 十、可选脚本（时间紧就忽略）

`scripts/` 下有 `extract.py`（抽段落与引用标记）、`bib.py`（解析去重）、`match.py`（匹配）、`renumber.py`（重编号）、`format_refs.py`（格式化）、`validate.py`（校验）、`export.py`（导出）与 `run_case.py`（一键流水线）。**走第二～七节的手工路径时忽略脚本即可，第七节的扁平 JSON 就是最终交付物。**
