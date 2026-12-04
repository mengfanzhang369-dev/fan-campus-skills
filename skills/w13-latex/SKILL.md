---
name: latex-build-doctor
description: Compile, diagnose and repair a LaTeX manuscript and deliver an editable, reproducible result. Use this skill when a case supplies a LaTeX project and asks for LaTeX writing, template adaptation, fixing math/tables/citations/cross-references, or diagnosing compilation errors to a specific file, line and root cause.
---

# LaTeX 写作与编译 Skill

目标：让源码「编译得通、改得对、交得可用、复现得了」，交付**可继续编辑的 `.tex` 源码**，而不是 PDF、截图或无法编译的片段。

## 工作方式（先读这一节）

**自动路径优先，手工路径兜底**——保证任何情况下都有产出：

1. **自动路径（优先）**：`/skills/weekly-skill/scripts/run_case.py` 一键完成“检查 → 编译 → 校验 → 导出”；编译错误由 `compile.py` 确定性定位到**文件、行号、根因类别**。脚本内部使用自身绝对路径，与当前工作目录无关。
2. **手工路径（兜底）**：脚本不存在、无法执行或中途报错时**不要停下**，按下面各节规则手工完成。

**先读这些参考文件，各管一段**（都在 `/skills/weekly-skill/reference/`，遇到对应环节就查）：

- 定位/修复编译错误 → `ERROR_CATEGORIES.md`（14 类错误根因表 + 修复策略 + 修复循环纪律）
- 模板与宏包检查 → `TEMPLATES.md`
- `result.json` 字段定义 → `SCHEMA.md`
- 复现记录 → `REPRODUCIBILITY.md`
- 诚实/可编辑/可核验规则 → `QA_RULES.md`

无论走哪条路径，最终都必须产出 `/app/output/result.json`：覆盖 `case.json` 的 `output_contract` 全部字段，并带上 `case_id`、`status`、`sources`、`uncertainty`、`change_log`。

## 一、读输入，定边界

1. 读 `/input/case.json`（稿件内容或工程路径、目标模板、`compiler`、`output_contract` 字段）和 `/input/task.md`。
2. 明确：是**新写**还是**迁入模板**？目标模板类型（期刊/会议/学位论文）与 TeX 发行版？
3. 实际输入文件和原论文是事实依据；不依据错误的领域标签补造数据。

## 二、编译得通

1. 找到主文件（含 `\documentclass` 的 `.tex`），识别 `\input`/`\include`、`.bib`、`.cls`/`.sty`、图片依赖。
2. 选引擎：有中文字符用 `xelatex`，否则 `pdflatex`；`case.json` 指定了 `compiler` 则以它为准。
3. 按轮次编译：`引擎 → bibtex/biber（若有文献库）→ 引擎再两遍`，让交叉引用和参考文献收敛。
4. 用 `-interaction=nonstopmode -file-line-error` 收集**全部**错误，而不是停在第一条。
5. 把每个错误定位到**文件、行号、根因类别**：未定义命令（`Undefined control sequence`）、缺文件、花括号不平衡、数学模式缺失、环境名写错、宏包选项冲突、`\cite` 键不在 `.bib`、`\ref` 找不到 `\label` 等。修复后重新编译验证。

## 三、改得对

1. **公式**：多行对齐、编号与 `\eqref`、上下标分组、单位正体/变量斜体、定理证明环境；符号含义与正文一致。
2. **表格**：三线表、列宽与对齐、合并单元格、宽表跨页；溢出就调整列宽/换行，**不靠 `\resizebox` 缩小掩盖**。
3. **引用**：`\cite/\ref` 的键与 `.bib` 条目、`\label` 一一对应；重编序号后交叉引用同步；重复 `\label` 要改。
4. **模板**：`\documentclass`、`\begin{document}`、`\end{document}`、`\title`、`\author`、摘要、参考文献样式等必填项逐项覆盖。
5. **修复纪律**：每次只改一处根因，改完立即重新编译验证；不要一次改多处导致新错误无法定位。`\label`/`\cite` 键除非它本身就是错误，否则不动。
6. 不为了消掉报错而删除内容；用正确写法替换。缺宏包/缺字体时如实报告，不伪造文件。

