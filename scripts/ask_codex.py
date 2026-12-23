#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
antigravity-codex-copilot: Headless caller for local OpenAI Codex CLI.

Pure Python 3.10+ standard library, cross-platform (Windows / macOS / Linux).
Lets a primary AI assistant (e.g. Antigravity / Gemini) delegate Skill reviews,
video/UI visual critiques, and read-only blind reviews to local Codex CLI
without copy-pasting between two windows.
"""

from __future__ import annotations

import argparse
import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def _is_windows() -> bool:
    return os.name == "nt"


def resolve_codex_bin(explicit_bin: str | None = None) -> str:
    """Resolve local Codex CLI binary across Windows, macOS, and Linux."""
    if explicit_bin:
        return explicit_bin

    env_bin = os.environ.get("CODEX_CLI_PATH", "").strip()
    if env_bin and Path(env_bin).exists():
        return env_bin

    cfg_toml = Path.home() / ".codex" / "config.toml"
    if cfg_toml.exists():
        try:
            txt = cfg_toml.read_text(encoding="utf-8", errors="replace")
            m = re.search(r"CODEX_CLI_PATH\s*=\s*['\"]([^'\"]+)['\"]", txt)
            if m and Path(m.group(1)).exists():
                return m.group(1)
        except OSError:
            pass

    if _is_windows():
        winapp_bins = sorted(
            glob.glob(r"C:\Program Files\WindowsApps\OpenAI.Codex_*\app\resources\codex.exe")
        )
        if winapp_bins:
            return winapp_bins[-1]

        # Prefer .exe / .cmd on Windows to avoid PowerShell ExecutionPolicy blocks on .ps1.
        for name in ("codex.exe", "codex.cmd"):
            found = shutil.which(name)
            if found:
                return found

        npm_cmd = Path.home() / "AppData" / "Roaming" / "npm" / "codex.cmd"
        if npm_cmd.exists():
            return str(npm_cmd)

        found_any = shutil.which("codex")
        if found_any and not found_any.lower().endswith(".ps1"):
            return found_any
        return "codex.cmd"

    found = shutil.which("codex")
    return found or "codex"


def parse_file_spec(spec: str) -> tuple[Path, int | None, int | None]:
    """Parse `path` or `path:start-end` (supports Windows drive letters and POSIX paths)."""
    # Detect trailing `:start-end` while preserving Windows drive prefix like `C:\foo`.
    m = re.match(r"^(.*):(\d+)-(\d+)$", spec)
    if m:
        raw_path, start_s, end_s = m.group(1), m.group(2), m.group(3)
        if raw_path:
            return Path(raw_path), int(start_s), int(end_s)
    return Path(spec), None, None


def load_file_snippet(spec: str, max_chars: int = 60000) -> str:
    """Inline a file or line slice into the prompt so Codex avoids wasteful scanning turns."""
    path, start_line, end_line = parse_file_spec(spec)
    if not path.exists():
        return f"\n### [File Not Found] {path}\n"
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        return f"\n### [Read Failed] {path}: {exc}\n"

    lines = text.splitlines()
    label = str(path)
    if start_line is not None and end_line is not None:
        s = max(1, start_line)
        e = min(len(lines), end_line)
        if s > e:
            selected = ""
        else:
            selected = "\n".join(f"{idx}: {lines[idx - 1]}" for idx in range(s, e + 1))
        label = f"{path} (L{s}-L{e})"
    else:
        selected = text

    if len(selected) > max_chars:
        selected = (
            selected[:max_chars]
            + f"\n... [truncated; original length {len(selected)} chars, raise --max-chars if needed] ..."
        )

    return f"\n### Attached Context File: {label}\n```\n{selected}\n```\n"


def build_codex_cmd(
    codex_bin: str,
    cd_path: str | Path,
    sandbox: str,
    effort: str,
    out_path: str | Path,
    model: str | None = None,
    images: list[str] | None = None,
) -> list[str]:
    """Assemble the headless `codex exec` argument list."""
    cmd = [
        codex_bin,
        "exec",
        "--ephemeral",
        "--skip-git-repo-check",
        "--color",
        "never",
        "-s",
        sandbox,
        "-C",
        str(Path(cd_path).resolve()),
        "-c",
        f'model_reasoning_effort="{effort}"',
        "-o",
        str(out_path),
    ]
    if model:
        cmd.extend(["-m", model])
    for img_p in images or []:
        cmd.extend(["-i", str(Path(img_p).resolve())])
    cmd.append("-")
    return cmd


def run_check_env(explicit_bin: str | None = None) -> int:
    """Zero-token local environment check: resolve Codex binary and inspect `--version`."""
    codex_bin = resolve_codex_bin(explicit_bin)
    print(f"python={sys.version.split()[0]}")
    print(f"platform={sys.platform}")
    print(f"codex_bin={codex_bin}")
    if os.path.isabs(codex_bin) and not Path(codex_bin).exists():
        print("[ERROR] Resolved Codex binary does not exist.", file=sys.stderr)
        return 1
    try:
        proc = subprocess.run(
            [codex_bin, "--version"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=15,
        )
    except FileNotFoundError:
        print(
            "[ERROR] Codex CLI not found. Install Codex CLI and run `codex login`, or pass --codex-bin.",
            file=sys.stderr,
        )
        return 1
    except subprocess.TimeoutExpired:
        print("[ERROR] `codex --version` timed out.", file=sys.stderr)
        return 124

    out = proc.stdout.decode("utf-8", errors="replace").strip()
    err = proc.stderr.decode("utf-8", errors="replace").strip()
    if proc.returncode != 0:
        print(f"[ERROR] `codex --version` exited {proc.returncode}: {err or out}", file=sys.stderr)
        return proc.returncode or 1

    print(f"codex_version={out or err}")
    print("[OK] Codex CLI is ready.")
    return 0


def run_self_test() -> int:
    """Zero-token built-in unit tests."""
    # 1) parse_file_spec: Windows plain path, Windows with range, POSIX plain path, POSIX with range
    win_plain = parse_file_spec(r"D:\project\SKILL.md")
    assert win_plain == (Path(r"D:\project\SKILL.md"), None, None), win_plain

    win_range = parse_file_spec(r"D:\project\app.py:12-48")
    assert win_range == (Path(r"D:\project\app.py"), 12, 48), win_range

    posix_plain = parse_file_spec("/tmp/demo/SKILL.md")
    assert posix_plain == (Path("/tmp/demo/SKILL.md"), None, None), posix_plain

    posix_range = parse_file_spec("/tmp/demo/app.py:3-9")
    assert posix_range == (Path("/tmp/demo/app.py"), 3, 9), posix_range

    # 2) load_file_snippet: range extraction, truncation, missing file
    with tempfile.TemporaryDirectory() as td:
        sample = Path(td) / "sample.txt"
        sample.write_text("line1\nline2\nline3\nline4\nline5\n", encoding="utf-8")

        sliced = load_file_snippet(f"{sample}:2-4")
        assert "2: line2" in sliced and "4: line4" in sliced, sliced
        assert "1: line1" not in sliced and "5: line5" not in sliced, sliced

        truncated = load_file_snippet(str(sample), max_chars=12)
        assert "truncated" in truncated, truncated

        missing = load_file_snippet(str(Path(td) / "nope.txt"))
        assert "File Not Found" in missing, missing

        # 3) build_codex_cmd: model, image, sandbox, effort
        img = Path(td) / "frame.png"
        img.write_bytes(b"fake")
        out_p = Path(td) / "out.md"
        cmd = build_codex_cmd(
            codex_bin="codex",
            cd_path=td,
            sandbox="read-only",
            effort="high",
            out_path=out_p,
            model="gpt-6.3-astra",
            images=[str(img)],
        )
        assert cmd[0] == "codex" and cmd[1] == "exec", cmd
        assert "-s" in cmd and cmd[cmd.index("-s") + 1] == "read-only", cmd
        assert "-m" in cmd and cmd[cmd.index("-m") + 1] == "gpt-6.3-astra", cmd
        assert "-i" in cmd and cmd[cmd.index("-i") + 1] == str(img.resolve()), cmd
        assert 'model_reasoning_effort="high"' in cmd, cmd
        assert cmd[-1] == "-", cmd

        # Without optional model/images
        cmd_min = build_codex_cmd(
            codex_bin="codex",
            cd_path=td,
            sandbox="workspace-write",
            effort="medium",
            out_path=out_p,
        )
        assert "-m" not in cmd_min and "-i" not in cmd_min, cmd_min
        assert cmd_min[cmd_min.index("-s") + 1] == "workspace-write", cmd_min

    print("[PASS] All 10 self-test assertions passed.")
    return 0


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(
        description="Headless caller for local OpenAI Codex CLI (antigravity-codex-copilot)."
    )
    parser.add_argument("--prompt", "-p", help="Instruction text sent to Codex.")
    parser.add_argument("--prompt-file", help="Read instruction text from a UTF-8 file.")
    parser.add_argument(
        "--file",
        "-f",
        action="append",
        default=[],
        help="Inline a file or line slice (`path` or `path:start-end`). Repeatable.",
    )
    parser.add_argument(
        "--image",
        "-i",
        action="append",
        default=[],
        help="Attach an image (video frame grid, motion screenshot, UI mockup). Repeatable.",
    )
    parser.add_argument(
        "--cd",
        "-C",
        default=os.getcwd(),
        help="Working directory (defaults to current dir; works in non-Git dirs).",
    )
    parser.add_argument(
        "--model",
        "-m",
        default=None,
        help="Optional model override (e.g. gpt-6.3-astra). Omit to use ~/.codex/config.toml default.",
    )
    parser.add_argument(
        "--effort",
        choices=["low", "medium", "high"],
        default="medium",
        help="Reasoning effort (default: medium). Use high for deep Skill/code/visual reviews.",
    )
    parser.add_argument(
        "--sandbox",
        choices=["read-only", "workspace-write", "danger-full-access"],
        default="read-only",
        help="Sandbox mode (default: read-only for blind review).",
    )
    parser.add_argument(
        "--max-chars",
        type=int,
        default=60000,
        help="Max characters inlined per --file snippet (default: 60000).",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=300,
        help="Timeout in seconds (default: 300).",
    )
    parser.add_argument(
        "--codex-bin",
        default=None,
        help="Optional explicit path to the codex executable.",
    )
    parser.add_argument(
        "--check-env",
        action="store_true",
        help="Zero-token check: resolve Codex CLI path and run `--version`.",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Zero-token built-in unit tests.",
    )
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()
    if args.check_env:
        return run_check_env(args.codex_bin)

    prompt_parts: list[str] = []
    if args.prompt_file:
        pf = Path(args.prompt_file)
        if not pf.exists():
            print(f"[ERROR] --prompt-file not found: {pf}", file=sys.stderr)
            return 2
        prompt_parts.append(pf.read_text(encoding="utf-8", errors="replace"))
    if args.prompt:
        prompt_parts.append(args.prompt)

    if not prompt_parts:
        print("[ERROR] Provide --prompt or --prompt-file (or use --check-env / --self-test).", file=sys.stderr)
        return 2

    for img_p in args.image:
        if not Path(img_p).exists():
            print(f"[ERROR] --image not found: {img_p}", file=sys.stderr)
            return 2

    guard_header = (
        "You are collaborating with the primary AI assistant via local Codex CLI.\n"
        "Focus directly on the concrete task below. Base your review on the supplied requirements, "
        "file slices, images, and raw logs; call out gaps explicitly when evidence is missing.\n\n"
    )
    full_prompt = guard_header + "\n\n".join(prompt_parts)

    for f_spec in args.file:
        full_prompt += load_file_snippet(f_spec, max_chars=args.max_chars)

    codex_bin = resolve_codex_bin(args.codex_bin)

    with tempfile.NamedTemporaryFile(prefix="codex_copilot_out_", suffix=".md", delete=False) as tmp:
        out_path = Path(tmp.name)

    cmd = build_codex_cmd(
        codex_bin=codex_bin,
        cd_path=args.cd,
        sandbox=args.sandbox,
        effort=args.effort,
        out_path=out_path,
        model=args.model,
        images=args.image,
    )

    t0 = time.time()
    try:
        proc = subprocess.run(
            cmd,
            input=full_prompt.encode("utf-8"),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=args.timeout,
        )
    except FileNotFoundError:
        out_path.unlink(missing_ok=True)
        print(
            f"[ERROR] Codex CLI executable not found: {codex_bin}. Run --check-env to diagnose.",
            file=sys.stderr,
        )
        return 1
    except subprocess.TimeoutExpired:
        out_path.unlink(missing_ok=True)
        print(
            f"[ERROR] Codex CLI timed out after {args.timeout}s. Narrow file slices or lower --effort.",
            file=sys.stderr,
        )
        return 124

    elapsed = time.time() - t0
    final_msg = ""
    if out_path.exists():
        final_msg = out_path.read_text(encoding="utf-8", errors="replace").strip()
        out_path.unlink(missing_ok=True)

    stderr_text = proc.stderr.decode("utf-8", errors="replace").strip()
    stdout_text = proc.stdout.decode("utf-8", errors="replace").strip()

    if proc.returncode != 0 and not final_msg:
        combined_err = f"{stderr_text}\n{stdout_text}".strip()
        if any(k in combined_err.lower() for k in ("rate limit", "usage limit", "quota", "too many requests", "5-hour")):
            print(
                "[RATE_LIMIT] Codex hit its rolling usage/quota limit. Finish this turn with the primary model or retry after reset.",
                file=sys.stderr,
            )
        else:
            print(f"[ERROR] Codex exited {proc.returncode}:\n{combined_err[-2000:]}", file=sys.stderr)
        return proc.returncode or 1

    model_label = args.model or "default"
    print(f"=== Codex Reply (model={model_label}, effort={args.effort}, sandbox={args.sandbox}, elapsed={elapsed:.1f}s) ===")
    if final_msg:
        print(final_msg)
    elif stdout_text:
        print(stdout_text)
    else:
        print("[WARN] Codex exited 0 without message text. stderr tail:\n" + stderr_text[-800:])

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
