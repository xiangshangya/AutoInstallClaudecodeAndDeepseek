"""
一键启动脚本：按顺序自动安装配置 Claude Code + DeepSeek。

调用链：
  start.py
    → check_node.py          (检查/安装 Node.js)
    → install_claudecode.py  (安装 Claude Code CLI)
    → cancel_verification.py (跳过首次 onboarding)
    → accessing_deepseek.py  (配置 DeepSeek API 环境变量)
"""

import subprocess
import sys
import os


def run_script(script_name):
    """运行同级目录下的 Python 脚本"""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    script_path = os.path.join(script_dir, script_name)

    print(f"\n{'#' * 55}")
    print(f"#  启动: {script_name}")
    print(f"{'#' * 55}")

    result = subprocess.run(
        [sys.executable, script_path],
        cwd=script_dir,
    )
    return result.returncode


def main():
    print("=" * 60)
    print("  Claude Code + DeepSeek 一键安装配置工具")
    print("=" * 60)
    print("\n  流程：Node.js → Claude Code → 跳过验证 → DeepSeek 配置")
    print()

    # 只调用第一个，后续由每个脚本内部链式调用
    exit_code = run_script("check_node.py")

    if exit_code != 0:
        print(f"\n[✗] 安装流程中断（退出码: {exit_code}）")
    else:
        print(f"\n{'=' * 60}")
        print("  全部安装配置完成！")
        print(f"{'=' * 60}")

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
