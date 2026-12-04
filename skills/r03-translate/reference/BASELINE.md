# 基线与 Skill 对照协议（可复现）

题面按「同一案例、同一模型、同一工具权限，加载 Skill 前后对照」计分。本文件给出可执行的对照办法与指标口径；其中没有任何预先填好的基线数字——基线必须由**真实运行**产生。

## 1. 控制变量

| 项 | 要求 |
|-|-|
| 案例输入 | 两个条件读同一份 `/input/case.json` 与同一篇论文 |
| 模型与参数 | 同模型、同 temperature、同最大输出长度 |
| Harness | 同版本 DeepSeek Harness，同工具白名单 |
| 预算 | 同请求数上限、同 wall-clock 上限（建议 64 requests / 900 s） |
| 任务提示 | 除「是否加载本 Skill」外，其余提示词逐字相同 |
| 重复次数 | 每个条件跑 3 次，记录每次而非只记最好一次 |

## 2. 运行

```bash
# 条件 A：基础 Agent（不加载 Skill），产出到 /app/work/base
# 条件 B：加载 Skill，产出到 /app/work/skill
# 两个条件都跑完校验与锚点复核：
python3 scripts/validate.py --translations /app/work/<cond>/translations.json \
  --extraction /app/output/extraction --glossary /app/work/glossary.json --out /app/work/<cond>
python3 scripts/locate.py --output /app/work/<cond> --extraction /app/output/extraction --verify

# 汇总差值
python3 scripts/compare.py --base /app/work/base/validation_report.json \
  --skill /app/work/skill/validation_report.json --out /app/work/comparison.json
```

## 3. 指标口径

| 指标 | 定义 | 来源 |
|-|-|-|
| `coverage` | 已有译文的正文件段数 /（总段数 − 带理由的 skip 段数） | `validate.py` |
| `term_consistency` | 命中锁定译名的术语出现次数 / 术语在原文出现的总次数 | `validate.py` |
| `number_retention` | 译文中保留的数字个数 / 原文数字个数 | `validate.py` |
| `citation_retention` | 保留的引用与图表编号数 / 原文总数 | `validate.py` |
| `negation_retention` | 否定句在译文中仍带否定标记的比例 | `validate.py` |
| `anchor_verified` | 能从页面原文原样切回的段数 / 有偏移的段数 | `validate.py` + `locate.py` |
| `local_quality_index` | 上述比率的加权和，仅用于回归比较 | `quality.py` |

`compare.py` 只做减法（skill − base），不补值、不平滑；某个条件缺该项就记 `null`，不当作 0。

## 4. 报告规则

- 只登记真实运行得到的数字；运行失败的记为 `failed` 并写原因，不折算成 0 分或满分。
- 样例论文（`examples/sample_paper.txt`）上的数字是回归观测，**不是**赛事成绩，报告中须注明来源。
- 单模型、3 个案例的对照只能说明「在该设置下」的差值，不外推到其他模型或学科。
- 官方对照由平台生成；本协议用于自证增益方向，替代不了平台评分。
