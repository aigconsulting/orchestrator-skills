import importlib.util, pathlib, shutil, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("check_snapshot", ROOT / "scripts" / "check_snapshot.py")
cn = importlib.util.module_from_spec(spec); spec.loader.exec_module(cn)


def git(*a, cwd):
    subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True,
                   env={"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
                        "GIT_COMMITTER_EMAIL": "t@t", "PATH": "/usr/bin:/bin:/usr/local/bin", "HOME": str(cwd)})


class Snapshot(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.dir = pathlib.Path(self.tmp.name)
        for repo, skills in (("alfa-skills", ["a1", "a2"]), ("beta-skills", ["b1", "b2"])):
            for s in skills:
                (self.dir / repo / s).mkdir(parents=True); (self.dir / repo / s / "SKILL.md").write_text("x")
        self.data = {"repos": {
            "alfa-skills": {"role": "steps", "commit": "0" * 40, "skills": ["a1", "a2"]},
            "beta-skills": {"role": "referral", "commit": "0" * 40, "skills": ["b1"]}}}

    def tearDown(self):
        self.tmp.cleanup()

    def test_ok_without_git(self):
        errs, warns = cn.check(self.data, self.dir)
        self.assertEqual(errs, [])
        self.assertTrue(all("commit non verificabile" in w for w in warns))

    def test_missing_skill_is_error(self):
        shutil.rmtree(self.dir / "alfa-skills" / "a2")
        errs, _ = cn.check(self.data, self.dir)
        self.assertTrue(any("alfa-skills/a2" in e for e in errs))

    def test_dir_without_skill_md_is_missing(self):
        (self.dir / "alfa-skills" / "a2" / "SKILL.md").unlink()
        errs, _ = cn.check(self.data, self.dir)
        self.assertTrue(any("alfa-skills/a2" in e for e in errs))

    def test_missing_repo_is_error(self):
        shutil.rmtree(self.dir / "beta-skills")
        errs, _ = cn.check(self.data, self.dir)
        self.assertTrue(any("beta-skills: checkout assente" in e for e in errs))

    def test_new_skill_is_warning_for_steps_repo_only(self):
        for repo, s in (("alfa-skills", "a3"), ("beta-skills", "b3")):
            (self.dir / repo / s).mkdir(); (self.dir / repo / s / "SKILL.md").write_text("x")
        errs, warns = cn.check(self.data, self.dir)
        self.assertEqual(errs, [])
        self.assertTrue(any("alfa-skills/a3" in w and "nuova" in w for w in warns))
        self.assertFalse(any("beta-skills/b3" in w for w in warns))

    def test_commit_mismatch_warning_or_error_when_strict(self):
        repo = self.dir / "alfa-skills"
        git("init", "-q", cwd=repo); git("add", "-A", cwd=repo); git("commit", "-q", "-m", "x", cwd=repo)
        errs, warns = cn.check(self.data, self.dir)
        self.assertEqual(errs, []); self.assertTrue(any("diverso dallo snapshot" in w for w in warns))
        errs, _ = cn.check(self.data, self.dir, strict_commit=True)
        self.assertTrue(any("diverso dallo snapshot" in e for e in errs))
        head = cn.head_commit(repo)
        self.data["repos"]["alfa-skills"]["commit"] = head
        errs, warns = cn.check(self.data, self.dir, strict_commit=True)
        self.assertEqual(errs, []); self.assertFalse(any("alfa-skills: HEAD" in w for w in warns))

    def test_cli_exit_codes(self):
        cmd = [sys.executable, "-I", str(ROOT / "scripts" / "check_snapshot.py")]
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)  # --repos-dir obbligatorio
        r = subprocess.run(cmd + ["--repos-dir", str(self.dir)], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)  # lo snapshot reale non coincide con i repo finti
        self.assertIn("ERRORE finance-orchestrator", r.stdout)
        r = subprocess.run(cmd + ["--repos-dir", str(self.dir), "--orchestrator", "ghost-orchestrator"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)


if __name__ == "__main__":
    unittest.main()
