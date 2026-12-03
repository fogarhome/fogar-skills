#!/usr/bin/env python3
"""Install the shared Fogar skills into a target repository.

  python3 scripts/install.py --target ../days

Reads <target>/.fogar-skills.json  ({"sets": ["review", "design"], "exclude": [], "adopt": []})
and writes:
  .claude/skills/<name>/        managed skills (Claude Code loads them automatically)
  .claude/agents/<name>.md      managed subagents
  .claude/fogar-skills.lock.json  what is managed, so removals are clean
  .agents/skills -> ../.claude/skills   same skills for Codex and other Agent Skills readers
  AGENTS.md                     managed block: where skills live and when to use each
  CLAUDE.md                     managed block importing AGENTS.md (skipped if already imported)

Repo-local skills/agents that are not in the lock file are never touched. A local
skill with the same name as a shared one wins, unless its name is listed in "adopt".
"""
import argparse, filecmp, json, os, re, shutil, subprocess, sys
from pathlib import Path

CENTRAL = Path(__file__).resolve().parent.parent
BEGIN, END = "<!-- BEGIN:fogar-skills -->", "<!-- END:fogar-skills -->"
DEFAULT_CFG = {"sets": ["review", "design"], "exclude": [], "adopt": []}


def frontmatter(md: Path) -> dict:
    text = md.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---", text, re.S)
    if not m:
        return {}
    out, key = {}, None
    for line in m.group(1).splitlines():
        kv = re.match(r"^([A-Za-z_-]+):\s*(.*)$", line)
        if kv:
            key, val = kv.group(1), kv.group(2).strip()
            out[key] = val.strip("\"'")
        elif key and line.startswith(" "):
            out[key] += " " + line.strip()
    return {k: re.sub(r"^[>|][-+]?\s*", "", v).strip().strip("\"'") for k, v in out.items()}


def same_tree(a: Path, b: Path) -> bool:
    cmp = filecmp.dircmp(a, b)
    if cmp.left_only or cmp.right_only or cmp.diff_files or cmp.funny_files:
        return False
    return all(same_tree(a / d, b / d) for d in cmp.common_dirs)


