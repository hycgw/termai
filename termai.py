#!/usr/bin/env python3
"""
termai - 终端 AI 助手（支持电脑操控）
======================================

在终端里和 AI 对话，AI 可以执行命令、读写文件、操控电脑帮你完成任务。
支持免费/付费模型，可自定义 API key。

用法:
    python termai.py                  # 启动对话
    python termai.py --safe           # 只读模式（禁止执行命令和写文件）
    python termai.py --config         # 重新配置
    python termai.py "帮我创建一个项目"  # 单次提问
"""

import os
import sys
import json
import re
import argparse
import subprocess
from pathlib import Path
from datetime import datetime

try:
    import requests
except ImportError:
    print("错误: 需要安装 requests 库")
    print("运行: pip install requests")
    sys.exit(1)

# ==================== 版本 ====================
VERSION = "2.1.0"

# ==================== 配置路径 ====================
CONFIG_DIR = Path.home() / ".termai"
CONFIG_FILE = CONFIG_DIR / "config.json"

# ==================== 提供商 & 模型配置 ====================
PROVIDERS = {
    "openai": {
        "name": "OpenAI",
        "base_url": "https://api.openai.com/v1",
        "key_hint": "在 platform.openai.com/api-keys 获取",
        "models": [
            {"id": "gpt-4o-mini", "name": "GPT-4o Mini", "tier": "free", "desc": "低价高速，日常对话首选"},
            {"id": "gpt-4o", "name": "GPT-4o", "tier": "pro", "desc": "旗舰模型，工具调用能力强"},
            {"id": "gpt-3.5-turbo", "name": "GPT-3.5 Turbo", "tier": "free", "desc": "经典模型，便宜够用"},
        ],
    },
    "deepseek": {
        "name": "DeepSeek",
        "base_url": "https://api.deepseek.com/v1",
        "key_hint": "在 platform.deepseek.com 获取，新用户送免费额度",
        "models": [
            {"id": "deepseek-chat", "name": "DeepSeek V3", "tier": "free", "desc": "通用对话，价格极低"},
            {"id": "deepseek-reasoner", "name": "DeepSeek R1", "tier": "pro", "desc": "推理模型，擅长代码/逻辑"},
        ],
    },
    "zhipu": {
        "name": "智谱 AI (GLM)",
        "base_url": "https://open.bigmodel.cn/api/paas/v4",
        "key_hint": "在 open.bigmodel.cn 获取",
        "models": [
            {"id": "glm-4-flash", "name": "GLM-4 Flash", "tier": "free", "desc": "完全免费！速度快"},
            {"id": "glm-4-air", "name": "GLM-4 Air", "tier": "free", "desc": "低价，平衡性能"},
            {"id": "glm-4", "name": "GLM-4", "tier": "pro", "desc": "通用能力强"},
            {"id": "glm-4-plus", "name": "GLM-4 Plus", "tier": "pro", "desc": "高性能，复杂任务"},
        ],
    },
    "qwen": {
        "name": "通义千问 (DashScope)",
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "key_hint": "在 dashscope.aliyuncs.com 获取",
        "models": [
            {"id": "qwen-turbo", "name": "Qwen Turbo", "tier": "free", "desc": "低价高速"},
            {"id": "qwen-plus", "name": "Qwen Plus", "tier": "pro", "desc": "性能更强"},
            {"id": "qwen-max", "name": "Qwen Max", "tier": "pro", "desc": "旗舰模型"},
        ],
    },
    "moonshot": {
        "name": "Moonshot (Kimi)",
        "base_url": "https://api.moonshot.cn/v1",
        "key_hint": "在 platform.moonshot.cn 获取",
        "models": [
            {"id": "moonshot-v1-8k", "name": "Kimi 8K", "tier": "free", "desc": "8K 上下文，低价"},
            {"id": "moonshot-v1-32k", "name": "Kimi 32K", "tier": "pro", "desc": "32K 长上下文"},
        ],
    },
    "custom": {
        "name": "自定义 (OpenAI 兼容)",
        "base_url": "",
        "key_hint": "输入你的 API 地址和密钥",
        "models": [],
    },
}

