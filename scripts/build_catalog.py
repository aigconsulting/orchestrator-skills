#!/usr/bin/env python3
"""Meta-catalogo dei repo di skill AIG (solo libreria standard).

Uso:
    python3 scripts/build_catalog.py --repos-dir DIR [--check]

DIR contiene un clone per repo (DIR/<repo>). Per ogni repo che ha cartelle con SKILL.md
(e per skills-core e orchestrator-skills come ruoli distinti) scrive:
- catalog/catalog.json  ordinato e deterministico (nessuna data): repo, ruolo, numero e nomi delle
  skill, SHA di `main`, orchestratori che includono il repo come `steps` o `referral` (letti dai
  blocchi `routing-data` delle routing-map);
- catalog/CATALOG.md    la stessa informazione in tabella.
Le skill e lo SHA sono letti dall'albero git di `main` del clone (non dalla working copy). Se un
repo non ha cartelle `*/SKILL.md` si usa `skills/*/SKILL.md` (campo `skills_path`).
orchestrator-skills è sempre questo repo (ROOT); le sue skill sono lette da `main` di questo clone, ma il suo SHA non è registrato (`main: null`): un catalogo che contiene lo SHA del repo che lo contiene sarebbe sempre in ritardo di un commit.
I repo noti ma assenti da DIR non compaiono nel catalogo: vengono solo segnalati (mai inventati).
Con --check il catalogo scritto è confrontato con quello ricostruibile: exit 1 se differiscono.
Exit 0 ok, 1 differenze (--check), 2 errori d'uso.
"""
import argparse
import importlib.util
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
CATALOG_DIR = "catalog"
SELF_REPO = "orchestrator-skills"
CORE_REPO = "skills-core"
# Repo AIG noti: servono solo a segnalare quelli assenti da --repos-dir.
KNOWN_REPOS = sorted([
    "ai-act-skills", "GDPR-skills", "eu-funding-skills", "business-funding-skills", "design-italia-skills",
    "investment-simulation-skills", "financial-analysis-skills", "risk-management-skills",
    "venture-capital-skills", "digital-transformation-skills", "internationalization-skills",
    "intellectual-property-skills", "innovation-skills", "strategic-marketing-skills", "training-skills",
    "cybersecurity-skills", "gap-analysis-skills", "remediation-planning-skills", "report-generation-skills",
    "italian-institutional-editor-skills", CORE_REPO, SELF_REPO])

_spec = importlib.util.spec_from_file_location("vrp", pathlib.Path(__file__).with_name("validate_routing_plan.py"))
vrp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(vrp)


