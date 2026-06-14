"""
安装 Claude Code CLI 工具（固定版本）
- 检查 npm 是否可用
- 检查 Claude Code 是否已安装
- 未安装或版本不匹配 → npm install -g @anthropic-ai/claude-code@{TARGET_VERSION}
- 验证安装结果

链式调用: 成功后自动运行 cancel_verification.py
"""

import subprocess
import sys
import re
import os
import platform

# ============================================================
# 目标版本：固定安装此版本
# ============================================================
TARGET_VERSION = "2.1.173"
PACKAGE_NAME = "@anthropic-ai/claude-code"

# ============================================================
# 链式调用: 下一个脚本
# ============================================================
CHAIN_NEXT = "cancel_verification.py"


def run_cmd(cmd, shell=True, timeout=60):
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


def check_npm():
    """检查 npm 是否可用，返回版本字符串或 None"""
    stdout, stderr, rc = run_cmd("npm --version")
    if rc == 0 and stdout:
        return stdout.strip()
    return None


def check_node():
    """检查 node 是否可用"""
    stdout, stderr, rc = run_cmd("node --version")
    if rc == 0 and stdout:
        return stdout.strip()
    return None


def get_claude_version():
    """获取当前安装的 Claude Code 版本，返回版本字符串或 None"""
    stdout, stderr, rc = run_cmd("claude --version", timeout=30)
    if rc == 0 and stdout:
        # 格式可能是 "v1.2.3" 或 "1.2.3" 或包含其他文字
        match = re.search(r"(\d+\.\d+\.\d+)", stdout)
        if match:
            return match.group(1)
        return stdout.strip()
    # 有些版本 stderr 中也可能包含版本信息
    combined = f"{stdout} {stderr}"
    match = re.search(r"(\d+\.\d+\.\d+)", combined)
    if match:
        return match.group(1)
    return None


def get_claude_path():
    """查找 claude 命令的完整路径"""
    stdout, stderr, rc = run_cmd("where claude", timeout=10)
    if rc == 0 and stdout:
        paths = stdout.strip().split("\n")
        return paths[0].strip()
    return None


def get_npm_global_prefix():
    """获取 npm 全局安装路径"""
    stdout, stderr, rc = run_cmd("npm config get prefix")
    if rc == 0 and stdout:
        return stdout.strip()
    return None


def check_target_version_exists():
    """检查目标版本是否存在于 npm registry"""
    print(f"[*] 验证目标版本 {TARGET_VERSION} 是否存在于 npm registry...")
    stdout, stderr, rc = run_cmd(
        f"npm view {PACKAGE_NAME}@{TARGET_VERSION} version",
        timeout=30,
    )
    if rc == 0 and stdout.strip() == TARGET_VERSION:
        print(f"[✓] 版本 {TARGET_VERSION} 存在于 registry")
        return True
    print(f"[!] 警告: 无法确认版本 {TARGET_VERSION} 是否存在，将尝试安装")
    return False


def install_claude_code():
    """通过 npm 全局安装固定版本的 Claude Code"""
    print(f"[*] 正在安装 Claude Code v{TARGET_VERSION}（全局安装）...")
    print(f"[*] 执行: npm install -g {PACKAGE_NAME}@{TARGET_VERSION}")
    print("[*] 这可能需要几分钟，请耐心等待...")

    stdout, stderr, rc = run_cmd(
        f"npm install -g {PACKAGE_NAME}@{TARGET_VERSION}",
        timeout=300,
    )

    if rc == 0:
        print("[+] Claude Code 安装成功")
        return True
    else:
        print(f"[!] 安装失败 (exit code: {rc})")
        if stdout:
            print(f"    stdout: {stdout[:500]}")
        if stderr:
            # 过滤掉 npm 常见的 warn 信息
            error_lines = [l for l in stderr.split("\n") if "ERR" in l.upper() or "error" in l.lower()]
            if error_lines:
                for line in error_lines[:10]:
                    print(f"    {line}")
            else:
                print(f"    {stderr[:500]}")
        return False


def reinstall_claude_code():
    """先卸载再重装 Claude Code（用于版本切换）"""
    print(f"[*] 当前版本不是 {TARGET_VERSION}，正在重装...")
    print("[*] 先卸载现有版本...")
    stdout, stderr, rc = run_cmd(
        f"npm uninstall -g {PACKAGE_NAME}",
        timeout=120,
    )
    # 卸载不管成功失败都继续安装
    print("[*] 重新安装目标版本...")
    return install_claude_code()