TIER_LABELS = {"free": "🟢 免费/低价", "pro": "🔴 付费/高性能"}

# ==================== 危险命令黑名单 ====================
DANGEROUS_PATTERNS = [
    r"rm\s+-rf\s+/",
    r"rm\s+-rf\s+~",
    r"format\s+[a-z]:",
    r"shutdown\s+/s",
    r"shutdown\s+-s",
    r"del\s+/f\s+/s\s+[a-z]:\\windows",
    r"reg\s+delete",
    r"dd\s+if=.*of=/dev/sd",
    r"mkfs",
    r":\(\)\{\s*:\|:&\s*\};:",  # fork bomb
    r"chmod\s+-R\s+777\s+/",
    r"curl\s+.*\|\s*(bash|sh|zsh)",
    r"wget\s+.*\|\s*(bash|sh|zsh)",
]

# ==================== 终端颜色 ====================
class Color:
    RESET = "\033[0m"; BOLD = "\033[1m"; DIM = "\033[2m"
    CYAN = "\033[36m"; GREEN = "\033[32m"; YELLOW = "\033[33m"
    RED = "\033[31m"; MAGENTA = "\033[35m"; GRAY = "\033[90m"
    BLUE = "\033[34m"

    @staticmethod
    def support():
        if sys.platform == "win32":
            os.system("")
        return True
Color.support()

def cprint(text, color="", end="\n"):
    print(f"{color}{text}{Color.RESET}", end=end)

# ==================== 配置管理 ====================
def load_config():
    if CONFIG_FILE.exists():
        try:
            return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}

def save_config(config):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")

