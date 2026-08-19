# termai

> 终端 AI 助手 | Chat with AI in your terminal

[![Python](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Version](https://img.shields.io/badge/version-1.0.0-orange.svg)]()

`termai` 是一个轻量级的终端 AI 对话工具，支持多家 AI 提供商的免费和付费模型，可自定义 API key。在终端里直接和 AI 聊天，流式输出，多轮对话。

## 功能特性

- **多提供商支持** — OpenAI、DeepSeek、智谱 GLM、通义千问、Moonshot(Kimi)、自定义 OpenAI 兼容接口
- **免费模型** — 内置免费/低价模型选项（如 GLM-4 Flash 完全免费）
- **流式输出** — 打字机效果，实时显示 AI 回复
- **多轮对话** — 自动维护上下文，支持清空
- **命令系统** — 运行中切换模型、切换提供商、清空上下文等
- **零配置启动** — 首次运行交互式引导，选择模型并输入密钥
- **配置持久化** — 保存在 `~/.termai/config.json`
- **历史记录** — 自动保存对话历史

## 安装

```bash
git clone https://github.com/hycgw/termai.git
cd termai
pip install requests
```

## 快速开始

### 启动对话

```bash
python termai.py
```

首次运行会引导你配置：

```
可用 AI 提供商:
  1. OpenAI
  2. DeepSeek (有免费额度)
  3. 智谱 AI (GLM) (glm-4-flash 免费)
  4. 通义千问 (DashScope)
  5. Moonshot (Kimi)
  6. 自定义 (OpenAI 兼容)

请选择提供商 [1-6]: 3

智谱 AI 可用模型:
  1. GLM-4 Flash  🟢 免费/低价
     完全免费！速度快，日常对话
  2. GLM-4 Air  🟢 免费/低价
     低价，平衡性能与价格
  3. GLM-4  🔴 付费/高性能
     通用能力强

请选择模型 [1-3]: 1

API Key: your-key-here

✅ 配置已保存!
```

配置完成后即可开始对话：

```
你: 你好
AI: 你好！有什么可以帮你的吗？

你: 用 Python 写一个快速排序
AI: def quick_sort(arr):
    ...
```

### 单次提问

```bash
python termai.py "解释一下什么是递归"
```

### 重新配置

```bash
python termai.py --config
```

### 指定提供商

```bash
python termai --provider deepseek
```

## 支持的提供商和模型

| 提供商 | 免费/低价模型 | 付费/高性能模型 | 获取 Key |
|--------|-------------|---------------|---------|
| **OpenAI** | GPT-4o Mini, GPT-3.5 Turbo | GPT-4o | platform.openai.com |
| **DeepSeek** | DeepSeek V3 (新用户免费额度) | DeepSeek R1 | platform.deepseek.com |
| **智谱 GLM** | GLM-4 Flash (完全免费), GLM-4 Air | GLM-4, GLM-4 Plus | open.bigmodel.cn |
| **通义千问** | Qwen Turbo | Qwen Plus, Qwen Max | dashscope.aliyuncs.com |
| **Moonshot** | Kimi 8K | Kimi 32K, Kimi 128K | platform.moonshot.cn |
| **自定义** | 任意 OpenAI 兼容接口 | - | 自己填 |

> 💡 **推荐免费入门**: 智谱 GLM-4 Flash 完全免费，注册即用。

## 对话中的命令

| 命令 | 说明 |
|------|------|
| `/help` | 显示帮助 |
| `/model` | 切换模型 |
| `/provider` | 切换提供商 |
| `/clear` | 清空对话上下文 |
| `/config` | 重新配置 |
| `/history` | 查看历史记录 |
| `/exit` | 退出 |

## 配置文件

配置保存在 `~/.termai/config.json`：

```json
{
  "provider": "zhipu",
  "base_url": "https://open.bigmodel.cn/api/paas/v4",
  "api_key": "your-api-key",
  "model": "glm-4-flash"
}
```

也可以直接编辑这个文件来修改配置。

## 自定义 API 接口

选择第 6 项"自定义"，可以接入任何 OpenAI 兼容的 API：

```
API 地址: https://your-api-endpoint.com/v1
API Key: your-key
模型名称: gpt-4o-mini
```

适用于：
- 自建 API 代理
- 第三方 OpenAI 兼容服务
- 本地部署的模型（如 Ollama 的 OpenAI 兼容接口）

## 项目结构

```
termai/
├── termai.py        # 主程序（单文件）
├── requirements.txt # 依赖
├── README.md        # 说明文档
├── LICENSE          # MIT 协议
└── .gitignore
```

## 技术实现

- API 调用：统一使用 OpenAI 兼容的 `/chat/completions` 接口
- 流式输出：SSE (Server-Sent Events) 逐字打印
- 配置存储：JSON 文件，位于用户目录下
- 终端颜色：ANSI 转义码，Windows 10+ 自动支持
- 仅依赖 `requests` 库

## License

[MIT](LICENSE) © termai contributors
