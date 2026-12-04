---
name: scientific-paper-translation
description: Translate a research paper, section or paragraph range into a verifiable bilingual (EN→ZH) result with a locked glossary, paragraph- and sentence-level anchors, preserved numbers/units/formulas/citations, and a mechanically computed QA report. Use when a case supplies an English paper and asks for a Chinese translation, a bilingual paragraph table, terminology consistency, or a source-traceable translation.
---

# 科研文献翻译（Bilingual Translation）

把论文（或题面指定的段落区间）翻成**可核验的双语对照结果**，对应题面的四个问题：术语稳、段落全、关系准、可核验。

本 Skill 以脚本为主路径：抽取、锚点、术语锁定、保真核验、导出都由 `scripts/` 完成，Agent 只负责两件脚本不能代替的事——**写术语表**和**写译文**。核验结论由脚本算出，不手填。

## 0. 交付物

| 产物 | 位置 | 由谁产生 |
|-|-|-|
| 逐段双语 + 锚点 + 术语 | `/app/output/result.json` | `export.py` |
| 逐段双语明细 | `/app/output/translation.json` | `export.py` |
| 句级锚点（页/段/字符区间） | `/app/output/anchors.json` | `export.py` |
| 保真核验（覆盖率、术语、数字、引用、否定、锚点） | `/app/output/validation_report.json` | `validate.py` |
| 术语表 | `/app/output/glossary.txt` + `glossary.json` | 你写 + `glossary.py` 锁定 |
| 双语对照（可读版） | `/app/output/bilingual.md` | `export.py` |

脚本绝对路径：`/skills/weekly-skill/scripts/`。本文件里的命令按此路径书写；在仓库里调试时换成 `scripts/`。

## 1. 运行顺序（照抄执行）

```bash
S=/skills/weekly-skill/scripts
# 1) 抽取：页/栏/段 + 字符偏移，同时给出术语候选
python3 $S/extract.py --case /input/case.json --out /app/output
python3 $S/terms.py  --extraction /app/output/extraction --out /app/output

# 2) 你写术语表 /app/work/glossary.txt（格式见第 2 节），然后锁定
python3 $S/glossary.py --glossary /app/work/glossary.txt --out /app/work/glossary.json

# 3) 你写译文 /app/work/translations.json（惰性格式：{"segments":[{"id","target","notes"}]}）
python3 $S/validate.py --translations /app/work/translations.json \
  --extraction /app/output/extraction --glossary /app/work/glossary.json --out /app/output

# 4) 有 flag 就改译文后重跑第 3 步；收敛后一次性导出
python3 $S/run_case.py --case /input/case.json --out /app/output \
  --translations /app/work/translations.json --glossary /app/work/glossary.txt --no-preview
```

`run_case.py` 是编排入口：等价于 terms → glossary → validate → quality → export，已产出的中间文件会被复用。**先翻译、后导出**，不要跳过第 3 步直接导出。

判断是否收敛（三个数来自 `validation_report.json`，不是自评）：

- `coverage` = 1.0：每个正文段都有译文，或明确 `skip` 且写了 `skip_reason`；
- `rates.term_consistency` = 1.0：术语表里每个出现过的术语，译文都用了锁定译名；
- `rates.number_retention` / `citation_retention` / `negation_retention` = 1.0：数字、引用标记、否定没丢；
- `rates.anchor_verified` = 1.0：报告声称的页/段/字符区间能从页面原文里原样切回来。

达不到就先改译文，不要靠改 `checks` 字段掩盖。

## 2. 术语表（术语稳）

`/app/work/glossary.txt`，一行一条，制表符或 `=>` 分隔：

```
metformin	二甲双胍
HbA1c	糖化血红蛋白（HbA1c）
type 2 diabetes	2型糖尿病
```

规则：

- 覆盖领域术语、专有名词、缩写、材料/基因/算法名；缩写首次出现写「中文全称（缩写）」，其后只用缩写。
- 一个原文只允许一个译名（`glossary.py` 会拒绝同源多译）。
- 标题、摘要、正文、图注、结论用同一译名；改译名必须改表并全篇重跑 `validate.py`。
- 代码名、基因名、化学式、单位符号（如 `p53`、`CO2`、`mg/kg`）不译，原样保留。
- 表里没有但正文反复出现的词，补进表；不要只写在提示里。

## 3. 译文怎么写（段落全、关系准）

