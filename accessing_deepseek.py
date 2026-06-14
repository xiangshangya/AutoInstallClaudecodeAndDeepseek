"""
配置 DeepSeek API 作为 Claude Code 的后端。

一、获取 DeepSeek API Key
   - 已有 → 用户输入
   - 没有 → 打开浏览器引导注册、充值、创建 API Key

二、将环境变量写入注册表（用户级别，持久生效）
   ANTHROPIC_BASE_URL           = https://api.deepseek.com/anthropic
   ANTHROPIC_AUTH_TOKEN         = <用户输入的 API Key>
   ANTHROPIC_MODEL              = deepseek-v4-pro[1m]
   ANTHROPIC_DEFAULT_OPUS_MODEL = deepseek-v4-pro[1m]
   ANTHROPIC_DEFAULT_SONNET_MODEL = deepseek-v4-pro[1m]
   ANTHROPIC_DEFAULT_HAIKU_MODEL  = deepseek-v4-flash
   CLAUDE_CODE_SUBAGENT_MODEL   = deepseek-v4-flash
   CLAUDE_CODE_EFFORT_LEVEL     = max
"""

import os
import sys
import subprocess
import webbrowser
import re
import winreg


def run_cmd(cmd, shell=True, timeout=30):
    """运行命令并返回 stdout, stderr, returncode"""
    try:
        result = subprocess.run(
            cmd,
            shell=shell,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return result.stdout.strip(), result.stderr.strip(), result.returncode
    except subprocess.TimeoutExpired:
        return "", "命令执行超时", 1
    except Exception as e:
        return "", str(e), 1


def print_header():
    print("=" * 60)
    print("  DeepSeek API 配置工具（Claude Code 后端）")
    print("=" * 60)


def print_step_section(num, title):
    """打印分隔明确的步骤标题"""
    print(f"\n{'─' * 55}")
    print(f"  [步骤 {num}] {title}")
    print(f"{'─' * 55}")


def get_api_key():
    """
    获取 DeepSeek API Key。先询问是否已有，没有则引导注册获取。
    """
    print_step_section("一", "获取 DeepSeek API Key")

    print("\n[*] Claude Code 需要 DeepSeek API Key 才能使用。")

    while True:
        print()
        answer = input("  你是否已有 DeepSeek API Key？(y/n): ").strip().lower()

        if answer in ("y", "yes"):
            print("\n[*] 请粘贴你的 API Key，然后按回车：")
            print("    （Key 通常以 sk- 开头）")
            api_key = input("  API Key: ").strip()

            if not api_key:
                print("[!] 输入为空，请重新输入。")
                continue
            if not api_key.startswith("sk-"):
                print("[!] 警告: API Key 通常以 sk- 开头，请确认输入是否正确。")
                confirm = input("  确认继续？(y/n): ").strip().lower()
                if confirm not in ("y", "yes"):
                    continue

            print(f"\n[✓] 已获取 API Key: {mask_key(api_key)}")
            return api_key

        elif answer in ("n", "no"):
            # 打开浏览器引导注册
            print("\n[*] 即将在浏览器中打开 DeepSeek 平台...")
            print("    请按以下步骤操作：")
            print()
            print("    1. 注册账号（已有账号则直接登录）")
            print("    2. 点击充值，进入充值界面，建议充值至少 1 元人民币")
            print("    3. 进入 API keys 页面，点击'创建 API key'")
            print("    4. 昵称可以随便填写，确认后复制生成的 Key")
            print()

            input("  按回车键打开 DeepSeek 平台...")

            try:
                webbrowser.open("https://platform.deepseek.com/")
                print("[✓] 浏览器已打开 https://platform.deepseek.com/")
            except Exception as e:
                print(f"[!] 自动打开浏览器失败: {e}")
                print("    请手动在浏览器中打开: https://platform.deepseek.com/")

            print("\n  完成上述步骤后，将 API Key 粘贴到下方。")
            api_key = input("  API Key: ").strip()

            if not api_key:
                print("[!] 输入为空，操作取消。")
                sys.exit(1)
            if not api_key.startswith("sk-"):
                print("[!] 警告: API Key 通常以 sk- 开头。")
                confirm = input("  确认使用此 Key？(y/n): ").strip().lower()
                if confirm not in ("y", "yes"):
                    print("[*] 操作取消。")
                    sys.exit(1)

            print(f"\n[✓] 已获取 API Key: {mask_key(api_key)}")
            return api_key

        else:
            print("[!] 请输入 y 或 n。")


def mask_key(key):
    """遮掩 API Key 中间部分，仅显示前7后4字符"""
    if len(key) <= 12:
        return key[:4] + "****"
    return key[:7] + "****" + key[-4:]


def set_user_env_var(name, value):
    """
    使用 winreg 直接将环境变量写入 HKCU\Environment（持久生效）。
    不需要通过 shell，彻底避免字符转义问题。
    返回是否成功。
    """
    try:
        key = winreg.OpenKeyEx(
            winreg.HKEY_CURRENT_USER,
            r"Environment",
            0,
            winreg.KEY_SET_VALUE,
        )
        winreg.SetValueEx(key, name, 0, winreg.REG_SZ, value)
        winreg.CloseKey(key)
        # 同时更新当前进程环境
        os.environ[name] = value
        return True
    except PermissionError:
        print(f"    [!] 权限不足，无法写入注册表: {name}")
        return False
    except Exception as e:
        print(f"    [!] 写入失败 {name}: {e}")
        return False


def check_existing_env():
    """检查是否已有 DeepSeek 相关环境变量（注册表 + 当前进程）"""
    print_step_section("零", "检查现有配置")
    existing = {}
    keys_to_check = [
        "ANTHROPIC_BASE_URL",
        "ANTHROPIC_AUTH_TOKEN",
        "ANTHROPIC_MODEL",
        "ANTHROPIC_DEFAULT_OPUS_MODEL",
        "ANTHROPIC_DEFAULT_SONNET_MODEL",
        "ANTHROPIC_DEFAULT_HAIKU_MODEL",
        "CLAUDE_CODE_SUBAGENT_MODEL",
        "CLAUDE_CODE_EFFORT_LEVEL",
    ]
    for key in keys_to_check:
        # 优先从注册表读取（持久存储）
        val = read_env_from_registry(key)
        if not val:
            # 回退到当前进程环境
            val = os.environ.get(key, "")
        if val:
            existing[key] = val

    if existing:
        print("\n[!] 检测到以下已有环境变量：")
        for k, v in existing.items():
            if "TOKEN" in k or "AUTH" in k:
                v = mask_key(v)
            print(f"    {k} = {v}")
        print()
        overwrite = input("  是否覆盖这些配置？(y/n，默认 n): ").strip().lower()
        if overwrite not in ("y", "yes"):
            print("[*] 保留现有配置，跳过环境变量设置。")
            return False
    else:
        print("[*] 未检测到已有 DeepSeek 环境变量。")

    return True


def set_all_env_vars(api_key):
    """设置所有 DeepSeek 相关的用户环境变量"""
    print_step_section("二", "设置环境变量（持久写入注册表）")

    env_vars = {
        "ANTHROPIC_BASE_URL": "https://api.deepseek.com/anthropic",
        "ANTHROPIC_AUTH_TOKEN": api_key,
        "ANTHROPIC_MODEL": "deepseek-v4-pro[1m]",
        "ANTHROPIC_DEFAULT_OPUS_MODEL": "deepseek-v4-pro[1m]",
        "ANTHROPIC_DEFAULT_SONNET_MODEL": "deepseek-v4-pro[1m]",
        "ANTHROPIC_DEFAULT_HAIKU_MODEL": "deepseek-v4-flash",
        "CLAUDE_CODE_SUBAGENT_MODEL": "deepseek-v4-flash",
        "CLAUDE_CODE_EFFORT_LEVEL": "max",
    }

    print("\n[*] 即将设置以下环境变量（用户级别，持久生效）：\n")

    success_count = 0

    for name, value in env_vars.items():
        if "TOKEN" in name or "AUTH" in name:
            display_val = mask_key(value)
        else:
            display_val = value

        success = set_user_env_var(name, value)
        if success:
            print(f"  [✓] {name} = {display_val}")
            success_count += 1
        else:
            print(f"  [✗] {name} 设置失败")

    print(f"\n[*] 成功设置 {success_count}/{len(env_vars)} 个环境变量。")
    return success_count == len(env_vars)


def read_env_from_registry(name):
    """用 winreg 从 HKCU\Environment 读取环境变量值"""
    try:
        key = winreg.OpenKeyEx(
            winreg.HKEY_CURRENT_USER,
            r"Environment",
            0,
            winreg.KEY_READ,
        )
        value, _ = winreg.QueryValueEx(key, name)
        winreg.CloseKey(key)
        return value
    except FileNotFoundError:
        return None
    except Exception:
        return None


def verify_settings(api_key):
    """验证环境变量是否正确写入注册表"""
    print_step_section("三", "验证配置")

    print("\n[*] 从注册表读取验证...")

    # 验证 AUTH_TOKEN
    stored_token = read_env_from_registry("ANTHROPIC_AUTH_TOKEN")
    if stored_token is not None:
        if stored_token == api_key:
            print("  [✓] ANTHROPIC_AUTH_TOKEN 验证通过")
        else:
            print("  [!] ANTHROPIC_AUTH_TOKEN 值与输入不匹配")
    else:
        print("  [!] 未在注册表中找到 ANTHROPIC_AUTH_TOKEN")

    # 验证 BASE_URL
    stored_url = read_env_from_registry("ANTHROPIC_BASE_URL")
    if stored_url is not None and "api.deepseek.com" in stored_url:
        print("  [✓] ANTHROPIC_BASE_URL 验证通过")
    elif stored_url is not None:
        print(f"  [!] ANTHROPIC_BASE_URL 值异常: {stored_url}")
    else:
        print("  [!] 未在注册表中找到 ANTHROPIC_BASE_URL")

    # 验证 MODEL
    stored_model = read_env_from_registry("ANTHROPIC_MODEL")
    if stored_model is not None:
        print(f"  [✓] ANTHROPIC_MODEL = {stored_model}")

    print("\n[!] 注意: 环境变量已写入注册表，但当前终端可能尚未刷新。")
    print("    新打开的终端会自动加载这些变量。")


def print_final_instructions():
    """打印最终使用说明"""
    print(f"\n{'=' * 60}")
    print("  配置完成！")
    print(f"{'=' * 60}")
    print()
    print("  下一步：")
    print("    1. 打开一个新的终端窗口（CMD 或 PowerShell）")
    print("    2. 输入 claude 启动 Claude Code")
    print("    3. 它将自动使用 DeepSeek 作为后端模型")
    print()
    print("  模型映射：")
    print("    Opus / Sonnet / 默认 → deepseek-v4-pro[1m]")
    print("    Haiku / SubAgent     → deepseek-v4-flash")
    print("    Effort Level         → max")
    print()
    print("  验证环境变量（在新终端中运行）：")
    print('    echo %ANTHROPIC_BASE_URL%')
    print('    echo %ANTHROPIC_MODEL%')
    print()
    print("  ── 常见问题 ──")
    print()
    print("  如果运行时提示：")
    print("    '无法加载文件 claude.ps1，因为在此系统上禁止运行脚本'")
    print()
    print("  解决方法：以管理员身份打开 PowerShell，执行：")
    print("    Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned")
    print("  然后关闭并重新打开终端，再运行 claude。")
    print()


def main(chain=False):
    print_header()

    # 检查现有配置
    should_continue = check_existing_env()
    if not should_continue:
        print("\n[*] 已跳过配置，现有环境变量保持不变。")
        print_final_instructions()
        return True

    # 获取 API Key
    api_key = get_api_key()

    # 设置环境变量
    set_all_env_vars(api_key)

    # 验证
    verify_settings(api_key)

    # 结束
    print_final_instructions()
    return True


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
