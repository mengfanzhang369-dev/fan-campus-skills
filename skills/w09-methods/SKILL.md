---
name: methods-and-experiments-writing
description: Write the methods and experiments section of a paper from scattered experiment records (configs, logs, code notes). Use when a case asks to turn experiment materials into an ordered, reproducible methods/experiments chapter covering steps, settings, parameters, datasets, baselines and limitations, with every number traceable to its source and every gap flagged for author confirmation.
---

# 方法与实验章节写作（Methods & Experiments Writing）

目标：把零散实验记录（配置、日志、代码说明）整理成**写得全、写得准、做得着、说得住**的方法与实验章节，让读者能按章节复做实验，且每个数值都能回到来源。

## 工作方式（先读）

**直接产出 + 脚本必跑核验。** 三步：

1. 读材料，整理成结构化结果 → `/app/output/methods.json`
2. 写出汇总结果 → `/app/output/result.json`
3. **写完必跑** `/skills/weekly-skill/scripts/check_completeness.py --result /app/output/result.json --out /app/output`：核验六要素齐全、每个参数/数据集/步骤都有 `source`；**缺什么回补什么，补完再查一遍**，直到报告无缺口或缺口已显式列入 `uncertainty`。

脚本跑不起来才按下面各节规则手工核对，不影响主产出。

## 一、读输入，定边界

- 读 `/input/case.json` 和 `/input/task.md`；材料是 `/input` 下的配置、日志、代码说明、数据说明（`.yaml/.json/.txt/.md` 等）。
- 先确认：写**方法**还是**实验**（或两者）？哪些材料是事实来源（配置文件、日志、代码）？
- 每个数值、版本、划分、种子都要记下**来源**（文件名 + 位置/行号）；材料里没有的**不补造**，标为缺口。

## 二、六要素全覆盖（写得全）

方法与实验章节至少覆盖六类要素，缺一不可：

1. **步骤**：有序、可执行的步骤序列；
2. **实验设置**：硬件、软件、运行环境、随机种子、重复次数；
3. **参数**：名称、取值、单位、作用对象、来源；
4. **数据集与划分**：名称、版本、规模、预处理、划分比例与随机方式、各子集用途；
5. **对照实验**：基线对象与版本、是否同预算、评价指标与统计方式；
6. **复现与限制**：代码版本、环境、命令、数据获取方式；限制落到具体失效场景。

材料里没有的要素，**显式标缺口**，不要用空话填。

## 三、写步骤（做得着）

- 把零散记录整理成**有序、可执行**的步骤序列；写清每步的输入、操作、输出与判断条件。
- 不把多步操作压成一句；关键步骤不省略。
- 训练、验证、测试流程**分开写**，避免条件串台。

## 四、参数与来源（写得准、可核验）

- 每个参数一条记录：`name`、`value`、`unit`、`applies_to`（作用对象）、`source`（配置/日志/代码 + 位置）、`verified`（是否与正文一致）。
- **正文数值与参数表必须一致**；不一致就改正文或标 `verified: false` 并追问。
- 只写材料里真实出现的数值，不为段落顺畅补数。

## 五、数据集与划分（写得准）

- 写清名称、版本、规模、预处理、划分比例与随机方式、各子集用途；版本含混会导致复现失败，必须写死。
- 划分比例、随机种子来自材料，没有就标缺口。

## 六、对照实验（做得着）

- 写清基线对象与版本、对照条件是否**同预算**、评价指标与统计方式；让"与基线比较"成为可比结论，而不是一句断言。
- 同预算、同指标、同随机种子下的比较才叫可比；材料没说明就追问。

## 七、复现与限制（说得住）

- 复现清单：代码版本、环境、命令、数据获取方式，逐项给全。
- 限制条件落到**具体失效场景**（如"仅在小规模数据集上验证，未在大规模分布式上测试"），不用套话。
- 缺口与不确定处显式标出并交作者确认。

## 八、输出格式（扁平，照这个写）

写 `/app/output/methods.json`：

