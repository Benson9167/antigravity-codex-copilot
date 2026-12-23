---
name: antigravity-codex-copilot
description: >-
  Let Antigravity (Gemini) directly invoke local OpenAI Codex CLI in the background
  without copy-pasting between windows. Use when optimizing SKILL.md files, critiquing
  video frames/motion graphics/UI screenshots, running read-only blind reviews on code
  or plans, or asking GPT (e.g. gpt-6.3-astra) for an independent second opinion.
---

# Antigravity × Codex Copilot

Let your primary assistant (Antigravity / Gemini) handle daily drafting, file search, and execution, then call local **OpenAI Codex CLI** (`codex exec`) directly for high-leverage critique and review — no heavy multi-agent wrapper, no manual copy-pasting between two chat windows.

## Pre-flight

1. Verify Python `3.10+` and local Codex CLI login (`codex login`).
2. Run the zero-token check once if unsure:
   - Script path relative to this Skill folder: `scripts/ask_codex.py`
   - Check command: `python -B -X utf8 scripts/ask_codex.py --check-env`
3. Check attachments before calling: confirm every `--file` / `--image` path exists and contains **no secrets** (passwords, API keys, tokens, cookies, or private credentials).

## Two Collaboration Modes

| Mode | Sandbox | When to use |
|---|---|---|
| **Read-only critique & blind review (recommended default)** | `--sandbox read-only` | Optimize `SKILL.md`, review video frames/motion/UI screenshots, find bugs or blind spots in code/plans. Codex must not edit files. |
| **Authorized editing** | `--sandbox workspace-write` | Explicitly ask Codex to modify files inside `--cd`. Back up important files first; never run concurrent edits on the same file. |

## Three High-Leverage Workflows

Set `$SCRIPT` (PowerShell) or `SCRIPT` (Bash) to the path of `scripts/ask_codex.py` inside this Skill folder.

### 1. Optimize a `SKILL.md`

Have `gpt-6.3-astra` review structure, trigger accuracy, ambiguity, and missing guardrails.

**PowerShell:**
```powershell
python -B -X utf8 $SCRIPT `
  --cd $TargetDir `
  --sandbox read-only `
  --model gpt-6.3-astra `
  --effort high `
  --file "path\to\SKILL.md" `
  --prompt "Review this SKILL.md for trigger clarity, ambiguity, redundant steps, and missing verification gates. List concrete edits ranked by severity."
```

**Bash (macOS / Linux):**
```bash
python3 -B -X utf8 "$SCRIPT" \
  --cd "$TARGET_DIR" \
  --sandbox read-only \
  --model gpt-6.3-astra \
  --effort high \
  --file "path/to/SKILL.md" \
  --prompt "Review this SKILL.md for trigger clarity, ambiguity, redundant steps, and missing verification gates. List concrete edits ranked by severity."
```

### 2. Critique Video Frames, Motion Graphics, or UI

Pass frame grids, before/after renders, or UI screenshots with `--image` (repeatable). Let the primary model apply the fixes afterward.

**PowerShell:**
```powershell
python -B -X utf8 $SCRIPT `
  --cd $TargetDir `
  --sandbox read-only `
  --model gpt-6.3-astra `
  --effort high `
  --image "path\to\contact_sheet.jpg" `
  --image "path\to\ui_detail.png" `
  --prompt "Critique composition, mobile readability, spacing, contrast, and visual hierarchy. Give specific actionable adjustments with priority order."
```

**Bash (macOS / Linux):**
```bash
python3 -B -X utf8 "$SCRIPT" \
  --cd "$TARGET_DIR" \
  --sandbox read-only \
  --model gpt-6.3-astra \
  --effort high \
  --image "path/to/contact_sheet.jpg" \
  --image "path/to/ui_detail.png" \
  --prompt "Critique composition, mobile readability, spacing, contrast, and visual hierarchy. Give specific actionable adjustments with priority order."
```

### 3. Read-Only Blind Review (Input Sanitization Rule)

When reviewing code, scripts, or technical plans, **separate writer and reviewer**:
- Feed **only raw inputs**: original task requirements, changed file list or `git diff` / line slices (`path:start-end`), and raw command exit codes / test log tails.
- **Never feed the writer assistant's self-praise summary** or pre-baked conclusion — otherwise the reviewer gets anchored and misses real bugs.

**PowerShell:**
```powershell
python -B -X utf8 $SCRIPT `
  --cd $TargetDir `
  --sandbox read-only `
  --model gpt-6.3-astra `
  --effort high `
  --prompt-file "path\to\sanitized_review_brief.md" `
  --file "path\to\module.py:1-120" `
  --prompt "Review only the attached raw materials. Report bugs, edge cases, and missing checks with severity, exact location, evidence, and fix."
```

**Bash (macOS / Linux):**
```bash
python3 -B -X utf8 "$SCRIPT" \
  --cd "$TARGET_DIR" \
  --sandbox read-only \
  --model gpt-6.3-astra \
  --effort high \
  --prompt-file "path/to/sanitized_review_brief.md" \
  --file "path/to/module.py:1-120" \
  --prompt "Review only the attached raw materials. Report bugs, edge cases, and missing checks with severity, exact location, evidence, and fix."
```

## Quick Parameter Reference

| Flag | Default | Notes |
|---|---|---|
| `--prompt` / `-p` | — | Inline instruction (prefer `--prompt-file` for long multi-line UTF-8 briefs) |
| `--prompt-file` | — | Read instructions from a UTF-8 file |
| `--file` / `-f` | `[]` | Repeatable; supports `path` or `path:start-end` slices to avoid wasteful scanning |
| `--image` / `-i` | `[]` | Repeatable; attach screenshots or frame grids for visual critique |
| `--model` / `-m` | `config.toml` | Optional override, e.g. `gpt-6.3-astra` |
| `--effort` | `medium` | `low` / `medium` / `high` |
| `--sandbox` | `read-only` | `read-only` / `workspace-write` / `danger-full-access` |
| `--cd` / `-C` | cwd | Target directory (works in non-Git directories too) |
| `--timeout` | `300` | Timeout in seconds |
| `--codex-bin` | auto | Manual override for the `codex` executable |
| `--check-env` | off | Zero-token check for local Codex CLI |
| `--self-test` | off | Zero-token built-in unit tests |

## Error Handling & Verification

- **`[RATE_LIMIT]`**: Codex hit its rolling quota window. Finish the turn with the primary model and explicitly note that independent Codex review did not run.
- **Exit code `124` (timeout)**: Confirm no unintended writes occurred, then narrow `--file` slices or lower `--effort`.
- **Non-zero exit or `[WARN]` empty reply**: Inspect stderr tail before retrying. Do not blindly repeat write runs.
- Always report the exit code, covered scope, and unverified items honestly.