# ==================== 配置向导 ====================
def select_provider():
    cprint("\n可用 AI 提供商:", Color.BOLD)
    items = list(PROVIDERS.items())
    for i, (key, p) in enumerate(items, 1):
        free_count = sum(1 for m in p["models"] if m["tier"] == "free")
        tag = f" ({free_count}个免费模型)" if free_count > 0 else ""
        cprint(f"  {i}. {p['name']}{tag}", Color.CYAN)
    print()
    while True:
        choice = input(f"请选择提供商 [1-{len(items)}]: ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(items):
            return items[int(choice) - 1][0]
        cprint("无效选择", Color.RED)

def select_model(provider_key):
    provider = PROVIDERS[provider_key]
    models = provider["models"]
    if not models:
        return input("模型名称: ").strip()
    cprint(f"\n{provider['name']} 可用模型:", Color.BOLD)
    for i, m in enumerate(models, 1):
        tier = TIER_LABELS.get(m["tier"], "")
        cprint(f"  {i}. {m['name']}  {tier}", Color.GREEN if m["tier"] == "free" else Color.YELLOW)
        cprint(f"     {m['desc']}", Color.GRAY)
    print()
    while True:
        choice = input(f"请选择模型 [1-{len(models)}]: ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(models):
            return models[int(choice) - 1]["id"]
        cprint("无效选择", Color.RED)

def setup_wizard(provider_override=None):
    cprint("\n" + "=" * 55, Color.DIM)
    cprint("  TermAI 首次配置", Color.BOLD + Color.CYAN)
    cprint("=" * 55, Color.DIM)
    provider_key = provider_override or select_provider()
    provider = PROVIDERS[provider_key]
    if provider_key == "custom":
        base_url = input("\nAPI 地址 (如 https://api.example.com/v1): ").strip()
        if not base_url:
            cprint("地址不能为空", Color.RED); sys.exit(1)
    else:
        base_url = provider["base_url"]
    cprint(f"\n获取 API Key: {provider['key_hint']}", Color.GRAY)
    api_key = input("API Key: ").strip()
    if not api_key:
        cprint("API Key 不能为空", Color.RED); sys.exit(1)
    model = select_model(provider_key)
    config = {"provider": provider_key, "base_url": base_url, "api_key": api_key, "model": model}
    save_config(config)
    cprint("\n✅ 配置已保存!", Color.GREEN)
    return config

# ==================== 系统提示词 ====================
SYSTEM_PROMPT = """你是 TermAI，一个可以操控用户电脑的 AI 助手。
你运行在用户的终端中，可以通过工具调用执行命令、读写文件来帮用户完成任务。

## 可用工具

当你需要操作电脑时，使用以下格式调用工具（每次只调用一个工具）：

<|tool|>
{"name": "工具名", "params": {"参数名": "参数值"}}
<|/tool|>

### 工具列表

1. **run_command** - 执行系统命令
   参数: {"command": "要执行的命令", "timeout": 30}

2. **read_file** - 读取文件内容
   参数: {"path": "文件路径"}

3. **write_file** - 写入文本文件（代码/配置/HTML/CSV等）
   参数: {"path": "文件路径", "content": "文件内容"}

4. **list_dir** - 列出目录内容
   参数: {"path": "目录路径"}

5. **search_files** - 按文件名搜索
   参数: {"pattern": "关键词", "path": "搜索目录"}

6. **generate_ppt** - 生成 PPT 演示文稿 (.pptx)
   参数: {"path": "文件路径", "title": "标题", "slides": [{"title": "页标题", "content": "内容"}]}

7. **generate_excel** - 生成 Excel 表格 (.xlsx)
   参数: {"path": "文件路径", "sheet_name": "工作表名", "data": [["列1","列2"], ["值1","值2"]]}

8. **generate_word** - 生成 Word 文档 (.docx)
   参数: {"path": "文件路径", "title": "标题", "paragraphs": ["段落1", "段落2"]}

9. **generate_gif** - 生成 GIF 动画
   参数: {"path": "文件路径", "frames": ["文字1","文字2"], "duration": 500, "colors": ["#颜色1","#颜色2"]}

10. **organize_files** - 整理目录中的文件（按类型/后缀/日期归类到子文件夹）
    参数: {"path": "目录路径", "mode": "type"}  mode可选: type/extension/date

11. **batch_create** - 批量创建多个文件
    参数: {"files": [{"path": "a.txt", "content": "内容1"}, {"path": "b.txt", "content": "内容2"}]}

## 生成文件的规则
- 生成文件后，结果中会包含文件的完整路径，务必告诉用户文件保存在哪里
- PPT/Excel/Word/GIF 用对应的 generate_* 工具，文本类文件用 write_file
- 可以一次生成多个不同类型的文件
- 不要在回复中贴出完整的文件内容，只说明生成了什么

## 使用规则

- 需要操作电脑时才调用工具，普通聊天直接回答
- 调用工具后，我会把执行结果返回给你，你再根据结果继续
- 执行命令前用户会确认，危险命令会被拦截
- Windows 系统用 cmd 命令（dir, type, mkdir 等）
- 完成任务后给用户简洁的总结

当前系统: {os_name}
当前时间: {current_time}
工作目录: {cwd}
"""

# ==================== 工具执行 ====================
def is_dangerous(command):
    cmd_lower = command.lower()
    for pattern in DANGEROUS_PATTERNS:
        if re.search(pattern, cmd_lower):
            return True
    return False

def confirm_action(prompt):
    """请求用户确认"""
    while True:
        ans = input(f"{Color.YELLOW}{prompt} [y/N]: {Color.RESET}").strip().lower()
        return ans in ("y", "yes")

def tool_run_command(params, safe_mode):
    if safe_mode:
        return "❌ 只读模式下禁止执行命令"
    command = params.get("command", "")
    timeout = params.get("timeout", 30)
    if not command:
        return "❌ 缺少 command 参数"
    if is_dangerous(command):
        return f"❌ 危险命令被拦截: {command}"
    display_cmd = command if len(command) <= 80 else command[:77] + "..."
    cprint(f"\n  ⚙️  执行命令: {display_cmd}", Color.YELLOW)
    if not confirm_action("  确认执行此命令？"):
        return "❌ 用户取消执行"
    try:
        result = subprocess.run(
            command, shell=True, capture_output=True, text=True,
            timeout=timeout, encoding="utf-8", errors="replace",
            cwd=os.getcwd(),
        )
        output = result.stdout
        if result.stderr:
            output += ("\n[stderr]\n" + result.stderr)
        if not output.strip():
            output = "(命令执行完成，无输出)"
        return f"✅ 退出码: {result.returncode}\n{output[:3000]}"
    except subprocess.TimeoutExpired:
        return f"⏰ 命令超时 ({timeout}秒)"
    except Exception as e:
        return f"❌ 执行失败: {e}"

def tool_read_file(params, safe_mode):
    path = params.get("path", "")
    if not path:
        return "❌ 缺少 path 参数"
    try:
        p = Path(path)
        if not p.exists():
            return f"❌ 文件不存在: {path}"
        if p.is_dir():
            return f"❌ 这是一个目录: {path}"
        if p.stat().st_size > 1024 * 1024:
            return f"⚠️ 文件过大 ({p.stat().st_size} 字节)，请用其他方式查看"
        content = p.read_text(encoding="utf-8", errors="replace")
        return f"📄 文件: {path}\n---\n{content[:5000]}"
    except Exception as e:
        return f"❌ 读取失败: {e}"

def tool_write_file(params, safe_mode):
    if safe_mode:
        return "❌ 只读模式下禁止写入文件"
    path = params.get("path", "")
    content = params.get("content", "")
    if not path:
        return "❌ 缺少 path 参数"
    cprint(f"\n  📝 写入文件: {path} ({len(content)} 字符)", Color.YELLOW)
    if not confirm_action("  确认写入？"):
        return "❌ 用户取消写入"
    try:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return f"✅ 已写入: {p.resolve()} ({len(content)} 字符)"
    except Exception as e:
        return f"❌ 写入失败: {e}"

def tool_list_dir(params, safe_mode):
    path = params.get("path", ".")
    try:
        p = Path(path)
        if not p.exists():
            return f"❌ 目录不存在: {path}"
        if not p.is_dir():
            return f"❌ 不是目录: {path}"
        items = []
        for entry in sorted(p.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower())):
            if entry.name.startswith("."):
                continue
            icon = "📁" if entry.is_dir() else "📄"
            size = f" ({entry.stat().st_size}B)" if entry.is_file() else ""
            items.append(f"{icon} {entry.name}{size}")
        if not items:
            return f"📂 目录为空: {path}"
        return f"📂 目录: {path}\n" + "\n".join(items[:100])
    except Exception as e:
        return f"❌ 列出失败: {e}"

def tool_search_files(params, safe_mode):
    pattern = params.get("pattern", "")
    path = params.get("path", ".")
    if not pattern:
        return "❌ 缺少 pattern 参数"
    try:
        results = []
        p = Path(path)
        for f in p.rglob(f"*{pattern}*"):
            if f.is_file() and not any(part.startswith(".") for part in f.parts):
                results.append(str(f))
                if len(results) >= 50:
                    break
        if not results:
            return f"🔍 未找到包含 '{pattern}' 的文件"
        return f"🔍 找到 {len(results)} 个文件:\n" + "\n".join(results)
    except Exception as e:
        return f"❌ 搜索失败: {e}"

# ==================== 文件生成工具 ====================

def tool_generate_ppt(params, safe_mode):
    """生成 PPT 文件"""
    if safe_mode:
        return "❌ 只读模式下禁止生成文件"
    path = params.get("path", "output.pptx")
    title = params.get("title", "演示文稿")
    slides = params.get("slides", [])
    if not path.endswith(".pptx"):
        path += ".pptx"
    cprint(f"\n  📊 生成 PPT: {path} ({len(slides)} 页)", Color.YELLOW)
    if not confirm_action("  确认生成？"):
        return "❌ 用户取消"
    try:
        from pptx import Presentation
        from pptx.util import Inches, Pt
        prs = Presentation()
        # 封面
        slide_layout = prs.slide_layouts[0]
        slide = prs.slides.add_slide(slide_layout)
        slide.shapes.title.text = title
        if len(slide.placeholders) > 1:
            slide.placeholders[1].text = "由 TermAI 生成"
        # 内容页
        for s in slides:
            slide_layout = prs.slide_layouts[1]
            slide = prs.slides.add_slide(slide_layout)
            slide.shapes.title.text = s.get("title", "")
            if len(slide.placeholders) > 1:
                tf = slide.placeholders[1].text_frame
                tf.text = s.get("content", "")
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        prs.save(str(p))
        return f"✅ PPT 已生成: {p.resolve()} ({len(slides)+1} 页)"
    except ImportError:
        return "❌ 需要安装 python-pptx: pip install python-pptx"
    except Exception as e:
        return f"❌ 生成失败: {e}"

def tool_generate_excel(params, safe_mode):
    """生成 Excel 文件"""
    if safe_mode:
        return "❌ 只读模式下禁止生成文件"
    path = params.get("path", "output.xlsx")
    sheet_name = params.get("sheet_name", "Sheet1")
    data = params.get("data", [])
    if not path.endswith(".xlsx"):
        path += ".xlsx"
    cprint(f"\n  📈 生成 Excel: {path}", Color.YELLOW)
    if not confirm_action("  确认生成？"):
        return "❌ 用户取消"
    try:
        from openpyxl import Workbook
        wb = Workbook()
        ws = wb.active
        ws.title = sheet_name[:31]
        for row in data:
            ws.append(row)
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        wb.save(str(p))
        return f"✅ Excel 已生成: {p.resolve()} ({len(data)} 行)"
    except ImportError:
        return "❌ 需要安装 openpyxl: pip install openpyxl"
    except Exception as e:
        return f"❌ 生成失败: {e}"

def tool_generate_word(params, safe_mode):
    """生成 Word 文档"""
    if safe_mode:
        return "❌ 只读模式下禁止生成文件"
    path = params.get("path", "output.docx")
    title = params.get("title", "")
    paragraphs = params.get("paragraphs", [])
    if not path.endswith(".docx"):
        path += ".docx"
    cprint(f"\n  📝 生成 Word: {path}", Color.YELLOW)
    if not confirm_action("  确认生成？"):
        return "❌ 用户取消"
    try:
        from docx import Document
        doc = Document()
        if title:
            doc.add_heading(title, level=0)
        for para in paragraphs:
            if isinstance(para, dict):
                level = para.get("level", 1)
                doc.add_heading(para.get("text", ""), level=level)
            else:
                doc.add_paragraph(str(para))
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        doc.save(str(p))
        return f"✅ Word 已生成: {p.resolve()} ({len(paragraphs)} 段)"
    except ImportError:
        return "❌ 需要安装 python-docx: pip install python-docx"
    except Exception as e:
        return f"❌ 生成失败: {e}"

def tool_generate_gif(params, safe_mode):
    """生成 GIF 动画"""
    if safe_mode:
        return "❌ 只读模式下禁止生成文件"
    path = params.get("path", "animation.gif")
    frames_text = params.get("frames", ["Frame 1", "Frame 2", "Frame 3"])
    duration = params.get("duration", 500)
    colors = params.get("colors", ["#3498db", "#e74c3c", "#2ecc71", "#f39c12", "#9b59b6"])
    if not path.endswith(".gif"):
        path += ".gif"
    cprint(f"\n  🎬 生成 GIF: {path} ({len(frames_text)} 帧)", Color.YELLOW)
    if not confirm_action("  确认生成？"):
        return "❌ 用户取消"
    try:
        from PIL import Image, ImageDraw, ImageFont
        frames = []
        w, h = 480, 270
        for i, text in enumerate(frames_text):
            color = colors[i % len(colors)]
            img = Image.new("RGB", (w, h), color)
            draw = ImageDraw.Draw(img)
            try:
                font = ImageFont.truetype("arial.ttf", 36)
            except Exception:
                font = ImageFont.load_default()
            bbox = draw.textbbox((0, 0), str(text), font=font)
            tw = bbox[2] - bbox[0]
            th = bbox[3] - bbox[1]
            draw.text(((w - tw) / 2, (h - th) / 2), str(text), fill="white", font=font)
            frames.append(img)
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        frames[0].save(str(p), save_all=True, append_images=frames[1:], duration=duration, loop=0)
        return f"✅ GIF 已生成: {p.resolve()} ({len(frames_text)} 帧, {duration}ms/帧)"
    except ImportError:
        return "❌ 需要安装 Pillow: pip install Pillow"
    except Exception as e:
        return f"❌ 生成失败: {e}"

def tool_organize_files(params, safe_mode):
    """整理文件到子文件夹"""
    if safe_mode:
        return "❌ 只读模式下禁止移动文件"
    path = params.get("path", ".")
    mode = params.get("mode", "type")  # type / extension / date
    cprint(f"\n  📂 整理目录: {path} (按{mode})", Color.YELLOW)
    if not confirm_action("  确认整理？文件将被移动到子文件夹"):
        return "❌ 用户取消"
    try:
        p = Path(path)
        if not p.is_dir():
            return f"❌ 不是目录: {path}"
        type_map = {
            "图片": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".svg"],
            "文档": [".pdf", ".doc", ".docx", ".txt", ".md", ".rtf", ".odt"],
            "表格": [".xls", ".xlsx", ".csv", ".ods"],
            "演示": [".ppt", ".pptx", ".key"],
            "视频": [".mp4", ".avi", ".mkv", ".mov", ".wmv", ".flv"],
            "音频": [".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a"],
            "压缩包": [".zip", ".rar", ".7z", ".tar", ".gz"],
            "代码": [".py", ".js", ".html", ".css", ".java", ".cpp", ".c", ".go", ".rs"],
            "程序": [".exe", ".msi", ".dmg", ".apk", ".deb"],
        }
        moved = 0
        for f in p.iterdir():
            if f.is_file() and not f.name.startswith("."):
                ext = f.suffix.lower()
                if mode == "extension":
                    folder = ext[1:] if ext else "无后缀"
                elif mode == "date":
                    mtime = datetime.fromtimestamp(f.stat().st_mtime)
                    folder = mtime.strftime("%Y-%m")
                else:  # type
                    folder = "其他"
                    for tname, exts in type_map.items():
                        if ext in exts:
                            folder = tname; break
                target_dir = p / folder
                target_dir.mkdir(exist_ok=True)
                target = target_dir / f.name
                if target.exists():
                    target = target_dir / f"{f.stem}_{moved}{f.suffix}"
                f.rename(target)
                moved += 1
        return f"✅ 整理完成: 移动了 {moved} 个文件到 {p.resolve()}"
    except Exception as e:
        return f"❌ 整理失败: {e}"

