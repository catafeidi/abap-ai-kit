#!/usr/bin/env python3
"""PreToolUse guard for text that leaves the machine under the user's name.

1. Hard-deny AI attribution ("Generated with Claude Code", "Co-Authored-By: Claude",
   "noreply@anthropic.com") in commit messages, pull requests, comments and any
   other write. Content goes out under the user's identity.
2. Ask-confirm every publishing call (pull request create/update, comments, wiki
   pages, work item writes, messages, mail), so the user sees the exact text and
   approves it, even when the action itself was already approved.

Wired on PreToolUse for Bash|PowerShell and mcp__.*. Fail-open on parse errors.
Tests: python hooks/tests/test_publish_guard.py
"""
import json
import re
import sys

ATTRIBUTION = re.compile(
    r"generated\s+(?:with|by)\s+\[?claude"
    r"|co-authored-by:\s*claude"
    r"|noreply@anthropic\.com",
    re.I,
)

SHELL_WRITE = re.compile(
    r"\bgit\s+(?:commit|tag|notes|push)\b"
    r"|\bgh\s+(?:pr|issue|release|api|gist)\b"
    r"|\baz\s+(?:repos|boards|devops)\b"
    r"|\bcurl\b|\bInvoke-RestMethod\b|\bInvoke-WebRequest\b",
    re.I,
)

SHELL_PUBLISH = re.compile(
    r"\bgh\s+(?:pr\s+(?:create|edit|comment|review|merge)|issue\s+(?:create|edit|comment)|release\s+create)\b"
    r"|\baz\s+repos\s+pr\s+(?:create|update|set-vote)\b"
    r"|\baz\s+boards\s+work-item\s+(?:create|update)\b",
    re.I,
)

MCP_PUBLISH = re.compile(
    r"comment|pull_request_write|pull_request_thread_write|wiki_upsert|wiki_.*write"
    r"|work_item_write|work_item_link_write|attachment_upload"
    r"|send_message|send_mail|reply|forward|post_message|chat_message"
    r"|create_issue|update_issue|create_pull_request|update_pull_request",
    re.I,
)

MCP_READ_ONLY_ACTIONS = {"get", "list", "read", "search", "query"}


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)


def decide(decision, reason):
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": decision,
            "permissionDecisionReason": reason,
        }
    }))
    sys.exit(2 if decision == "deny" else 0)


def main():
    try:
        data = json.load(sys.stdin)
        tool = data.get("tool_name", "") or ""
        tool_input = data.get("tool_input", {}) or {}
    except Exception:
        sys.exit(0)

    if tool in ("Bash", "PowerShell"):
        command = tool_input.get("command", "") or ""
        if SHELL_WRITE.search(command) and ATTRIBUTION.search(command):
            decide("deny", "No AI attribution (Generated with Claude Code / Co-Authored-By: Claude) "
                           "in commits, pull requests or comments. Remove the line.")
        if SHELL_PUBLISH.search(command):
            decide("ask", "Publishing text under the user's name: show the exact title/description/comment "
                          "to the user and get an explicit yes on the text first.")
        sys.exit(0)

    if tool.startswith("mcp__"):
        text = "\n".join(strings(tool_input))
        action = str(tool_input.get("action", "")).lower()
        short_name = tool.rsplit("__", 1)[-1].lower()
        if action in MCP_READ_ONLY_ACTIONS or short_name.startswith(("read", "list", "get", "search", "query")):
            sys.exit(0)
        if ATTRIBUTION.search(text):
            decide("deny", "No AI attribution (Generated with Claude Code / Co-Authored-By: Claude) "
                           "in anything published under the user's name. Remove the line.")
        if MCP_PUBLISH.search(tool):
            decide("ask", "Publishing text under the user's name: show the exact text to the user "
                          "and get an explicit yes on the text first.")
    sys.exit(0)


if __name__ == "__main__":
    main()
