# introduction-and-related-work-writing

引言与相关工作写作 Skill：写出「立得住、分得清、说得实、对得上」的引言，
每条引用可回到来源、每条贡献可回到正文证据。

## 文件结构

| 路径 | 内容 |
| --- | --- |
| `SKILL.md` | 触发条件、四段式规则、引用绑定、贡献证据、输出 schema、示例、异常处理、自检 |
| `scripts/check_intro.py` | 可选：核对四要素、引用绑定、贡献证据、引用元数据 |
| `scripts/selftest.py` | 回归测试（合成用例，不声称官方成绩） |
| `examples/case.json` | 示例输入契约（`output_contract`） |
| `examples/materials.txt` | 合成事实底稿与相关工作 |
| `examples/example_output/result.json` | 示例输出（标注 EXAMPLE ONLY） |

## 使用

1. 读 `/input/case.json` 与 `/input/task.md`，确认新写/改写、引用制式、篇幅；
2. 写 `background`（论断带引用/判断标记）、`related_work`（分组比较）、
   `gap`（由引用缺口推导）、`contributions`（带正文证据）、`references`；
3. 写 `intro.json`，再写 `result.json`（覆盖 `output_contract` + `case_id`）；
4. 可选：`python3 scripts/check_intro.py --intro intro.json --out ...`。

## 适用与限制

- 适用：引言/相关工作起草与改写；引用与论断绑定；空白推导；贡献与图表对齐。
- 限制：不编造引用元数据；引用查不到标 `verified: false`；空白缺依据标 `author_judgment`。

## 示例

`examples/example_output/result.json` 是**合成示例**，仅示意输出格式，不是正式案例结果。