def refresh_env_path():
    """刷新当前进程的 PATH 环境变量，确保能找到 npm 全局安装的命令"""
    try:
        # 从注册表读取系统 PATH
        stdout, _, rc = run_cmd(
            'reg query "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Environment" /v PATH',
            timeout=10,
        )
        if rc == 0:
            match = re.search(r"PATH\s+REG_(?:EXPAND_)?SZ\s+(.+)", stdout.strip())
            if match:
                system_path = match.group(1).strip()
                os.environ["PATH"] = system_path + ";" + os.environ.get("PATH", "")

        # 也加入用户 PATH
        stdout2, _, rc2 = run_cmd(
            'reg query "HKCU\\Environment" /v PATH',
            timeout=10,
        )
        if rc2 == 0:
            match2 = re.search(r"PATH\s+REG_(?:EXPAND_)?SZ\s+(.+)", stdout2.strip())
            if match2:
                user_path = match2.group(1).strip()
                current = os.environ.get("PATH", "")
                if user_path not in current:
                    os.environ["PATH"] = user_path + ";" + current
    except Exception:
        pass

    # 添加常见的 npm 全局 bin 路径
    extra_paths = [
        os.path.join(os.environ.get("APPDATA", ""), "npm"),
        r"C:\Program Files\nodejs",
    ]
    npm_prefix = get_npm_global_prefix()
    if npm_prefix:
        extra_paths.append(npm_prefix)
        # Windows 上 npm 全局命令通常在 prefix 目录下
        # 或者在 prefix/Scripts 下（如果 prefix 是用户目录）
        if os.name == "nt":
            extra_paths.append(npm_prefix)

    current_path = os.environ.get("PATH", "")
    for p in extra_paths:
        if p and os.path.isdir(p) and p not in current_path:
            os.environ["PATH"] = p + ";" + current_path


def fix_powershell_policy():
    """
    PowerShell 默认 Restricted 策略会禁止运行 .ps1 脚本，
    导致 claude 命令无法执行。设置为 RemoteSigned（当前用户），
    允许本地脚本和签名远程脚本运行。

    注意：必须直接调用 powershell.exe 而不能通过 cmd.exe，
          否则引号会被 cmd 破坏导致命令无效。
    """
    print("\n[*] 检查 PowerShell 执行策略...")

    # 直接调用 powershell.exe，不走 cmd shell（避免引号转义问题）
    try:
        result = subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-Command",
                "Get-ExecutionPolicy -Scope CurrentUser",
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
        current_policy = result.stdout.strip() if result.returncode == 0 else ""
    except Exception:
        current_policy = ""

    print(f"[*] 当前 CurrentUser 策略: {current_policy or '(未设置)'}")

    if current_policy in ("RemoteSigned", "Unrestricted", "Bypass"):
        print("[✓] 执行策略已允许脚本运行，无需修改。")
        return True

    # 需要修改
    print("[*] 正在设置为 RemoteSigned...")
    try:
        result = subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-Command",
                "Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser -Force",
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
        if result.returncode == 0:
            print("[✓] 执行策略已设置为 RemoteSigned（当前用户）")
            return True
        else:
            stderr = result.stderr.strip()
            print(f"[!] 自动设置失败，请以管理员身份运行 PowerShell 并执行：")
            print("    Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser")
            if stderr:
                print(f"    错误: {stderr[:300]}")
            return False
    except Exception as e:
        print(f"[!] 执行失败: {e}")
        return False


def verify_installation():
    """运行 claude --version 检查安装是否成功"""
    # 先刷新 PATH
    refresh_env_path()

    # 直接运行 claude --version
    stdout, stderr, rc = run_cmd("claude --version", timeout=30)
    if rc == 0 and stdout:
        print(f"[✓] 安装成功！")
        print(f"    claude --version → {stdout.strip()}")
        return True

    # 如果命令行找不到，尝试显式路径
    claude_path = get_claude_path()
    if claude_path and os.path.exists(claude_path):
        stdout, _, rc = run_cmd(f'"{claude_path}" --version', timeout=10)
        if rc == 0 and stdout:
            print(f"[✓] 安装成功！")
            print(f"    {claude_path} --version → {stdout.strip()}")
            return True

    # 失败时打印诊断信息
    if stderr:
        print(f"[!] stderr: {stderr[:300]}")
    return False


def get_install_suggestion():
    """获取安装建议（需要管理员权限等情况）"""
    npm_prefix = get_npm_global_prefix()
    if npm_prefix:
        # 检查是否需要管理员权限
        if npm_prefix.startswith(r"C:\Program Files"):
            return (
                "提示: npm 全局路径在系统目录 ({})，可能需要管理员权限。\n"
                "如果安装失败，请以管理员身份运行终端，或修改 npm 全局路径：\n"
                "  npm config set prefix \"%APPDATA%\\npm\"".format(npm_prefix)
            )
    return ""


