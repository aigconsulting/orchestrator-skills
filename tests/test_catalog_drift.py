import importlib.util, json, os, pathlib, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


bc = load("build_catalog")
cd = load("check_drift")
ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
       "GIT_COMMITTER_EMAIL": "t@t", "PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": "/nonexistent"}


def git(cwd, *a):
    return subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True, env=ENV).stdout.strip()


def make_repo(path, skills, layout="."):
    path = pathlib.Path(path); path.mkdir(parents=True, exist_ok=True)
    git(path, "init", "-q", "-b", "main")
    for s in skills:
        add_skill(path, s, layout)
    return commit(path, "init")


def add_skill(path, name, layout="."):
    d = pathlib.Path(path) / (layout if layout != "." else "") / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "SKILL.md").write_text(f"# {name}\ncontenuto della skill {name} abbastanza lungo da essere riconosciuto come rinomina\n" * 3)


def commit(path, msg):
    git(path, "add", "-A"); git(path, "commit", "-q", "--allow-empty", "-m", msg)
    return git(path, "rev-parse", "HEAD")


class CompareSkills(unittest.TestCase):
    def test_no_drift(self):
        r = cd.compare_skills(["a", "b"], ["a", "b"], "steps")
        self.assertEqual(r, {"new": [], "removed": [], "renamed": []})

    def test_new_skill_only_for_steps(self):
        self.assertEqual(cd.compare_skills(["a"], ["a", "b"], "steps")["new"], ["b"])
        self.assertEqual(cd.compare_skills(["a"], ["a", "b"], "referral")["new"], [])

    def test_removed_skill(self):
        self.assertEqual(cd.compare_skills(["a", "b"], ["a"], "referral")["removed"], ["b"])

    def test_renamed_skill_not_new_nor_removed(self):
        r = cd.compare_skills(["a", "b"], ["a", "c"], "steps", renames=[("b", "c")])
        self.assertEqual(r, {"new": [], "removed": [], "renamed": [("b", "c")]})


