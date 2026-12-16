import importlib.util, json, pathlib, re, shutil, subprocess, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


cs = load("check_skills")
vrp = load("validate_routing_plan")


class Catalog(unittest.TestCase):
    def test_catalog_has_orchestrators(self):
        self.assertIn("finance-orchestrator", [f.parent.name for f in cs.orchestrators()])

    def test_every_orchestrator_is_valid(self):
        errs = [e for f in cs.orchestrators() for e in cs.check_skill(f)]
        self.assertEqual(errs, [])

    def test_readme_matches_directories(self):
        self.assertEqual(cs.check_readme([f.parent.name for f in cs.orchestrators()]), [])

    def test_every_orchestrator_has_its_files_and_at_least_ten_cases(self):
        for name in vrp.discover_orchestrators():
            refs = ROOT / name / "references"
            for f in cs.REQUIRED_FILES:
                self.assertTrue((refs / f).is_file(), f"{name}/{f}")
            self.assertTrue(list(refs.glob("example-plan*.json")), name)
            text = (refs / "test-cases.md").read_text(encoding="utf-8")
            rows = [l for l in text.splitlines() if l[:1] == "|" and l.split("|")[1].strip().isdigit()]
            self.assertGreaterEqual(len(rows), 10, name)  # almeno dieci (cybersecurity-orchestrator ne ha 14)
            self.assertIn("Atteso", text)
            self.assertTrue("non ancora eseguiti con un agente isolato" in text or "eseguiti una volta con agente isolato" in text, name)

    def test_every_orchestrator_example_is_valid_and_map_consistent(self):
        for name in vrp.discover_orchestrators():
            data = vrp.load_map(name, ROOT)
            self.assertEqual(vrp.check_map(data, name), [], name)
            for f in (ROOT / name / "references").glob("example-plan*.json"):
                plan = json.loads(f.read_text(encoding="utf-8"))
                self.assertEqual(plan["orchestrator"], name)
                self.assertEqual(vrp.validate(plan, ROOT), [], f.name)

    def test_snapshot_commits_are_full_shas_and_consistent_across_orchestrators(self):
        seen = {}
        for name in vrp.discover_orchestrators():
            for repo, info in vrp.load_map(name, ROOT)["repos"].items():
                self.assertRegex(info["commit"], r"^[0-9a-f]{40}$")
                self.assertEqual(seen.setdefault(repo, info["commit"]), info["commit"], f"{repo}: SHA diverso fra orchestratori")

    def test_ci_checks_out_every_snapshot_repo_at_the_pinned_sha(self):
        ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        pinned = dict(re.findall(r"repository: aigconsulting/(\S+)\n\s+ref: ([0-9a-f]{40})", ci))
        for name in vrp.discover_orchestrators():
            for repo, info in vrp.load_map(name, ROOT)["repos"].items():
                self.assertEqual(pinned.get(repo), info["commit"], f"CI: {repo} assente o con SHA diverso dallo snapshot")
        self.assertEqual(pinned.get("skills-core"), "63b2779f2b6e09548ee006d0ac3c1d9373be2d90")
        for needle in ("check_snapshot.py", "check_skills.py", "validate_routing_plan.py", "unittest discover",
                       "check_status_vocabulary.py", "--strict", "RUNNER_TEMP"):
            self.assertIn(needle, ci)

    def test_no_pycache_tracked(self):
        if shutil.which("git") and (ROOT / ".git").exists():
            out = subprocess.run(["git", "-C", str(ROOT), "ls-files"], capture_output=True, text=True).stdout
            self.assertNotIn("pycache", out)
            self.assertNotIn(".pyc", out)