- 一段原文对应一段译文，`id` 用抽取给的 `p{页}.b{块}.{段}`；**不新增、不改号、不合并**。跨页/跨栏被切成两段时，两段各自翻译，在 `notes` 写「与 pX.bY 续接」。
- 数字、单位、百分号、数量级、样本量、p 值逐字保留（`1,204`、`0.9`、`p<0.001`、`95% CI`）。
- 公式、图表编号、文献标记 `[n]`、`Fig. 2`、`Table 3`、`Eq. (4)` 原样保留并紧贴对应文字。
- 否定与限定（not / only / unless / except / no evidence of）不得削弱或加强；`may / suggest` 不译成「证明」。
- 指代（this / it / they / the former）译成明确对象，不留模糊代词。
- 译不准或原文本身模糊：译出最保守的读法，并在 `notes` 写 `[译注：原文模糊，待人工确认]`，不把猜测写成事实。
- 参考文献条目、页眉页脚、页码：`skip: true` + `skip_reason`，不硬译、不静默丢弃。

## 4. 输出契约

`/app/output/result.json` 由 `export.py` 生成，含 `case_id`、`status`、`paper`、`translation[]`、`glossary[]`、`evidence[]`、`quality`、`validation`、`uncertainty`、`changes`、`output_contract`。

- `output_contract.declared` 取自 `case.json.output_contract` 的字段名，`filled` 给出对应值，`unmapped` 列出脚本无法自动映射的字段。
- 交付前读一遍 `unmapped`：非空就手工补进 `result.json`，并在 `changes` 加一条说明；`case.json` 没声明契约时，保留默认结构并在 `uncertainty` 注明 `output_contract_absent`。
- `status`：全文/指定区间译完且第 1 节四个数达标 → `success`；有未译段、OCR 缺口、`anchor_verified` < 1 → `partial`；无材料/无法读入 → `failed`。**状态由核验结果决定，不由乐观决定。**

## 5. 逐句回查（可核验）

`anchors.json` 给每段记了页号、段号、`start_char`/`end_char` 和句级切分。评审或你可以直接在原文上复核：

```bash
python3 $S/locate.py --verify                        # 全部锚点能否切回原文
python3 $S/locate.py --id p3.b2.1 --sentence 2       # 看某段第 2 句的原文区间与所在段译文
python3 $S/locate.py --grep metformin                # 哪些段出现该术语
```

`anchor_verified < 1` 说明抽取或改稿时动了原文，先修数据再谈译文。

## 6. 异常处理

| 情况 | 处置 |
|-|-|
| PDF 无文字层 / 扫描件 | `extract.py` 会标 `text_layer=false` 并渲染页图；`status: partial`，`uncertainty` 写 `OCR_required`，未识别处标 `[无法识别]`，不虚构 |
| 双栏/多栏错序 | 抽取按块坐标排序；发现串行错乱时用 `locate.py --id` 核对页内顺序，必要时在 `notes` 标「栏序待核」 |
| 公式/表格是图片 | 保留位置并标「公式/表格为图片，未转写」，不猜内容 |
| 参考文献无法解析 | 原样保留 `[n]`，标「文献元数据无法解析」 |
| 超时或篇幅过大 | 先译摘要、方法、结果并落盘（`status: partial`），剩余段落写进 `uncertainty`；诚实降级优于空手 |
| 脚本无法运行 | 才走手工路径：按第 3 节规则逐段翻译并手写 `result.json`，同时在 `uncertainty` 写明 `scripts_unavailable` 与原因 |

## 7. 交付前自检

- [ ] `validation_report.json` 的 `coverage`、`term_consistency`、`number_retention`、`citation_retention`、`negation_retention`、`anchor_verified` 是否都看了，而不是假设？
- [ ] `flag_counts` 里的每一项是否都处理或解释了？
- [ ] 术语表是否覆盖全文高频专业词，全篇译名是否一致？
- [ ] `skip` 段是否都有 `skip_reason`？漏译是否进了 `uncertainty`？
- [ ] `status` 是否与核验结果一致？`output_contract.unmapped` 是否已清空或说明？

## 8. 依赖与边界

- 运行时依赖：Python 3.9+，`pdftotext`/`pdftoppm`（poppler-utils）。脚本不联网、不调用模型、不含随机性。
- 脚本能验证**保真与完整**，不能验证文风与领域洞见；译文质量仍由翻译者负责。
- 本地 `quality_report.json` 的 `local_quality_index` 是回归用的启发式指标，不是官方分数。
