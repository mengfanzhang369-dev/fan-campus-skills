# Bohrium Campus Challenge · ZZU Station — Agent Skills

10 个可被 Agent 调用的科研读写 Skill，参加「玻尔高校挑战赛 · 郑州大学分站赛」（Bohrium Campus Challenge · ZZU station）。

每个 Skill 遵循 Anthropic Agent Skill 规范：`SKILL.md` 以 `name` / `description` YAML frontmatter 开头，正文给出可执行的工作流、规则、结构化输出约定、自检清单与异常处理。

## 阅读类（文献理解与知识结构化）

| 目录 | 题号 | 主题 | 说明 |
|-|-|-|-|
| `skills/r01-parse` | 阅读01 | 文献文档解析 | 逐字提取、多栏阅读顺序、表格与章节结构、公式保真、扫描版 OCR |
| `skills/r03-translate` | 阅读03 | 文献翻译 | 术语一致性、长文分段、双语对照、译文核验 |
| `skills/r10-notes` | 阅读10 | 文献总结与结构化笔记 | 章节对齐、字段化、知识点提取、来源回链 |
| `skills/r14-nanopub` | 阅读14 | Nanopublication | 断言拆解、证据绑定、来源元数据、结构化导出 |
| `skills/r15-kg` | 阅读15 | 文献知识图谱构建 | 实体识别与对齐、关系抽取、来源绑定、图谱查询 |

## 写作类（学术写作与格式）

| 目录 | 题号 | 主题 | 说明 |
|-|-|-|-|
| `skills/w02-polish` | 写作02 | 学术语言润色 | 语法句法、术语一致、学术语域、语义保持、修改记录 |
| `skills/w04-citations` | 写作04 | 参考文献与引用管理 | 引用定位、编号更新、去重归并、格式转换、来源核验 |
| `skills/w08-intro` | 写作08 | 引言与相关工作写作 | 研究背景、相关工作分组、研究空白、贡献表述 |
| `skills/w09-methods` | 写作09 | 方法与实验章节写作 | 方法步骤、参数来源、数据集划分、可复现与限制 |
| `skills/w13-latex` | 写作13 | LaTeX 写作与编译 | 源码结构、公式表格、交叉引用、模板适配、可重复构建 |

## 统一骨架

每个 SKILL.md 均按以下结构组织：

1. **读输入定边界** — 读取 `case.json` 的 `output_contract` 与 `task.md`，以实际材料为准；
2. **核心方法** — 对应题面「重点关注问题」与「突破方向」的可执行规则；
3. **结构化输出 `result.json`** — 覆盖 `output_contract` 全部字段 + `case_id` + `status` / `sources` / `uncertainties` / `change_log`；
4. **自检清单** — 逐项核对是否覆盖题面要求；
5. **最小调用示例** — 说明接口与完整使用流程（示例明确标注，不冒充正式答案）。

## 使用

安装 Playground CLI 后，提交单个 Skill：

```bash
export PLAYGROUND_TOKEN=asp_xxx
playground submit \
  --challenge-id <challenge-id> \
  --outputs <outputs-dir> \
  --skill skills/<skill-dir> \
  --trace <trace.jsonl> \
  --model <model> --harness <harness>
```

评测方将把 Skill 安装到 `/skills/weekly-skill`，用官方 DeepSeek Harness 在 3 个固定科研案例上运行，并与基础 Agent 对照。
