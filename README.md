# antigravity-codex-copilot

> 让 **Antigravity（Gemini）** 直接在后台调用本机 **OpenAI Codex CLI** 的轻量 Skill——不装重型多 Agent 框架，也不用两个窗口之间来回复制粘贴。

## 为什么这样搭？

日常写稿、查文件、改代码、跑流程，全部放在主工作区（Antigravity / Gemini）里完成；但**同一个模型自己写完自己查，很容易“自己哄自己”**，很多问题根本看不出来。

我现在的用法很简单：
- **主力**：Gemini（Antigravity）扛日常重活和执行；
- **副官**：只配一个 **ChatGPT Plus**（调本机 Codex CLI，推荐 `gpt-6.3-astra`），**不拿它干杂活，专门干高价值挑刺**：
  1. **优化 `SKILL.md`**：检查触发词、流程歧义、冗余步骤和缺失验收点；
  2. **视频画面 / 动效 / UI 挑刺**：把抽帧拼图或界面截图直接丢给 GPT 看，拿回来让 Gemini 改出更好的版本；
  3. **代码 / 方案只读盲审**：写和审分家，只喂原始需求、Diff / 代码切片和实测日志，**不喂写手自己的总结自夸**。

通过这个 Skill，你只需要跟 Antigravity 说一句话，它会在后台自动调用 `codex exec`、拿回挑刺意见再继续改，全程不用切窗口。

## 前提条件

- Python `3.10+`（**零第三方依赖**，纯标准库，支持 Windows / macOS / Linux）
- 本机已安装并登录 **OpenAI Codex CLI**（终端可执行 `codex login` 完成登录）

## 3 步快速安装到 Antigravity

### 1. 克隆或下载仓库

```bash
git clone https://github.com/Benson9167/antigravity-codex-copilot.git
```

### 2. 放进 Antigravity 的 Skill 目录

选一种方式即可：
- **全局生效**：把整个 `antigravity-codex-copilot` 文件夹复制到 `~/.gemini/antigravity/skills/antigravity-codex-copilot`（Windows 下为 `%USERPROFILE%\.gemini\antigravity\skills\antigravity-codex-copilot`）
- **仅当前项目生效**：放到项目目录下的 `.agents/skills/antigravity-codex-copilot`

### 3. 跑一次 0-Token 环境自检

```bash
cd antigravity-codex-copilot
python -B -X utf8 scripts/ask_codex.py --check-env
python -B -X utf8 scripts/ask_codex.py --self-test
```

看到 `codex_version=...`、`[OK] Codex CLI is ready.` 和 `[PASS]` 就说明装好了。

## 怎么用？

### 方式一：直接用自然语言指挥 Antigravity（推荐）

装好后直接说：
- 「用 GPT 6.3 Astra 帮我优化一下这个 `SKILL.md`，指出不清楚和冗余的地方」
- 「把这张视频抽帧图发给 GPT，帮我挑刺画面排版、动效和 UI，然后你来改」
- 「叫 Codex 只读盲审一下这个脚本和报错日志，别喂你自己的总结」

### 方式二：命令行直接调用

**优化 Skill：**
```bash
python -B -X utf8 scripts/ask_codex.py \
  --sandbox read-only \
  --model gpt-6.3-astra \
  --effort high \
  --file path/to/SKILL.md \
  --prompt "检查这份 SKILL.md 的触发词、歧义、冗余和缺失校验，按严重度给修改建议。"
```

**视频画面 / 动效 / UI 视觉挑刺：**
```bash
python -B -X utf8 scripts/ask_codex.py \
  --sandbox read-only \
  --model gpt-6.3-astra \
  --effort high \
  --image frame_grid.jpg \
  --prompt "挑刺这张视频抽帧图的构图、字体可读性、对比度与 UI 层次，按优先级给具体改法。"
```

**代码切片 + 日志盲审（PowerShell 示例）：**
```powershell
python -B -X utf8 scripts\ask_codex.py `
  --sandbox read-only `
  --model gpt-6.3-astra `
  --effort high `
  --file "src\app.py:1-120" `
  --prompt "只看提供的代码切片和需求，找出 Bug、边界风险与缺漏检查。"
```

## 常用参数

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `--prompt` / `-p` | — | 直接传指令 |
| `--prompt-file` | — | 从 UTF-8 文件读取长指令（推荐在 PowerShell 下使用） |
| `--file` / `-f` | `[]` | 可重复；支持 `path` 或 `path:start-end` 精确切片，省去扫盘轮次 |
| `--image` / `-i` | `[]` | 可重复；附带截图或视频抽帧图做视觉挑刺 |
| `--model` / `-m` | `config.toml` | 可选覆盖模型名，例如 `gpt-6.3-astra` |
| `--effort` | `medium` | `low` / `medium` / `high` |
| `--sandbox` | `read-only` | 默认只读盲审；授权改文件时传 `workspace-write` |
| `--cd` / `-C` | 当前目录 | 支持任意非 Git 目录（内置 `--skip-git-repo-check`） |
| `--timeout` | `300` | 超时秒数 |
| `--codex-bin` | 自动探测 | 手动指定 `codex` 可执行文件路径 |
| `--check-env` | 关闭 | 0-Token 自检本机 Codex CLI |
| `--self-test` | 关闭 | 0-Token 运行内置单元测试 |

## 跨平台 Codex 路径自动探测顺序

1. `--codex-bin` 参数
2. 环境变量 `CODEX_CLI_PATH`
3. `~/.codex/config.toml` 中的 `CODEX_CLI_PATH`
4. Windows 下优先探测 `WindowsApps\OpenAI.Codex_*\app\resources\codex.exe`（Desktop 内核通常版本更新、支持新模型），并自动优先 `.exe` / `.cmd` 以避开 PowerShell `.ps1` 执行策略拦截
5. 系统 `PATH` 中的 `codex` / `codex.cmd`

## 隐私与安全说明

- 纯本地转发至官方 `codex exec`，**不读取** `~/.codex/auth.json`，**不上传**任何数据到第三方服务器。
- 默认 `--sandbox read-only` + `--ephemeral`，不会改动你的文件也不会污染会话历史。
- 调用前请自行确认传入的 `--file` / `--image` 不包含密码、API Key、Token 或 Cookie。

## License

[MIT License](./LICENSE)
