# termai

> 可操控电脑的终端 AI 助手 | AI agent that controls your computer, generates files

[![Python](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Version](https://img.shields.io/badge/version-2.1.0-orange.svg)]()

`termai` 是一个可以**操控你电脑**的终端 AI 助手。不只是聊天——它能执行命令、读写文件、生成 PPT/Excel/Word/GIF、整理文件，帮你自动完成各种任务。支持多家 AI 提供商的免费和付费模型。

## 功能特性

- 🤖 **电脑操控** — 执行命令、读写文件、搜索文件
- 📊 **生成 PPT** — 直接输出 .pptx 演示文稿
- 📈 **生成 Excel** — 直接输出 .xlsx 表格
- 📝 **生成 Word** — 直接输出 .docx 文档
- 🎬 **生成 GIF 动画** — 文字动画、彩色帧
- 📂 **文件整理** — 按类型/后缀/日期自动归类
- 📦 **批量创建** — 一次生成多个文件
- 🛡️ **安全确认** — 执行命令和写文件前需确认，危险命令拦截
- 🔒 **只读模式** — `--safe` 只能读取，禁止修改
- 💬 **流式输出** — 打字机效果
- 📦 **多提供商** — OpenAI / DeepSeek / 智谱 GLM / 通义千问 / Moonshot / 自定义

## 安装

```bash
git clone https://github.com/hycgw/termai.git
cd termai
pip install -r requirements.txt
```

## 快速开始

```bash
# 启动（完整模式）
python termai.py

# 只读模式
python termai.py --safe

# 单次任务
python termai.py "帮我做一个关于人工智能的 PPT"
```

## AI 能帮你做什么

### 生成 PPT

```
你: 帮我做一个关于Python入门的PPT，3页
AI: → 调用 generate_ppt → 你确认 → 生成完成
    ✅ PPT 已生成: C:\Users\...\python_intro.pptx (4 页)
```

### 生成 Excel

```
你: 帮我做一个学生成绩表，包含姓名、语文、数学、英语
AI: → 调用 generate_excel → 生成 .xlsx 文件
```

### 生成 Word

```
你: 帮我写一份会议纪要，标题是"周会纪要"
AI: → 调用 generate_word → 生成 .docx 文件
```

### 生成 GIF 动画

```
你: 帮我做一个"加油！"的GIF动画，3帧
AI: → 调用 generate_gif → 生成 .gif 动画
```

### 整理文件

```
你: 帮我把下载文件夹里的文件按类型整理一下
AI: → 调用 organize_files → 自动归类到 图片/文档/视频 等子文件夹
```

### 批量创建文件

```
你: 帮我创建一个项目结构，包含 src/main.py, tests/test.py, README.md
AI: → 调用 batch_create → 一次创建所有文件
```

## 全部工具列表（11 个）

| 工具 | 功能 | 输出格式 | 需要确认 |
|------|------|---------|---------|
| `run_command` | 执行系统命令 | - | ✅ |
| `read_file` | 读取文件 | 文本 | ❌ |
| `write_file` | 写入文本文件 | 任意文本格式 | ✅ |
| `list_dir` | 列出目录 | - | ❌ |
| `search_files` | 搜索文件 | - | ❌ |
| `generate_ppt` | 生成演示文稿 | .pptx | ✅ |
| `generate_excel` | 生成表格 | .xlsx | ✅ |
| `generate_word` | 生成文档 | .docx | ✅ |
| `generate_gif` | 生成动画 | .gif | ✅ |
| `organize_files` | 整理文件 | 移动到子文件夹 | ✅ |
| `batch_create` | 批量创建文件 | 多个文件 | ✅ |

> 生成完成后会显示文件的**完整路径**，方便你找到文件。

## 支持的提供商和模型

| 提供商 | 免费/低价模型 | 付费/高性能 |
|--------|-------------|-----------|
| **OpenAI** | GPT-4o Mini, GPT-3.5 Turbo | GPT-4o |
| **DeepSeek** | DeepSeek V3（新用户免费额度） | DeepSeek R1 |
| **智谱 GLM** | GLM-4 Flash（完全免费）, GLM-4 Air | GLM-4, GLM-4 Plus |
| **通义千问** | Qwen Turbo | Qwen Plus, Qwen Max |
| **Moonshot** | Kimi 8K | Kimi 32K |
| **自定义** | 任意 OpenAI 兼容接口 | - |

## 对话中的命令

| 命令 | 说明 |
|------|------|
| `/help` | 显示帮助 |
| `/model` | 切换模型 |
| `/provider` | 切换提供商 |
| `/clear` | 清空上下文 |
| `/safe` | 切换只读模式 |
| `/config` | 重新配置 |
| `/exit` | 退出 |

## 安全机制

- **执行前确认** — 命令、文件写入、文件生成都需要你确认（y/N）
- **危险命令拦截** — 自动拦截 `rm -rf /`、格式化、关机等
- **只读模式** — `--safe` 完全禁止修改操作
- **长命令截断** — 终端显示超长命令时自动截断，不刷屏
- **命令超时** — 默认 30 秒超时

## 配置文件

保存在 `~/.termai/config.json`。

## 项目结构

```
termai/
├── termai.py          # 主程序（单文件）
├── requirements.txt   # 依赖
├── README.md
├── LICENSE
└── .gitignore
```

## License

[MIT](LICENSE) © termai contributors