def replace_block(path: Path, block: str, header: str = "") -> None:
    wrapped = f"{BEGIN}\n{block.rstrip()}\n{END}"
    if path.exists():
        text = path.read_text(encoding="utf-8")
        if BEGIN in text and END in text:
            text = re.sub(re.escape(BEGIN) + r".*?" + re.escape(END), lambda _: wrapped, text, flags=re.S)
        else:
            text = text.rstrip() + "\n\n" + wrapped + "\n"
    else:
        text = (header + "\n\n" if header else "") + wrapped + "\n"
    path.write_text(text, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True)
    ap.add_argument("--central-ref", default=None, help="commit of fogar-skills being installed (for the lock file)")
    opts = ap.parse_args()
    tgt = Path(opts.target).resolve()

    cfg_file = tgt / ".fogar-skills.json"
    if not cfg_file.exists():
        cfg_file.write_text(json.dumps(DEFAULT_CFG, indent=2) + "\n")
    cfg = {**DEFAULT_CFG, **json.loads(cfg_file.read_text())}
    sets = json.loads((CENTRAL / "sets.json").read_text())

    want_skills, want_agents = [], []
    for s in cfg["sets"]:
        if s not in sets["sets"]:
            sys.exit(f"unknown set '{s}' in {cfg_file}; known: {', '.join(sets['sets'])}")
        want_skills += [x for x in sets["sets"][s]["skills"] if x not in want_skills]
        want_agents += [x for x in sets["sets"][s]["agents"] if x not in want_agents]
    want_skills = [x for x in want_skills if x not in cfg["exclude"]]
    want_agents = [x for x in want_agents if x not in cfg["exclude"]]

    skills_dir, agents_dir = tgt / ".claude/skills", tgt / ".claude/agents"
    lock_file = tgt / ".claude/fogar-skills.lock.json"
    old = json.loads(lock_file.read_text()) if lock_file.exists() else {"skills": [], "agents": []}

    open_dir = tgt / ".agents/skills"  # Agent Skills standard: OpenClaw, Codex, Vercel `skills` CLI…
    if open_dir.is_symlink():  # older installs linked it to .claude/skills; OpenClaw rejects that
        open_dir.unlink()
    old.setdefault("mirrored", [])

    # drop managed items that are no longer wanted
    for name in (set(old["skills"]) - set(want_skills)) | set(old["mirrored"]):
        shutil.rmtree(skills_dir / name, ignore_errors=True) if name in old["skills"] else None
        shutil.rmtree(open_dir / name, ignore_errors=True)
    for name in set(old["agents"]) - set(want_agents):
        (agents_dir / f"{name}.md").unlink(missing_ok=True)

    installed_skills, installed_agents, skipped = [], [], []
    skills_dir.mkdir(parents=True, exist_ok=True)
    for name in want_skills:
        src, dst = CENTRAL / "skills" / name, skills_dir / name
        if not (src / "SKILL.md").exists():
            sys.exit(f"shared skill '{name}' has no SKILL.md")
        if dst.exists() and name not in old["skills"] and name not in cfg["adopt"] and not same_tree(src, dst):
            skipped.append(name)  # a local skill with this name wins
            continue
        for d in (dst, open_dir / name):
            shutil.rmtree(d, ignore_errors=True)
            shutil.copytree(src, d, symlinks=True)
        installed_skills.append(name)

    # repo-local skills (edited in .claude/skills) are mirrored so other agents see them too
    mirrored = []
    for d in sorted(skills_dir.iterdir()):
        if d.is_dir() and (d / "SKILL.md").exists() and d.name not in installed_skills:
            shutil.rmtree(open_dir / d.name, ignore_errors=True)
            shutil.copytree(d, open_dir / d.name, symlinks=True)
            mirrored.append(d.name)
    if want_agents:
        agents_dir.mkdir(parents=True, exist_ok=True)
    for name in want_agents:
        src, dst = CENTRAL / "agents" / f"{name}.md", agents_dir / f"{name}.md"
        if dst.exists() and name not in old["agents"] and name not in cfg["adopt"] and not filecmp.cmp(src, dst, shallow=False):
            skipped.append(name)
            continue
        shutil.copy(src, dst)
        installed_agents.append(name)

    try:
        ref = opts.central_ref or subprocess.run(["git", "rev-parse", "HEAD"], cwd=CENTRAL, capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        ref = "unknown"
    lock_file.write_text(json.dumps({
        "source": "https://github.com/fogarhome/fogar-skills",
        "commit": ref,
        "sets": cfg["sets"],
        "skills": sorted(installed_skills),
        "agents": sorted(installed_agents),
        "local_overrides": sorted(skipped),
        "mirrored": mirrored,
    }, indent=2) + "\n")

    # weekly sync workflow, installed once (the repo may edit its schedule afterwards)
    wf = tgt / ".github/workflows/fogar-skills-sync.yml"
    if not wf.exists():
        wf.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(CENTRAL / "templates/fogar-skills-sync.yml", wf)

    # always-on rules from the chosen sets (e.g. Ponytail), injected into AGENTS.md
    rule_names = []
    for s in cfg["sets"]:
        rule_names += [r for r in sets["sets"][s].get("rules", []) if r not in rule_names]
    rules_text = ""
    for r in rule_names:
        body = (CENTRAL / "rules" / f"{r}.md").read_text(encoding="utf-8")
        body = "\n".join(l for l in body.splitlines()
                         if "repo itself" not in l and not l.startswith("<!--"))  # upstream-repo remarks
        body = re.sub(r"^# ", "### ", re.sub(r"^## ", "#### ", body, flags=re.M), flags=re.M)
        rules_text += f"\n{body.strip()}\n"

    # AGENTS.md block
    rows = []
    for name in sorted(p.name for p in skills_dir.iterdir() if (p / "SKILL.md").exists()):
        desc = frontmatter(skills_dir / name / "SKILL.md").get("description", "")
        desc = re.sub(r"\s+", " ", desc).replace("|", "/")
        if len(desc) > 220:
            desc = desc[:217].rsplit(" ", 1)[0] + "…"
        origin = "shared" if name in installed_skills else "this repo"
        rows.append(f"| `{name}` | {origin} | {desc} |")
    present = {p.name for p in skills_dir.iterdir()}
    routing = "\n".join(f"- **{r['when']}** → {r['use']}" for r in sets["routing"]
                        if all(n in present for n in r.get("needs", [])))
    agents_list = ", ".join(f"`{a}`" for a in sorted(installed_agents)) or "none"
    block = f"""## Agent skills (all AI agents)

This repo ships its own skills so every agent has them, whether or not they are installed
on the machine. The same skills are in two places, as real copies:

- `.agents/skills/<name>/SKILL.md`: read by OpenClaw, Codex and other Agent Skills hosts.
- `.claude/skills/<name>/SKILL.md`: read by Claude Code (invoke by name, e.g. `/code-review`).
- Any other agent: before a task that matches the table below, open that skill's `SKILL.md`
  and follow it. Paths inside a skill are relative to its folder.

Shared skills come from [fogarhome/fogar-skills](https://github.com/fogarhome/fogar-skills), where every
third-party skill is security-audited before use, and are overwritten by the weekly sync: change them
there. This repo's own skills are edited in `.claude/skills/` and mirrored to `.agents/skills/`.

### When to use what

{routing}

Use them in every development, review, audit, critique and improvement flow, not only when asked.
When a job needs several skills, split it across subagents with one role and its skill each,
and have them challenge each other's findings before reporting.

### Skills in this repo

| Skill | Origin | Use for |
|---|---|---|
{chr(10).join(rows)}

Shared subagents (`.claude/agents/`): {agents_list}.
""" + (f"\n### Always-on coding rules\n{rules_text}" if rules_text else "")
    replace_block(tgt / "AGENTS.md", block, header="# AGENTS.md")

    claude_md = tgt / "CLAUDE.md"
    current = claude_md.read_text(encoding="utf-8") if claude_md.exists() else ""
    outside = re.sub(re.escape(BEGIN) + r".*?" + re.escape(END), "", current, flags=re.S)
    if "@AGENTS.md" not in outside:
        replace_block(claude_md, "Shared agent skills and when to use them:\n@AGENTS.md", header="# CLAUDE.md")

    print(f"installed {len(installed_skills)} skills, {len(installed_agents)} agents into {tgt.name}")
    if skipped:
        print(f"kept local versions of: {', '.join(skipped)} (add to \"adopt\" to replace)")


if __name__ == "__main__":
    main()
