#!/usr/bin/env python3
"""
termai - 终端 AI 助手
======================

在终端里和 AI 对话，支持免费/付费模型，可自定义 API key。
零配置启动，首次运行引导选择模型和输入密钥。

用法:
    python termai.py                  # 启动对话
    python termai.py --config         # 重新配置
    python termai.py --provider openai  # 指定提供商
    python termai.py "你好"           # 单次提问
"""

import os
import sys
import json
import argparse
from pathlib import Path

try:
    import requests
except ImportError:
    print("错误: 需要安装 requests 库")
    print("运行: pip install requests")
    sys.exit(1)

# ==================== 版本 ====================
VERSION = "1.0.0"

# ==================== 配置路径 ====================
CONFIG_DIR = Path.home() / ".termai"
CONFIG_FILE = CONFIG_DIR / "config.json"
HISTORY_FILE = CONFIG_DIR / "history.json"

# ==================== 提供商 & 模型配置 ====================
# 所有提供商均使用 OpenAI 兼容接口
PROVIDERS = {
    "openai": {
        "name": "OpenAI",
        "base_url": "https://api.openai.com/v1",
        "key_hint": "在 platform.openai.com/api-keys 获取",
        "models": [
            {"id": "gpt-4o-mini", "name": "GPT-4o Mini", "tier": "free", "desc": "低价高速，日常对话首选"},
            {"id": "gpt-4o", "name": "GPT-4o", "tier": "pro", "desc": "旗舰模型，多模态能力强"},
            {"id": "gpt-3.5-turbo", "name": "GPT-3.5 Turbo", "tier": "free", "desc": "经典模型，便宜够用"},
        ],
    },
    "deepseek": {
        "name": "DeepSeek",
        "base_url": "https://api.deepseek.com/v1",
        "key_hint": "在 platform.deepseek.com 获取，新用户送免费额度",
        "models": [
            {"id": "deepseek-chat", "name": "DeepSeek V3", "tier": "free", "desc": "通用对话，价格极低，新用户免费额度"},
            {"id": "deepseek-reasoner", "name": "DeepSeek R1", "tier": "pro", "desc": "推理模型，擅长数学/代码/逻辑"},
        ],
    },
    "zhipu": {
        "name": "智谱 AI (GLM)",
        "base_url": "https://open.bigmodel.cn/api/paas/v4",
        "key_hint": "在 open.bigmodel.cn 获取",
        "models": [
            {"id": "glm-4-flash", "name": "GLM-4 Flash", "tier": "free", "desc": "完全免费！速度快，日常对话"},
            {"id": "glm-4-air", "name": "GLM-4 Air", "tier": "free", "desc": "低价，平衡性能与价格"},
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
            {"id": "moonshot-v1-128k", "name": "Kimi 128K", "tier": "pro", "desc": "128K 超长上下文"},
        ],
    },
    "custom": {
        "name": "自定义 (OpenAI 兼容)",
        "base_url": "",
        "key_hint": "输入你的 API 地址和密钥",
        "models": [],
    },
}

TIER_LABELS = {
    "free": "🟢 免费/低价",
    "pro": "🔴 付费/高性能",
}

