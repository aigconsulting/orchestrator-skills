#!/usr/bin/env python3
"""Controlli statici delle skill orchestratore del repo (solo libreria standard).

Verifica per ogni cartella `<nome>/SKILL.md`: frontmatter (name = cartella, description),
sezioni minime (compresa «Stati e esiti» e «Fonti»), file di riferimento presenti, link relativi
che risolvono solo verso file interni all'orchestratore (nessun link verso altri repo né verso
altre cartelle), riferimenti `repo/skill` coerenti con lo snapshot, README coerente con le
cartelle. Non valida il comportamento agentico né il merito delle skill instradate.
"""
import importlib.util
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("vrp", pathlib.Path(__file__).with_name("validate_routing_plan.py"))
vrp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(vrp)

# Ogni voce elenca le intestazioni accettate (regex sul testo dopo «## »).
REQUIRED = (
    ("Competenza e criterio di attivazione", r"Competenza e criterio di attivazione"),
    ("Input necessari", r"Input necessari"),
    ("Metodo", r"Metodo"),
    ("Output atteso", r"Output atteso"),
    ("Stati e esiti", r"Stati e esiti"),
    ("Limiti e sicurezza", r"Limiti e sicurezza"),
    ("Fonti", r"Fonti(?: ufficiali di partenza| di partenza)?"),
)
REQUIRED_FILES = ("routing-map.md", "plan-template.md", "example-plan.json", "test-cases.md")
VOCAB_STATUSES = sorted(vrp.STATUSES)
VOCAB_LINK = "https://github.com/aigconsulting/skills-core/blob/63b2779f2b6e09548ee006d0ac3c1d9373be2d90/status-vocabulary.md"
LINK = re.compile(r"\]\(([^)\s]+)\)")
OTHER_REPO_URL = re.compile(r"github\.com/aigconsulting/([A-Za-z0-9._-]+)")
TICKED_REF = re.compile(r"`([A-Za-z0-9][A-Za-z0-9._-]*)/([A-Za-z0-9][A-Za-z0-9._-]*)`")


def orchestrators(root=ROOT):
    return sorted(pathlib.Path(root).glob("*/SKILL.md"))


def check_links(md_path, orch_dir):
    """Link relativi: devono esistere ed essere interni a `orch_dir`; niente URL di altri repo AIG."""
    errs = []
    text = md_path.read_text(encoding="utf-8")
    label = f"{md_path.parent.name}/{md_path.name}" if md_path.parent == orch_dir else f"{orch_dir.name}/{md_path.relative_to(orch_dir)}"
    for link in LINK.findall(text):
        if re.match(r"(https?:|mailto:|#)", link):
            continue
        target = (md_path.parent / link.split("#")[0]).resolve()
        if not target.exists():
            errs.append(f"{label}: link relativo rotto '{link}'")
        elif orch_dir.resolve() not in target.parents and target != orch_dir.resolve():
            errs.append(f"{label}: link verso file esterno all'orchestratore '{link}' (le skill altrui si citano per nome, come testo)")
    for repo in OTHER_REPO_URL.findall(text):
        if repo != "skills-core":
            errs.append(f"{label}: URL verso un altro repo AIG '{repo}' (solo testo `repo/skill`)")
    return errs


