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

下面以 NASA cFS Limit Checker 为例。把路径改成实际下载位置，并让需求和源码来自同一版本。

```powershell
python -m testgen generate `
  --requirements 'D:\graduate\Code\LC\docs\lc_FunctionalRequirements.csv' `
  --source 'D:\graduate\Code\LC' `
  --target LC_SignedCompare `
  --requirement-id LC2003.1 `
  --out .\generated `
  --trace
```

- `--target` 可以是函数名或模块源文件的相对路径。省略时，分析角色会从筛选后的源码中选择一个目标，输出文件名反映实际选择。第一次实验建议显式指定。
- `--requirement-id` 可重复传入。需求文件支持 UTF-8 CSV、Markdown、TXT。大文档可以按编号缩小范围。
- 如果关键的定义没有出现在自动选取的片段中，用 `--context` 追加相对于项目根目录的头文件、源码或构建文件路径。源码定位使用文件名、函数名和直接包含关系。复杂宏、生成头文件和跨模块调用可能需要手动补充上下文。常见的上游单元测试目录会从输入中排除。
- `--trace` 额外输出 `*_plan.json`，记录分析、预期、生成内容和审查结果，便于把出错的用例追溯到对应角色。不要将包含项目内容的记录当作公开日志。
- CLI 返回 `0` 表示已生成经模型审查的测试文件，`2` 表示输入、配置、模型服务或响应格式错误，`3` 表示没有可接受的用例。审查可以触发一次返修。如果只支持部分场景，CLI 输出这部分测试以及遗漏原因。返修后仍未通过的任务不写入新测试文件。后续成功执行同一目标时会更新同名文件。

## 单独调整智能体

| 角色 | 提示词文件 | 可以调整的内容 |
| --- | --- | --- |
| `analysis` 分析 | `prompts/analysis.md` | 场景设计方法、边界和状态的优先级 |
| `oracle` 预言 | `prompts/oracle.md` | 如何根据需求确定预期、怎样处理歧义 |
| `generate` 生成 | `prompts/generate.md` | 如何调用目标函数以及组织测试代码 |
| `review` 审查 | `prompts/review.md` | 检查重点、哪些问题需要返修 |

`config/models.toml` 的 `[roles.analysis]`、`[roles.oracle]`、`[roles.generate]`、`[roles.review]` 分别配置 `prompt_file` 和 `key_var`。每个角色可选填 `model`、`max_tokens` 和 `timeout_seconds`，未填写的参数继承 `[service]`。例如，要仅为生成角色调整输出长度和超时，可以把以下两行加到现有的 `[roles.generate]` 小节：

```toml
max_tokens = 10000
timeout_seconds = 240
```

`prompt_file` 的相对路径从该 TOML 所在目录计算。省略此项时，使用 Demo 中对应的默认提示词。`--models` 可选择一份额外的配置用于对比实验。`testgen/workflow.py` 管理调用顺序、返修路径和 JSON 交接格式。运行时会给每个角色的提示词附上对应的 JSON 格式要求。

## 框架和模型如何替换

`templates/gtest/basic_test.cpp.tpl` 前半部分定义文件，`@@CASE@@` 后半部分定义可以重复渲染的单个用例。`framework_profiles/gtest.toml` 定义断言写法、文件扩展名以及为构建阶段预留的框架路径。可以通过 `--framework` 选择其他配置，配置中的模板路径以 Demo 根目录为基准。

GoogleTest 的完整头文件目录和匹配工具链的库可以分别放到 `frameworks/gtest/include` 和 `frameworks/gtest/lib`。当前目录只预留位置，生成文件无需安装 GoogleTest。以后构建测试时，由编译配置查找这些头文件和库，并链接被测函数的实际实现。

`config/models.toml` 管理模型地址、名称、角色和可选鉴权。当前使用 DeepSeek API，请求只包含本地筛选出的任务上下文，智能体没有联网工具。完全断网时，改用符合部署条件的本机服务地址并指定本地模型。内网服务适用于允许访问内网的环境。服务兼容 Chat Completions 时可直接更换配置，若不支持响应格式参数可设 `json_mode = false`，输出仍需是 JSON。更换 API 协议时，在 `testgen/models.py` 实现对应调用即可。