def tool_batch_create(params, safe_mode):
    """批量创建文件"""
    if safe_mode:
        return "❌ 只读模式下禁止创建文件"
    files = params.get("files", [])
    if not files:
        return "❌ 没有指定文件"
    cprint(f"\n  📦 批量创建 {len(files)} 个文件:", Color.YELLOW)
    for f in files[:10]:
        cprint(f"    - {f.get('path', '?')}", Color.GRAY)
    if len(files) > 10:
        cprint(f"    ... 还有 {len(files)-10} 个", Color.GRAY)
    if not confirm_action("  确认批量创建？"):
        return "❌ 用户取消"
    created = []
    try:
        for f in files:
            fp = Path(f["path"])
            fp.parent.mkdir(parents=True, exist_ok=True)
            fp.write_text(f.get("content", ""), encoding="utf-8")
            created.append(str(fp.resolve()))
        return f"✅ 批量创建完成 ({len(created)} 个文件):\n" + "\n".join(created)
    except Exception as e:
        return f"❌ 创建失败: {e} (已创建 {len(created)} 个)"

TOOLS = {
    "run_command": tool_run_command,
    "read_file": tool_read_file,
    "write_file": tool_write_file,
    "list_dir": tool_list_dir,
    "search_files": tool_search_files,
    "generate_ppt": tool_generate_ppt,
    "generate_excel": tool_generate_excel,
    "generate_word": tool_generate_word,
    "generate_gif": tool_generate_gif,
    "organize_files": tool_organize_files,
    "batch_create": tool_batch_create,
}

