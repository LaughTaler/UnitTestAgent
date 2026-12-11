# 从需求和源码生成 GoogleTest 用例

本地 Python CLI 依次调用分析、预言、生成和审查四个角色。输入是需求文件、C/C++ 项目源码目录和可选的目标函数。输出是当前模块的一份测试文件。CLI 显示依据不足、缺少依赖控制及审查未通过的事项。编译、链接、运行、覆盖率和变异评价在后续阶段接入。

## 在 Windows 上运行

需要 Python 3.12 或更高版本和一个 DeepSeek API Key。CLI 只用 Python 标准库。在 Demo 目录下运行以下命令。

```powershell
Set-Location 'D:\graduate\Code\testgen-demo'
```

打开 `config/api_keys.local.env` 填入 `DEEPSEEK_API_KEY`。全新副本中如果缺少这个文件，从同目录的 `api_keys.local.env.example` 复制一份即可。某个角色有专用 Key 时，填写对应的变量。CLI 优先选择角色 Key，然后用共用 Key。真实密钥文件已配置为被 Git 忽略。也可用已有环境变量，或通过 `--keys` 指向其他本地密钥文件。

```powershell
python -m testgen generate --help
```

下面以 NASA cFS Limit Checker 为例。把 `nasa/LC` 克隆到 Demo 目录之外，直接使用该仓库里的需求 CSV 和源码。第一轮记录提交号，之后比较提示词时使用同一个提交。

```powershell
New-Item -ItemType Directory -Force 'D:\graduate\datasets\NASA' | Out-Null
git clone --branch main https://github.com/nasa/LC.git 'D:\graduate\datasets\NASA\LC'
git -C 'D:\graduate\datasets\NASA\LC' rev-parse HEAD
```

在 Demo 根目录执行以下命令。`--out` 可为每次实验选择不同目录，便于对照结果。

```powershell
python -m testgen generate `
  --requirements 'D:\graduate\datasets\NASA\LC\docs\lc_FunctionalRequirements.csv' `
  --source 'D:\graduate\datasets\NASA\LC' `
  --target LC_SignedCompare `
  --requirement-id LC2003.1 `
  --out 'D:\graduate\Code\testgen-demo\generated\lc-baseline' `
  --trace
```

- `--target` 可以是函数名或模块源文件的相对路径。省略时，分析角色会从筛选后的源码中选择一个目标，输出文件名反映实际选择。第一次实验建议显式指定。
- `--requirement-id` 可重复传入。需求文件支持 UTF-8 CSV、Markdown、TXT。大文档可以按编号缩小范围。
- 如果关键的定义没有出现在自动选取的片段中，用 `--context` 追加相对于项目根目录的头文件、源码或构建文件路径。源码定位使用文件名、函数名和直接包含关系。复杂宏、生成头文件和跨模块调用可能需要手动补充上下文。常见的上游单元测试目录会从输入中排除。
- `--trace` 逐阶段写入 `trace/run-*/attempt-*/`，并保留任务返回后的 `*_plan.json` 汇总。终端会打印本次阶段记录的路径。
- CLI 返回 `0` 表示已生成经模型审查的测试文件，`2` 表示输入、配置、模型服务或响应格式错误，`3` 表示没有可接受的用例。审查可以触发一次返修。如果只支持部分场景，CLI 输出这部分测试以及遗漏原因。返修后仍未通过的任务不写入新测试文件。后续成功执行同一目标时会更新同名文件。

## 检查 LC 首轮结果

`trace/run-*/00_inputs.json` 列出本轮提供的需求、源码片段、框架和角色提示词。`attempt-01` 保存首轮的模型输出。发生返修时，从被重新调用的阶段开始将新输出保存到 `attempt-02`。每个已收到的 JSON 响应会立即写盘，便于定位后续调用或结构校验失败。

| 文件 | 优先检查的内容 |
| --- | --- |
| `01_analysis.json` | 目标函数、比较运算符、输入小于／等于／大于比较值等场景，以及如何准备配置表 |
| `02_oracle.json` | 每个场景的期望是否有需求依据，例如输入相等时 `>=` 为真而 `>` 为假 |
| `03_generate.json` 与 `03_candidate.cpp` | 草稿是否设置了真实函数使用的运算符，调用了实际的 `LC_SignedCompare()` 并检查返回值 |
| `04_review.json` | 审查是否识别遗漏、错误断言、无依据场景，以及应从哪里返修 |

生成结束后，可以再对照同一提交的 `unit-test/` 目录。核对用例是否覆盖同一行为，是否有合理的新增场景。需要确认能否编译、链接、运行时，再单独准备 cFS 依赖和 GoogleTest 测试目标，链接 LC 的实际实现。CLI 退出码 `0` 表示文件已生成并通过模型审查。

