#!/usr/bin/env python3
"""Refresh vendored skills/agents from their upstream repos (sources.json).

  python3 scripts/vendor.py            # re-copy everything at the pinned refs
  python3 scripts/vendor.py --update   # move tracked sources to the tip of their branch, then copy

Own skills (listed in sets.json but absent from sources.json) are never touched.
Frozen sources (track: null) are skipped; edit them in place.
An agent item with "tools" gets that `tools:` line in its frontmatter on every copy.
"""
import argparse, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def git(*args, cwd=None):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def no_links(base, rel, ignore=None):
    """base/rel, refusing any symbolic link in its path or in what would be copied from it (never followed)."""
    path = base / rel
    links = [] if path.resolve() == path else [path]
    for d, dirs, files in os.walk(path):  # os.walk does not descend into linked dirs
        skip = ignore(d, dirs + files) if ignore else set()
        dirs[:] = [n for n in dirs if n not in skip]
        links += [Path(d, n) for n in dirs + files if n not in skip and os.path.islink(os.path.join(d, n))]
    if links:
        sys.exit(f"refusing to vendor symbolic link {links[0].relative_to(base)}")
    return path


def set_tools(md, tools):
    """Replace the `tools:` entry of an agent's frontmatter with `tools: <tools>`."""
    text = md.read_text(encoding="utf-8")
    head, sep, body = text.partition("\n---\n")
    if not text.startswith("---\n") or not sep:
        sys.exit(f"{md.name}: no frontmatter to set tools in")
    lines, skipping = [], False
    for line in head.split("\n"):
        skipping = line.startswith("tools:") or (skipping and line[:1] in (" ", "\t", "-"))
        if not skipping:
            lines.append(line)
    md.write_text("\n".join(lines + [f"tools: {tools}"]) + sep + body, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--update", action="store_true", help="bump tracked refs to the branch tip")
    opts = ap.parse_args()

    cfg_path = ROOT / "sources.json"
    cfg = json.loads(cfg_path.read_text())
    changed = False

    for src in cfg["sources"]:
        if not src["repo"].startswith("https://"):
            continue  # local frozen copy, maintained in place
        if opts.update and not src.get("track"):
            continue  # frozen at its pinned commit
        with tempfile.TemporaryDirectory() as tmp:
            # shallow, sparse fetch of exactly one commit: works for huge repos (home-assistant/core)
            ref = src["track"] if opts.update else src["ref"]
            paths = [i["path"] for i in src["items"]] + ([src["license_file"]] if src.get("license_file") else [])
            git("init", "-q", tmp)
            git("remote", "add", "origin", src["repo"], cwd=tmp)
            git("sparse-checkout", "set", "--no-cone", *[f"/{p}" for p in paths], cwd=tmp)
            git("fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", ref, cwd=tmp)
            git("checkout", "-q", "FETCH_HEAD", cwd=tmp)
            sha = git("rev-parse", "HEAD", cwd=tmp)
            if sha != src["ref"]:
                src["ref"], changed = sha, True
            base = Path(tmp).resolve()
            lic = no_links(base, src["license_file"]) if src.get("license_file") else None
            for item in src["items"]:
                ignore = shutil.ignore_patterns(".git", *item.get("ignore", []))
                origin = no_links(base, item["path"], ignore if item["kind"] == "skill" else None)
                if not origin.exists():
                    sys.exit(f"missing upstream path {item['path']} in {src['repo']}@{sha}")
                if item["kind"] == "skill":
                    dest = ROOT / "skills" / item["name"]
                    shutil.rmtree(dest, ignore_errors=True)
                    shutil.copytree(origin, dest, ignore=ignore)
                    if lic and not any(dest.glob("LICENSE*")):
                        shutil.copy(lic, dest / "LICENSE")
                    (dest / "UPSTREAM").write_text(
                        f"source: {src['repo']}\npath: {item['path']}\ncommit: {sha}\nlicense: {src['license']}\n"
                        "Vendored by fogarhome/fogar-skills (scripts/vendor.py). Do not edit here; edit upstream or fork.\n")
                elif item["kind"] == "rules":  # always-on rules injected into AGENTS.md
                    dest = ROOT / "rules" / f"{item['name']}.md"
                    dest.parent.mkdir(exist_ok=True)
                    body = origin.read_text(encoding="utf-8")
                    dest.write_text(f"<!-- {src['repo']} @ {sha[:12]} ({src['license']}) -->\n{body}", encoding="utf-8")
                else:
                    dest = ROOT / "agents" / f"{item['name']}.md"
                    dest.parent.mkdir(exist_ok=True)
                    shutil.copy(origin, dest)
                    if item.get("tools"):
                        set_tools(dest, item["tools"])
            print(f"{src['repo']} @ {sha[:12]}")

    if changed:
        cfg_path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