def check_skill(path, root=ROOT):
    orch = path.parent
    name = orch.name
    errs = []
    text = path.read_text(encoding="utf-8")
    m = re.match(r"---\nname: (.+)\ndescription: (.+)\n---\n", text)
    if not m:
        return [f"{name}: frontmatter assente o malformato"]
    if m.group(1).strip() != name:
        errs.append(f"{name}: name '{m.group(1)}' diverso dalla cartella")
    if not name.endswith("-orchestrator"):
        errs.append(f"{name}: il nome della cartella deve finire con '-orchestrator'")
    if len(m.group(2).strip()) < 20:
        errs.append(f"{name}: description troppo breve")
    for label, pattern in REQUIRED:
        if not re.search(rf"^## {pattern}\s*$", text, re.MULTILINE):
            errs.append(f"{name}: sezione mancante '{label}'")
    for f in REQUIRED_FILES:
        if not (orch / "references" / f).is_file():
            errs.append(f"{name}: file mancante references/{f}")
    for md in [path] + sorted((orch / "references").glob("*.md")):
        errs += check_links(md, orch)
    sec = re.search(r"^## Stati e esiti\s*$(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL)
    if sec:
        body = sec.group(1)
        for st in VOCAB_STATUSES:
            if st not in body:
                errs.append(f"{name}: «Stati e esiti» non cita lo stato {st}")
        for oc in sorted(vrp.PLAN_OUTCOMES):
            if oc not in body:
                errs.append(f"{name}: «Stati e esiti» non cita l'esito {oc}")
        if VOCAB_LINK not in body:
            errs.append(f"{name}: «Stati e esiti» deve linkare il vocabolario skills-core al commit fissato")
    # riferimenti repo/skill coerenti con lo snapshot
    try:
        data = vrp.load_map(name, root)
    except (ValueError, OSError, json.JSONDecodeError) as e:
        return errs + [f"{name}: mappa non leggibile ({e})"]
    errs += [f"{name}: {e}" for e in vrp.check_map(data, name)]
    steps_refs, ref_refs = vrp.refs_of(data, "steps"), vrp.refs_of(data, "referral")
    known_repos = set(data.get("repos", {}))
    mentioned = set()
    for md in [path] + sorted((orch / "references").glob("*.md")):
        for repo, skill in TICKED_REF.findall(md.read_text(encoding="utf-8")):
            if repo in known_repos:
                k = vrp.ref(repo, skill)
                mentioned.add((md.name, k))
                if k not in steps_refs and k not in ref_refs:
                    errs.append(f"{name}/{md.name}: '{k}' citata ma assente dallo snapshot")
    skill_text = {k for fn, k in mentioned if fn == "SKILL.md"}
    for k in sorted(steps_refs - skill_text):
        errs.append(f"{name}: SKILL.md non elenca la skill instradabile `{k}`")
    map_text = (orch / "references" / "routing-map.md").read_text(encoding="utf-8") if (orch / "references" / "routing-map.md").is_file() else ""
    for k in sorted(steps_refs):
        if f"`{k}`" not in map_text:
            errs.append(f"{name}: la tabella di routing-map.md non cita `{k}`")
    if "bozza" not in map_text.lower():
        errs.append(f"{name}: routing-map.md deve dichiarare che la matrice delle sovrapposizioni è una bozza non approvata")
    if "proposta" not in map_text.lower():
        errs.append(f"{name}: routing-map.md deve dichiarare che la scelta fra skill sovrapposte è una proposta")
    return errs


def check_readme(names, root=ROOT):
    readme = (pathlib.Path(root) / "README.md").read_text(encoding="utf-8")
    linked = set(re.findall(r"\(([^/)]+)/SKILL\.md\)", readme))
    errs = [f"README: orchestratore non elencato '{n}'" for n in sorted(set(names) - linked)]
    errs += [f"README: link a orchestratore inesistente '{n}'" for n in sorted(linked - set(names))]
    for link in LINK.findall(readme):
        if not re.match(r"(https?:|mailto:|#)", link) and not (pathlib.Path(root) / link.split("#")[0]).exists():
            errs.append(f"README: link relativo rotto '{link}'")
    return errs


def main():
    files = orchestrators()
    if not files:
        print("Nessun orchestratore trovato")
        return 1
    errs = [e for f in files for e in check_skill(f)]
    errs += check_readme([f.parent.name for f in files])
    for e in errs:
        print("ERRORE", e)
    print(f"{len(files)} orchestratori controllati, {len(errs)} errori")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
