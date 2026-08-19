# termai

> 可操控电脑的终端 AI 助手 | AI agent that controls your computer from terminal

[![Python](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Version](https://img.shields.io/badge/version-2.0.0-orange.svg)]()

`termai` 是一个可以**操控你电脑**的终端 AI 助手。不只是聊天——它能执行命令、读写文件、搜索文件，帮你自动完成任务。支持多家 AI 提供商的免费和付费模型。

## 功能特性

- 🤖 **电脑操控** — AI 可以执行命令、读写文件、搜索文件，帮你完成实际任务
- 🔧 **5 种工具** — run_command / read_file / write_file / list_dir / search_files
- 🛡️ **安全确认** — 执行命令和写文件前需用户确认，危险命令自动拦截
- 🔒 **只读模式** — `--safe` 模式下只能读取，禁止任何修改操作
- 💬 **流式输出** — 打字机效果实时显示
- 🔄 **多轮工具调用** — AI 可连续调用多个工具完成复杂任务
- 📦 **多提供商** — OpenAI / DeepSeek / 智谱 GLM / 通义千问 / Moonshot / 自定义
- 🆓 **免费模型** — 内置免费/低价模型选项

## 安装

```bash
git clone https://github.com/hycgw/termai.git
cd termai
pip install requests
```

## 快速开始

```bash
# 启动（电脑助手模式）
python termai.py

# 只读模式（安全，只能读取不能修改）
python termai.py --safe

# 单次任务
python termai.py "在桌面创建一个 hello.py，内容是打印 Hello World"
```

## AI 能帮你做什么

直接用自然语言描述任务，AI 会自动调用工具完成：

```
你: 帮我看看当前目录有哪些文件
AI: （调用 list_dir）当前目录包含:
    📁 src
    📄 README.md
    📄 main.py
    ...

你: 帮我创建一个项目结构，包含 src/ 和 tests/ 目录，以及一个 requirements.txt
AI: （调用 run_command 创建目录）（调用 write_file 写文件）
    ✅ 已创建项目结构:
    - src/
    - tests/
    - requirements.txt

你: 搜索一下电脑上有哪些 .pdf 文件
AI: （调用 search_files）找到以下文件...
```

## AI 可用的工具

| 工具 | 说明 | 需要确认 |
|------|------|---------|
| `run_command` | 执行系统命令 | ✅ 是 |
| `read_file` | 读取文件内容 | ❌ 否 |
| `write_file` | 写入/覆盖文件 | ✅ 是 |
| `list_dir` | 列出目录内容 | ❌ 否 |
| `search_files` | 按文件名搜索 | ❌ 否 |

### 安全机制

- **执行前确认** — 每个命令和文件写入都会提示你确认（y/N）
- **危险命令拦截** — 自动拦截 `rm -rf /`、格式化、关机、注册表删除等危险操作
- **只读模式** — `--safe` 参数完全禁止执行命令和写文件
- **超时保护** — 命令默认 30 秒超时，避免卡死

## 支持的提供商和模型

| 提供商 | 免费/低价模型 | 付费/高性能 |
|--------|-------------|-----------|
| **OpenAI** | GPT-4o Mini, GPT-3.5 Turbo | GPT-4o |
| **DeepSeek** | DeepSeek V3（新用户免费额度） | DeepSeek R1 |
| **智谱 GLM** | GLM-4 Flash（完全免费）, GLM-4 Air | GLM-4, GLM-4 Plus |
| **通义千问** | Qwen Turbo | Qwen Plus, Qwen Max |
| **Moonshot** | Kimi 8K | Kimi 32K |
| **自定义** | 任意 OpenAI 兼容接口 | - |

> 💡 推荐用 **GLM-4 Flash**（完全免费）或 **GPT-4o Mini**（低价），工具调用能力都不错。

## 对话中的命令

| 命令 | 说明 |
|------|------|
| `/help` | 显示帮助 |
| `/model` | 切换模型 |
| `/provider` | 切换提供商 |
| `/clear` | 清空对话上下文 |
| `/safe` | 切换只读模式 |
| `/config` | 重新配置 |
| `/exit` | 退出 |

## 配置文件

保存在 `~/.termai/config.json`：

```json
{
  "provider": "zhipu",
  "base_url": "https://open.bigmodel.cn/api/paas/v4",
  "api_key": "your-api-key",
  "model": "glm-4-flash"
}
```

## 使用示例

### 示例1：创建项目

```
你: 帮我在当前目录创建一个 Python 项目，包含 main.py 和 README.md
AI: 我来帮你创建项目结构。
  🔧 调用工具: write_file
  📝 写入文件: main.py (45 字符)
  确认写入？[y/N]: y
  ✅ 已写入: main.py
  ...
✅ 项目创建完成！
```

### 示例2：分析文件

```
你: 读取当前目录的 README.md，然后帮我总结一下
AI: （调用 read_file）
这个项目是一个...
```

### 示例3：搜索文件

```
你: 搜索一下桌面上有哪些图片
AI: （调用 search_files）找到 12 个图片文件...
```

## 技术实现

- **工具调用** — 提示词驱动，AI 输出 `<|tool|>` 标签格式的工具调用
- **多轮执行** — 工具结果返回给 AI，AI 可继续调用或总结
- **API 兼容** — 统一使用 OpenAI 兼容的 `/chat/completions` 接口
- **流式输出** — SSE 逐字打印
- 仅依赖 `requests` 库

## 安全提示

- 本工具会执行你确认过的命令，请仔细查看每次确认提示
- 建议首次使用 `--safe` 只读模式体验
- 不要在不信任的目录下运行完整模式
- API Key 保存在本地配置文件中，不会上传

## License

[MIT](LICENSE) © termai contributors
