# academic-language-polishing

学术语言润色 Skill：把论文/摘要/基金申请/审稿回复润色成**正确、地道、不失真**的文本，
交付「润色后完整文本 + 逐句修改说明」。

## 文件结构

| 路径 | 内容 |
| --- | --- |
| `SKILL.md` | 触发条件、工作步骤、最小编辑规则、输出 schema、示例、异常处理、自检 |
| `scripts/check_preservation.py` | 可选：核对数字/引用/图表指向/限定词/否定是否在改文中保留 |
| `scripts/selftest.py` | 回归测试（合成用例，不声称官方成绩） |
| `examples/case.json` | 示例输入契约（`output_contract`） |
| `examples/sample.txt` | 合成示例原文 |
| `examples/example_output/result.json` | 示例输出（标注 EXAMPLE ONLY） |

## 使用

1. 读 `/input/case.json` 与 `/input/task.md`，确认文体、语言方向、处理区间；
2. 列出必须原样保留的项（数字、单位、`[n]`、Fig./Table、may/might/suggest、not/only/unless）；
3. 逐段润色，写 `polished.json`（`polished_text` + `edits` + `terms` + `checks`）；
4. 写 `result.json`（覆盖 `output_contract` + `case_id`）；
5. 可选：`python3 scripts/check_preservation.py --original ... --revised ... --out ...`。

## 适用与限制

- 适用：期刊论文、学位论文、基金申请书、审稿回复、英文摘要的语法/术语/语域/中英表达润色。
- 限制：不做内容层面的学术判断；不改变作者结论强度；不替代同行评审。
- 公式、图表、引用编号只保留不改写；扫描件需先 OCR，无法识别处明确标注。

## 示例

`examples/example_output/result.json` 是**合成示例**，仅示意输出格式，不是正式案例结果。
