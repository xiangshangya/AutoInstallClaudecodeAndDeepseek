# Claude Code + DeepSeek 一键安装配置工具

傻瓜式安装 [Claude Code](https://docs.anthropic.com/en/docs/claude-code) 并接入 [DeepSeek](https://platform.deepseek.com/) 作为后端，面向**无 Python 环境**的普通用户。

## 这是什么？

Claude Code 是 Anthropic 官方出品的命令行 AI 编程助手，但默认需要 Anthropic API。本项目帮你：

1. **自动安装 Node.js**（如未安装或版本过低）
2. **安装 Claude Code CLI**（固定版本 2.1.173）
3. **跳过首次 onboarding 验证**
4. **配置 DeepSeek API 作为后端**（写入环境变量）
5. **修复 PowerShell 执行策略**（解决 `.ps1` 脚本禁止运行的问题）

## 快速开始

### 方式一：下载 EXE 直接运行（推荐）

1. 从 [Releases](../../releases) 下载 `ClaudeCode_DeepSeek_Setup.exe`
2. 双击运行，按提示操作
3. 打开新终端，输入 `claude` 即可

### 方式二：Python 源码运行

```bash
# 1. 进入项目目录
cd AutoInstallClaudecodeAndDeepseek

# 2. 一键运行（自动串联所有步骤）
python start.py

# 3. 打开新终端，输入 claude
```

也可以单独运行某个步骤：

```bash
python check_node.py           # 仅检查/安装 Node.js
python install_claudecode.py   # 仅安装 Claude Code
python cancel_verification.py  # 仅跳过 onboarding
python accessing_deepseek.py   # 仅配置 DeepSeek API
```

## 前置要求

| 条件 | 说明 |
|------|------|
| 操作系统 | Windows 10/11 |
| 网络 | 能访问 npm registry 和 DeepSeek 平台 |
| DeepSeek 账号 | 需要 API Key（脚本会引导注册） |
| 充值 | 建议至少 1 元人民币 |

> EXE 版本无需安装 Python，源码运行需要 Python 3.x。

## 环境变量配置

脚本会自动写入以下用户环境变量（持久生效）：

| 变量名 | 值 |
|--------|-----|
| `ANTHROPIC_BASE_URL` | `https://api.deepseek.com/anthropic` |
| `ANTHROPIC_AUTH_TOKEN` | 你的 DeepSeek API Key |
| `ANTHROPIC_MODEL` | `deepseek-v4-pro[1m]` |
| `ANTHROPIC_DEFAULT_OPUS_MODEL` | `deepseek-v4-pro[1m]` |
| `ANTHROPIC_DEFAULT_SONNET_MODEL` | `deepseek-v4-pro[1m]` |
| `ANTHROPIC_DEFAULT_HAIKU_MODEL` | `deepseek-v4-flash` |
| `CLAUDE_CODE_SUBAGENT_MODEL` | `deepseek-v4-flash` |
| `CLAUDE_CODE_EFFORT_LEVEL` | `max` |

## 常见问题

### 提示 "无法加载文件 claude.ps1，因为在此系统上禁止运行脚本"

以管理员身份打开 PowerShell，执行：

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

然后关闭并重新打开终端即可。

### 提示 "未检测到 Node.js"

脚本会自动安装，如自动安装失败，手动下载：https://nodejs.org

### claude --version 无反应

打开新终端再试。环境变量写入注册表后，当前终端不会立即生效。

## 打包为 EXE

```bash
pip install pyinstaller
python build_exe.py
# 输出 → dist/ClaudeCode_DeepSeek_Setup.exe
```

## 项目结构

```
├── start.py                    # 入口（subprocess 链式调用）
├── check_node.py               # 步骤1: Node.js 环境检查/安装
├── install_claudecode.py       # 步骤2: Claude Code CLI 安装
├── cancel_verification.py      # 步骤3: 跳过 onboarding
├── accessing_deepseek.py       # 步骤4: DeepSeek API 配置
├── bundle_main.py              # EXE 打包入口（import 串联）
├── build_exe.py                # PyInstaller 打包脚本
└── dist/
    └── ClaudeCode_DeepSeek_Setup.exe  # 打包好的 EXE
```

## 免责声明

本项目仅供学习和合法使用。使用 DeepSeek API 请遵守其服务条款。API Key 属于敏感信息，请妥善保管。
