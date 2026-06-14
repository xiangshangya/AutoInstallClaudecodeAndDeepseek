"""
使用 PyInstaller 打包项目为单个 EXE 文件。

前提：pip install pyinstaller

输出：dist/ClaudeCode_DeepSeek_Setup.exe
"""

import subprocess
import sys
import os
import shutil


def check_pyinstaller():
    """检查 PyInstaller 是否已安装"""
    try:
        import PyInstaller
        return True
    except ImportError:
        return False


def install_pyinstaller():
    """安装 PyInstaller"""
    print("[*] 正在安装 PyInstaller...")
    result = subprocess.run(
        [sys.executable, "-m", "pip", "install", "pyinstaller"],
        capture_output=False,
    )
    return result.returncode == 0


def clean_dist():
    """清理旧的打包产物"""
    for d in ["dist", "build"]:
        if os.path.exists(d):
            print(f"[*] 清理 {d}/ ...")
            shutil.rmtree(d)
    spec = "bundle_main.spec"
    if os.path.exists(spec):
        os.remove(spec)


def build():
    """运行 PyInstaller 打包"""
    print("=" * 55)
    print("  PyInstaller 打包工具")
    print("=" * 55)

    # 切换到项目目录
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)

    # 检查 PyInstaller
    if not check_pyinstaller():
        print("[!] 未安装 PyInstaller")
        if not install_pyinstaller():
            print("[✗] PyInstaller 安装失败")
            sys.exit(1)

    # 清理
    clean_dist()

    # PyInstaller 参数
    exe_name = "ClaudeCode_DeepSeek_Setup"

    cmd = [
        sys.executable,
        "-m", "PyInstaller",
        "--onefile",
        "--console",
        f"--name={exe_name}",
        "--clean",
        "--noconfirm",
        # 添加图标（如果有的话）
        # "--icon=icon.ico",
        # 入口文件
        "bundle_main.py",
    ]

    print(f"\n[*] 开始打包...")
    print(f"[*] 命令: {' '.join(cmd)}")
    print()

    result = subprocess.run(cmd, cwd=script_dir)

    if result.returncode != 0:
        print(f"\n[✗] 打包失败 (exit code: {result.returncode})")
        sys.exit(1)

    # 检查输出
    exe_path = os.path.join(script_dir, "dist", f"{exe_name}.exe")
    if os.path.exists(exe_path):
        size_mb = os.path.getsize(exe_path) / (1024 * 1024)
        print(f"\n[✓] 打包成功！")
        print(f"    文件: {exe_path}")
        print(f"    大小: {size_mb:.1f} MB")
    else:
        print(f"\n[✗] 未找到输出文件: {exe_path}")
        sys.exit(1)


if __name__ == "__main__":
    build()