def print_header():
    """打印标题头"""
    print("=" * 55)
    print("  Claude Code CLI 安装工具")
    print("  npm: @anthropic-ai/claude-code")
    print("=" * 55)


def print_footer():
    """打印结束分隔线"""
    print("\n" + "=" * 55)
    print("  安装流程完成")
    print("=" * 55)


def run_next():
    """链式调用: 运行下一个脚本"""
    if CHAIN_NEXT is None:
        return
    script_dir = os.path.dirname(os.path.abspath(__file__))
    next_path = os.path.join(script_dir, CHAIN_NEXT)
    if not os.path.exists(next_path):
        print(f"[!] 找不到下一个脚本: {next_path}")
        return
    print(f"\n{'#' * 55}")
    print(f"#  自动进入下一步: {CHAIN_NEXT}")
    print(f"{'#' * 55}")
    result = subprocess.run([sys.executable, next_path], cwd=script_dir)
    if result.returncode != 0:
        print(f"\n[!] {CHAIN_NEXT} 异常退出 (exit code: {result.returncode})")


def main(chain=True):
    print_header()
    print(f"\n[*] 目标版本: {PACKAGE_NAME}@{TARGET_VERSION}")

    # 1. 检查 Node.js 环境
    print("\n[步骤 1/4] 检查 Node.js 环境...")
    node_ver = check_node()
    if node_ver is None:
        print("[✗] 未检测到 Node.js！")
        print("    请先运行 check_node.py 安装 Node.js，然后再运行本脚本。")
        print("    或者访问 https://nodejs.org 下载安装。")
        return False
    print(f"[✓] Node.js 版本: {node_ver}")

    # 2. 检查 npm
    print("\n[步骤 2/4] 检查 npm...")
    npm_ver = check_npm()
    if npm_ver is None:
        print("[✗] 未检测到 npm！请检查 Node.js 安装是否完整。")
        return False
    print(f"[✓] npm 版本: {npm_ver}")

    # 3. 检查 Claude Code 当前状态
    print("\n[步骤 3/4] 检查 Claude Code 安装状态...")
    current_version = get_claude_version()

    need_install = False

    if current_version:
        print(f"[*] 当前已安装 Claude Code 版本: {current_version}")
        print(f"[*] 目标版本: {TARGET_VERSION}")

        if current_version == TARGET_VERSION:
            print(f"[✓] Claude Code 已是目标版本 v{TARGET_VERSION}，无需安装。")
            print_footer()
            if chain:
                run_next()
            return True
        else:
            print(f"[!] 版本不匹配: {current_version} → {TARGET_VERSION}，需要重装。")
            need_install = True
    else:
        print("[!] 未检测到 Claude Code")
        suggestion = get_install_suggestion()
        if suggestion:
            print(suggestion)
        need_install = True

    if not need_install:
        print_footer()
        return True

    # 4. 安装目标版本
    print(f"\n[步骤 4/4] 安装 Claude Code v{TARGET_VERSION}...")

    # 如果已安装其他版本，先卸载
    if current_version:
        if not reinstall_claude_code():
            print("\n[✗] 重装失败，请手动执行：")
            print(f"    npm uninstall -g {PACKAGE_NAME}")
            print(f"    npm install -g {PACKAGE_NAME}@{TARGET_VERSION}")
            return False
    else:
        if not install_claude_code():
            print("\n[✗] 安装失败，请手动执行：")
            print(f"    npm install -g {PACKAGE_NAME}@{TARGET_VERSION}")
            print("    或参考文档: https://docs.anthropic.com/en/docs/claude-code")
            return False

    # 5. 验证安装（仅运行 claude --version，不启动交互式 claude）
    print("\n[*] 验证安装（claude --version）...")
    if verify_installation():
        version = get_claude_version()
        if version and version != TARGET_VERSION:
            print(f"    [!] 注意: 运行版本 {version} ≠ 目标版本 {TARGET_VERSION}")
    else:
        print("\n[✗] 验证失败，无法执行 claude --version。")
        print("    请重新打开终端后运行 claude --version 检查。")
        npm_prefix = get_npm_global_prefix()
        if npm_prefix:
            print(f"    npm 全局路径: {npm_prefix}")

    # 6. 修复 PowerShell 执行策略（否则 claude.ps1 被禁止运行）
    fix_powershell_policy()

    print_footer()

    # 链式调用下一个脚本
    if chain:
        run_next()
    return True


if __name__ == "__main__":
    sys.exit(0 if main(chain=True) else 1)