def execute_tool(name, params, safe_mode):
    if name not in TOOLS:
        return f"❌ 未知工具: {name}"
    return TOOLS[name](params, safe_mode)

def parse_tool_calls(text):
    """从 AI 回复中解析工具调用"""
    calls = []
    pattern = r"<\|tool\|>\s*(.*?)\s*<\|/tool\|>"
    matches = re.findall(pattern, text, re.DOTALL)
    for match in matches:
        try:
            data = json.loads(match.strip())
            calls.append(data)
        except json.JSONDecodeError:
            continue
    return calls

def strip_tool_calls(text):
    """移除文本中的工具调用标记，只保留自然语言部分"""
    text = re.sub(r"<\|tool\|>.*?<\|/tool\|>", "", text, flags=re.DOTALL)
    return text.strip()

# ==================== API 调用 ====================
def chat_stream(config, messages):
    url = config["base_url"].rstrip("/") + "/chat/completions"
    headers = {"Authorization": f"Bearer {config['api_key']}", "Content-Type": "application/json"}
    data = {"model": config["model"], "messages": messages, "stream": True, "temperature": 0.7}
    try:
        resp = requests.post(url, headers=headers, json=data, stream=True, timeout=120)
        resp.raise_for_status()
    except requests.exceptions.HTTPError:
        try:
            err = resp.json()
            msg = err.get("error", {}).get("message", str(resp.status_code))
        except Exception:
            msg = f"HTTP {resp.status_code}"
        raise RuntimeError(f"API 错误: {msg}")
    except requests.exceptions.ConnectionError:
        raise RuntimeError("网络连接失败")
    except requests.exceptions.Timeout:
        raise RuntimeError("请求超时")

    full_content = ""
    for line in resp.iter_lines(decode_unicode=True):
        if not line or not line.startswith("data: "):
            continue
        data_str = line[6:]
        if data_str == "[DONE]":
            break
        try:
            chunk = json.loads(data_str)
            content = chunk["choices"][0]["delta"].get("content", "")
            if content:
                full_content += content
                print(content, end="", flush=True)
        except Exception:
            continue
    print()
    return full_content

