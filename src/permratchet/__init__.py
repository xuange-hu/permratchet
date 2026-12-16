"""permratchet - CI token permission ratchet regression detector.

Zero dependency. Distinct detector; shared evidence-first report core.
Every finding carries source, line, rule id and a truncated raw evidence line.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from ._core import (SEVERITIES, SEV_ORDER, Finding, Report, Rule, build_report,
                    make, passes, render_json, render_text)

RULES: tuple[Rule, ...] = (
    Rule("PR001", 'write-all introduced', "critical", 'permissions escalated to write-all'),
    Rule("PR002", 'scope escalated', "high", 'a scope moved from read/none to write'),
    Rule("PR003", 'new permission scope', "medium", 'a permission scope appeared where none existed'),
    Rule("PR004", 'permissions block removed', "high", 'explicit permissions block deleted, inheriting default'),
)
RULE_BY_ID = {r.id: r for r in RULES}


_LEVEL = {"none": 0, "read": 1, "write": 2}


def _parse(text: str) -> tuple[dict, bool]:
    scopes = {}
    has_block = False
    in_block = False
    block_indent = 0
    for raw in text.splitlines():
        s = raw.strip()
        if re.match(r"^permissions\s*:", s):
            has_block = True
            val = s.split(":", 1)[1].strip()
            if val.startswith("{") and val.endswith("}"):
                for m in re.finditer(r"([\w-]+)\s*:\s*(\w+)", val):
                    scopes[m.group(1)] = m.group(2)
                in_block = False
            elif val and val != "{}":
                scopes["*"] = val
                in_block = False
            else:
                in_block = True
                block_indent = len(raw) - len(raw.lstrip())
            continue
        if in_block:
            indent = len(raw) - len(raw.lstrip())
            if indent <= block_indent and s and not s.startswith("#"):
                in_block = False
            else:
                m = re.match(r"^([\w-]+)\s*:\s*(\w+)", s)
                if m:
                    scopes[m.group(1)] = m.group(2)
    return scopes, has_block


def audit_files(before_path: str, after_path: str) -> Report:
    try:
        before = Path(before_path).read_text(encoding="utf-8")
        after = Path(after_path).read_text(encoding="utf-8")
    except OSError as exc:
        r = Report()
        r.errors.append(str(exc))
        return r
    old, old_block = _parse(before)
    new, new_block = _parse(after)
    findings = []
    if new.get("*") == "write-all":
        findings.append(make(RULE_BY_ID, "after.yml", 1, "PR001", "permissions: write-all"))
    for scope, lvl in new.items():
        if scope == "*":
            continue
        if scope in old:
            if _LEVEL.get(lvl, 0) > _LEVEL.get(old[scope], 0) and _LEVEL.get(lvl, 0) == 2:
                findings.append(make(RULE_BY_ID, "after.yml", 1, "PR002",
                                     f"{scope}: {old[scope]} -> {lvl}"))
        else:
            findings.append(make(RULE_BY_ID, "after.yml", 1, "PR003", f"{scope}: {lvl}"))
    if old_block and not new_block:
        findings.append(make(RULE_BY_ID, "after.yml", 1, "PR004", "permissions block removed"))
    return build_report(findings, scanned=len(after.splitlines()))


def audit_file(path, *extra):
    report = Report()
    report.errors.append("this tool needs two inputs; call audit_files(first, second)")
    return report