```json
{
  "case_id": "<case.json 的 case_id>",
  "status": "success",
  "section": "methods_and_experiments",
  "manuscript": "<生成的章节正文（Markdown）>",
  "steps": [
    {"id": "st1", "step": "加载 CIFAR-10 训练集并做随机水平翻转增强",
     "input": "原始图像与标签", "output": "增强后的 batch",
     "condition": "仅训练集增强", "source": "config.yaml L8"}
  ],
  "settings": {
    "hardware": "single NVIDIA A100 40GB",
    "software": "PyTorch 2.1, CUDA 12.1",
    "random_seed": 42,
    "repeats": 3,
    "source": "config.yaml L2-L5"
  },
  "parameters": [
    {"name": "learning_rate", "value": "1e-4", "unit": "",
     "applies_to": "Adam optimizer", "source": "config.yaml L12", "verified": true}
  ],
  "datasets": [
    {"name": "CIFAR-10", "version": "v1", "size": 60000,
     "preprocessing": "per-channel normalization", "split": "45000/5000/10000",
     "split_method": "random, seed 42", "purpose": "train/val/test", "source": "data.md L3"}
  ],
  "baselines": [
    {"name": "ResNet-18", "version": "torchvision 0.15", "budget_matched": true,
     "metric": "top-1 accuracy, mean±std over 3 runs", "stat_method": "mean ± std"}
  ],
  "reproducibility": {
    "code_version": "git commit abc1234",
    "environment": "requirements.txt",
    "commands": ["python train.py --config config.yaml"],
    "data_access": "CIFAR-10 official download"
  },
  "limitations": [
    {"scope": "仅单卡训练", "failure_scenario": "未验证分布式与大规模数据",
     "status": "author_confirm"}
  ]
}
```

字段说明：

| 字段 | 含义 |
| --- | --- |
| `case_id` / `status` | 案例编号；`success`/`partial`/`failed` |
| `section` | 写的是方法 / 实验 / 两者 |
| `manuscript` | 生成的章节正文（可编辑 Markdown） |
| `steps[]` | 步骤：输入/操作/输出/判断条件/来源 |
| `settings` | 硬件/软件/种子/重复次数/来源 |
| `parameters[]` | 名称/取值/单位/作用对象/来源/是否与正文一致 |
| `datasets[]` | 名称/版本/规模/预处理/划分/用途/来源 |
| `baselines[]` | 基线/版本/是否同预算/指标/统计方式 |
| `reproducibility` | 代码版本/环境/命令/数据获取 |
| `limitations[]` | 具体失效场景 + 状态（author_confirm / material_missing） |

**每个 `parameters[]`、`datasets[]`、`steps[]` 都要有 `source`**；没有来源的数值标 `source: "MISSING"` 并写进 `uncertainty`。

## 九、result.json（照这个写）

写 `/app/output/result.json`：

```json
{
  "case_id": "<case.json 的 case_id>",
  "status": "success | partial | failed",
  "section": "methods_and_experiments",
  "manuscript": "<同 methods.json>",
  "steps": [ "..." ], "settings": { "...": "..." }, "parameters": [ "..." ],
  "datasets": [ "..." ], "baselines": [ "..." ],
  "reproducibility": { "...": "..." }, "limitations": [ "..." ],
  "counts": {"steps": 3, "parameters": 5, "datasets": 1, "baselines": 1, "gaps": 2},
  "uncertainty": ["<缺口/冲突/需作者确认项，逐条列>"],
  "change_log": ["<做了什么：整理步骤、建参数表、对齐来源、标缺口>"],
  "output_contract": {"<case 声明的字段名>": "<值>", "...": "..."}
}
```

- `status`：六要素齐全、参数与来源一致 → `success`；有缺口 → `partial`；无材料 → `failed`。
- `output_contract` 覆盖 `case.json.output_contract` 声明的**每个**字段；没有就写 `null` 并注明。
- 不新增材料外事实；缺口写 `uncertainty`，不猜。

## 十、完整示例（合成材料，仅示意）

合成实验记录 `records.txt`（仅示意）：

> config.yaml: learning_rate=1e-4, batch_size=32, epochs=50, seed=42, optimizer=Adam; hardware=A100 40GB; PyTorch 2.1 / CUDA 12.1. Dataset: CIFAR-10 v1, 50000 train / 10000 test, split 45000/5000/10000 (random, seed 42). Baseline: ResNet-18 (torchvision 0.15), same budget. Metric: top-1 accuracy, mean±std over 3 runs. Command: python train.py --config config.yaml.

