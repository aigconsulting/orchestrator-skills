#!/usr/bin/env python3
"""Confronta lo snapshot di ogni orchestratore con i checkout reali dei repo (solo libreria standard).

Uso:
    python3 scripts/check_snapshot.py --repos-dir DIR [--orchestrator NAME] [--strict-commit]

DIR contiene un checkout per repo (DIR/<repo>/<skill>/SKILL.md). Per ogni repo dello snapshot:
- ERRORE se il checkout manca o se una skill dello snapshot non esiste (cartella senza SKILL.md);
- ERRORE con --strict-commit (usato in CI) se HEAD del checkout è diverso dal commit fissato;
  senza l'opzione la differenza è un AVVISO (snapshot da aggiornare);
- AVVISO (non bloccante) per le skill presenti nel checkout e assenti dallo snapshot, solo per i
  repo con role 'steps'; per i repo con role 'referral' lo snapshot elenca solo le skill citate.
Exit 0 senza errori (gli avvisi non cambiano l'esito), 1 con errori, 2 per errori d'uso.
"""
import argparse
import importlib.util
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("vrp", pathlib.Path(__file__).with_name("validate_routing_plan.py"))
vrp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(vrp)


def head_commit(repo_dir):
    """SHA di HEAD se la cartella è un checkout git, altrimenti None."""
    if not (pathlib.Path(repo_dir) / ".git").exists():
        return None
    try:
        out = subprocess.run(["git", "-C", str(repo_dir), "rev-parse", "HEAD"], capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    return out.stdout.strip()


def real_skills(repo_dir):
    return sorted(p.parent.name for p in pathlib.Path(repo_dir).glob("*/SKILL.md"))


def check(data, repos_dir, strict_commit=False):
    """Restituisce (errori, avvisi) per lo snapshot `data` rispetto a `repos_dir`."""
    errors, warnings = [], []
    repos_dir = pathlib.Path(repos_dir)
    for repo, info in sorted(data.get("repos", {}).items()):
        d = repos_dir / repo
        if not d.is_dir():
            errors.append(f"{repo}: checkout assente in {repos_dir}")
            continue
        head = head_commit(d)
        if head is None:
            warnings.append(f"{repo}: nessun repository git, commit non verificabile")
        elif head != info.get("commit"):
            msg = f"{repo}: HEAD {head[:12]} diverso dallo snapshot {str(info.get('commit'))[:12]}"
            (errors if strict_commit else warnings).append(msg)
        real = set(real_skills(d))
        for s in info.get("skills", []):
            if s not in real:
                errors.append(f"{repo}/{s}: skill dello snapshot non trovata nel checkout")
        if info.get("role") == "steps":
            for s in sorted(real - set(info.get("skills", []))):
                warnings.append(f"{repo}/{s}: skill nuova non presente nello snapshot (valutare se instradarla)")
    return errors, warnings


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repos-dir", required=True, help="cartella con i checkout dei repo")
    ap.add_argument("--orchestrator", help="solo questo orchestratore (default: tutti)")
    ap.add_argument("--strict-commit", action="store_true", help="HEAD diverso dallo snapshot è un errore")
    args = ap.parse_args(argv)
    names = [args.orchestrator] if args.orchestrator else vrp.discover_orchestrators(ROOT)
    if not names:
        print("Nessun orchestratore trovato", file=sys.stderr)
        return 2
    total_err = 0
    for name in names:
        try:
            data = vrp.load_map(name, ROOT)
        except (ValueError, OSError) as e:
            print(f"ERRORE {name}: {e}")
            total_err += 1
            continue
        errors, warnings = check(data, args.repos_dir, args.strict_commit)
        for w in warnings:
            print(f"AVVISO {name}: {w}")
        for e in errors:
            print(f"ERRORE {name}: {e}")
        n = sum(len(v.get("skills", [])) for v in data["repos"].values())
        print(f"{name}: {len(data['repos'])} repo, {n} skill nello snapshot, {len(errors)} errori, {len(warnings)} avvisi")
        total_err += len(errors)
    return 1 if total_err else 0


if __name__ == "__main__":
    sys.exit(main())
