"""
PyInstaller 打包入口 — 进程内串联所有安装步骤。

与 start.py 的区别：
  start.py → 通过 subprocess 链式调用各 .py 脚本（需要 Python 环境）
  本文件   → 直接 import 各模块的 main() 调用（打包成 exe 后无 Python 也可运行）
"""

import sys
import os

# 确保模块搜索路径正确（PyInstaller 打包后 sys.path 可能不包含脚本目录）
_script_dir = os.path.dirname(os.path.abspath(__file__))
if _script_dir not in sys.path:
    sys.path.insert(0, _script_dir)

import check_node
import install_claudecode
import cancel_verification
import accessing_deepseek


PHASES = [
    ("1/4  Node.js 环境",          check_node.main),
    ("2/4  Claude Code 安装",      install_claudecode.main),
    ("3/4  跳过 Onboarding",       cancel_verification.main),
    ("4/4  DeepSeek API 配置",     accessing_deepseek.main),
]


def main():
    print()
    print("=" * 60)
    print("  Claude Code + DeepSeek 一键安装配置工具")
    print("  (已打包为独立 EXE，无需 Python 环境)")
    print("=" * 60)

    for i, (name, fn) in enumerate(PHASES, 1):
        print(f"\n{'#' * 55}")
        print(f"#  阶段 {name}")
        print(f"{'#' * 55}")

        try:
            # chain=False 关闭 subprocess 链式调用
            ok = fn(chain=False)
        except SystemExit as e:
            # 子模块调用了 sys.exit()（如用户取消输入）
            if e.code == 0:
                ok = True  # 正常退出
            else:
                print(f"\n[✗] 阶段中断 (exit code: {e.code})")
                ok = False
        except Exception as e:
            print(f"\n[✗] 阶段异常: {e}")
            ok = False

        if not ok:
            print(f"\n[✗] 阶段失败: {name}")
            print("  安装流程中断。")
            print()
            input("按回车键退出...")
            sys.exit(1)

    print()
    print("=" * 60)
    print("  [✓] 全部安装配置完成！")
    print("=" * 60)
    print()
    print("  请打开新终端，输入 claude 即可使用。")
    print()
    input("按回车键退出...")


if __name__ == "__main__":
    main()
