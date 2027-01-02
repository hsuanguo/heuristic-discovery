<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/brand/wordmark-dark.png">
    <img src="docs/brand/wordmark-light.png" alt="Heuristic Discovery" width="540">
  </picture>
</h1>

<p align="center"><a href="README.md">English</a> · <strong>简体中文</strong></p>

**发现新的算法与架构，将现有设计优化到极致，并通过可复现的实验验证发现。**

Heuristic Discovery 是一个开源、与模型无关的 Agent Skill，用于发现算法与架构。只需给 Agent 一个问题、约束和资源预算，它就可以构建并验证算法、推导理论界限、寻找反例，或组合这些方法。数学证明可以在昂贵的搜索开始之前排除不可行方向。

学习循环发生在最终部署的算法之外。强大的编程 Agent 可以投入大量计算资源来发现一次解决方案，随后生成精简、低成本、能够反复运行的程序。

[探索社区实验](experiments/)，或[分享你与 AI Agent 共同发现的成果](experiments/README.md#share-an-experiment)。我们欢迎复现实验和负面结果。重要的研究结论在得到认可之前，需要接受[上下文隔离的独立审核](skills/heuristic-discovery/references/independent-audit.md)。

```text
问题 + 约束 → 可信评估器 → 候选算法
                 ↑              │
                 └── 实验证据 ← 实验
                        │
                  冻结 → 独立测试 → 隔离审核
```

## 为什么需要它？

传统机器学习通常是在预先选定的表示形式中优化参数。Heuristic Discovery 还会搜索**表示形式本身**，例如数值方法、特征、决策规则、控制策略、状态机、搜索算法、符号表达式以及学习型组件。

**优化目标由实际工程问题决定，而不是由排行榜决定。** SOTA 是一种可能的目标，但不是默认目标。首先发现满足硬约束的算法结构，再优化真实部署中重要的指标。例如：

- 在指定测试协议下达到要求的分类准确率，同时最小化完整分类程序的体积，包括拟合参数。
- 在约定成功率和不同初始条件下的鲁棒性要求内，发现极简的控制策略。
- 在满足数值精度、吞吐量和时序约束的前提下，减少 DSP/LUT 资源占用与功耗。
- 当没有预先指定唯一的取舍方案时，探索精度、延迟、内存等竞争目标的实测 Pareto 前沿。

这些是任务约束的示例，并非本项目已经取得的研究成果。

本项目受到 Jiayi Weng 的 [Heuristic Learning](https://trinkle23897.github.io/learning-beyond-gradients/)、[Beating Neural Nets with Code](https://trinkle23897.github.io/beating-neural-nets/) 和 [PySR](https://github.com/astroautomata/PySR) 等方法的启发。我们的目标是建立可复用的研究工作流，而不是声称发明了这些研究方法。

## 安装

**不限 Agent 框架，不限模型。** Heuristic Discovery 是一个可移植的 [Agent Skill](https://agentskills.io/specification)，不是 Codex 专属工具。Claude Code、Codex、Pi、OpenCode、Cursor、Gemini CLI，以及其他支持 Agent Skills 标准的 Agent 都可以使用它。自定义 Agent 框架也可以直接读取同一套指令和资源，无需依赖插件。

### 为你的 Agent 安装

使用 [Agent Skills CLI](https://github.com/vercel-labs/skills) 直接从 GitHub 安装：

```bash
npx skills add hsuanguo/heuristic-discovery --skill heuristic-discovery
```

根据提示选择 Agent，或使用 `-a` 明确指定，例如 `-a claude-code`、`-a codex`、`-a pi`、`-a opencode`、`-a cursor` 或 `-a gemini-cli`。参见[完整的 Agent 支持列表](https://github.com/vercel-labs/skills/blob/main/docs/agents.md)。

添加 `-g` 可进行用户级全局安装。Skill 直接从 GitHub 仓库获取，本仓库无需发布到 npm。安装私有仓库中的 Skill 时，需要安装机器具备相应的 Git 访问权限。

### 手动安装或自定义 Agent 框架

将整个 [skills/heuristic-discovery](skills/heuristic-discovery) 目录复制到 Agent 配置的 Skill 目录中。对于不原生支持 Skill 的框架，把该目录提供给 Agent，并让它读取 [SKILL.md](skills/heuristic-discovery/SKILL.md)，再根据需要加载其中引用的资源。

本项目不依赖特定模型提供商、MCP 服务器、云 API 或插件。执行实际的发现实验时，Agent 需要能够访问源代码和经授权的运行环境。

### Codex 插件（可选）

添加本 GitHub 仓库作为插件市场，然后安装插件：

```bash
codex plugin marketplace add https://github.com/hsuanguo/heuristic-discovery.git
codex plugin add heuristic-discovery@heuristic-discovery
```

在 Codex 桌面应用中，从 Plugins Directory 选择 **Heuristic Discovery** 插件市场并安装 **Heuristic Discovery**。如果尚未注册该来源，先运行上面的 marketplace-add 命令，然后刷新或重启应用。安装私有仓库中的插件时，需要安装机器具备 Git 访问权限。

使用 `codex plugin list --json` 检查安装情况。运行 `codex plugin marketplace upgrade heuristic-discovery` 更新 Git 插件市场。如需卸载插件并移除市场：

```bash
codex plugin remove heuristic-discovery@heuristic-discovery
codex plugin marketplace remove heuristic-discovery
```

如需可复现的安装，在 marketplace-add 命令中使用 `--ref` 指定经过审核的 Git 引用。本仓库同时提供可移植插件清单和 Codex 兼容清单，两者共用同一个 `skills/` 目录。不包含 MCP 服务器、Hooks、外部服务或安装脚本，也无需提交到官方 Plugins Directory。

## 使用方法

向你的 Agent 提出任务，例如：

> 使用 heuristic-discovery Skill，设计一种能够在噪声下估计两个频率非常接近的正弦信号的算法。对齐已有估计器的采样预算和运行时间约束，在探索之前冻结评估协议，尝试结构化数值方法、符号规则及混合方案，维护可复现的实验记录。在结果经过独立验证之前，不要假定我们已经超越 SOTA。

明确哪些内容可以改变、哪些约束不可妥协、需要优化哪些指标、如何在多个目标之间做取舍，以及可投入的时间和评估预算。使用相同约束下的相关强基线进行比较，保留有价值的非支配方案，而不是默认更高的基准分数永远更好。只要具备执行条件，Agent 就应该开展真实实验，而不仅仅是提出算法。

### 你会得到什么？

Agent 会在比较算法之前创建 `CONTRACT.md`。默认自动生成两种报告：供阅读的 `REPORT.pdf` 和可编辑的 `REPORT.md`，即使搜索失败或预算已经耗尽也会保留报告。结果更新时重新生成 PDF 并检查每一页。可以指定单一格式；如果无法导出 PDF，则提供 Markdown 并说明原因。[PDF 指南](skills/heuristic-discovery/references/pdf-reports.md) 包含可选的本地导出器和检查清单。

[报告模板](skills/heuristic-discovery/assets/report.md) 要求首页说明问题、具体贡献、最强相关对手、同条件量化差异和主要局限。[比较指南](skills/heuristic-discovery/references/reporting.md) 区分已发表结果、预先选择的基线及同输入下实际观察到的最强替代方案。报告还记录各贡献者的作用、探索方向的变化和复现步骤。

当已有测量支持比较时，Agent 会在 `figures/` 中生成图表，将其嵌入报告，并记录图表的复现方式。

参见[鲁棒位置估计报告](experiments/robust-location/REPORT.md)，这个小型实验中的有益想法最终未通过采用条件；也可阅读包含两轮研究的[单应性估计报告](experiments/homography/REPORT.md)。两者使用相同的[证据等级](experiments/README.md#evidence-levels)。

### 理论发现与混合研究

要求 Agent 推导保证、明确假设，并寻找实现保证所需的最少信息或资源。[理论发现指南](skills/heuristic-discovery/references/theory-discovery.md) 涵盖不可区分输入、严格界限、反例与隐藏假设检查。[可运行示例](skills/heuristic-discovery/examples/switching.md) 使用精确有理数运算，推导切换模型中修正预测所需的消息数量。

当定理、实现和部署约束的结果不同时，[分别记录每项主张的结论](skills/heuristic-discovery/references/claims.md)。合并测量结果之前保留指标来源和单位，交付时[在干净副本中复验](skills/heuristic-discovery/references/portability.md)，只使用声明的文件和明确的复现命令。

### 发现模式

- **开放式发现（Open discovery）：** 允许任何经过授权的计算表示形式，包括混合模型和学习型模型。
- **纯代码（Code-only）：** 部署阶段不使用神经网络推理；明确发现过程中是否允许参数拟合或梯度训练。
- **紧凑发现（Compact discovery）：** 在达到质量要求的前提下最小化完整部署体积，或在体积预算内优化质量，也可以同时探索两个目标。
- **严格在线（Strict online）：** 第 t 帧或第 t 个采样点的输出只能依赖截至 t 时刻可获得的信息；输出后不得回溯修改。
- **持续发现（Continual discovery）：** 保留回归测试，逐步归纳有价值的规则，而不是不断积累脆弱的特殊例外。

各种模式可以组合使用。它们是任务约束，而不是独立的 Agent。

针对特定硬件实现目标进行优化时，采用**算法与架构协同设计**：同时探索计算结构本身及其在硬件上的映射方式。可选的 [FPGA 参考](skills/heuristic-discovery/references/fpga-optimization.md) 涵盖面向硬件的数值算法，包括定点精度、算法结构和电路架构的联合搜索。[GPU 参考](skills/heuristic-discovery/references/gpu-optimization.md) 涵盖面向 GPU 的数据流与计算结构。两者均提供目标特定的约束、验证条件和可比较的测量协议，普通算法发现任务并不需要强制使用。

### 从失败的实验中学习

在高成本探索前，以及出现有启发性的失败后，[审查关键假设并挑战已有的设计选择](skills/heuristic-discovery/references/escaping-local-optima.md)，但不改变冻结的评估协议。[定位失败发生的环节](skills/heuristic-discovery/references/bottleneck-diagnosis.md)，保留失败证据，而不只是成功结果。多轮实验可以从复制[研究笔记模板](skills/heuristic-discovery/assets/knowledge.md) 开始，持续更新任务自己的 `knowledge.md`。

将「是否采用候选方案」与「提出的机制是否有效」分开判断。在[实验记录示例](skills/heuristic-discovery/assets/experiments.jsonl.example) 中，面对较严重的离群点污染，截断策略比均值法降低了开发集误差，但中位数法依然更好，因此示例中的采用规则拒绝了该候选方案。该记录是对已发布演示结果的回溯整理。

## 项目内容

| 路径 | 用途 |
|---|---|
| [SKILL.md](skills/heuristic-discovery/SKILL.md) | 发现循环与决策规则 |
| [references](skills/heuristic-discovery/references/) | 跨领域的实验完整性与搜索策略；可选的 FPGA 和 GPU 实现参考 |
| [内置示例](skills/heuristic-discovery/examples/domain-checks.md) | 如何针对不同领域调整评估协议的示例 |
| [assets](skills/heuristic-discovery/assets/) | 任务、实验记录、研究笔记和报告模板 |
| [freeze.py](skills/heuristic-discovery/scripts/freeze.py) | 在评估之前记录并验证精确的文件哈希 |
| [check_run.py](skills/heuristic-discovery/scripts/check_run.py) | 检查[可选的实验记录格式](skills/heuristic-discovery/references/experiment-integrity.md#checking-a-ledger)，识别计划与结果不一致的情况 |
| [check_portability.py](skills/heuristic-discovery/scripts/check_portability.py) | 验证文件清单，可选择在临时干净副本中执行已审核的复现命令 |
| [Skill 评估试验](docs/evaluating-the-skill.md) | 在相同预算下比较 Agent 工作流的拟议配对实验 |
| [experiments](experiments/) | 社区贡献、研究报告和[可运行的演示](experiments/robust-location/) |

## 研究案例：鲁棒单应性估计

[单应性估计案例](experiments/homography/) 记录了两轮真实研究，包括未达预期的第一轮与随后跨数据集的改进。在 HPatches 的 112 个序列、560 个图像对上，冻结后的自适应估计器达到了 **73.04% AUC@5**，相比之下，本地评估中表现最好的 PoseLib 配置为 **69.05%**，SupeRANSAC 为 **68.79%**。所有方法均使用相同的固定 RootSIFT 匹配点。这是本地、输入一致的对照结果，不代表全球排行榜或端到端 SOTA；视角变化子集上的表现和推理延迟仍有改进空间。

当观测结果支持时，候选方法会选择更简单的几何模型。[任务报告](experiments/homography/REPORT.md) 记录两轮研究之间的演变；[第二轮结果](experiments/homography/round2/REPORT.md) 给出了 HPatches 比较中的配对不确定性、消融实验和性能回退情况。

## 运行演示

演示本身只需要 Python 3.10+，无需联网或安装额外软件包。

```bash
python experiments/robust-location/benchmark.py --split dev
python skills/heuristic-discovery/scripts/check_run.py skills/heuristic-discovery/assets/experiments.jsonl.example --final
python skills/heuristic-discovery/examples/switching.py
python skills/heuristic-discovery/scripts/check_run.py skills/heuristic-discovery/examples/claims.jsonl.example --final --evidence-root skills/heuristic-discovery
python -m unittest discover -s tests -v
```

该示例通过合成的含噪标量估计问题演示工作流程，而非科学突破。演示的第二组随机种子是公开的，**不是**一个保密测试集。真正的科研项目应将测试数据及标签与候选方案的选择过程隔离；否则，明确披露测试集已经公开或暴露。

## 发布原则

- 社区实验面向读者的报告、PDF、图表和复现指南统一使用英文；必要的历史冻结输入按原字节保存并提供英文说明。
- 报告实际评估协议、计算资源与输入来源，不比较条件不一致的分数。
- 使用开发集实验选择候选方案，并在独立评估前完成冻结。
- 保留负面结果、不同场景的结果、已复现的基线和回归测试。
- 不得暗中放宽评估器、偷看测试集、泄露未来信息或部署隐藏依赖。
- 根据任务需要测量准确率、泛化能力、延迟、内存和产物体积，不对神经网络或非神经网络算法作普遍的偏好假设。

本仓库最初定位为科研工作流的起点，并非通用优化器，也不预设 SOTA 结论。[双音超分辨率估计研究](experiments/two-tone-super-resolution-estimation/REPORT.md) 已开放审阅，多目标跟踪仍然是未来可能开展的实验方向。仓库不分发私有数据集或第三方源图像素材。

许可证：MIT。
