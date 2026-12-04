# scientific-paper-structured-notes

科研文献总结与结构化笔记 Skill：把论文整理成**章节对齐、字段齐备、锚点可回链、
可继续复用**的结构化笔记。

## 文件结构

| 路径 | 内容 |
| --- | --- |
| `SKILL.md` | 触发条件、章节对齐规则、卡片六项、锚点规范、输出 schema、示例、异常处理、自检 |
| `scripts/check_anchors.py` | 主路径：核对每条 outline/card 字段/note 是否都有锚点，并把锚点解析回原文（section/paragraph/page 真实存在） |
| `scripts/selftest.py` | 回归测试（合成用例，不声称官方成绩） |
| `examples/case.json` | 示例输入契约（`output_contract`） |
| `examples/sample_paper.txt` | 合成示例论文 |
| `examples/example_output/result.json` | 示例输出（标注 EXAMPLE ONLY） |

## 使用

1. 读 `/input/case.json` 与 `/input/task.md`，识别论文章节骨架；
2. 按章节写 `outline`，按六项写 `card`，抽 `notes`，每条都带锚点；
3. 写 `notes.json`，跑 `check_anchors.py --notes notes.json --material <论文> --out ...`，把 `anchor_report.json` 里 `unresolved` 逐条清零；
4. 收敛后写 `result.json`（覆盖 `output_contract` + `case_id`，`counts.anchor_verified` 取自报告）。

## 锚点格式

```json
{"section": "Results", "paragraph": 1, "page": 3, "table": "Table 1"}
```

`section` 必填；`paragraph`/`page`/`figure`/`table` 按可核验粒度补全。`check_anchors.py` 会把 `section`+`paragraph`+`page` 解析回原文，锚点指向不存在的章节或越界的段落会记为 `unresolved`。

## 适用与限制

- 适用：章节总结、论文卡片、知识点条目、多篇论文并排比较。
- 限制：不编造未报告数据；找不到锚点标 `null` 并写入 `uncertainty`；扫描件需先 OCR。

## 示例

`examples/example_output/result.json` 是**合成示例**，仅示意输出格式，不是正式案例结果。
