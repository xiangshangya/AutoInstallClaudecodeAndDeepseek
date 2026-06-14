r"""
跳过 Claude Code 首次启动的 onboarding 验证。
读取 C:\Users\{用户名}\.claude.json，设置 hasCompletedOnboarding = true。
文件不存在则创建，已存在则合并修改。

链式调用: 成功后自动运行 accessing_deepseek.py
"""

import os
import sys
import json
import subprocess


# ============================================================
# 配置
# ============================================================
CLAUDE_CONFIG_FILENAME = ".claude.json"
ONBOARDING_KEY = "hasCompletedOnboarding"

# ============================================================
# 链式调用: 下一个脚本
# ============================================================
CHAIN_NEXT = "accessing_deepseek.py"


def get_config_path():
    """获取 .claude.json 的完整路径"""
    home = os.path.expanduser("~")
    return os.path.join(home, CLAUDE_CONFIG_FILENAME)


def read_config(path):
    """读取现有配置文件，返回 dict 或 None"""
    if not os.path.exists(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            content = f.read().strip()
            if not content:
                return {}
            return json.loads(content)
    except json.JSONDecodeError as e:
        print(f"[!] JSON 解析失败: {e}")
        print("[*] 将备份原文件并重新创建...")
        backup = path + ".backup"
        try:
            os.rename(path, backup)
            print(f"[*] 已备份到: {backup}")
        except Exception:
            pass
        return None
    except Exception as e:
        print(f"[!] 读取配置文件失败: {e}")
        return None


def write_config(path, data):
    """写入配置文件"""
    try:
        # 确保目录存在
        dirname = os.path.dirname(path)
        if dirname and not os.path.exists(dirname):
            os.makedirs(dirname, exist_ok=True)

        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write("\n")
        return True
    except PermissionError:
        print(f"[✗] 权限不足，无法写入: {path}")
        return False
    except Exception as e:
        print(f"[✗] 写入失败: {e}")
        return False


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
    print("  Claude Code Onboarding 跳过工具")
    print("=" * 55)

    config_path = get_config_path()
    print(f"\n[*] 配置文件路径: {config_path}")

    # 读取现有配置
    config = read_config(config_path)

    if config is None:
        print("[*] 配置文件不存在或损坏，将新建")
        config = {}
    else:
        existing = config.get(ONBOARDING_KEY)
        print(f"[*] 当前 {ONBOARDING_KEY} = {existing}")

    # 检查是否已经设置
    if config.get(ONBOARDING_KEY) is True:
        print(f"\n[✓] {ONBOARDING_KEY} 已为 true，无需修改。")
        print("\n" + "=" * 55)
        print("  完成")
        print("=" * 55)
        if chain:
            run_next()
        return True

    # 设置
    config[ONBOARDING_KEY] = True
    print(f"\n[*] 设置 {ONBOARDING_KEY} = true")

    if write_config(config_path, config):
        print(f"[✓] 写入成功: {config_path}")
        # 验证写入
        verify = read_config(config_path)
        if verify and verify.get(ONBOARDING_KEY) is True:
            print(f"[✓] 验证通过，onboarding 已跳过。")
            print(f"\n    下次启动 claude 时将直接进入，无需首次设置。")
        else:
            print(f"[!] 验证失败，请手动检查文件内容。")
    else:
        print(f"\n[✗] 操作失败。")
        print(f"    请手动打开 {config_path}，确保内容包含：")
        print(f'    {{ "hasCompletedOnboarding": true }}')
        return False

    print("\n" + "=" * 55)
    print("  完成")
    print("=" * 55)

    # 链式调用下一个脚本
    if chain:
        run_next()
    return True


if __name__ == "__main__":
    sys.exit(0 if main(chain=True) else 1)
