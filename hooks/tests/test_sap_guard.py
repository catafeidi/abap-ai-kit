"""Tests for sap-guard.py. Run: python hooks/tests/test_sap_guard.py"""
import json
import os
import subprocess
import tempfile

HOOK = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sap-guard.py")

PROJECT = tempfile.mkdtemp()
os.makedirs(os.path.join(PROJECT, ".claude"))
json.dump({"read_only_servers": ["sap-ref"], "read_only_destinations": ["REF_"]},
          open(os.path.join(PROJECT, ".claude", "sap-guard.json"), "w"))
NO_CONFIG = tempfile.mkdtemp()

CASES = [  # (project, tool, input, expected decision; None = allowed)
    # vsp single-tool mode on a read-only server
    (PROJECT, "mcp__sap-ref__SAP", {"action": "edit", "target": "CLAS ZCL_X", "params": {"source": "x"}}, "deny"),
    (PROJECT, "mcp__sap-ref__SAP", {"action": "create", "target": "PROG ZX"}, "deny"),
    (PROJECT, "mcp__sap-ref__SAP", {"action": "read", "target": "CLAS ZCL_X"}, None),
    (PROJECT, "mcp__sap-ref__SAP", {"action": "grep", "params": {"pattern": "x"}}, None),
    (PROJECT, "mcp__sap-ref__SAP", {"action": "rfc", "target": "STFC_CONNECTION"}, None),   # describe
    (PROJECT, "mcp__sap-ref__SAP", {"action": "rfc", "params": {"op": "read_table"}}, None),
    (PROJECT, "mcp__sap-ref__SAP", {"action": "rfc", "target": "Z_FM", "params": {"op": "call"}}, "ask"),
    # vsp granular mode on a read-only server
    (PROJECT, "mcp__sap-ref__WriteSource", {"object_url": "/x"}, "deny"),
    (PROJECT, "mcp__sap-ref__ImportFromFile", {"file": "x"}, "deny"),
    (PROJECT, "mcp__sap-ref__CallRFC", {"function": "Z_FM"}, "ask"),
    (PROJECT, "mcp__sap-ref__GetSource", {"object_url": "/x"}, None),
    # other servers
    (PROJECT, "mcp__sap-dev__SAP", {"action": "edit", "target": "CLAS ZCL_X"}, None),
    (PROJECT, "mcp__sap-dev__SAP", {"action": "rfc", "target": "TR_RELEASE_REQUEST", "params": {"op": "call"}}, "ask"),
    (PROJECT, "mcp__sap-dev__CallRFC", {"function": "TR_RELEASE_REQUEST"}, "ask"),
    (PROJECT, "mcp__adt__abap_update_source", {"destination": "REF_100_USER_EN", "uri": "x"}, "deny"),
    (PROJECT, "mcp__adt__abap_update_source", {"destination": "DEV_100_USER_EN"}, None),
    (PROJECT, "mcp__adt__abap_update_source", {"destination": "DEV_100_USER_EN", "source": "* see REF_100"}, None),
    (PROJECT, "mcp__adt__abap_get_source", {"destination": "REF_100_USER_EN"}, None),
    (PROJECT, "mcp__adt__abap_release_transport", {"destination": "DEV_100_USER_EN"}, "ask"),
    # ARC-1: the operation is in the action field
    (PROJECT, "mcp__sap-dev__SAPTransport", {"action": "release", "id": "DEVK900001"}, "ask"),
    (PROJECT, "mcp__sap-dev__SAPTransport", {"action": "release_recursive", "id": "DEVK900001"}, "ask"),
    (PROJECT, "mcp__sap-dev__SAPTransport", {"action": "create", "description": "x"}, None),
    (PROJECT, "mcp__sap-dev__SAPTransport", {"action": "list"}, None),
    (PROJECT, "mcp__sap-dev__SAPGit", {"action": "push", "message": "x"}, "ask"),
    (PROJECT, "mcp__sap-dev__SAPGit", {"action": "list_repos"}, None),
    (PROJECT, "mcp__sap-dev__SAPWrite", {"action": "edit_method", "name": "ZCL_X"}, None),
    (PROJECT, "mcp__sap-dev__SAPDiagnose", {"action": "trace_start"}, None),
    (PROJECT, "mcp__sap-ref__SAPTransport", {"action": "list"}, None),
    (PROJECT, "mcp__sap-ref__SAPTransport", {"action": "get", "id": "REFK900001"}, None),
    (PROJECT, "mcp__sap-ref__SAPTransport", {"action": "create", "description": "x"}, "deny"),
    (PROJECT, "mcp__sap-ref__SAPTransport", {"action": "delete", "id": "REFK900001"}, "deny"),
    (PROJECT, "mcp__sap-ref__SAPTransport", {"action": "reassign", "id": "REFK900001"}, "deny"),
    (PROJECT, "mcp__sap-ref__SAPTransport", {"action": "remove_object", "id": "REFK900001"}, "deny"),
    (PROJECT, "mcp__sap-ref__SAPManage", {"action": "features"}, None),
    (PROJECT, "mcp__sap-ref__SAPManage", {"action": "flp_list_tiles", "catalogId": "X"}, None),
    (PROJECT, "mcp__sap-ref__SAPManage", {"action": "create_package", "name": "ZX"}, "deny"),
    (PROJECT, "mcp__sap-ref__SAPManage", {"action": "flp_add_tile_to_group"}, "deny"),
    (PROJECT, "mcp__sap-ref__SAPManage", {"action": "set_api_state", "name": "ZX"}, "deny"),
    (PROJECT, "mcp__sap-ref__SAPWrite", {"action": "edit_method", "name": "ZCL_X"}, "deny"),
    (PROJECT, "mcp__sap-ref__SAPWrite", {"action": "edit_content", "name": "ZX"}, "deny"),   # ARC-1 1.11
    (PROJECT, "mcp__sap-ref__SAPWrite", {"action": "generate", "dryRun": True}, "deny"),    # ARC-1 1.11
    (PROJECT, "mcp__sap-dev__SAPWrite", {"action": "edit_content", "name": "ZX"}, None),
    (PROJECT, "mcp__sap-ref__SAPTransport", {"action": "create", "requestType": "W"}, "deny"),
    (PROJECT, "mcp__sap-ref__SAPDiagnose", {"action": "dumps"}, None),
    (PROJECT, "mcp__sap-ref__SAPActivate", {"action": "publish_srvb", "name": "ZX"}, "deny"),
    # LISA (translations): its own server, or as an ARC-1 plugin
    (PROJECT, "mcp__sap-ref__TranslateSetTexts", {"target_type": "data_element", "transport": "REFK900001"}, "deny"),
    (PROJECT, "mcp__sap-ref__Custom_TranslateSetTexts", {"target_type": "data_element"}, "deny"),
    (PROJECT, "mcp__sap-ref__TranslateGetTexts", {"target_type": "data_element"}, None),
    (PROJECT, "mcp__sap-dev__TranslateSetTexts", {"target_type": "data_element"}, None),
    # ADAM (debugger): observes only
    (PROJECT, "mcp__sap-ref__abap_debug", {"type": "CLAS", "name": "ZCL_X", "line": 42}, None),
    (PROJECT, "mcp__sap-ref__abap_breakpoints", {"action": "list"}, None),
    (PROJECT, "mcp__sap-ref__SAPDiagnose", {"action": "atc", "name": "ZCL_X"}, None),
    (PROJECT, "mcp__sap-ref__SAPDiagnose", {"action": "apply_quickfix", "name": "ZCL_X"}, None),
    (PROJECT, "mcp__sap-ref__SAPDiagnose", {"action": "trace_start"}, "ask"),
    (PROJECT, "mcp__sap-ref__SAPDiagnose", {"action": "set_sql_trace_state", "sqlOn": True}, "deny"),
    (PROJECT, "mcp__sap-ref__SAPLint", {"action": "lint_and_fix", "source": "x"}, None),
    (PROJECT, "mcp__sap-ref__SAPLint", {"action": "set_formatter_settings"}, "deny"),
    (PROJECT, "mcp__sap-ref__SAPContext", {"action": "deps", "name": "ZCL_X"}, None),
    (PROJECT, "mcp__sap-ref__SAPRead", {"type": "CLAS", "name": "ZCL_X"}, None),
    (NO_CONFIG, "mcp__sap-ref__SAPTransport", {"action": "release", "id": "REFK900001"}, "ask"),
    (NO_CONFIG, "mcp__sap-ref__SAPTransport", {"action": "create", "description": "x"}, None),
    # shells
    (PROJECT, "Bash", {"command": "python dev_release.py DEVK900001"}, "ask"),
    (PROJECT, "PowerShell", {"command": "python dev_release.py DEVK900001"}, "ask"),
    (PROJECT, "Bash", {"command": "git status"}, None),
    # no config: only the release guard is active
    (NO_CONFIG, "mcp__sap-ref__SAP", {"action": "edit", "target": "CLAS ZCL_X"}, None),
    (PROJECT, "mcp__jira__createIssue", {"summary": "x"}, None),
]
fails = 0
for project, tool, tool_input, expected in CASES:
    env = dict(os.environ, CLAUDE_PROJECT_DIR=project)
    out = subprocess.run(["python", HOOK], input=json.dumps({"tool_name": tool, "tool_input": tool_input}),
                         capture_output=True, text=True, env=env, cwd=project).stdout
    got = (json.loads(out or "{}").get("hookSpecificOutput") or {}).get("permissionDecision")
    fails += got != expected
    print("ok  " if got == expected else "FAIL", tool, tool_input.get("action", ""), "->", got)
print("failures:", fails)
raise SystemExit(1 if fails else 0)
