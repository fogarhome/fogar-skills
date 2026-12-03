#!/usr/bin/env python3
"""Validate the catalogue: every skill/agent named in sets.json exists and has sane frontmatter."""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from install import frontmatter  # noqa: E402

errors = []
sets = json.loads((ROOT / "sets.json").read_text())
json.loads((ROOT / "sources.json").read_text())
json.loads((ROOT / "consumers.json").read_text())
for repo, sl in json.loads((ROOT / "consumers.json").read_text()).items():
    if not repo.startswith("_"):
        errors += [f"consumers.json: {repo} has unknown set {x}" for x in sl if x not in sets["sets"]]

for set_name, s in sets["sets"].items():
    for name in s["skills"]:
        md = ROOT / "skills" / name / "SKILL.md"
        if not md.exists():
            errors.append(f"{set_name}: skills/{name}/SKILL.md missing")
            continue
        fm = frontmatter(md)
        if fm.get("name") != name:
            errors.append(f"skills/{name}: frontmatter name is {fm.get('name')!r}")
        if not fm.get("description"):
            errors.append(f"skills/{name}: empty description")
        elif len(fm["description"]) > 1024:
            errors.append(f"skills/{name}: description over 1024 chars")
        if not re.fullmatch(r"[a-z0-9-]{1,64}", name):
            errors.append(f"skills/{name}: name must be kebab-case, max 64")
    for name in s["agents"]:
        md = ROOT / "agents" / f"{name}.md"
        if not md.exists():
            errors.append(f"{set_name}: agents/{name}.md missing")
        elif frontmatter(md).get("name") != name:
            errors.append(f"agents/{name}.md: frontmatter name mismatch")

listed = {n for s in sets["sets"].values() for n in s["skills"]}
for d in (ROOT / "skills").iterdir():
    if d.is_dir() and d.name not in listed:
        errors.append(f"skills/{d.name} is not in any set")

print("\n".join(errors) or "catalogue OK")
sys.exit(1 if errors else 0)