优化时固定需求、源码提交、模型、框架和被测目标，每次调整一个角色的提示词并使用新的 `--out`，对照相应阶段文件。调试记录包含所提供的需求和源码片段，适合保存在本地实验目录。

## 单独调整智能体

| 角色 | 提示词文件 | 可以调整的内容 |
| --- | --- | --- |
| `analysis` 分析 | `prompts/analysis.md` | 场景设计方法、边界和状态的优先级 |
| `oracle` 预言 | `prompts/oracle.md` | 如何根据需求确定预期、怎样处理歧义 |
| `generate` 生成 | `prompts/generate.md` | 如何调用目标函数以及组织测试代码 |
| `review` 审查 | `prompts/review.md` | 检查重点、哪些问题需要返修 |

`config/models.toml` 的 `[roles.analysis]`、`[roles.oracle]`、`[roles.generate]`、`[roles.review]` 分别配置 `prompt_file` 和 `key_var`。每个角色可选填 `model`、`max_tokens` 和 `timeout_seconds`，未填写的参数继承 `[service]`。例如，要仅为生成角色调整输出长度和超时，可以把以下两行加到现有的 `[roles.generate]` 小节：

```toml
max_tokens = 100000
timeout_seconds = 240
```

`prompt_file` 的相对路径从该 TOML 所在目录计算。省略此项时，使用 Demo 中对应的默认提示词。`--models` 可选择一份额外的配置用于对比实验。`testgen/workflow.py` 管理调用顺序、返修路径和 JSON 交接格式。运行时会给每个角色的提示词附上对应的 JSON 格式要求。

## 框架和模型如何替换

`templates/gtest/basic_test.cpp.tpl` 前半部分定义文件，`@@CASE@@` 后半部分定义可以重复渲染的单个用例。`framework_profiles/gtest.toml` 定义断言写法、文件扩展名以及为构建阶段预留的框架路径。可以通过 `--framework` 选择其他配置，配置中的模板路径以 Demo 根目录为基准。

GoogleTest 的完整头文件目录和匹配工具链的库可以分别放到 `frameworks/gtest/include` 和 `frameworks/gtest/lib`。当前目录只预留位置，生成文件无需安装 GoogleTest。以后构建测试时，由编译配置查找这些头文件和库，并链接被测函数的实际实现。

`config/models.toml` 管理模型地址、名称、角色和可选鉴权。当前使用 DeepSeek API，请求只包含本地筛选出的任务上下文，智能体没有联网工具。完全断网时，改用符合部署条件的本机服务地址并指定本地模型。内网服务适用于允许访问内网的环境。服务兼容 Chat Completions 时可直接更换配置，若不支持响应格式参数可设 `json_mode = false`，输出仍需是 JSON。更换 API 协议时，在 `testgen/models.py` 实现对应调用即可。

## 接入本地 MCP 工具

用 `mcp list` 查看服务公开的工具及参数格式，用 `mcp call` 调用指定工具。以下命令调用自带的模拟服务，直接在 Demo 目录运行，无需 API Key。

```powershell
python -m testgen mcp list --server demo
python -m testgen mcp call --server demo --tool simulator_status
```

工具参数可以通过 `--arguments` 传入一个 JSON 对象，也可以通过 `--arguments-file` 指向 UTF-8 JSON 文件。CLI 在标准输出保留服务返回的 `content`、`structuredContent` 和 `isError` 等字段。退出码 `0` 表示成功，`2` 表示配置、连接或协议错误，`3` 表示服务以 `isError: true` 报告工具执行失败。示例服务返回模拟状态，真实 IDE 和模拟机需要各自提供 MCP 服务。

在 `config/mcp.toml` 增加 `[servers.ide]` 或 `[servers.simulator]`，填写 `command` 和可选的 `args`、`cwd`、`timeout_seconds`。`cwd` 相对于配置文件目录，含目录的 `command` 路径相对于 `cwd`，裸命令名通过系统 `PATH` 查找。工具服务还需要读取某个环境变量时，可以把变量名加入 `inherit_env`。也可以用 `--config` 指定另一份 TOML。

客户端支持本地 `stdio`，实现 MCP 初始化、工具发现和调用。每条 CLI 命令建立一个会话。需要在同一会话内打开工程、编译和运行时，可以在项目代码中复用同一个 `StdioMcpClient` 异步上下文，依次调用 `list_tools()` 或 `call_tool()`。现阶段 MCP 由这两个入口显式调用，四角色 `generate` 流程仍由 Python 调度。