# ==================== 对话循环 ====================
HELP_TEXT = """
可用命令:
  /help      显示帮助
  /model     切换模型
  /provider  切换提供商
  /clear     清空对话上下文
  /config    重新配置
  /safe      切换只读模式
  /exit      退出
"""

def run_interactive(config, safe_mode):
    provider = PROVIDERS.get(config["provider"], {})
    model_name = config["model"]
    for m in provider.get("models", []):
        if m["id"] == config["model"]:
            model_name = m["name"]; break

    cprint("\n" + "=" * 55, Color.DIM)
    cprint(f"  TermAI v{VERSION} - 电脑助手模式", Color.BOLD + Color.CYAN)
    cprint(f"  提供商: {provider.get('name', config['provider'])} | 模型: {model_name}", Color.GREEN)
    cprint(f"  模式: {'🔒 只读' if safe_mode else '🔓 完整操控'}", Color.YELLOW if safe_mode else Color.GREEN)
    cprint("=" * 55, Color.DIM)
    cprint("AI 可以执行命令、读写文件帮你完成任务。输入 /help 查看命令，/exit 退出\n", Color.GRAY)

    system_msg = SYSTEM_PROMPT
    system_msg = system_msg.replace("{os_name}", sys.platform)
    system_msg = system_msg.replace("{current_time}", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    system_msg = system_msg.replace("{cwd}", os.getcwd())
    messages = [{"role": "system", "content": system_msg}]

    while True:
        try:
            user_input = input(f"{Color.CYAN}你:{Color.RESET} ").strip()
        except (KeyboardInterrupt, EOFError):
            cprint("\n再见！", Color.YELLOW); break

        if not user_input:
            continue

        if user_input.startswith("/"):
            if user_input in ("/exit", "/quit"):
                cprint("再见！", Color.YELLOW); break
            elif user_input == "/help":
                cprint(HELP_TEXT, Color.GRAY); continue
            elif user_input == "/clear":
                messages = [{"role": "system", "content": system_msg}]
                cprint("✅ 上下文已清空", Color.GREEN); continue
            elif user_input == "/model":
                config["model"] = select_model(config["provider"])
                save_config(config)
                cprint(f"✅ 已切换模型: {config['model']}", Color.GREEN); continue
            elif user_input == "/provider":
                config = setup_wizard(); messages = [{"role": "system", "content": system_msg}]; continue
            elif user_input == "/config":
                config = setup_wizard(); messages = [{"role": "system", "content": system_msg}]; continue
            elif user_input == "/safe":
                safe_mode = not safe_mode
                cprint(f"✅ 只读模式: {'开启' if safe_mode else '关闭'}", Color.GREEN); continue
            else:
                cprint(f"未知命令，输入 /help 查看", Color.RED); continue

        messages.append({"role": "user", "content": user_input})

        # AI 回复循环（可能包含多次工具调用）
        max_rounds = 10
        for round_num in range(max_rounds):
            cprint(f"\n{Color.MAGENTA}AI:{Color.RESET} ", end="")
            try:
                reply = chat_stream(config, messages)
            except Exception as e:
                cprint(f"\n❌ {e}", Color.RED)
                messages.pop()
                break

            messages.append({"role": "assistant", "content": reply})

            # 检测工具调用
            tool_calls = parse_tool_calls(reply)
            if not tool_calls:
                break  # 没有工具调用，结束本轮

            # 执行工具
            for tc in tool_calls:
                name = tc.get("name", "")
                params = tc.get("params", {})
                cprint(f"\n  🔧 调用工具: {name}", Color.BLUE)
                result = execute_tool(name, params, safe_mode)
                cprint(f"  {result[:500]}", Color.GRAY)
                messages.append({
                    "role": "user",
                    "content": f"工具执行结果:\n{result}\n\n请根据结果继续回答用户。如果任务已完成，请给出总结。",
                })
        print()

def run_single_question(config, question, safe_mode):
    system_msg = SYSTEM_PROMPT
    system_msg = system_msg.replace("{os_name}", sys.platform)
    system_msg = system_msg.replace("{current_time}", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    system_msg = system_msg.replace("{cwd}", os.getcwd())
    messages = [{"role": "system", "content": system_msg}, {"role": "user", "content": question}]
    for _ in range(5):
        try:
            reply = chat_stream(config, messages)
        except Exception as e:
            cprint(f"❌ {e}", Color.RED); sys.exit(1)
        messages.append({"role": "assistant", "content": reply})
        tool_calls = parse_tool_calls(reply)
        if not tool_calls:
            break
        for tc in tool_calls:
            result = execute_tool(tc.get("name", ""), tc.get("params", {}), safe_mode)
            cprint(f"\n🔧 {tc.get('name')}: {result[:500]}", Color.GRAY)
            messages.append({"role": "user", "content": f"工具结果:\n{result}\n请继续。"})

# ==================== 主程序 ====================
def main():
    parser = argparse.ArgumentParser(
        prog="termai", description=f"TermAI v{VERSION} - 可操控电脑的终端 AI 助手",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  termai                        # 启动对话（电脑助手模式）
  termai --safe                 # 只读模式（禁止执行命令和写文件）
  termai "创建一个 hello.py 文件" # 单次任务
  termai --config               # 重新配置
        """,
    )
    parser.add_argument("question", nargs="*", help="单次提问/任务")
    parser.add_argument("--config", action="store_true", help="重新配置")
    parser.add_argument("--safe", action="store_true", help="只读模式")
    parser.add_argument("--provider", type=str, help="指定提供商")
    parser.add_argument("-v", "--version", action="version", version=f"termai {VERSION}")
    args = parser.parse_args()

    config = load_config()
    if args.config or not config or args.provider:
        config = setup_wizard(provider_override=args.provider if args.provider in PROVIDERS else None)

    if args.question:
        run_single_question(config, " ".join(args.question), args.safe)
    else:
        run_interactive(config, args.safe)

if __name__ == "__main__":
    main()