对应 `methods.json`（节选）：

```json
{
  "case_id": "demo-methods-001",
  "status": "success",
  "section": "methods_and_experiments",
  "manuscript": "## Methods\nWe trained ... learning rate 1e-4 ... CIFAR-10 ... 45000/5000/10000 ...\n\n## Experiments\n... compared with ResNet-18 ... top-1 accuracy over 3 runs ...",
  "steps": [
    {"id": "st1", "step": "Load CIFAR-10 and apply random horizontal flip",
     "input": "raw images", "output": "augmented batch",
     "condition": "train set only", "source": "config.yaml L8"},
    {"id": "st2", "step": "Train with Adam at lr=1e-4, batch_size=32, 50 epochs",
     "input": "augmented train batch", "output": "checkpoint",
     "condition": "seed 42", "source": "config.yaml L12"}
  ],
  "parameters": [
    {"name": "learning_rate", "value": "1e-4", "unit": "", "applies_to": "Adam",
     "source": "config.yaml L12", "verified": true},
    {"name": "batch_size", "value": "32", "unit": "", "applies_to": "data loader",
     "source": "config.yaml L13", "verified": true},
    {"name": "epochs", "value": "50", "unit": "", "applies_to": "training",
     "source": "config.yaml L14", "verified": true}
  ],
  "datasets": [
    {"name": "CIFAR-10", "version": "v1", "size": 60000,
     "preprocessing": "per-channel normalization", "split": "45000/5000/10000",
     "split_method": "random, seed 42", "purpose": "train/val/test", "source": "data.md L3"}
  ],
  "baselines": [
    {"name": "ResNet-18", "version": "torchvision 0.15", "budget_matched": true,
     "metric": "top-1 accuracy, mean±std over 3 runs", "stat_method": "mean ± std"}
  ],
  "reproducibility": {
    "code_version": "git commit abc1234", "environment": "requirements.txt",
    "commands": ["python train.py --config config.yaml"],
    "data_access": "CIFAR-10 official download"
  },
  "limitations": [
    {"scope": "single-GPU training", "failure_scenario": "not validated at scale",
     "status": "author_confirm"}
  ]
}
```

注意：`1e-4`、`32`、`50`、`45000/5000/10000`、`42` 全部来自记录；正文与参数表一致；没有补造材料外的数值。

## 十一、质量自检（写完逐条过）

- 六要素（步骤/设置/参数/数据集/对照/复现与限制）是否都写了？缺的要素是否标缺口？
- 每个参数、数据集、步骤是否有 `source`？正文数值是否与参数表一致？
- 训练/验证/测试是否分开写，有没有条件串台？
- 基线是否同预算、同指标、同种子？可比性是否成立？
- 复现清单是否给全（代码版本/环境/命令/数据获取）？
- 限制是否落到具体失效场景，而不是套话？
- `status` 是否诚实？`result.json` 是否覆盖 `output_contract` + `case_id`？

## 十二、异常与兜底

- 材料缺失（无配置/无日志/无代码）→ `status: partial`，`uncertainty` 逐条列缺口。
- 参数无来源 → `source: "MISSING"`，`verified: false`，写进 `uncertainty`。
- 配置冲突 / 数据集版本不明 → 标 `author_confirm`，不擅自取一方。
- 权限不足/文件读不到 → 记录到 `uncertainty`，可写的部分先落盘。
- 时间紧 → 先写 `steps` + `parameters` + `datasets` 落盘，再补其余要素；诚实的 `partial` 好过空手。

## 十三、核验脚本（写完必跑）

```bash
python3 /skills/weekly-skill/scripts/check_completeness.py --result /app/output/result.json --out /app/output
```

脚本做**六要素与来源完整性核对**：`missing_elements`（缺哪个要素）、`parameters_without_source`、`datasets_without_source`、`steps_without_source`，输出 `completeness_report.json`。报告里的每个缺口要么回补，要么显式写进 `result.json` 的 `uncertainty` 并保留 `status: partial`。章节正文仍需你按上面规则写，脚本失败才手工核对。
