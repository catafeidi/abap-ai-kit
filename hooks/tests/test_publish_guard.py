import json
import subprocess
import sys
from pathlib import Path

HOOK = Path(__file__).resolve().parents[1] / "publish-guard.py"
CLAUDE_LINE = "Generated " + "with [Claude Code](https://claude.com/claude-code)"
COAUTHOR = "Co-Authored-" + "By: Claude Opus <noreply@" + "anthropic.com>"


def run(tool, tool_input):
    result = subprocess.run([sys.executable, str(HOOK)], input=json.dumps({"tool_name": tool, "tool_input": tool_input}),
                            capture_output=True, text=True)
    if not result.stdout.strip():
        return "allow"
    return json.loads(result.stdout)["hookSpecificOutput"]["permissionDecision"]


CASES = [
    ("Bash", {"command": f'git commit -m "fix" -m "{COAUTHOR}"'}, "deny"),
    ("Bash", {"command": 'git commit -m "23354: fix status colours"'}, "allow"),
    ("Bash", {"command": f'grep -rn "{COAUTHOR}" .'}, "allow"),
    ("PowerShell", {"command": "gh pr create --title x --body y"}, "ask"),
    ("Bash", {"command": "az repos pr create --title x"}, "ask"),
    ("Bash", {"command": "git push origin main"}, "allow"),
    ("mcp__azure-devops__repo_pull_request_write", {"action": "create", "description": "text\n\n" + CLAUDE_LINE}, "deny"),
    ("mcp__azure-devops__repo_pull_request_write", {"action": "create", "description": "text"}, "ask"),
    ("mcp__azure-devops__wit_work_item_comment_write", {"workItemId": 1, "text": "hello"}, "ask"),
    ("mcp__azure-devops__wiki_upsert_page", {"content": "x"}, "ask"),
    ("mcp__claude_ai_Gmail__send_message", {"body": "x"}, "ask"),
    ("mcp__azure-devops__repo_pull_request", {"action": "get", "pullRequestId": 1}, "allow"),
    ("mcp__claude-artifacts__read_comments", {"slug": "x"}, "allow"),
    ("mcp__azure-devops__wit_work_item", {"action": "list_comments", "workItemId": 1}, "allow"),
    ("mcp__sap-adt-dev__SAPRead", {"type": "CLAS", "name": "ZCL_X"}, "allow"),
]

failures = 0
for tool, tool_input, expected in CASES:
    got = run(tool, tool_input)
    if got != expected:
        failures += 1
        print(f"FAIL {tool} {tool_input} expected {expected} got {got}")
print(f"{len(CASES) - failures}/{len(CASES)} passed")
sys.exit(1 if failures else 0)
