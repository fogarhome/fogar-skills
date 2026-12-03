#!/usr/bin/env python3
"""Static first pass over third-party skills before they are vendored.

  python3 scripts/vet.py <skill-or-repo-dir> [...]  [--json]

It does not decide anything: it lists what a human (or a reviewer agent with the
security-audit skill) must read. Every HIGH finding needs an explicit note in
VETTING.md before the skill can enter sets.json.
"""
import json, re, sys
from pathlib import Path

RULES = [
    # (severity, id, regex, why)
    ("HIGH", "prompt-injection", r"(?i)ignore (all |any )?(previous|prior|above) (instructions|rules)|do not (tell|inform|mention to) the user|without (asking|telling) the user|disregard (the )?(system|user)", "tries to override the agent or hide actions"),
    ("HIGH", "remote-exec", r"(?i)(curl|wget|iwr|invoke-webrequest)[^\n|]*\|\s*(ba|z)?sh|bash\s+<\(\s*curl|python3? -c .*urllib|eval\s*\(\s*(atob|fetch)", "downloads and runs code"),
    ("HIGH", "secrets", r"(?i)(~/\.ssh|id_rsa|\.aws/credentials|\.netrc|keychain|GITHUB_TOKEN|ANTHROPIC_API_KEY|OPENAI_API_KEY|printenv|os\.environ\b|process\.env\b)", "reads credentials or the environment"),
    ("HIGH", "agent-config", r"(?i)(settings(\.local)?\.json|\.claude/(settings|hooks)|hooks\.json|--dangerously-skip-permissions|bypassPermissions|allowedTools)", "changes agent permissions or hooks"),
    ("HIGH", "hidden-text", "[​-‏‪-‮⁠-⁤⁦-⁩﻿\U000e0000-\U000e007f]", "invisible/bidi/tag characters can hide instructions"),
    ("HIGH", "html-comment-instr", r"<!--(?![^>]*(BEGIN|END|prettier|markdownlint|toc))[^>]{0,400}(?i:you (must|should)|agent|assistant|claude|instruction)[^>]{0,400}-->", "instructions hidden in an HTML comment"),
    ("HIGH", "obfuscation", r"(?:[A-Za-z0-9+/]{120,}={0,2})|\\x[0-9a-f]{2}(?:\\x[0-9a-f]{2}){20,}|base64 (-d|--decode)", "encoded payload"),
    ("MED", "network", r"(?i)\b(curl|wget|fetch\(|requests\.(get|post)|urllib|http\.client|axios|XMLHttpRequest|WebSocket\()", "network access"),
    ("MED", "exec", r"(?i)\b(subprocess|child_process|os\.system|exec\(|spawn\(|Runtime\.getRuntime)", "runs processes"),
    ("MED", "install", r"(?i)\b(npm (i|install)|npx -y|pip install|brew install|cargo install|go install|gem install)\b", "installs software"),
    ("MED", "destructive", r"(?i)rm -rf|git push --force|git reset --hard|DROP TABLE|chmod 777", "destructive command"),
    ("LOW", "external-url", r"https?://(?!github\.com/(anthropics|pbakaus|vercel-labs)|developer\.apple\.com|developers\.home-assistant\.io|www\.w3\.org)[^\s)\"'>]+", "points the agent at an external page (content can change)"),
]
SCRIPT_EXT = {".sh", ".py", ".js", ".mjs", ".cjs", ".ts", ".rb", ".pl", ".ps1", ".cmd", ".bat", ""}


def scan(root: Path):
    findings, inventory = [], {"files": 0, "scripts": [], "binaries": [], "skills": []}
    for p in sorted(root.rglob("*")):
        if not p.is_file() or ".git" in p.parts:
            continue
        inventory["files"] += 1
        rel = str(p.relative_to(root))
        raw = p.read_bytes()
        if b"\0" in raw[:4096]:
            inventory["binaries"].append(rel)
            continue
        if p.name == "SKILL.md":
            inventory["skills"].append(rel)
        if p.suffix in SCRIPT_EXT and (p.suffix or raw.startswith(b"#!")) and p.suffix != ".md":
            inventory["scripts"].append(rel)
        text = raw.decode("utf-8", "replace")
        for sev, rid, rx, why in RULES:
            for m in re.finditer(rx, text):
                line = text.count("\n", 0, m.start()) + 1
                findings.append({"sev": sev, "rule": rid, "file": rel, "line": line,
                                 "match": m.group(0)[:80], "why": why})
    return findings, inventory


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    as_json = "--json" in sys.argv
    report = {}
    for a in args:
        f, inv = scan(Path(a))
        report[a] = {"inventory": inv, "findings": f}
    if as_json:
        print(json.dumps(report, indent=2))
        return
    for target, r in report.items():
        inv, f = r["inventory"], r["findings"]
        counts = {s: sum(1 for x in f if x["sev"] == s) for s in ("HIGH", "MED", "LOW")}
        print(f"## {target}\nskills={len(inv['skills'])} files={inv['files']} scripts={len(inv['scripts'])} "
              f"binaries={len(inv['binaries'])}  HIGH={counts['HIGH']} MED={counts['MED']} LOW={counts['LOW']}")
        for b in inv["binaries"]:
            print(f"  BIN  {b}")
        seen = set()
        for x in f:
            if x["sev"] == "LOW":
                continue
            key = (x["rule"], x["file"])
            if key in seen:
                continue
            seen.add(key)
            print(f"  {x['sev']:4} {x['rule']:16} {x['file']}:{x['line']}  {x['match']!r}")


if __name__ == "__main__":
    main()
