"""scripts/vendor.py against a fake local upstream (no network): python3 -I -m unittest discover -s tests -v"""
import json, os, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

VENDOR = Path(__file__).resolve().parent.parent / "scripts" / "vendor.py"
FAKE_REPO = "https://fake.invalid/up.git"
MARKER = "FAKE-MARKER-not-a-secret"


class VendorTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        (self.tmp / "home").mkdir()
        self.up = self.tmp / "up"
        self.root = self.tmp / "root"
        (self.root / "scripts").mkdir(parents=True)
        shutil.copy(VENDOR, self.root / "scripts" / "vendor.py")
        # Outside the upstream: what a link must never bring in.
        (self.tmp / "outside").mkdir()
        (self.tmp / "outside" / "creds.config").write_text(MARKER)
        gitconfig = self.tmp / "gitconfig"
        gitconfig.write_text(
            f'[url "file://{self.up}"]\n\tinsteadOf = {FAKE_REPO}\n'
            '[protocol "file"]\n\tallow = always\n'
            "[user]\n\tname = test\n\temail = test@example.invalid\n")
        self.env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(self.tmp / "home"),
                    "GIT_CONFIG_GLOBAL": str(gitconfig), "GIT_CONFIG_NOSYSTEM": "1", "LC_ALL": "C",
                    "GIT_ALLOW_PROTOCOL": "file"}
        self.git("init", "-q", "-b", "main", str(self.up))
        self.write("LICENSE", "fake licence\n")
        self.write("skills/good/SKILL.md", "---\nname: good\ndescription: d\n---\nbody\n")

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.up if self.up.exists() else None, env=self.env, check=True,
                       capture_output=True)

    def write(self, rel, text):
        p = self.up / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    def link(self, rel, target):
        p = self.up / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        os.symlink(target, p)

    def vendor(self, items):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "up")
        (self.root / "sources.json").write_text(json.dumps({"sources": [{
            "repo": FAKE_REPO, "license": "MIT", "track": "main", "ref": "0" * 40,
            "license_file": "LICENSE", "items": items}]}))
        return subprocess.run([sys.executable, "-I", str(self.root / "scripts" / "vendor.py"), "--update"],
                              cwd=self.root, env=self.env, capture_output=True, text=True, timeout=60)

    def assert_no_marker(self):
        for f in self.root.rglob("*"):
            self.assertFalse(f.is_symlink(), f)
            if f.is_file():
                self.assertNotIn(MARKER, f.read_text(errors="replace"), f)

    def test_plain_skill_is_copied(self):
        r = self.vendor([{"kind": "skill", "path": "skills/good", "name": "good"}])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("name: good", (self.root / "skills/good/SKILL.md").read_text())
        self.assertTrue((self.root / "skills/good/LICENSE").is_file())
        self.assertIn("commit: ", (self.root / "skills/good/UPSTREAM").read_text())
        self.assertNotEqual(json.loads((self.root / "sources.json").read_text())["sources"][0]["ref"], "0" * 40)

    def test_link_to_outside_dir_is_refused(self):
        self.link("skills/good/leak", str(self.tmp / "outside"))
        r = self.vendor([{"kind": "skill", "path": "skills/good", "name": "good"}])
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("symbolic link", r.stderr)
        self.assert_no_marker()

    def test_linked_item_path_is_refused(self):
        self.link("skills/x", str(self.tmp / "outside"))
        r = self.vendor([{"kind": "skill", "path": "skills/x", "name": "x"}])
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("symbolic link", r.stderr)
        self.assert_no_marker()

    def test_link_inside_ignored_dir_is_allowed(self):
        self.link("skills/good/extra/leak", str(self.tmp / "outside"))
        r = self.vendor([{"kind": "skill", "path": "skills/good", "name": "good", "ignore": ["extra"]}])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse((self.root / "skills/good/extra").exists())
        self.assert_no_marker()

    def test_linked_license_is_refused(self):
        (self.up / "LICENSE").unlink()
        self.link("LICENSE", str(self.tmp / "outside" / "creds.config"))
        r = self.vendor([{"kind": "skill", "path": "skills/good", "name": "good"}])
        self.assertNotEqual(r.returncode, 0)
        self.assert_no_marker()

    def test_agent_tools_are_set_from_sources(self):
        self.write("agents/a.md", "---\nname: a\ntools:\n  - Bash\nmodel: inherit\n---\nbody\n")
        self.write("agents/b.md", "---\nname: b\ntools: Bash\n---\nbody\n")
        r = self.vendor([{"kind": "agent", "path": "agents/a.md", "name": "a", "tools": "Read, Edit, Glob, Grep"},
                         {"kind": "agent", "path": "agents/b.md", "name": "b"}])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual((self.root / "agents/a.md").read_text(),
                         "---\nname: a\nmodel: inherit\ntools: Read, Edit, Glob, Grep\n---\nbody\n")
        self.assertEqual((self.root / "agents/b.md").read_text(), "---\nname: b\ntools: Bash\n---\nbody\n")

    def test_linked_agent_and_rules_are_refused(self):
        for kind in ("agent", "rules"):
            with self.subTest(kind=kind):
                self.link(f"{kind}/x.md", str(self.tmp / "outside" / "creds.config"))
                r = self.vendor([{"kind": kind, "path": f"{kind}/x.md", "name": "x"}])
                self.assertNotEqual(r.returncode, 0)
                self.assert_no_marker()


if __name__ == "__main__":
    unittest.main()