class DriftOnGit(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.dir = pathlib.Path(self.tmp.name)
        self.repo = self.dir / "alfa-skills"
        self.pinned = make_repo(self.repo, ["a1", "a2"])
        self.info = {"role": "steps", "commit": self.pinned, "skills": ["a1", "a2"]}

    def tearDown(self):
        self.tmp.cleanup()

    def test_no_drift(self):
        r = cd.compare_repo("alfa-skills", self.info, self.dir)
        self.assertEqual((r["status"], r["ahead"]), ("ok", 0))
        self.assertFalse(cd.has_drift(r)); self.assertEqual(cd.format_result(r), [])

    def test_commits_ahead_without_skill_changes(self):
        (self.repo / "a1" / "extra.md").write_text("x"); commit(self.repo, "c1")
        (self.repo / "a1" / "extra.md").write_text("y"); commit(self.repo, "c2")
        r = cd.compare_repo("alfa-skills", self.info, self.dir)
        self.assertEqual((r["status"], r["ahead"]), ("deriva", 2))
        self.assertIn("avanti di 2 commit", "\n".join(cd.format_result(r)))

    def test_new_skill(self):
        add_skill(self.repo, "a3"); commit(self.repo, "nuova")
        r = cd.compare_repo("alfa-skills", self.info, self.dir)
        self.assertEqual((r["new"], r["ahead"]), (["a3"], 1))
        self.assertIn("skill nuova: a3", "\n".join(cd.format_result(r)))

    def test_removed_skill(self):
        git(self.repo, "rm", "-rq", "a2"); commit(self.repo, "rimossa")
        r = cd.compare_repo("alfa-skills", self.info, self.dir)
        self.assertEqual((r["removed"], r["new"], r["renamed"]), (["a2"], [], []))

    def test_renamed_skill(self):
        git(self.repo, "mv", "a2", "a2-nuova"); commit(self.repo, "rinomina")
        r = cd.compare_repo("alfa-skills", self.info, self.dir)
        self.assertEqual((r["renamed"], r["new"], r["removed"]), ([("a2", "a2-nuova")], [], []))

    def test_pinned_missing_from_clone(self):
        info = dict(self.info, commit="f" * 40)
        r = cd.compare_repo("alfa-skills", info, self.dir)
        self.assertEqual((r["status"], r["ahead"]), ("pinned_assente", None))
        self.assertIn("non presente nel clone", "\n".join(cd.format_result(r)))
        self.assertTrue(cd.has_drift(r))

    def test_missing_clone(self):
        r = cd.compare_repo("ghost-skills", self.info, self.dir)
        self.assertEqual(r["status"], "clone_assente"); self.assertTrue(cd.has_drift(r))

    def test_only_main_is_considered(self):
        git(self.repo, "checkout", "-q", "-b", "feat"); add_skill(self.repo, "a9"); commit(self.repo, "su feat")
        r = cd.compare_repo("alfa-skills", self.info, self.dir)
        self.assertEqual(r["status"], "ok")

    def test_cli_exit_codes(self):
        data = {"repos": {"alfa-skills": self.info}}
        add_skill(self.repo, "a3"); commit(self.repo, "nuova")
        res = cd.drift_report(data, self.dir)
        self.assertTrue(any(cd.has_drift(x) for x in res))
        cmd = [sys.executable, "-I", str(ROOT / "scripts" / "check_drift.py"), "--repos-dir", str(self.dir)]
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)  # report: exit 0 anche con deriva (qui: clone assenti dello snapshot reale)
        self.assertIn("clone assente", r.stdout)
        r = subprocess.run(cmd + ["--fail-on-drift"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        r = subprocess.run(cmd[:-2] + ["--repos-dir", str(self.dir / "nope")], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)
        r = subprocess.run(cmd + ["--orchestrator", "ghost-orchestrator"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)


MAP = """# mappa
```json routing-data
{"version": 1, "orchestrator": "demo-orchestrator",
 "referral_repos": {"gamma-skills": []},
 "repos": {"alfa-skills": {"role": "steps", "commit": "%s", "skills": ["a1"]},
           "beta-skills": {"role": "referral", "commit": "%s", "skills": ["b1"]}}}
```
"""


class BuildCatalog(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); t = pathlib.Path(self.tmp.name)
        self.repos = t / "repos"; self.repos.mkdir()
        self.root = t / "orch"
        (self.root / "demo-orchestrator" / "references").mkdir(parents=True)
        (self.root / "demo-orchestrator" / "SKILL.md").write_text("# demo\n")
        (self.root / "demo-orchestrator" / "references" / "routing-map.md").write_text(MAP % ("0" * 40, "0" * 40))
        git(self.root, "init", "-q", "-b", "main"); commit(self.root, "init")
        self.alfa = make_repo(self.repos / "alfa-skills", ["a2", "a1"])
        make_repo(self.repos / "beta-skills", ["b1"])
        make_repo(self.repos / "training-skills", ["t1"], layout="skills")
        make_repo(self.repos / "skills-core", [])
        make_repo(self.repos / "vuoto-skills", [])

    def tearDown(self):
        self.tmp.cleanup()

    def entries(self, cat):
        return {e["repo"]: e for e in cat["repos"]}

    def test_roles_skills_and_orchestrators(self):
        cat, warns = bc.build(self.repos, self.root)
        e = self.entries(cat)
        self.assertEqual(e["alfa-skills"]["skills"], ["a1", "a2"])
        self.assertEqual((e["alfa-skills"]["role"], e["alfa-skills"]["skill_count"], e["alfa-skills"]["main"]), ("skills", 2, self.alfa))
        self.assertEqual(e["alfa-skills"]["orchestrators"], {"steps": ["demo-orchestrator"], "referral": []})
        self.assertEqual(e["beta-skills"]["orchestrators"], {"steps": [], "referral": ["demo-orchestrator"]})
        self.assertEqual(e["skills-core"]["role"], "core")
        self.assertEqual(e["orchestrator-skills"]["role"], "orchestrators")
        self.assertEqual(e["orchestrator-skills"]["skills"], ["demo-orchestrator"])
        self.assertEqual((e["training-skills"]["skills_path"], e["training-skills"]["skills"]), ("skills", ["t1"]))
        self.assertNotIn("vuoto-skills", e)

    def test_missing_repos_are_omitted_and_reported(self):
        cat, warns = bc.build(self.repos, self.root)
        self.assertNotIn("gamma-skills", self.entries(cat))
        self.assertTrue(any(w.startswith("gamma-skills: clone assente") for w in warns))
        self.assertTrue(any(w.startswith("ai-act-skills: clone assente") for w in warns))

    def test_deterministic_sorted_and_no_dates(self):
        a = bc.render_json(bc.build(self.repos, self.root)[0]); b = bc.render_json(bc.build(self.repos, self.root)[0])
        self.assertEqual(a, b)
        names = [e["repo"] for e in json.loads(a)["repos"]]
        self.assertEqual(names, sorted(names))
        self.assertNotIn("generated_at", a)
        self.assertIn("| `alfa-skills` | skills | 2 |", bc.render_md(json.loads(a)))

    def test_check_detects_differences(self):
        cat, _ = bc.build(self.repos, self.root)
        (self.root / "catalog").mkdir()
        self.assertTrue(any("file assente" in x for x in bc.check(cat, self.root)))
        (self.root / "catalog" / "catalog.json").write_text(bc.render_json(cat))
        (self.root / "catalog" / "CATALOG.md").write_text(bc.render_md(cat))
        self.assertEqual(bc.check(cat, self.root), [])
        add_skill(self.repos / "alfa-skills", "a3"); commit(self.repos / "alfa-skills", "nuova")
        cat2, _ = bc.build(self.repos, self.root)
        diffs = bc.check(cat2, self.root)
        self.assertTrue(any("a3" in x for x in diffs))

    def test_own_sha_is_not_recorded_and_new_commit_keeps_check_green(self):
        cat, _ = bc.build(self.repos, self.root)
        own = [e for e in cat["repos"] if e["repo"] == bc.SELF_REPO]
        self.assertEqual(len(own), 1); self.assertIsNone(own[0]["main"])
        (self.root / "catalog").mkdir(exist_ok=True)
        (self.root / "catalog" / "catalog.json").write_text(bc.render_json(cat))
        (self.root / "catalog" / "CATALOG.md").write_text(bc.render_md(cat))
        (self.root / "extra.txt").write_text("x"); commit(self.root, "altro commit")
        cat2, _ = bc.build(self.repos, self.root)
        self.assertEqual(bc.check(cat2, self.root), [])
        # un altro repo che avanza resta rilevato
        add_skill(self.repos / "alfa-skills", "a9"); commit(self.repos / "alfa-skills", "n")
        cat3, _ = bc.build(self.repos, self.root)
        self.assertTrue(bc.check(cat3, self.root))

    def test_uncommitted_work_is_not_in_catalog(self):
        add_skill(self.repos / "alfa-skills", "zz")
        self.assertEqual(self.entries(bc.build(self.repos, self.root)[0])["alfa-skills"]["skills"], ["a1", "a2"])


class RealCatalogFile(unittest.TestCase):
    def test_committed_catalog_is_well_formed_and_matches_routing_maps(self):
        cat = json.loads((ROOT / "catalog" / "catalog.json").read_text(encoding="utf-8"))
        names = [e["repo"] for e in cat["repos"]]
        self.assertEqual(names, sorted(names)); self.assertEqual(len(names), len(set(names)))
        inc = bc.orchestrator_includes(ROOT)
        for e in cat["repos"]:
            if e["repo"] == "orchestrator-skills":
                self.assertIsNone(e["main"])
            else:
                self.assertRegex(e["main"], r"^[0-9a-f]{40}$")
            self.assertIn(e["role"], ("skills", "core", "orchestrators"))
            self.assertEqual(e["skill_count"], len(e["skills"])); self.assertEqual(e["skills"], sorted(e["skills"]))
            want = inc.get(e["repo"], {"steps": set(), "referral": set()})
            self.assertEqual(e["orchestrators"], {"steps": sorted(want["steps"]), "referral": sorted(want["referral"])}, e["repo"])
        self.assertNotIn("generated_at", cat)

    def test_cli_check_exit_codes(self):
        cmd = [sys.executable, "-I", str(ROOT / "scripts" / "build_catalog.py")]
        self.assertEqual(subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True).returncode, 2)
        with tempfile.TemporaryDirectory() as d:
            r = subprocess.run(cmd + ["--repos-dir", d, "--check"], cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)  # repos-dir vuoto: il catalogo scritto non coincide
            r = subprocess.run(cmd + ["--repos-dir", d + "/nope", "--check"], cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(r.returncode, 2)


if __name__ == "__main__":
    unittest.main()
