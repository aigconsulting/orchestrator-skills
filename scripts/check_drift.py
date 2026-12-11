#!/usr/bin/env python3
"""Deriva degli snapshot degli orchestratori rispetto a `main` dei repo (solo libreria standard).

Uso:
    python3 scripts/check_drift.py --repos-dir DIR [--orchestrator NAME] [--fail-on-drift]

Per ogni repo dello snapshot confronta lo SHA pinned con `main` del clone in DIR/<repo> e riporta:
- i commit in più (`git rev-list --count pinned..main`); se il pinned non è nel clone lo dice;
- le skill nuove, rimosse e rinominate fra lo snapshot e `main` (rinomina: rilevata da git sui
  file SKILL.md fra pinned e main, quindi solo se il pinned è nel clone). Le skill nuove si
  riportano solo per i repo `steps`: per i repo `referral` lo snapshot elenca le sole skill citate.
Il report non scrive nulla e non usa la rete. Exit 0 sempre (è un report); con --fail-on-drift
exit 1 se c'è deriva, pinned assente dal clone o clone mancante; exit 2 per errori d'uso.
"""
import argparse
import importlib.util
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _load(name):
    spec = importlib.util.spec_from_file_location(name, pathlib.Path(__file__).with_name(f"{name}.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


vrp = _load("validate_routing_plan")
bc = _load("build_catalog")


def compare_skills(snapshot_skills, head_skills, role, renames=None):
    """Confronto puro fra le skill dello snapshot e quelle di main.

    `renames` è una lista di coppie (vecchio, nuovo). Restituisce un dict con liste ordinate
    `new`, `removed`, `renamed` (coppie): una rinomina compare solo in `renamed` se il vecchio nome
    era nello snapshot e il nuovo esiste in main.
    """
    snap, head = set(snapshot_skills), set(head_skills)
    renamed = sorted((o, n) for o, n in (renames or []) if o in snap and n in head and o not in head)
    gone = {o for o, _ in renamed}
    arrived = {n for _, n in renamed}
    removed = sorted(snap - head - gone)
    new = sorted(head - snap - arrived) if role == "steps" else []
    return {"new": new, "removed": removed, "renamed": renamed}


def compare_repo(repo, info, repos_dir):
    """Esito del confronto di un repo dello snapshot: dict con `status` e i dettagli."""
    d = pathlib.Path(repos_dir) / repo
    pinned = info.get("commit")
    res = {"repo": repo, "pinned": pinned, "head": None, "ahead": None, "status": "ok", "notes": [],
           "new": [], "removed": [], "renamed": []}
    if not d.is_dir():
        res["status"] = "clone_assente"
        return res
    head = bc.main_sha(d)
    if head is None:
        res["status"] = "no_main"
        return res
    res["head"] = head
    pinned_known = bc._git(d, "cat-file", "-e", f"{pinned}^{{commit}}") is not None
    renames = []
    if pinned_known:
        out = bc._git(d, "rev-list", "--count", f"{pinned}..{head}")
        res["ahead"] = int(out.strip()) if out else 0
        diff = bc._git(d, "diff", "--name-status", "-M", pinned, head, "--", "*/SKILL.md") or ""
        for line in diff.splitlines():
            parts = line.split("\t")
            if parts[0].startswith("R") and len(parts) == 3:
                o, n = (re.fullmatch(r"([^/]+)/SKILL\.md", p) for p in parts[1:])
                if o and n:
                    renames.append((o.group(1), n.group(1)))
        if head != pinned and res["ahead"] == 0:
            res["notes"].append("main non discende dal commit pinned (history riscritta o ramo diverso)")
    else:
        res["notes"].append("commit pinned non presente nel clone: commit in più e rinomine non calcolabili")
    _, head_skills = bc.skills_at(d, head)
    res.update(compare_skills(info.get("skills", []), head_skills, info.get("role"), renames))
    if not pinned_known:
        res["status"] = "pinned_assente"
    elif head != pinned or res["new"] or res["removed"] or res["renamed"]:
        res["status"] = "deriva"
    return res


def has_drift(res):
    return res["status"] != "ok" or bool(res["new"] or res["removed"] or res["renamed"])


def format_result(res):
    """Righe del report per un repo (vuoto se nessuna deriva)."""
    r, st = res["repo"], res["status"]
    if st == "clone_assente":
        return [f"  {r}: clone assente, deriva non verificabile"]
    if st == "no_main":
        return [f"  {r}: nessun ramo main nel clone, deriva non verificabile"]
    if not has_drift(res):
        return []
    head, pinned = res["head"][:12], res["pinned"][:12]
    lines = []
    if res["ahead"] is not None:
        lines.append(f"  {r}: main {head} è avanti di {res['ahead']} commit rispetto al pinned {pinned}")
    else:
        lines.append(f"  {r}: main {head}, pinned {pinned} non presente nel clone")
    for n in res["notes"]:
        lines.append(f"    nota: {n}")
    for s in res["new"]:
        lines.append(f"    skill nuova: {s}")
    for s in res["removed"]:
        lines.append(f"    skill rimossa: {s}")
    for o, n in res["renamed"]:
        lines.append(f"    skill rinominata: {o} -> {n}")
    return lines


def drift_report(data, repos_dir):
    return [compare_repo(repo, info, repos_dir) for repo, info in sorted((data.get("repos") or {}).items())]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repos-dir", required=True, help="cartella con i clone dei repo")
    ap.add_argument("--orchestrator", help="solo questo orchestratore (default: tutti)")
    ap.add_argument("--fail-on-drift", action="store_true", help="exit 1 se c'è deriva o non è verificabile")
    args = ap.parse_args(argv)
    if not pathlib.Path(args.repos_dir).is_dir():
        print(f"ERRORE: {args.repos_dir} non è una cartella", file=sys.stderr)
        return 2
    names = [args.orchestrator] if args.orchestrator else vrp.discover_orchestrators(ROOT)
    if not names:
        print("Nessun orchestratore trovato", file=sys.stderr)
        return 2
    drifted = 0
    for name in names:
        try:
            data = vrp.load_map(name, ROOT)
        except (ValueError, OSError) as e:
            print(f"ERRORE {name}: {e}", file=sys.stderr)
            return 2
        results = drift_report(data, args.repos_dir)
        bad = [x for x in results if has_drift(x)]
        print(f"{name}: {len(results)} repo, {len(bad)} con deriva o non verificabili")
        for x in results:
            for line in format_result(x):
                print(line)
        drifted += len(bad)
    return 1 if (args.fail_on_drift and drifted) else 0


if __name__ == "__main__":
    sys.exit(main())
