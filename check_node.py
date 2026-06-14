"""
检查 Windows 系统 Node.js 环境
- 无 Node.js → 使用官方源安装最新 LTS
- 版本 < 18.0.0 → 卸载后安装最新 LTS
- 版本 >= 18.0.0 → 提示版本有效

链式调用: 成功后自动运行 install_claudecode.py
"""

import subprocess
import sys
import re
import os
import urllib.request
import json
import tempfile
import shutil
import platform

# ============================================================
# 链式调用: 下一个脚本
# ============================================================
CHAIN_NEXT = "install_claudecode.py"


def run_cmd(cmd, shell=True, timeout=30):
    """运行命令并返回 stdout"""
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


def get_node_version():
    """获取当前 Node.js 版本，返回 (major, minor, patch, full_string) 或 None"""
    stdout, stderr, rc = run_cmd("node --version")
    if rc != 0 or not stdout:
        return None
    # 格式: v18.17.0 或 v20.10.0
    match = re.match(r"v?(\d+)\.(\d+)\.(\d+)", stdout)
    if match:
        return (
            int(match.group(1)),
            int(match.group(2)),
            int(match.group(3)),
            stdout.strip(),
        )
    return None


def get_latest_lts_info():
    """从 Node.js 官方 API 获取最新 LTS 版本信息"""
    print("[*] 正在从 nodejs.org 获取最新 LTS 版本信息...")
    try:
        url = "https://nodejs.org/dist/index.json"
        req = urllib.request.Request(url, headers={"User-Agent": "Python"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        # 找到最新的 LTS 版本
        for entry in data:
            if entry.get("lts"):
                version = entry["version"]  # e.g. "v22.12.0"
                return version.lstrip("v"), version
        # 如果没找到 LTS，返回最新稳定版
        if data:
            version = data[0]["version"]
            return version.lstrip("v"), version
    except Exception as e:
        print(f"[!] 获取版本信息失败: {e}")
    return None, None


def get_download_url(version_str):
    """根据版本号生成 Windows MSI 下载链接"""
    # 检测系统架构
    arch = platform.machine().lower()
    if arch in ("amd64", "x86_64"):
        arch = "x64"
    elif arch in ("arm64", "aarch64"):
        arch = "arm64"
    else:
        arch = "x86"

    url = f"https://nodejs.org/dist/{version_str}/node-{version_str}-{arch}.msi"
    return url


def check_winget():
    """检查 winget 是否可用"""
    stdout, stderr, rc = run_cmd("winget --version")
    return rc == 0


def install_via_winget():
    """通过 winget 安装 Node.js LTS"""
    print("[*] 使用 winget 安装 Node.js LTS...")
    stdout, stderr, rc = run_cmd(
        "winget install OpenJS.NodeJS.LTS --silent --accept-package-agreements --accept-source-agreements",
        timeout=300,
    )
    if rc == 0:
        print("[+] winget 安装完成")
        return True
    else:
        print(f"[!] winget 安装失败: {stderr or stdout}")
        return False


def uninstall_via_winget():
    """通过 winget 卸载 Node.js"""
    print("[*] 尝试通过 winget 卸载旧版本 Node.js...")
    # winget 卸载
    cmds = [
        "winget uninstall OpenJS.NodeJS --silent --accept-source-agreements",
        "winget uninstall OpenJS.NodeJS.LTS --silent --accept-source-agreements",
        "winget uninstall Node.js --silent --accept-source-agreements",
    ]
    for cmd in cmds:
        stdout, stderr, rc = run_cmd(cmd, timeout=120)
        if rc == 0:
            print("[+] winget 卸载完成")
            return True
    print("[!] winget 卸载未能完成，将尝试覆盖安装")
    return False


def install_via_msi(version_str):
    """下载 MSI 安装包并静默安装"""
    url = get_download_url(version_str)
    print(f"[*] 下载地址: {url}")

    temp_dir = tempfile.gettempdir()
    msi_path = os.path.join(temp_dir, f"node-{version_str}-setup.msi")

    # 下载
    print(f"[*] 正在下载 Node.js {version_str}...")
    try:
        def progress_hook(block_num, block_size, total_size):
            downloaded = block_num * block_size
            if total_size > 0:
                percent = min(100, downloaded * 100 // total_size)
                print(f"\r[*] 下载进度: {percent}%", end="", flush=True)

        urllib.request.urlretrieve(url, msi_path, reporthook=progress_hook)
        print("\n[+] 下载完成")
    except Exception as e:
        print(f"\n[!] 下载失败: {e}")
        return False

    # 静默安装
    print("[*] 正在安装 Node.js（静默模式）...")
    install_cmd = f'msiexec /i "{msi_path}" /quiet /norestart'
    stdout, stderr, rc = run_cmd(install_cmd, timeout=300)

    if rc == 0 or rc == 3010:  # 3010 = 需要重启
        print("[+] 安装完成" + ("（可能需要重启生效）" if rc == 3010 else ""))
        # 更新当前进程的 PATH
        os.environ["PATH"] = (
            r"C:\Program Files\nodejs;" + os.environ.get("PATH", "")
        )
        return True
    else:
        print(f"[!] 安装失败 (exit code: {rc})")
        if stderr:
            print(f"    {stderr}")
        return False


def refresh_env_path():
    """刷新当前进程的环境变量 PATH"""
    # 从注册表读取最新的系统 PATH
    try:
        stdout, _, rc = run_cmd(
            'reg query "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Environment" /v PATH',
            timeout=10,
        )
        if rc == 0:
            # 从输出中提取 PATH 值
            match = re.search(r"PATH\s+REG_(?:EXPAND_)?SZ\s+(.+)", stdout.strip())
            if match:
                system_path = match.group(1).strip()
                # 合并到当前进程环境
                current_path = os.environ.get("PATH", "")
                os.environ["PATH"] = f"{
                    r'C:\Program Files\nodejs'};{system_path}"
    except Exception:
        pass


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
    print("=" * 55)
    print("  Windows Node.js 环境检查工具")
    print("=" * 55)

    # 1. 检查当前 Node.js 版本
    version_info = get_node_version()

    if version_info is None:
        print("\n[!] 未检测到 Node.js")
    else:
        major, minor, patch, full = version_info
        print(f"\n[*] 当前 Node.js 版本: {full}")
        print(f"[*] 主版本号: {major}.{minor}.{patch}")

        if major >= 18:
            print(f"\n[✓] Node.js 版本 >= 18.0.0，当前版本有效，无需更新。")
            print("\n" + "=" * 55)
            print("  检查完成")
            print("=" * 55)
            if chain:
                run_next()
            return True

        print(f"\n[!] 版本 {full} < 18.0.0，需要升级。")

    # 2. 获取最新 LTS 版本
    lts_ver, lts_full = get_latest_lts_info()
    if lts_ver is None:
        print("[!] 无法获取最新 LTS 版本信息，使用预设版本 v22.12.0")
        lts_ver = "22.12.0"
        lts_full = "v22.12.0"

    print(f"[*] 最新 LTS 版本: {lts_full}")

    # 3. 卸载旧版本（如果存在）
    if version_info is not None:
        print("\n[*] 正在卸载旧版本 Node.js...")
        if check_winget():
            uninstall_via_winget()
        else:
            print("[*] winget 不可用，跳过卸载，将直接覆盖安装")

    # 4. 安装最新 LTS
    print(f"\n[*] 开始安装 Node.js {lts_full}...")

    installed = False

    # 优先使用 winget
    if check_winget():
        installed = install_via_winget()

    # winget 失败则下载 MSI
    if not installed:
        print("[*] 改用 MSI 安装包方式...")
        installed = install_via_msi(lts_ver)

    if not installed:
        print("\n[✗] 自动安装失败，请手动安装：")
        print(f"    下载地址: {get_download_url(lts_ver)}")
        return False

    # 5. 刷新环境变量并验证
    print("\n[*] 刷新环境变量...")
    refresh_env_path()

    # 尝试找到新安装的 node
    new_version = get_node_version()
    if new_version is None:
        # 尝试显式路径
        node_exe = r"C:\Program Files\nodejs\node.exe"
        if os.path.exists(node_exe):
            stdout, _, rc = run_cmd(f'"{node_exe}" --version')
            if rc == 0:
                new_version_str = stdout.strip()
                match = re.match(r"v?(\d+)\.(\d+)\.(\d+)", new_version_str)
                if match:
                    new_version = (
                        int(match.group(1)),
                        int(match.group(2)),
                        int(match.group(3)),
                        new_version_str,
                    )

    if new_version:
        major, minor, patch, full = new_version
        print(f"\n[✓] 安装成功！当前 Node.js 版本: {full}")
        if major >= 18:
            print("[✓] 版本满足 >= 18.0.0 的要求")
        else:
            print(f"[!] 警告: 安装的版本 {full} 仍低于 18.0.0，请检查")
    else:
        print("\n[!] 安装似乎已完成，但无法在当前终端中检测到 node。")
        print("    请重新打开终端后运行 node --version 验证。")

    print("\n" + "=" * 55)
    print("  检查完成")
    print("=" * 55)

    # 链式调用下一个脚本
    if chain:
        run_next()
    return True


if __name__ == "__main__":
    sys.exit(0 if main(chain=True) else 1)
