# literature-knowledge-graph

文献知识图谱构建 Skill：从两篇论文抽取实体与关系，绑定 `source_id` + `paragraph_id` +
`quote` 证据，记录跨篇合并与不得合并的冲突，并回答至少 3 个查询。

## 文件结构

| 路径 | 内容 |
| --- | --- |
| `SKILL.md` | 触发条件、输入契约、实体/关系/对齐/绑定/查询规则、输出 schema、示例、异常处理 |
| `scripts/check_graph.py` | 可选：核对证据字段、关系端点、查询覆盖 |
| `scripts/selftest.py` | 回归测试（合成用例，不声称官方成绩） |
| `examples/case.json` | 示例输入契约（`output_contract`） |
| `examples/primary-material.txt` / `secondary-material.txt` | 合成两篇论文 |
| `examples/example_output/result.json` | 示例输出（标注 EXAMPLE ONLY） |

## 关键契约

- 位置用 `paragraph_id`（JATS 段落 ID），**不是 PDF 页码**；
- 每个节点/边用独立 `source_id`（primary/secondary）+ `paragraph_id` + `quote`；
- 跨篇同名候选要记录 `merges`（合并依据）与 `conflicts`（不得合并原因）；
- 不把两篇的条件、样本、数值合成一个结论。

## 使用

1. 读 `/input/corpus-manifest.json`、`material.json`、`primary-material.json`、`secondary-material.json`；
2. 抽 `entities`、`relations`（都带四个证据字段），记录 `merges`/`conflicts`，写 ≥3 个 `queries`；
3. 写 `graph.json`，再写 `result.json`（覆盖 `output_contract` + `case_id`）；
4. 可选：`python3 scripts/check_graph.py --graph graph.json --out ...`。

## 示例

`examples/example_output/result.json` 是**合成示例**，仅示意输出格式，不是正式案例结果。
