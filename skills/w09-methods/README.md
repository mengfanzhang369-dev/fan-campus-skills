# methods-and-experiments-writing

方法与实验章节写作 Skill：把零散实验记录（配置、日志、代码说明）整理成**写得全、
写得准、做得着、说得住**的方法与实验章节，每个数值可追溯到来源。

## 文件结构

| 路径 | 内容 |
| --- | --- |
| `SKILL.md` | 触发条件、六要素规则、输出 schema、示例、异常处理、自检 |
| `scripts/check_completeness.py` | 可选：核对六要素与参数/数据集/步骤来源是否齐全 |
| `scripts/selftest.py` | 回归测试（合成用例，不声称官方成绩） |
| `examples/case.json` | 示例输入契约（`output_contract`） |
| `examples/records.txt` | 合成实验记录 |
| `examples/example_output/result.json` | 示例输出（标注 EXAMPLE ONLY） |

## 使用

1. 读 `/input/case.json` 与 `/input/task.md`，确认写方法还是实验、材料来源；
2. 按六要素（步骤/设置/参数/数据集/对照/复现与限制）整理，每个数值带 `source`；
3. 写 `methods.json`（`manuscript` + 六要素数组）；
4. 写 `result.json`（覆盖 `output_contract` + `case_id`）；
5. 可选：`python3 scripts/check_completeness.py --result result.json --out ...`。

## 适用与限制

- 适用：从配置/日志/代码说明生成方法与实验章节；参数表、数据集划分、基线对照、复现清单。
- 限制：不补造材料外的数值；缺口与冲突显式标出交作者确认；不替代实验本身。

## 示例

`examples/example_output/result.json` 是**合成示例**，仅示意输出格式，不是正式案例结果。