## 四、交得可用

1. 交付**可编辑、可维护的 `.tex` 源码**（含子文件/`.bib`/必要的 `.cls`/`.sty`），写入 `/app/output`。
2. 同时给出编译成功的 `paper.pdf` 和 `preview-*.png`（`pdftoppm` 渲染）作为复核，而不是拿截图当结果。
3. 修复差异用 unified diff 写入 `changes.txt`，让评审能看出改了什么。

## 五、复现得了

在 `/app/output/build_info.json`（或 `reproduce.txt`）记录：引擎、编译命令、轮次、`\documentclass`、宏包列表、项目文件清单与 SHA-256。他人按记录应能复现同一份 PDF。

## 六、结构化输出 result.json

写入 `/app/output/result.json`，字段如下（示例值仅为示意）：

```json
{
  "case_id": "<case.json 的 case_id>",
  "status": "success | partial | failed",
  "main_tex": "main.tex",
  "compiled_pdf": "paper.pdf",
  "previews": ["preview-1.png"],
  "build": {"engine": "pdflatex", "commands": ["pdflatex main.tex", "bibtex", "..."], "rounds": 3, "pages": 8},
  "errors": [{"file": "main.tex", "line": 42, "category": "undefined_command", "message": "..."}],
  "warnings": ["..."],
  "changes": ["<unified diff 行>"],
  "sources": {"citations": ["..."], "references": ["..."], "labels": ["..."], "bibliography": ["refs.bib"]},
  "uncertainty": ["<未解决的错误/缺失依赖/需人工确认项>"],
  "artifacts": {"tex": "main.tex", "pdf": "paper.pdf", "changes": "changes.txt", "build_info": "build_info.json"},
  "output_contract": {"<原字段名>": "<值>", "...": "..."}
}
```

要点：

- `status`：编译通过且无未定义引用/文献、结构完整 → `success`；有产物但仍有错误 → `partial`；无 PDF/无主文件 → `failed`。
- `errors` 每条给 file/line/category/message；`uncertainty` 列出剩余错误、缺失宏包/字体、需人工确认项。
- `output_contract` 必须覆盖 `case.json.output_contract` 声明的**每个**字段（找不到对应就写 null 或显式说明）。
- 不新增材料外事实；不确定的字段留空并写进 `uncertainty`。

## 七、自检清单

- 源码能否按预期轮次编译通过？错误是否定位到文件/行号/根因？
- 公式/表格/交叉引用/参考文献是否正确？
- 交付的是否为可维护源码（而非截图）？
- 他人能否按记录复现同一份 PDF？
- result.json 是否覆盖 output_contract 全部字段 + case_id？

## 八、自动路径命令（可选）

```bash
# 一键：检查 → 编译 → 校验 → 导出
python3 /skills/weekly-skill/scripts/run_case.py --case /input/case.json --out /app/output

# 分步
python3 /skills/weekly-skill/scripts/inspect.py --case /input/case.json --out /app/output
python3 /skills/weekly-skill/scripts/compile.py --main /path/to/main.tex --out /app/output
python3 /skills/weekly-skill/scripts/validate.py --inspect /app/output/inspect.json --compile /app/output/compile_report.json --out /app/output
python3 /skills/weekly-skill/scripts/export.py --case /input/case.json --main /path/to/main.tex --out /app/output
```

修复稿写好后，用 `--fixed /app/work/main_fixed.tex` 重新编译验证：

```bash
python3 /skills/weekly-skill/scripts/run_case.py --case /input/case.json --out /app/output --fixed /app/work/main_fixed.tex
```

## 九、最小调用示例（示例，非正式答案）

输入：一份报错的 `.tex`（如 `\foo` 未定义、`\cite{missing}`、`\ref{eq:missing}`）。
输出：修复后的 `main.tex` + `paper.pdf` + `preview-*.png` + `changes.txt` + `build_info.json` + `result.json`（错误定位到文件/行号/根因）。