class CheckSkillsRules(unittest.TestCase):
    def build(self, root, skill_md=None, map_extra=None):
        shutil.copytree(ROOT / "finance-orchestrator", root / "finance-orchestrator")
        if skill_md is not None:
            (root / "finance-orchestrator" / "SKILL.md").write_text(skill_md, encoding="utf-8")
        shutil.copy(ROOT / "README.md", root / "README.md")

    def run_check(self, mutate):
        with tempfile.TemporaryDirectory() as t:
            root = pathlib.Path(t)
            self.build(root)
            sk = root / "finance-orchestrator" / "SKILL.md"
            sk.write_text(mutate(sk.read_text(encoding="utf-8")), encoding="utf-8")
            return cs.check_skill(sk, root)

    def test_clean_copy_is_valid(self):
        self.assertEqual(self.run_check(lambda t: t), [])

    def test_missing_section_rejected(self):
        errs = self.run_check(lambda t: t.replace("## Stati e esiti", "## Altro"))
        self.assertTrue(any("sezione mancante 'Stati e esiti'" in e for e in errs), errs)
        errs = self.run_check(lambda t: t.replace("## Fonti\n", "## Altro\n"))
        self.assertTrue(any("'Fonti'" in e for e in errs), errs)

    def test_link_outside_orchestrator_rejected(self):
        errs = self.run_check(lambda t: t + "\n[x](../README.md)\n")
        self.assertTrue(any("esterno all'orchestratore" in e for e in errs), errs)

    def test_link_to_other_repo_skill_rejected(self):
        errs = self.run_check(lambda t: t + "\n[x](../financial-analysis-skills/financial-statement-analyzer/SKILL.md)\n")
        self.assertTrue(any("rotto" in e or "esterno" in e for e in errs), errs)

    def test_url_to_other_aig_repo_rejected(self):
        errs = self.run_check(lambda t: t + "\n[x](https://github.com/aigconsulting/risk-management-skills)\n")
        self.assertTrue(any("altro repo AIG" in e for e in errs), errs)

    def test_internal_link_allowed_and_broken_internal_rejected(self):
        self.assertEqual(self.run_check(lambda t: t + "\n[ok](references/plan-template.md)\n"), [])
        errs = self.run_check(lambda t: t + "\n[no](references/inesistente.md)\n")
        self.assertTrue(any("rotto" in e for e in errs), errs)

    def test_skill_not_in_snapshot_rejected(self):
        errs = self.run_check(lambda t: t + "\nVedi `risk-management-skills/risk-fantasma`.\n")
        self.assertTrue(any("assente dallo snapshot" in e for e in errs), errs)

    def test_routable_skill_not_listed_rejected(self):
        errs = self.run_check(lambda t: t.replace("`venture-capital-skills/vc-pitch-designer`", "vc-pitch"))
        self.assertTrue(any("non elenca" in e for e in errs), errs)

    def test_missing_vocabulary_state_rejected(self):
        errs = self.run_check(lambda t: t.replace("NON_APPLICABILE", "N_A"))
        self.assertTrue(any("NON_APPLICABILE" in e for e in errs), errs)

    def test_frontmatter_name_must_match_folder(self):
        errs = self.run_check(lambda t: t.replace("name: finance-orchestrator", "name: altro-orchestrator", 1))
        self.assertTrue(any("diverso dalla cartella" in e for e in errs), errs)

    def test_readme_rules(self):
        with tempfile.TemporaryDirectory() as t:
            root = pathlib.Path(t); self.build(root)
            both = sorted(f.parent.name for f in cs.orchestrators())
            for n in both:
                if not (root / n).exists():
                    shutil.copytree(ROOT / n, root / n)
            self.assertEqual(cs.check_readme(both, root), [])
            self.assertTrue(any("non elencato" in e for e in cs.check_readme(both + ["x-orchestrator"], root)))
            self.assertTrue(any("inesistente" in e for e in cs.check_readme(["finance-orchestrator"], root)))
            (root / "README.md").write_text("[a](ghost-orchestrator/SKILL.md)", encoding="utf-8")
            self.assertTrue(any("inesistente" in e for e in cs.check_readme(["finance-orchestrator"], root)))


if __name__ == "__main__":
    unittest.main()
