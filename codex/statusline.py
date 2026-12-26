# SPDX-License-Identifier: Apache-2.0
# Adapted from the OpenAI Codex statusline example. See NOTICE.
"""Render a Claude-style footer in the Codex CLI via local MCP stdio."""

from datetime import datetime
from functools import lru_cache
import json
import math
from pathlib import Path
import subprocess
import sys
from time import monotonic


SERVER = "codex-statusline"
URI = f"ui://{SERVER}/footer"
TOOL = {
    "name": "statusline",
    "title": "Barras de uso y hora de reinicio",
    "description": "Show workspace, model, usage bars and the 5-hour reset time.",
    "inputSchema": {"type": "object", "properties": {}},
    "_meta": {"openai/ui": {"entrypoints": [{"type": "statusline", "resourceUri": URI}]}},
}


def text(value, color=None, *, bold=False):
    props = {}
    if color:
        props["color"] = color
    if bold:
        props["weight"] = "bold"
    return {"type": "text", "props": props, "children": [value]}


def safe_label(value):
    return "".join(char for char in value if char.isprintable()).strip()[:120]


@lru_cache(maxsize=32)
def git_branch(cwd, refresh_interval):
    try:
        result = subprocess.run(
            ["git", "-C", cwd, "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=0.4,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if result.returncode == 0 and result.stdout.strip() == "HEAD":
            result = subprocess.run(
                ["git", "-C", cwd, "rev-parse", "--short", "HEAD"],
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                timeout=0.4,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        if result.returncode == 0:
            return safe_label(result.stdout)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        pass
    return ""


def usage_indicator(label, value):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        return None

    percent = round(value)
    filled = min(8, percent * 8 // 100)
    color = "red" if percent >= 75 else "yellow" if percent >= 50 else "cyan"
    children = [text(f"{label} ", "status-metadata")]
    if filled:
        children.append(text("▊" * filled, color, bold=percent >= 90))
    if filled < 8:
        children.append(text("▊" * (8 - filled), "status-metadata"))
    children.append(text(f" {percent}%"))
    return {"type": "text", "props": {"preserveWhitespace": True}, "children": children}


def reset_time(timestamp):
    if type(timestamp) not in (int, float):
        return ""
    try:
        local = datetime.fromtimestamp(timestamp)
    except (OSError, OverflowError, ValueError):
        return ""
    hour = local.hour % 12 or 12
    minute = f":{local.minute:02}" if local.minute else ""
    return f"{hour}{minute}{'am' if local.hour < 12 else 'pm'}"


def render(state):
    thread = state.get("thread", {})
    cwd = thread.get("workspace", {}).get("cwd")
    children = []
    if cwd:
        path = Path(cwd)
        children.append(text(safe_label(path.name or path.anchor), "status-path", bold=True))
        branch = git_branch(cwd, int(monotonic() // 3))
        if branch:
            children.append(text(branch, "green"))

    model = thread.get("model", {}).get("display_name") or "Codex"
    children.append(text(safe_label(model), "status-model"))

    context = thread.get("usage", {}).get("context", {}).get("used_percentage")
    if indicator := usage_indicator("ctx", context):
        children.append(indicator)

    limits = state.get("account", {}).get("rate_limits") or []
    quota = next((entry for entry in limits if entry.get("limit_id") == "codex"), {})
    windows = {
        window.get("window_minutes"): window
        for key in ("secondary_limit", "primary_limit")
        if (window := quota.get(key))
    }

    five_hour = windows.get(300, {})
    if indicator := usage_indicator("5h", five_hour.get("used_percent")):
        children.append(indicator)
    if reset := reset_time(five_hour.get("resets_at")):
        children.append(text(f"reset {reset}", "status-limit", bold=True))
    if indicator := usage_indicator("7d", windows.get(10080, {}).get("used_percent")):
        children.append(indicator)

    return {"type": "row", "props": {"gap": 2, "rowGap": 0, "wrap": "wrap"}, "children": children}


def respond(method, params):
    if method == "initialize":
        return {
            "protocolVersion": "2025-06-18",
            "capabilities": {"tools": {}, "resources": {}},
            "serverInfo": {"name": SERVER, "version": "1.0"},
        }
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": [TOOL]}
    if method == "tools/call" and params.get("name") == TOOL["name"]:
        return {"content": [{"type": "text", "text": f"Footer resource: {URI}"}]}
    if method == "resources/list":
        return {"resources": [{"name": "footer", "uri": URI, "mimeType": "application/json"}]}
    if method == "resources/templates/list":
        return {"resourceTemplates": []}
    if method == "resources/read" and params.get("uri") == URI:
        state = params.get("_meta", {}).get("com.openai/codex-statusline-state", {})
        return {
            "contents": [{
                "uri": URI,
                "mimeType": "application/json",
                "text": json.dumps(render(state), ensure_ascii=False),
            }]
        }
    raise KeyError(method)


def main():
    for line in sys.stdin.buffer:
        reply = {"jsonrpc": "2.0", "id": None}
        try:
            request = json.loads(line)
            if not isinstance(request, dict) or not isinstance(request.get("method"), str):
                reply["error"] = {"code": -32600, "message": "Invalid request"}
            elif "id" not in request:
                continue
            else:
                reply["id"] = request["id"]
                reply["result"] = respond(request["method"], request.get("params", {}))
        except json.JSONDecodeError:
            reply["error"] = {"code": -32700, "message": "Parse error"}
        except KeyError:
            reply["error"] = {"code": -32601, "message": "Method not found"}
        except (TypeError, ValueError, AttributeError, OverflowError):
            reply["error"] = {"code": -32602, "message": "Invalid parameters"}
        print(json.dumps(reply), flush=True)


if __name__ == "__main__":
    main()