# ==================== 终端颜色 ====================
class Color:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    CYAN = "\033[36m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    RED = "\033[31m"
    MAGENTA = "\033[35m"
    GRAY = "\033[90m"

    @staticmethod
    def support():
        """检测是否支持颜色"""
        if sys.platform == "win32":
            os.system("")  # 启用 Windows 10 ANSI 支持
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


def load_history():
    if HISTORY_FILE.exists():
        try:
            return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        except Exception:
            return []
    return []


def save_history(history):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    HISTORY_FILE.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")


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
        choice = input("请选择提供商 [1-{}]: ".format(len(items))).strip()
        if choice.isdigit() and 1 <= int(choice) <= len(items):
            return items[int(choice) - 1][0]
        cprint("无效选择，请输入数字", Color.RED)


def select_model(provider_key):
    provider = PROVIDERS[provider_key]
    models = provider["models"]

    if not models:
        # 自定义提供商
        model_id = input("模型名称 (如 gpt-4o-mini): ").strip()
        return model_id

    cprint(f"\n{provider['name']} 可用模型:", Color.BOLD)
    for i, m in enumerate(models, 1):
        tier = TIER_LABELS.get(m["tier"], "")
        cprint(f"  {i}. {m['name']}  {tier}", Color.GREEN if m["tier"] == "free" else Color.YELLOW)
        cprint(f"     {m['desc']}", Color.GRAY)
    print()

    while True:
        choice = input("请选择模型 [1-{}]: ".format(len(models))).strip()
        if choice.isdigit() and 1 <= int(choice) <= len(models):
            return models[int(choice) - 1]["id"]
        cprint("无效选择", Color.RED)


def setup_wizard(provider_override=None):
    cprint("\n" + "=" * 50, Color.DIM)
    cprint("  TermAI 首次配置", Color.BOLD + Color.CYAN)
    cprint("=" * 50, Color.DIM)

    provider_key = provider_override or select_provider()
    provider = PROVIDERS[provider_key]

    # base_url
    if provider_key == "custom":
        base_url = input(f"\nAPI 地址 (如 https://api.example.com/v1): ").strip()
        if not base_url:
            cprint("地址不能为空", Color.RED)
            sys.exit(1)
    else:
        base_url = provider["base_url"]

    # api_key
    cprint(f"\n获取 API Key: {provider['key_hint']}", Color.GRAY)
    api_key = input("API Key: ").strip()
    if not api_key:
        cprint("API Key 不能为空", Color.RED)
        sys.exit(1)

    # model
    model = select_model(provider_key)

    config = {
        "provider": provider_key,
        "base_url": base_url,
        "api_key": api_key,
        "model": model,
    }
    save_config(config)
    cprint("\n✅ 配置已保存!", Color.GREEN)
    return config


# ==================== API 调用 ====================
def chat_stream(config, messages):
    """流式调用 AI API"""
    url = config["base_url"].rstrip("/") + "/chat/completions"
    headers = {
        "Authorization": f"Bearer {config['api_key']}",
        "Content-Type": "application/json",
    }
    data = {
        "model": config["model"],
        "messages": messages,
        "stream": True,
        "temperature": 0.7,
    }

    try:
        resp = requests.post(url, headers=headers, json=data, stream=True, timeout=60)
        resp.raise_for_status()
    except requests.exceptions.HTTPError as e:
        try:
            err = resp.json()
            msg = err.get("error", {}).get("message", str(e))
        except Exception:
            msg = str(e)
        raise RuntimeError(f"API 错误: {msg}")
    except requests.exceptions.ConnectionError:
        raise RuntimeError("网络连接失败，请检查网络或 API 地址")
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
            delta = chunk["choices"][0]["delta"]
            content = delta.get("content", "")
            if content:
                full_content += content
                print(content, end="", flush=True)
        except Exception:
            continue

    print()  # 换行
    return full_content


# ==================== 对话循环 ====================
HELP_TEXT = """
可用命令:
  /help      显示帮助
  /model     切换模型
  /provider  切换提供商
  /clear     清空对话上下文
  /config    重新配置
  /history   查看历史记录
  /exit      退出
"""


def run_interactive(config):
    provider = PROVIDERS.get(config["provider"], {})
    model_name = config["model"]
    for m in provider.get("models", []):
        if m["id"] == config["model"]:
            model_name = m["name"]
            break

    cprint("\n" + "=" * 50, Color.DIM)
    cprint(f"  TermAI v{VERSION}", Color.BOLD + Color.CYAN)
    cprint(f"  提供商: {provider.get('name', config['provider'])}", Color.GREEN)
    cprint(f"  模型: {model_name}", Color.GREEN)
    cprint("=" * 50, Color.DIM)
    cprint("输入 /help 查看命令，/exit 退出\n", Color.GRAY)

    messages = []
    history = load_history()

    while True:
        try:
            user_input = input(f"{Color.CYAN}你:{Color.RESET} ").strip()
        except (KeyboardInterrupt, EOFError):
            cprint("\n再见！", Color.YELLOW)
            break

        if not user_input:
            continue

        # 命令处理
        if user_input.startswith("/"):
            if user_input == "/exit" or user_input == "/quit":
                cprint("再见！", Color.YELLOW)
                break
            elif user_input == "/help":
                cprint(HELP_TEXT, Color.GRAY)
                continue
            elif user_input == "/clear":
                messages = []
                cprint("✅ 上下文已清空", Color.GREEN)
                continue
            elif user_input == "/model":
                new_model = select_model(config["provider"])
                config["model"] = new_model
                save_config(config)
                cprint(f"✅ 已切换到模型: {new_model}", Color.GREEN)
                continue
            elif user_input == "/provider":
                config = setup_wizard()
                messages = []
                cprint("✅ 提供商已切换", Color.GREEN)
                continue
            elif user_input == "/config":
                config = setup_wizard()
                messages = []
                continue
            elif user_input == "/history":
                if history:
                    cprint(f"\n历史对话 ({len(history)} 条):", Color.BOLD)
                    for i, h in enumerate(history[-10:], 1):
                        cprint(f"  {i}. {h[:50]}...", Color.GRAY)
                else:
                    cprint("暂无历史记录", Color.GRAY)
                continue
            else:
                cprint(f"未知命令: {user_input}，输入 /help 查看", Color.RED)
                continue

        # 正常对话
        messages.append({"role": "user", "content": user_input})
        history.append(user_input)
        if len(history) > 100:
            history = history[-100:]
        save_history(history)

        cprint(f"\n{Color.MAGENTA}AI:{Color.RESET} ", end="")
        try:
            reply = chat_stream(config, messages)
            messages.append({"role": "assistant", "content": reply})
        except Exception as e:
            cprint(f"\n❌ {e}", Color.RED)
            messages.pop()  # 移除失败的用户消息
        print()


def run_single_question(config, question):
    """单次提问模式"""
    messages = [{"role": "user", "content": question}]
    try:
        chat_stream(config, messages)
    except Exception as e:
        cprint(f"❌ {e}", Color.RED)
        sys.exit(1)


# ==================== 主程序 ====================
def main():
    parser = argparse.ArgumentParser(
        prog="termai",
        description=f"TermAI v{VERSION} - 终端 AI 助手",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  termai                        # 启动对话
  termai "解释一下量子计算"       # 单次提问
  termai --config               # 重新配置
  termai --provider deepseek    # 指定提供商启动
        """,
    )
    parser.add_argument("question", nargs="*", help="单次提问的问题")
    parser.add_argument("--config", action="store_true", help="重新运行配置向导")
    parser.add_argument("--provider", type=str, help="指定提供商 (openai/deepseek/zhipu/qwen/moonshot/custom)")
    parser.add_argument("-v", "--version", action="version", version=f"termai {VERSION}")

    args = parser.parse_args()

    config = load_config()

    # 需要配置的情况
    if args.config or not config or args.provider:
        if args.provider and args.provider in PROVIDERS:
            config = setup_wizard(provider_override=args.provider)
        else:
            config = setup_wizard()

    # 单次提问
    if args.question:
        question = " ".join(args.question)
        run_single_question(config, question)
        return

    # 交互模式
    run_interactive(config)


if __name__ == "__main__":
    main()