def _git(repo_dir, *args):
    try:
        out = subprocess.run(["git", "-C", str(repo_dir), *args], capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    return out.stdout


def main_sha(repo_dir):
    """SHA completo di `main` del clone (altrimenti None)."""
    out = _git(repo_dir, "rev-parse", "--verify", "-q", "refs/heads/main^{commit}")
    return out.strip() if out else None


def skills_at(repo_dir, sha):
    """(percorso, nomi ordinati) delle skill nell'albero di `sha`: `*/SKILL.md`, altrimenti `skills/*/SKILL.md`."""
    out = _git(repo_dir, "ls-tree", "-r", "--name-only", sha)
    if out is None:
        return None, []
    files = out.splitlines()
    top = sorted(m.group(1) for f in files if (m := re.fullmatch(r"([^/]+)/SKILL\.md", f)))
    if top:
        return ".", top
    sub = sorted(m.group(1) for f in files if (m := re.fullmatch(r"skills/([^/]+)/SKILL\.md", f)))
    return ("skills", sub) if sub else (".", [])


def orchestrator_includes(root=ROOT):
    """{repo: {"steps": [orchestratori], "referral": [orchestratori]}} dalle routing-map."""
    inc = {}
    for name in vrp.discover_orchestrators(root):
        data = vrp.load_map(name, root)
        for repo, info in (data.get("repos") or {}).items():
            role = "steps" if isinstance(info, dict) and info.get("role") == "steps" else "referral"
            inc.setdefault(repo, {"steps": set(), "referral": set()})[role].add(name)
        for repo in (data.get("referral_repos") or {}):
            inc.setdefault(repo, {"steps": set(), "referral": set()})["referral"].add(name)
    return inc


def known_repos(root=ROOT):
    """Repo noti: elenco fisso più quelli citati nelle routing-map."""
    return sorted(set(KNOWN_REPOS) | {r for r in orchestrator_includes(root) if not r.endswith("-orchestrator")})


def build(repos_dir, root=ROOT):
    """Restituisce (catalogo, avvisi). Il catalogo non contiene date."""
    repos_dir, root = pathlib.Path(repos_dir), pathlib.Path(root)
    inc = orchestrator_includes(root)
    entries, warnings, present = [], [], set()
    # orchestrator-skills = questo repo; un clone omonimo in repos_dir non lo sostituisce.
    candidates = {r: repos_dir / r for r in known_repos(root) if r != SELF_REPO}
    candidates[SELF_REPO] = root
    for repo in sorted(candidates):
        d = candidates[repo]
        if not d.is_dir():
            continue
        sha = main_sha(d)
        if sha is None:
            warnings.append(f"{repo}: nessun ramo main in un repository git, omesso")
            continue
        path, skills = skills_at(d, sha)
        role = "core" if repo == CORE_REPO else "orchestrators" if repo == SELF_REPO else "skills"
        if not skills and role == "skills":
            warnings.append(f"{repo}: nessuna cartella con SKILL.md, omesso")
            continue
        present.add(repo)
        i = inc.get(repo, {"steps": set(), "referral": set()})
        entries.append({
            "repo": repo, "role": role, "skills_path": path, "skill_count": len(skills), "skills": skills,
            "main": None if repo == SELF_REPO else sha, "orchestrators": {"steps": sorted(i["steps"]), "referral": sorted(i["referral"])}})
    for repo in known_repos(root):
        if repo not in present and not any(repo in w for w in warnings):
            warnings.append(f"{repo}: clone assente in {repos_dir}, omesso dal catalogo")
    return {"version": 1, "repos": entries}, sorted(warnings)


def render_json(catalog):
    return json.dumps(catalog, indent=2, ensure_ascii=False, sort_keys=True) + "\n"


def render_md(catalog):
    lines = ["# Catalogo dei repo di skill AIG", "",
             "Generato da `scripts/build_catalog.py` (non modificare a mano; vedi README, «Catalogo e deriva»). "
             "Lo SHA è quello di `main` del clone al momento della generazione.", "",
             "| Repo | Ruolo | Skill | `main` | Orchestratori (passi) | Orchestratori (rinvio) |",
             "| --- | --- | --- | --- | --- | --- |"]
    for e in catalog["repos"]:
        o = e["orchestrators"]
        fmt = lambda xs: ", ".join(f"`{x}`" for x in xs) or "-"
        lines.append(f"| `{e['repo']}` | {e['role']} | {e['skill_count']} | {('`' + e['main'][:12] + '`') if e['main'] else '-'} | {fmt(o['steps'])} | {fmt(o['referral'])} |")
    lines += ["", "## Skill per repo", ""]
    for e in catalog["repos"]:
        lines.append(f"- `{e['repo']}` ({e['skill_count']}): " + (", ".join(f"`{s}`" for s in e["skills"]) or "nessuna"))
    return "\n".join(lines) + "\n"


def diff_texts(name, old, new):
    import difflib
    return list(difflib.unified_diff(old.splitlines(), new.splitlines(), f"{name} (scritto)", f"{name} (ricostruito)", lineterm="", n=0))


def check(catalog, root=ROOT):
    """Differenze fra i file scritti e il catalogo ricostruito: lista di righe (vuota se coincidono)."""
    out = []
    for fname, text in (("catalog.json", render_json(catalog)), ("CATALOG.md", render_md(catalog))):
        p = pathlib.Path(root) / CATALOG_DIR / fname
        if not p.is_file():
            out.append(f"{CATALOG_DIR}/{fname}: file assente")
            continue
        out += diff_texts(f"{CATALOG_DIR}/{fname}", p.read_text(encoding="utf-8"), text)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repos-dir", required=True, help="cartella con i clone dei repo")
    ap.add_argument("--check", action="store_true", help="non scrive: confronta i file con il catalogo ricostruibile")
    args = ap.parse_args(argv)
    if not pathlib.Path(args.repos_dir).is_dir():
        print(f"ERRORE: {args.repos_dir} non è una cartella", file=sys.stderr)
        return 2
    catalog, warnings = build(args.repos_dir)
    for w in warnings:
        print(f"AVVISO {w}")
    if args.check:
        diffs = check(catalog)
        for line in diffs:
            print(line)
        print(f"catalogo: {len(catalog['repos'])} repo, {'DIFFERENZE (rigenerare)' if diffs else 'aggiornato'}")
        return 1 if diffs else 0
    out = ROOT / CATALOG_DIR
    out.mkdir(exist_ok=True)
    (out / "catalog.json").write_text(render_json(catalog), encoding="utf-8")
    (out / "CATALOG.md").write_text(render_md(catalog), encoding="utf-8")
    print(f"scritti {CATALOG_DIR}/catalog.json e {CATALOG_DIR}/CATALOG.md: {len(catalog['repos'])} repo")
    return 0


if __name__ == "__main__":
    sys.exit(main())
