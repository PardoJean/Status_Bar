import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
ANSI = re.compile(r"\x1b\[[0-9;]*m")
RESET_TIME = re.compile(r"reset \d{1,2}(?::\d{2})?(?:am|pm)")


def run(*args, input_text=None):
    return subprocess.run(
        args, input=input_text, capture_output=True, encoding="utf-8", check=True
    ).stdout


def claude(bash, cwd, usage):
    payload = {"cwd": cwd.as_posix(), "model": {"display_name": "Sample"}, **usage}
    output = run(bash, str(ROOT / "claude/statusline.sh"), input_text=json.dumps(payload))
    return ANSI.sub("", output)


def flatten(node):
    if isinstance(node, str):
        return node
    separator = " " if node["type"] == "row" else ""
    return separator.join(flatten(child) for child in node["children"])


def codex(cwd, usage, limits):
    snapshot = {
        "thread": {
            "workspace": {"cwd": str(cwd)},
            "model": {"display_name": "Sample"},
            "usage": usage,
        },
        "account": {"rate_limits": limits},
    }
    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
        {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "resources/read",
            "params": {
                "uri": "ui://codex-statusline/footer",
                "_meta": {"com.openai/codex-statusline-state": snapshot},
            },
        },
    ]
    output = run(
        sys.executable,
        str(ROOT / "codex/statusline.py"),
        input_text="".join(json.dumps(request) + "\n" for request in requests),
    )
    advertised, footer = map(json.loads, output.splitlines())
    tool = advertised["result"]["tools"][0]
    resource = footer["result"]["contents"][0]
    assert tool["_meta"]["openai/ui"]["entrypoints"][0]["resourceUri"] == resource["uri"]
    return flatten(json.loads(resource["text"]))


def main():
    bash = os.environ.get("STATUS_BAR_BASH") or shutil.which("bash")
    assert bash, "Set STATUS_BAR_BASH to the path of Git Bash or Bash"
    with TemporaryDirectory(prefix="status bar ") as directory:
        outside = Path(directory)
        repo = outside / "demo project"
        run("git", "init", "-b", "example-branch", str(repo))
        # Make HEAD resolve even before somebody has configured a Git identity.
        run(
            "git", "-C", str(repo), "-c", "user.name=Example", "-c",
            "user.email=example@example.invalid", "-c", "commit.gpgsign=false",
            "-c", "core.hooksPath=" + str(outside / "no-hooks"), "commit", "--allow-empty", "-m", "sample",
        )
        claude_full = claude(bash, repo, {
            "context_window": {"used_percentage": 37},
            "rate_limits": {
                "five_hour": {"used_percentage": 25, "resets_at": 1767225600},
                "seven_day": {"used_percentage": 55},
            },
        })
        codex_full = codex(repo, {"context": {"used_percentage": 37}}, [{
            "limit_id": "codex",
            "primary_limit": {"window_minutes": 300, "used_percent": 25, "resets_at": 1767225600},
            "secondary_limit": {"window_minutes": 10080, "used_percent": 55},
        }])
        for footer in (claude_full, codex_full):
            assert all(item in footer for item in ("demo project", "example-branch", "Sample")), footer
            assert all(item in footer for item in ("37%", "25%", "55%")), footer
            assert RESET_TIME.search(footer), footer
        for footer in (claude(bash, outside, {}), codex(outside, {}, [])):
            assert "Sample" in footer and outside.name in footer, footer
            assert all(item not in footer for item in ("example-branch", "ctx ", "5h ", "7d ", "reset ")), footer

    print("Claude and Codex smoke checks passed.")


if __name__ == "__main__":
    main()
