#!/usr/bin/env python3
"""Validatore condiviso dei piani di lavoro degli orchestratori (solo libreria standard).

Uso (dalla radice del repo):
    python3 scripts/validate_routing_plan.py piano.json [altro.json ...]

Il piano porta il campo `orchestrator` (nome della cartella, per esempio
`finance-orchestrator`): il validatore carica la mappa di quell'orchestratore
(`<orchestrator>/references/routing-map.md`, blocco `json routing-data`) e controlla
che ogni passo citi `repo` e `skill` presenti nello snapshot, che l'ordine e i
prerequisiti rispettino la mappa, che stati ed esiti siano coerenti e che il piano
non contenga conclusioni di merito (il testo che cita la richiesta dell'utente è escluso dal filtro
sulle frasi). Le regole facoltative si attivano nella mappa con un solo meccanismo: `plan_rules`
(`declared_needs_note`, `questions_resolve`, `blocking_needs_question`, `question_order`, `named_repo_needs_referral`)
e `referral_repos` (destinatari dei rinvii).
Aggiungere un orchestratore significa aggiungere una cartella con la sua mappa: questo file non cambia.

NON controlla che l'instradamento sia quello giusto, che il messaggio dell'utente sia
stato capito, che i fatti dichiarati siano veri né il merito finanziario o giuridico.
Il confronto dello snapshot con i repo reali è di `scripts/check_snapshot.py`.
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
ORCHESTRATOR_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*-orchestrator$")
MAP_REL = pathlib.Path("references") / "routing-map.md"
SHA_RE = re.compile(r"^[0-9a-f]{40}$")

STATUSES = {
    "VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI",
    "IPOTESI", "PROPOSTA", "DECISIONE_APPROVATA", "MANCANTE", "NON_APPLICABILE",
}
PLAN_OUTCOMES = {"COMPLETO", "PARZIALE", "BLOCCATO_DA_DATI"}
# Un prerequisito in uno di questi stati impedisce ready=true (scelta più severa del GDPR orchestrator
# per IPOTESI e simili: il dato non è acquisito in modo utilizzabile).
BLOCKING = {"MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI", "IPOTESI"}
MAX_QUESTIONS = 3
ROLES = {"steps", "referral"}
OVERLAP_RELATIONS = {"Parziale", "Da verificare"}

PLACEHOLDERS = {
    "n.d.", "n.d", "nd", "n/d", "n/a", "na", "non indicato", "non indicata", "tbd", "tba", "todo",
    "da definire", "da compilare", "non specificato", "non specificata", "nessuno", "null", "none",
    "-", "--", "...", "…", "?", "??", "xxx", "lorem ipsum", "vedi sopra", "come sopra", "da verificare",
    "boh",
}
# Parti di nome di campo che indicano una conclusione: l'orchestratore non ne produce.
FORBIDDEN_KEY_PARTS = (
    "conformit", "conformity", "complian", "conforme", "certific", "parere", "legal_opinion",
    "opinion", "rischio", "risk", "classificazione", "classification", "verdetto", "verdict",
    "ammissibil", "eligib", "bancabil", "rating", "esito_giuridico", "in_scope", "ambito_esito",
    "raccomandazione", "recommendation",
)
FORBIDDEN_KEYS_EXACT = {
    "van", "npv", "tir", "irr", "roi", "dscr", "payback", "rendimento", "return", "score",
    "punteggio", "ranking", "classifica", "valutazione", "decisione", "decision",
}
# Asserzioni di merito nei testi (euristica): una frase che le contiene e non è formulata
# come verifica da svolgere (se, verificare, valutare... prima della conclusione: vedi HINT_WORDS) è rifiutata.
CONCLUSION_PATTERNS = [
    r"\b(?:è|sono|risulta|risultano|rientra|rientrano|resta|restano)\s+(?:un\s+sistema\s+|una\s+pratica\s+)?(?:ad\s+|a\s+)?(?:alto|elevato)\s+rischio",
    r"\brischio\s+(?:(?:è|risulta|appare)\s+)?(?:alto|elevato|basso|medio|critico|inaccettabile|trascurabile)\b",
    r"\b(?:è|sono|risulta|risultano)\s+(?:pienamente\s+)?conform\w*",
    r"\bnon\s+(?:è|sono|risulta|risultano)\s+conform\w*",
    r"\b(?:è|sono|risulta|risultano)\s+(?:\w+\s+){0,2}(?:convenient\w*|redditizi\w*|vantaggios\w*|sostenibil\w*|insostenibil\w*|bancabil\w*|finanziabil\w*|ammissibil\w*|inammissibil\w*|solvibil\w*|congru\w*|adeguat\w*|inadeguat\w*|sufficient\w*|insufficient\w*)",
    r"\b(?:il\s+)?(?:van|npv|tir|irr|dscr|roi|payback)\s+(?:è\s+)?(?:positiv\w*|negativ\w*|superiore|inferiore|adeguat\w*|insufficient\w*|accettabil\w*)",
    r"\b(?:garantisc\w+|garantiamo|garantito|garantita)\s+(?:il\s+|un\s+|la\s+)?(?:rendimento|ritorno|finanziamento|liquidità|successo|esito)",
    r"\bla\s+liquidità\s+(?:è|risulta)\s+(?:sufficiente|insufficiente|a\s+rischio|garantita)",
    r"\b(?:ottiene|otterrà|otterrete|otterrai|ottenete)\s+(?:il\s+|un\s+|la\s+)?(?:finanziamento|contributo|round|investimento)",
    r"\b(?:certifico|certifichiamo|si\s+certifica|è\s+certificat\w+)\b",
    # Conclusioni tipiche dei finanziamenti: concessione, probabilità di successo, diritto al contributo,
    # idoneità o eleggibilità (aggiunte con il funding-orchestrator; filtro additivo, euristico).
    r"\b(?:sarà|sarete|sarai|saranno|verrà|verranno)\s+(?:\w+\s+){0,2}(?:finanziat\w*|concess\w*|accolt\w*|ammess\w*|selezionat\w*|vincitor\w*|premiat\w*)",
    r"\b(?:alt\w*|elevat\w*|buon\w*|ottim\w*|bass\w*|scars\w*|ridott\w*|concret\w*|molt\w*|poch\w*|discret\w*)\s+(?:probabilit[àa]|possibilit[àa]|chance)\s+(?:di\s+)?(?:successo|vittoria|vincere|ottenere|essere\s+(?:finanziat|ammess|selezionat|accolt)\w*|finanziament\w*|approvazion\w*|accoglimento)",
    r"\b(?:ha|hanno|avete|hai)\s+(?:già\s+)?diritto\s+(?:al|a|ad)\s+(?:\w+\s+){0,2}(?:contribut\w*|agevolazion\w*|finanziament\w*|incentiv\w*)",
    r"\b(?:è|sono|risulta|risultano)\s+(?:\w+\s+){0,2}(?:eleggibil\w*|ineleggibil\w*|idone\w*|ammess\w*)",
    # Conclusioni tipiche di cybersicurezza e NIS2: ambito e categoria del soggetto, significatività dell'incidente,
    # obbligo, termine e ritardo della notifica, misure «in regola» (aggiunte con il cybersecurity-orchestrator;
    # filtro additivo, euristico, circoscritto ai termini del dominio).
    r"\b(?:non\s+)?(?:rientra|rientrano|rientrate|rientri|rientriamo)\s+(?:\w+\s+){0,3}(?:nell['’]ambito|nel\s+perimetro|nel\s+campo\s+di\s+applicazione|tra\s+i\s+soggetti|nella\s+(?:nis2|direttiva))",
    r"\b(?:è|sono|risulta|risultano|siete|siamo)\s+(?:un\s+|uno\s+)?soggett\w+\s+(?:essenzial\w*|important\w*)",
    r"\b(?:è|sono|risulta|risultano|siete|siamo)\s+(?:\w+\s+){0,2}soggett\w+\s+(?:alla|a)\s+(?:nis2|direttiva|normativa)",
    r"\b(?:incident\w*|event\w*|violazion\w*|attacc\w*)\s+(?:non\s+)?(?:è|sono|risulta|risultano|appare)\s+(?:\w+\s+){0,2}significativ\w*",
    r"\bsi\s+tratta\s+di\s+(?:un\s+|una\s+)?(?:incident\w*|violazion\w*)\s+(?:non\s+)?significativ\w*",
    r"\b(?:si\s+qualifica|va\s+qualificat\w+|è\s+qualificat\w+)\s+come\s+(?:incident\w*\s+)?significativ\w*",
    r"\b(?:la\s+)?notific\w*\s+(?:è|risulta|appare)\s+(?:\w+\s+){0,2}(?:obbligatori\w*|dovut\w*|necessari\w*)",
    r"\b(?:dovete|dovrete|siete\s+tenut\w*|è\s+tenut\w*)\s+(?:\w+\s+){0,3}notific\w*",
    r"\bentro\s+(?:le\s+)?\d+\s*(?:ore|h|giorni|gg)\b",
    r"\b(?:il\s+)?termine\s+(?:è\s+)?(?:scade|scadrà|scaduto|scadut\w+)\b",
    r"\bin\s+ritardo\s+(?:con|nella|per)\s+(?:la\s+)?(?:notific\w*|comunicazion\w*|segnalazion\w*)",
    r"\b(?:è|sono|siete|siamo|risulta|risultano)\s+(?:\w+\s+){0,2}in\s+regola\b",
]
# Parole che rendono una frase una verifica da svolgere: esentano una conclusione solo se la PRECEDONO nella stessa
# proposizione (tra due segni fra , ; : ( ) — –), oppure se la proposizione è una domanda (finisce con «?»). Una parola
# che segue la conclusione («è conforme, se…», «è conforme solo se…») non la esenta.
HINT_WORDS = re.compile(
    r"\b(?:se|verificare|verifica|valutare|stabilire|determinare|capire|accertare|"
    r"classificare|qualificare|eventuale|eventuali|oppure|ovvero|quale|quali|dubbio|calcolare)\b",
    re.IGNORECASE,
)
CLAUSE_BOUNDARY = re.compile(r"[,;:()—–]")
LINK_RE = re.compile(r"https?://|\]\(|\.\./|\.md\b")
QUESTION_ID = re.compile(r"^Q\d{1,3}$")
STEP_ID = re.compile(r"^S\d{1,3}$")
RESOLVES_RE = re.compile(r"^(S\d{1,3})\.([1-9]\d{0,2})$")  # «S2.3» = terzo prerequisito del passo S2 (se senza id)

TOP_KEYS = {"schema_version", "orchestrator", "request_summary", "outcome", "outcome_reason", "steps",
            "questions", "not_covered", "referrals", "refusals", "notes"}
STEP_KEYS = {"id", "order", "repo", "skill", "reason", "ready", "prerequisites", "waits_for", "condition",
             "overlap"}
PREREQ_KEYS = {"item", "repo", "skill", "status", "note", "id"}
QUESTION_KEYS = {"id", "text", "resolves"}
NOTE_KEYS = {"step", "text"}
PREREQ_ID_RE = re.compile(r"^[a-z][a-z0-9_]{2,40}$")
# Regole facoltative, attivate dalla mappa dell'orchestratore con la chiave `plan_rules` (le mappe che non
# la dichiarano mantengono il comportamento precedente).
PLAN_RULES = {
    "declared_needs_note",   # ogni prerequisito DICHIARATO porta una nota che cita il messaggio dell'utente
    "questions_resolve",     # ogni domanda attesa da un passo indica in `resolves` il prerequisito che risolve
    "question_order",        # domande ordinate per numero di passi che sbloccano (dal maggiore)
    "blocking_needs_question",  # (con questions_resolve) ogni prerequisito bloccante di un passo non pronto ha la sua domanda
    "named_repo_needs_referral",  # un repo di rinvio (referral_repos o role 'referral') nominato in un testo libero è in referrals
}
OVERLAP_KEYS = {"group", "status", "reason", "alternatives"}


# ---------------------------------------------------------------- mappa e snapshot

def ref(repo, skill):
    return f"{repo}/{skill}"


def discover_orchestrators(root=ROOT):
    """Cartelle con `references/routing-map.md`."""
    return sorted(p.parent.parent.name for p in pathlib.Path(root).glob(f"*/{MAP_REL.as_posix()}"))


def load_map(name, root=ROOT):
    """Blocco `json routing-data` della mappa dell'orchestratore `name`."""
    if not isinstance(name, str) or not ORCHESTRATOR_RE.match(name):
        raise ValueError(f"orchestrator: nome non valido {name!r} (atteso es. finance-orchestrator)")
    path = pathlib.Path(root) / name / MAP_REL
    if not path.is_file():
        raise ValueError(f"orchestrator: '{name}' non esiste in questo repo (manca {name}/{MAP_REL.as_posix()})")
    text = path.read_text(encoding="utf-8")
    m = re.search(r"```json routing-data\n(.*?)\n```", text, re.DOTALL)
    if not m:
        raise ValueError(f"{name}/{MAP_REL.as_posix()}: blocco 'json routing-data' assente")
    data = json.loads(m.group(1))
    if not isinstance(data, dict):
        raise ValueError(f"{name}/{MAP_REL.as_posix()}: routing-data deve essere un oggetto")
    return data


def _repos(data, role=None):
    repos = data.get("repos") if isinstance(data.get("repos"), dict) else {}
    return {r: v for r, v in repos.items() if isinstance(v, dict) and (role is None or v.get("role") == role)}


def refs_of(data, role):
    """Insieme dei riferimenti `repo/skill` dello snapshot per il ruolo dato."""
    out = set()
    for r, v in _repos(data, role).items():
        for s in v.get("skills", []) if isinstance(v.get("skills"), list) else []:
            if isinstance(s, str):
                out.add(ref(r, s))
    return out


def group_index(data):
    """ref di una skill-passo -> (id gruppo, etichetta candidato). I rinvii testuali non sono indicizzati."""
    idx = {}
    steps = refs_of(data, "steps")
    for g in data.get("overlaps", []) if isinstance(data.get("overlaps"), list) else []:
        for c in g.get("candidates", []) if isinstance(g, dict) else []:
            for r in c.get("refs", []) if isinstance(c, dict) else []:
                if r in steps:
                    idx[r] = (g.get("id"), c.get("label"))
    return idx


def _norm_placeholder(value):
    """Valore intero senza maiuscole, spazi né punteggiatura (come negli altri orchestratori)."""
    return re.sub(r"[\W_]+", "", value.lower())


_PLACEHOLDERS_NORM = {_norm_placeholder(p) for p in PLACEHOLDERS} | {""}


def is_placeholder(value):
    """Rifiutato solo il valore INTERO del campo: «volumi non indicati dall'utente» è un'etichetta ammessa."""
    if not isinstance(value, str):
        return True
    return _norm_placeholder(value) in _PLACEHOLDERS_NORM


def meaningful(value, min_words=1, min_chars=3):
    return (
        isinstance(value, str)
        and not is_placeholder(value)
        and len(value.strip()) >= min_chars
        and len(value.split()) >= min_words
    )


def check_map(data, name=None, root=ROOT):
    """Coerenza interna della mappa di un orchestratore (non legge i repo: lo fa check_snapshot)."""
    errs = []
    if not isinstance(data, dict):
        return ["mappa: deve essere un oggetto"]
    if data.get("version") != 1:
        errs.append("mappa: version atteso 1")
    if name is not None and data.get("orchestrator") != name:
        errs.append(f"mappa: orchestrator '{data.get('orchestrator')}' diverso dalla cartella '{name}'")
    om = data.get("overlap_matrix")
    if not isinstance(om, dict) or om.get("status") != "bozza_non_approvata" or om.get("choices") != "PROPOSTA":
        errs.append("mappa: overlap_matrix deve dichiarare status 'bozza_non_approvata' e choices 'PROPOSTA'")
    repos = data.get("repos")
    if not isinstance(repos, dict) or not repos:
        return errs + ["mappa: 'repos' assente o vuoto"]
    for r, v in repos.items():
        if not isinstance(v, dict):
            errs.append(f"mappa: repos.{r} deve essere un oggetto"); continue
        if v.get("role") not in ROLES:
            errs.append(f"mappa: repos.{r}.role deve essere uno fra {sorted(ROLES)}")
        if not (isinstance(v.get("commit"), str) and SHA_RE.match(v["commit"])):
            errs.append(f"mappa: repos.{r}.commit deve essere uno SHA completo di 40 caratteri esadecimali")
        sk = v.get("skills")
        if not (isinstance(sk, list) and sk and all(isinstance(s, str) and s for s in sk)):
            errs.append(f"mappa: repos.{r}.skills deve essere un elenco non vuoto di nomi")
        elif len(set(sk)) != len(sk):
            errs.append(f"mappa: repos.{r}.skills contiene duplicati")
        extra = set(v) - {"role", "commit", "skills"}
        if extra:
            errs.append(f"mappa: repos.{r}: campi non previsti {sorted(extra)}")
    if not _repos(data, "steps"):
        errs.append("mappa: serve almeno un repo con role 'steps'")
    rules = data.get("plan_rules")
    if rules is not None:
        if not isinstance(rules, dict) or any(k not in PLAN_RULES or rules[k] is not True for k in rules):
            errs.append(f"mappa: plan_rules deve essere un oggetto con chiavi fra {sorted(PLAN_RULES)} e valore true")
    rr = data.get("referral_repos")
    if rr is not None:
        if not isinstance(rr, dict) or not rr:
            errs.append("mappa: referral_repos deve essere un oggetto non vuoto {repo: [skill note]}")
        else:
            for name_, sk_ in rr.items():
                if not (isinstance(sk_, list) and all(isinstance(x, str) and x for x in sk_)):
                    errs.append(f"mappa: referral_repos.{name_} deve essere un elenco di nomi di skill (anche vuoto)")
                if name_ in _repos(data, "steps"):
                    errs.append(f"mappa: referral_repos non può contenere il repo coperto '{name_}'")
                elif name_ in (data.get("repos") if isinstance(data.get("repos"), dict) else {}):
                    errs.append(f"mappa: referral_repos.{name_} è già in repos (il ruolo di un repo è uno solo)")
                if name is not None and name_ == name:
                    errs.append(f"mappa: referral_repos non può contenere l'orchestratore stesso '{name_}'")
                if isinstance(name_, str) and ORCHESTRATOR_RE.match(name_):
                    # un altro orchestratore di questo repo: deve esistere e non ha skill citabili
                    if not (pathlib.Path(root) / name_ / MAP_REL).is_file():
                        errs.append(f"mappa: referral_repos.{name_} è un orchestratore che non esiste in questo repo")
                    elif sk_:
                        errs.append(f"mappa: referral_repos.{name_}: un orchestratore non ha skill citabili (elenco vuoto)")
    steps_refs, ref_refs = refs_of(data, "steps"), refs_of(data, "referral")
    sf = data.get("step_facts")
    if sf is not None:
        if not isinstance(sf, dict) or not sf:
            errs.append("mappa: step_facts deve essere un oggetto non vuoto {id del prerequisito: repo/skill del passo}")
        else:
            for fid, sref in sf.items():
                if not (isinstance(fid, str) and PREREQ_ID_RE.match(fid)):
                    errs.append(f"mappa: step_facts: id di prerequisito non valido {fid!r}")
                if sref not in steps_refs:
                    errs.append(f"mappa: step_facts.{fid} cita '{sref}', che non è un passo dello snapshot")
    pdn = data.get("personal_data_note")
    if pdn is not None:
        if not (isinstance(pdn, dict) and set(pdn) == {"step", "referral", "token"}
                and all(isinstance(v, str) and v for v in pdn.values())):
            errs.append("mappa: personal_data_note deve avere esattamente 'step', 'referral' e 'token' (testi)")
        else:
            if pdn["step"] not in steps_refs:
                errs.append(f"mappa: personal_data_note.step '{pdn['step']}' non è un passo dello snapshot")
            if pdn["referral"] not in ref_refs:
                errs.append(f"mappa: personal_data_note.referral '{pdn['referral']}' non è un rinvio dello snapshot")
    skills = data.get("skills")
    if not isinstance(skills, dict):
        return errs + ["mappa: 'skills' assente"]
    for k in sorted(steps_refs - set(skills)):
        errs.append(f"mappa: skill dello snapshot non mappata '{k}'")
    for k in sorted(set(skills) - steps_refs):
        errs.append(f"mappa: skill mappata assente dai repo con role 'steps' '{k}'")
    for k, rule in skills.items():
        if not isinstance(rule, dict) or set(rule) != {"requires", "recommends"}:
            errs.append(f"mappa: {k}: attesi esattamente 'requires' e 'recommends'"); continue
        for kind in ("requires", "recommends"):
            if not isinstance(rule[kind], list):
                errs.append(f"mappa: {k}.{kind} deve essere un elenco"); continue
            for dep in rule[kind]:
                if dep not in skills:
                    errs.append(f"mappa: {k}.{kind} cita '{dep}' non mappata")
                if dep == k:
                    errs.append(f"mappa: {k}.{kind} cita sé stessa")
    state = {}

    def visit(n, stack):
        if state.get(n) == 2:
            return
        if state.get(n) == 1:
            errs.append("mappa: ciclo " + " -> ".join(stack + [n])); return
        state[n] = 1
        rule = skills.get(n, {})
        deps = (rule.get("requires", []) + rule.get("recommends", [])) if isinstance(rule, dict) else []
        for dep in deps:
            if dep in skills:
                visit(dep, stack + [n])
        state[n] = 2

    for n in skills:
        visit(n, [])
    # sovrapposizioni
    overlaps = data.get("overlaps", [])
    if not isinstance(overlaps, list):
        return errs + ["mappa: 'overlaps' deve essere un elenco"]
    seen_ids, seen_refs = set(), {}
    for i, g in enumerate(overlaps):
        w = f"mappa: overlaps[{i}]"
        if not isinstance(g, dict):
            errs.append(f"{w}: deve essere un oggetto"); continue
        gid = g.get("id")
        if not (isinstance(gid, str) and re.match(r"^[A-Za-z0-9-]+$", gid)):
            errs.append(f"{w}.id: assente o non valido")
        elif gid in seen_ids:
            errs.append(f"{w}.id: duplicato '{gid}'")
        else:
            seen_ids.add(gid)
        if not isinstance(g.get("cluster"), int) or isinstance(g.get("cluster"), bool):
            errs.append(f"{w}.cluster: numero del cluster della matrice")
        if not meaningful(g.get("topic"), min_words=2, min_chars=8):
            errs.append(f"{w}.topic: assente o segnaposto")
        if g.get("relation") not in OVERLAP_RELATIONS:
            errs.append(f"{w}.relation: uno fra {sorted(OVERLAP_RELATIONS)} (le relazioni 'Distinta' sono solo rinvii, non gruppi)")
        if g.get("status") != "PROPOSTA":
            errs.append(f"{w}.status: la scelta è sempre 'PROPOSTA' (la matrice è una bozza non approvata)")
        cands = g.get("candidates")
        if not (isinstance(cands, list) and len(cands) >= 2):
            errs.append(f"{w}.candidates: servono almeno due candidati"); continue
        labels, has_step = [], False
        for j, c in enumerate(cands):
            cw = f"{w}.candidates[{j}]"
            if not isinstance(c, dict) or not meaningful(c.get("label"), min_chars=3) or not isinstance(c.get("refs"), list) or not c["refs"]:
                errs.append(f"{cw}: attesi label e refs non vuoti"); continue
            if c["label"] in labels:
                errs.append(f"{cw}.label: duplicata")
            labels.append(c["label"])
            for r in c["refs"]:
                if r not in steps_refs and r not in ref_refs:
                    errs.append(f"{cw}.refs: '{r}' non presente nello snapshot")
                if r in steps_refs:
                    if r in seen_refs and seen_refs[r] != gid:
                        errs.append(f"{cw}.refs: la skill '{r}' è già in un altro gruppo '{seen_refs[r]}'")
                    seen_refs[r] = gid
                has_step = has_step or r in steps_refs
        if not has_step:
            errs.append(f"{w}: almeno un candidato deve contenere una skill con role 'steps'")
        prop = g.get("proposed")
        if prop is not None:
            in_cands = any(prop in c.get("refs", []) for c in cands if isinstance(c, dict))
            if prop not in steps_refs or not in_cands:
                errs.append(f"{w}.proposed: '{prop}' deve essere una skill 'steps' fra i candidati (o null)")
    return errs


# ---------------------------------------------------------------- controlli sul piano

def _walk_keys(node, path, errors):
    if isinstance(node, dict):
        for k, v in node.items():
            low = str(k).lower()
            if low in FORBIDDEN_KEYS_EXACT or any(part in low for part in FORBIDDEN_KEY_PARTS):
                errors.append(f"{path}.{k}: campo di conclusione non ammesso (l'orchestratore instrada, non conclude)")
            _walk_keys(v, f"{path}.{k}", errors)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            _walk_keys(v, f"{path}[{i}]", errors)


def _is_quoted(path):
    """True per i testi che CITANO la richiesta dell'utente: request_summary e refusals[].request."""
    return path == "$.request_summary" or re.fullmatch(r"\$\.refusals\[\d+\]\.request", path) is not None


def _walk_values(node, path, errors):
    if isinstance(node, dict):
        for k, v in node.items():
            _walk_values(v, f"{path}.{k}", errors)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            _walk_values(v, f"{path}[{i}]", errors)
    elif isinstance(node, str):
        if LINK_RE.search(node):
            errors.append(f"{path}: link, URL o percorsi non ammessi nel piano (le skill si citano per nome, come testo)")
        if _is_quoted(path):
            return  # la richiesta citata non è una conclusione dell'orchestratore; il resto dei testi resta controllato
        for sentence in re.split(r"(?<=[.;!?])\s+", node):
            if conclusion_in(sentence):
                errors.append(f"{path}: conclusione di merito nel testo ('{sentence.strip()[:60]}'): spetta alla skill dedicata")


def conclusion_in(sentence):
    """Restituisce il primo pattern di conclusione presente nella frase e non esentato, oppure None.

    Una conclusione è esentata se nella stessa proposizione una parola di verifica (HINT_WORDS) la precede, oppure se
    la proposizione è una domanda. Prima (fino al 2026-12) bastava un indizio in qualsiasi punto della frase."""
    for pat in CONCLUSION_PATTERNS:
        for m in re.finditer(pat, sentence, re.IGNORECASE):
            starts = [b.end() for b in CLAUSE_BOUNDARY.finditer(sentence, 0, m.start())]
            start = starts[-1] if starts else 0
            nxt = CLAUSE_BOUNDARY.search(sentence, m.end())
            end = nxt.start() if nxt else len(sentence)
            if HINT_WORDS.search(sentence, start, m.start()) or "?" in sentence[m.start():end]:
                continue
            return pat
    return None


def _free_texts(node, path="$"):
    """Testi liberi del piano: esclusi i campi repo e skill e i testi che citano l'utente (_is_quoted)."""
    if isinstance(node, dict):
        for k, v in node.items():
            if k in ("repo", "skill") and not isinstance(v, (dict, list)):
                continue
            yield from _free_texts(v, f"{path}.{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from _free_texts(v, f"{path}[{i}]")
    elif isinstance(node, str) and not _is_quoted(path):
        yield path, node


def _is_list(x):
    return isinstance(x, list)


def _ref_of(obj, where, steps_refs, referral_refs, errs, field_repo="repo", field_skill="skill"):
    """Legge repo/skill da un oggetto; restituisce 'repo/skill' se presente nello snapshot (steps)."""
    repo, skill = obj.get(field_repo), obj.get(field_skill)
    if not (isinstance(repo, str) and isinstance(skill, str) and repo and skill):
        errs.append(f"{where}: repo e skill devono essere due stringhe")
        return None
    k = ref(repo, skill)
    if k in steps_refs:
        return k
    if k in referral_refs:
        errs.append(f"{where}: '{k}' è un rinvio testuale ad altro orchestratore, non un passo (usare referrals)")
    else:
        errs.append(f"{where}: '{k}' non è nello snapshot della mappa (rinvii ad altri repo vanno in referrals, come testo)")
    return None


def _deferred_by_note(notes, step_id, token, item):
    """True se una nota del passo (o del piano, `step` null) cita il prerequisito `Sx.n` o la sua etichetta."""
    label = item.strip().lower() if isinstance(item, str) and len(item.strip()) >= 4 else None
    tok = re.compile(r"(?<![A-Za-z0-9.])" + re.escape(token) + r"(?![0-9])")
    for n in notes:
        if not (isinstance(n, dict) and isinstance(n.get("text"), str) and n.get("step") in (None, step_id)):
            continue
        if tok.search(n["text"]) or (label is not None and label in n["text"].lower()):
            return True
    return False


def validate(plan, root=ROOT, data=None):
    """Restituisce la lista degli errori (vuota = piano valido)."""
    errs = []
    if not isinstance(plan, dict):
        return ["il piano deve essere un oggetto JSON"]
    name = plan.get("orchestrator")
    if data is None:
        try:
            data = load_map(name, root)
        except (ValueError, OSError, json.JSONDecodeError) as e:
            return [f"orchestrator: {e}"]
    elif not (isinstance(name, str) and ORCHESTRATOR_RE.match(name)):
        return [f"orchestrator: nome non valido {name!r}"]
    elif data.get("orchestrator") != name:
        return [f"orchestrator: '{name}' diverso da quello della mappa '{data.get('orchestrator')}'"]
    steps_refs, referral_refs = refs_of(data, "steps"), refs_of(data, "referral")
    routing = data.get("skills", {})
    rules = data.get("plan_rules") if isinstance(data.get("plan_rules"), dict) else {}
    groups = {g["id"]: g for g in data.get("overlaps", []) if isinstance(g, dict) and "id" in g}
    gidx = group_index(data)
    step_repos = set(_repos(data, "steps"))

    _walk_keys(plan, "$", errs)
    _walk_values(plan, "$", errs)

    if plan.get("schema_version") != 1:
        errs.append("schema_version: atteso 1")
    if not meaningful(plan.get("request_summary"), min_words=3):
        errs.append("request_summary: sintesi della richiesta assente o segnaposto")

    outcome = plan.get("outcome")
    if outcome not in PLAN_OUTCOMES:
        errs.append(f"outcome: deve essere uno fra {sorted(PLAN_OUTCOMES)} (trovato {outcome!r})")
    reason = plan.get("outcome_reason")
    if outcome == "COMPLETO":
        if reason is not None:
            errs.append("outcome_reason: deve essere null quando l'esito è COMPLETO")
    elif outcome in PLAN_OUTCOMES and not meaningful(reason, min_words=3, min_chars=15):
        errs.append("outcome_reason: motivo obbligatorio e non segnaposto se l'esito non è COMPLETO")

    steps, questions = plan.get("steps"), plan.get("questions")
    not_covered, referrals = plan.get("not_covered"), plan.get("referrals")
    refusals = plan.get("refusals", [])
    for lname, val in (("steps", steps), ("questions", questions), ("not_covered", not_covered),
                       ("referrals", referrals), ("refusals", refusals)):
        if not _is_list(val):
            errs.append(f"{lname}: deve essere un elenco (anche vuoto)")
    if not all(_is_list(v) for v in (steps, questions, not_covered, referrals, refusals)):
        return errs
    extra_top = set(plan) - TOP_KEYS
    if extra_top:
        errs.append(f"campi non previsti nel piano: {sorted(extra_top)}")

    # --- domande
    qids, resolved_ids = [], set()
    qres = {}  # id domanda -> id del prerequisito che risolve (o None)
    if len(questions) > MAX_QUESTIONS:
        errs.append(f"questions: massimo {MAX_QUESTIONS} domande per volta (trovate {len(questions)})")
    for i, q in enumerate(questions):
        where = f"questions[{i}]"
        if not isinstance(q, dict):
            errs.append(f"{where}: deve essere un oggetto"); continue
        if not QUESTION_ID.match(str(q.get("id", ""))):
            errs.append(f"{where}.id: formato atteso Q1, Q2...")
        elif q["id"] in qids:
            errs.append(f"{where}.id: duplicato '{q['id']}'")
        else:
            qids.append(q["id"])
            qres[q["id"]] = q.get("resolves")
        if not meaningful(q.get("text"), min_words=3, min_chars=10):
            errs.append(f"{where}.text: domanda assente o segnaposto")
        elif q["text"].count("?") > 1:
            errs.append(f"{where}.text: una sola domanda per voce")
        extra = set(q) - QUESTION_KEYS
        if extra:
            errs.append(f"{where}: campi non previsti {sorted(extra)}")
        # `resolves`: l'id di un prerequisito (stringa) oppure un elenco di riferimenti; un riferimento è l'id di un
        # prerequisito (`prerequisites[].id`) o «Sx.n» (n-esimo prerequisito del passo Sx, per i prerequisiti senza id)
        res = q.get("resolves")
        if isinstance(res, str):
            if not PREREQ_ID_RE.match(res):
                errs.append(f"{where}.resolves: null/assente oppure l'id di un prerequisito (minuscole, cifre, _)")
            elif res in resolved_ids:
                errs.append(f"{where}.resolves: una domanda per voce: '{res}' è già oggetto di un'altra domanda")
            else:
                resolved_ids.add(res)
        elif _is_list(res):
            for r in res:
                if not (isinstance(r, str) and (PREREQ_ID_RE.match(r) or RESOLVES_RE.match(r))):
                    errs.append(f"{where}.resolves: '{r}' non è un riferimento «Sx.n» né l'id di un prerequisito (minuscole, cifre, _)")
                elif r in resolved_ids:
                    errs.append(f"{where}.resolves: una domanda per voce: '{r}' è già oggetto di un'altra domanda")
                else:
                    resolved_ids.add(r)
        elif res is not None:
            errs.append(f"{where}.resolves: null/assente, l'id di un prerequisito o un elenco di riferimenti")

    # --- passi
    step_index = {}   # ref -> posizione
    step_pids = {}    # posizione -> id dei prerequisiti
    own_blocking = {}  # posizione -> id dei prerequisiti bloccanti
    blocking = {}     # posizione -> ha un prerequisito bloccante
    ids, orders, used_questions = [], [], set()
    for i, s in enumerate(steps):
        where = f"steps[{i}]"
        if not isinstance(s, dict):
            errs.append(f"{where}: deve essere un oggetto"); continue
        sid = s.get("id")
        if not STEP_ID.match(str(sid)):
            errs.append(f"{where}.id: formato atteso S1, S2...")
        elif sid in ids:
            errs.append(f"{where}.id: duplicato '{sid}'")
        else:
            ids.append(sid)
        orders.append(s.get("order"))
        k = _ref_of(s, f"{where}", steps_refs, referral_refs, errs)
        if k is not None:
            if k in step_index:
                errs.append(f"{where}: '{k}' compare più volte")
            else:
                step_index[k] = i
        r_text = (s.get("reason") or "").strip().lower() if isinstance(s.get("reason"), str) else ""
        if not meaningful(s.get("reason"), min_words=4, min_chars=20) or r_text in (str(s.get("skill")).lower(), str(k).lower()):
            errs.append(f"{where}.reason: motivo assente, segnaposto o troppo generico")
        if not isinstance(s.get("ready"), bool):
            errs.append(f"{where}.ready: deve essere true o false")
        prereqs = s.get("prerequisites")
        if not _is_list(prereqs):
            errs.append(f"{where}.prerequisites: deve essere un elenco"); prereqs = []
        waits = s.get("waits_for")
        if not _is_list(waits):
            errs.append(f"{where}.waits_for: deve essere un elenco di id domanda (anche vuoto)"); waits = []
        cond = s.get("condition")
        if cond is not None and not meaningful(cond, min_words=3, min_chars=15):
            errs.append(f"{where}.condition: usare null invece di un segnaposto, oppure descrivere la condizione")
        extra = set(s) - STEP_KEYS
        if extra:
            errs.append(f"{where}: campi non previsti {sorted(extra)}")
        for w in waits:
            if w not in qids:
                errs.append(f"{where}.waits_for: domanda '{w}' inesistente")
            used_questions.add(w)
        blocking_here = False
        for j, p in enumerate(prereqs):
            pw = f"{where}.prerequisites[{j}]"
            if not isinstance(p, dict):
                errs.append(f"{pw}: deve essere un oggetto"); continue
            if not meaningful(p.get("item"), min_chars=2):
                errs.append(f"{pw}.item: descrizione assente o segnaposto (è ammessa un'etichetta breve, per esempio «Cap table»)")
            if p.get("status") not in STATUSES:
                errs.append(f"{pw}.status: '{p.get('status')}' fuori dal vocabolario skills-core")
            elif p["status"] in BLOCKING:
                blocking_here = True
            pr, ps = p.get("repo"), p.get("skill")
            if (pr is None) != (ps is None):
                errs.append(f"{pw}: repo e skill vanno indicati insieme oppure entrambi null (prerequisito che è un fatto)")
            elif pr is not None:
                _ref_of(p, pw, steps_refs, referral_refs, errs)
                if (pr, ps) == (s.get("repo"), s.get("skill")):
                    errs.append(f"{pw}: una skill non è prerequisito di sé stessa; un esito già in possesso dell'utente "
                                "(anche della stessa famiglia di analisi) si riporta come fatto con repo e skill null, stato DICHIARATO e nota sulla fonte")
                if p.get("status") == "VERIFICATO":
                    errs.append(f"{pw}.status: VERIFICATO non ammesso per l'esito di una skill (l'orchestratore non lo esamina): usare DICHIARATO con nota sulla fonte")
            note = p.get("note")
            if note is not None and not meaningful(note, min_chars=3):
                errs.append(f"{pw}.note: usare null invece di un segnaposto")
            if rules.get("declared_needs_note") and p.get("status") == "DICHIARATO" and note is None:
                errs.append(f"{pw}.note: prerequisito DICHIARATO: la nota deve citare il messaggio dell'utente (e la data, se nota) o la fonte riferita")
            pid = p.get("id")
            if pid is not None:
                if not (isinstance(pid, str) and PREREQ_ID_RE.match(pid)):
                    errs.append(f"{pw}.id: facoltativo; minuscole, cifre e _ (per esempio aiuti_ricevuti)")
                elif pid in step_pids.setdefault(i, set()):
                    errs.append(f"{pw}.id: duplicato '{pid}' nello stesso passo")
                else:
                    step_pids[i].add(pid)
            extra = set(p) - PREREQ_KEYS
            if extra:
                errs.append(f"{pw}: campi non previsti {sorted(extra)}")
        blocking[i] = blocking_here

    if all(isinstance(o, int) and not isinstance(o, bool) for o in orders):
        if orders != list(range(1, len(steps) + 1)):
            errs.append(f"steps.order: atteso 1..{len(steps)} nell'ordine dell'elenco (trovato {orders})")
    else:
        errs.append("steps.order: deve essere un intero")

    # --- note (facoltative): {step: id del passo o null, text}
    notes = plan.get("notes", [])
    if not _is_list(notes):
        errs.append("notes: deve essere un elenco (anche vuoto)")
        notes = []
    for i, n in enumerate(notes):
        w = f"notes[{i}]"
        if not isinstance(n, dict):
            errs.append(f"{w}: deve essere un oggetto"); continue
        if n.get("step") is not None and n.get("step") not in ids:
            errs.append(f"{w}.step: id di un passo esistente oppure null (nota sul piano)")
        if not meaningful(n.get("text"), min_words=3, min_chars=15):
            errs.append(f"{w}.text: testo della nota assente o segnaposto")
        extra = set(n) - NOTE_KEYS
        if extra:
            errs.append(f"{w}: campi non previsti {sorted(extra)}")

    # --- prerequisiti della mappa e dipendenze
    unlock = {}  # posizione -> id dei prerequisiti la cui risposta sblocca il passo (anche tramite i passi da cui dipende)
    step_keys = {}
    for i, s in enumerate(steps):
        if isinstance(s, dict) and isinstance(s.get("repo"), str) and isinstance(s.get("skill"), str):
            step_keys[i] = ref(s["repo"], s["skill"])
    def blocking_prereqs(i, s):
        """[(n da 1, prerequisito)] che bloccano `ready`: un fatto o un esito obbligatorio con stato bloccante.
        Un esito solo consigliato (`recommends`, non `requires`) non blocca: se non è pronto va in `notes`."""
        k = step_keys.get(i)
        rule = routing.get(k, {}) if k in steps_refs else {}
        out = []
        for n, p in enumerate(s["prerequisites"] if _is_list(s.get("prerequisites")) else [], 1):
            if not (isinstance(p, dict) and p.get("status") in BLOCKING):
                continue
            pk = ref(p["repo"], p["skill"]) if isinstance(p.get("repo"), str) and isinstance(p.get("skill"), str) else None
            if pk is not None and pk in rule.get("recommends", []) and pk not in rule.get("requires", []):
                continue
            out.append((n, p))
        return out

    for i, s in enumerate(steps):
        if isinstance(s, dict):
            toks = set()
            for n, p in blocking_prereqs(i, s):
                toks.add(f"{s.get('id')}.{n}")
                if isinstance(p.get("id"), str):
                    toks.add(p["id"])
            own_blocking[i] = toks
    for i, s in enumerate(steps):
        k = step_keys.get(i)
        if not isinstance(s, dict) or k not in steps_refs:
            continue
        where = f"steps[{i}]({k})"
        rule = routing.get(k, {"requires": [], "recommends": []})
        prereqs = [p for p in s["prerequisites"] if isinstance(p, dict)] if _is_list(s.get("prerequisites")) else []
        by_ref = {ref(p["repo"], p["skill"]): p for p in prereqs
                  if isinstance(p.get("repo"), str) and isinstance(p.get("skill"), str)}
        dependent_not_ready = False
        unlock[i] = set(own_blocking.get(i, set()))
        # skill consigliate prima (`recommends`): non bloccano `ready`. Il piano le segnala in notes solo se la skill
        # consigliata è NEL piano come passo non pronto; se è assente dal piano nessuna nota è obbligatoria (anche se
        # l'utente ne dichiara l'esito in `prerequisites`: quello è un fatto riferito, non un passo del piano).
        rec_unready = []
        for dep in rule.get("recommends", []):
            if dep in step_index and step_index[dep] > i:
                errs.append(f"{where}: ordine errato, '{dep}' deve precedere")
            elif (dep in step_index and isinstance(steps[step_index[dep]], dict)
                    and steps[step_index[dep]].get("ready") is False and dep not in rec_unready):
                rec_unready.append(dep)
        if s.get("ready") is True:
            for dep in sorted(set(rec_unready)):
                dskill = dep.split("/", 1)[1]
                if not any(isinstance(n, dict) and n.get("step") == s.get("id") and isinstance(n.get("text"), str)
                           and dskill in n["text"] for n in notes):
                    errs.append(f"{where}: ready=true ma il passo consigliato prima '{dep}' è nel piano e non è pronto: "
                                f"aggiungere in notes una nota per il passo {s.get('id')} che citi '{dskill}' "
                                "(nessuna nota se la skill consigliata non è nel piano)")
        for dep in rule.get("requires", []):
            entry = by_ref.get(dep)
            if dep in step_index:
                if step_index[dep] > i:
                    errs.append(f"{where}: ordine errato, il prerequisito '{dep}' deve precedere")
                elif isinstance(steps[step_index[dep]], dict) and steps[step_index[dep]].get("ready") is False:
                    dependent_not_ready = True
                    unlock[i] |= unlock.get(step_index[dep], set())
            elif entry is None:
                errs.append(f"{where}: prerequisito '{dep}' né nel piano né dichiarato in prerequisites "
                            "(inserire il passo prima di questo oppure dichiararlo in prerequisites con repo, skill, status e nota sulla fonte)")
            elif entry.get("status") in BLOCKING:
                pass  # gestito sotto: il passo non è pronto
            elif not meaningful(entry.get("note"), min_chars=3):
                errs.append(f"{where}: prerequisito '{dep}' già noto richiede una nota sulla fonte (l'utente lo dichiara)")
        ready = s.get("ready")
        own = bool(own_blocking.get(i))
        if ready is True:
            if own:
                errs.append(f"{where}: ready=true con prerequisito MANCANTE, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI o IPOTESI")
            if dependent_not_ready:
                errs.append(f"{where}: ready=true ma un prerequisito del piano non è pronto")
            if s.get("waits_for"):
                errs.append(f"{where}: ready=true non può attendere domande")
        elif ready is False:
            if not (own or dependent_not_ready):
                errs.append(f"{where}: ready=false senza prerequisito bloccante (un fatto o un esito obbligatorio con stato bloccante, "
                            "oppure un passo obbligatorio precedente non pronto: un esito solo consigliato non blocca)")
            if not s.get("waits_for"):
                errs.append(f"{where}: passo non pronto senza domanda in questions (waits_for vuoto)")

    # --- sovrapposizioni (matrice: bozza, scelta sempre PROPOSTA)
    present = {}  # gruppo -> {etichetta candidato: [indici passo]}
    for i, k in step_keys.items():
        if k in gidx and k in steps_refs:
            present.setdefault(gidx[k][0], {}).setdefault(gidx[k][1], []).append(i)
    for gid, by_label in present.items():
        if len(by_label) > 1:
            errs.append(f"sovrapposizione '{gid}': candidati diversi ({sorted(by_label)}) entrambi come passi; "
                        "il piano ne propone uno e l'altro va in alternatives")
    for i, s in enumerate(steps):
        k = step_keys.get(i)
        if not isinstance(s, dict) or k not in steps_refs:
            continue
        where = f"steps[{i}]({k})"
        ov = s.get("overlap")
        gid = gidx.get(k, (None, None))[0]
        if gid is not None and gid not in groups:
            continue
        if ov is None:
            if gid is not None:
                first = min(j for lab in present[gid].values() for j in lab)
                if i == first:
                    alts_ = sorted({r for c in groups[gid]["candidates"] if c["label"] != gidx[k][1] for r in c["refs"]})
                    errs.append(f"{where}: skill in sovrapposizione '{gid}' (matrice, bozza): serve overlap con alternatives e motivo "
                                f"(group '{gid}', status PROPOSTA, alternatives {alts_})")
            continue
        if gid is None:
            errs.append(f"{where}.overlap: la skill non appartiene a nessun gruppo di sovrapposizione della mappa")
            continue
        if not isinstance(ov, dict):
            errs.append(f"{where}.overlap: deve essere un oggetto"); continue
        extra = set(ov) - OVERLAP_KEYS
        if extra:
            errs.append(f"{where}.overlap: campi non previsti {sorted(extra)}")
        if ov.get("group") != gid:
            errs.append(f"{where}.overlap.group: atteso '{gid}'")
        if ov.get("status") != "PROPOSTA":
            errs.append(f"{where}.overlap.status: la scelta tra skill sovrapposte è sempre 'PROPOSTA' (matrice non approvata)")
        if not meaningful(ov.get("reason"), min_words=5, min_chars=25):
            errs.append(f"{where}.overlap.reason: motivo della scelta assente o segnaposto")
        alts = ov.get("alternatives")
        if not (_is_list(alts) and alts):
            errs.append(f"{where}.overlap.alternatives: elenco non vuoto di {{repo, skill}}"); continue
        mine = gidx[k][1]
        group = groups[gid]
        other_refs = {c["label"]: set(c["refs"]) for c in group["candidates"] if c["label"] != mine}
        covered = set()
        for a in alts:
            if not isinstance(a, dict) or set(a) != {"repo", "skill"} or not isinstance(a.get("repo"), str) or not isinstance(a.get("skill"), str):
                errs.append(f"{where}.overlap.alternatives: ogni voce è {{repo, skill}}"); continue
            ar = ref(a["repo"], a["skill"])
            hit = [lab for lab, rs in other_refs.items() if ar in rs]
            if not hit:
                errs.append(f"{where}.overlap.alternatives: '{ar}' non è un candidato alternativo del gruppo '{gid}'")
            covered.update(hit)
            if ar in step_index:
                errs.append(f"{where}.overlap.alternatives: '{ar}' è anche un passo del piano (duplicato)")
        for lab in sorted(set(other_refs) - covered):
            errs.append(f"{where}.overlap.alternatives: manca un'alternativa del candidato '{lab}'")

    if steps:
        for q in qids:
            if q not in used_questions:
                errs.append(f"questions: la domanda '{q}' non è attesa da alcun passo")
    # domande e prerequisiti: `resolves` indica i prerequisiti che la risposta risolve (id o «Sx.n»)
    all_pids = {pid for ps in step_pids.values() for pid in ps}
    step_by_id = {st.get("id"): j for j, st in enumerate(steps) if isinstance(st, dict)}
    waits_of = {st.get("id"): set(st.get("waits_for") or []) for st in steps
                if isinstance(st, dict) and _is_list(st.get("waits_for"))}
    resolver = {}  # token -> id domanda
    for i, q in enumerate(questions):
        if not isinstance(q, dict) or q.get("id") not in qres:
            continue
        res = qres[q["id"]]
        rl = [res] if isinstance(res, str) else [r for r in res if isinstance(r, str)] if _is_list(res) else []
        w = f"questions[{i}]"
        cited = [j for j, st in enumerate(steps) if isinstance(st, dict) and isinstance(st.get("waits_for"), list) and q["id"] in st["waits_for"]]
        if not rl:
            if cited and rules.get("questions_resolve"):
                errs.append(f"{w}.resolves: obbligatorio, domanda attesa da un passo: indicare l'id del prerequisito "
                            "(oppure «Sx.n» se non ha id) che la risposta risolve")
            continue
        if not steps:
            errs.append(f"{w}.resolves: il piano non ha passi, la domanda non risolve alcun prerequisito: deve essere vuoto o assente (usare assente o null)")
            continue
        known_refs = []  # riferimenti validi (esistenti e bloccanti)
        for r in rl:
            m = RESOLVES_RE.match(r)
            if m:
                sid, n = m.group(1), int(m.group(2))
                j = step_by_id.get(sid)
                pre = steps[j].get("prerequisites") if j is not None else None
                if not (_is_list(pre) and 1 <= n <= len(pre)):
                    errs.append(f"{w}.resolves: '{r}' non esiste nel piano"); continue
                if r not in own_blocking.get(j, set()):
                    errs.append(f"{w}.resolves: '{r}' non è un prerequisito bloccante (la risposta non sblocca nulla)"); continue
                resolver[r] = q["id"]
                if q["id"] not in waits_of.get(sid, set()):
                    errs.append(f"{w}.resolves: '{r}' ma il passo {sid} non attende la domanda '{q['id']}' (waits_for)")
            elif r not in all_pids:
                errs.append(f"{w}.resolves: '{r}' non è l'id di alcun prerequisito del piano (e non è un riferimento «Sx.n»)")
                continue
            else:
                resolver[r] = q["id"]
            known_refs.append(r)
        for j in cited:
            if known_refs and not set(known_refs) & unlock.get(j, set()):
                errs.append(f"steps[{j}].waits_for: la domanda '{q['id']}' (resolves {known_refs}) non sblocca il passo: "
                            f"non risolve alcun prerequisito bloccante di {steps[j].get('id')} né di un passo da cui dipende")
    if rules.get("blocking_needs_question"):
        # ogni prerequisito bloccante di un passo non pronto ha la sua domanda
        for j, st in enumerate(steps):
            if not isinstance(st, dict) or st.get("ready") is not False:
                continue
            for n, p in blocking_prereqs(j, st):
                toks = {f"{st.get('id')}.{n}"} | ({p["id"]} if isinstance(p.get("id"), str) else set())
                if toks & set(resolver):
                    continue
                # Più di 3 prerequisiti bloccanti: le domande sono esattamente 3 e il prerequisito che resta senza domanda
                # è citato da una nota (sul passo o sul piano) che dice che sarà chiesto al giro successivo.
                if len(questions) == MAX_QUESTIONS and _deferred_by_note(notes, st.get("id"), f"{st.get('id')}.{n}", p.get("item")):
                    continue
                errs.append(f"steps[{j}].prerequisites[{n - 1}] ({st.get('id')}.{n}): prerequisito bloccante senza domanda che lo risolva "
                            "(indicarlo in questions[].resolves; solo se i prerequisiti bloccanti sono più di 3 e le domande sono "
                            "esattamente 3, il prerequisito resta senza domanda con una nota in notes che lo cita e dice che sarà chiesto al giro successivo)")
    if steps and rules.get("question_order"):
        counts = [sum(1 for st in steps if isinstance(st, dict) and isinstance(st.get("waits_for"), list) and q.get("id") in st["waits_for"])
                  for q in questions if isinstance(q, dict)]
        if counts != sorted(counts, reverse=True):
            errs.append(f"questions: ordine errato: prima le domande che sbloccano più passi (passi per domanda: {counts})")

    # --- temi non coperti, rinvii, rifiuti
    for i, n in enumerate(not_covered):
        w = f"not_covered[{i}]"
        if not isinstance(n, dict):
            errs.append(f"{w}: deve essere un oggetto"); continue
        if not meaningful(n.get("topic"), min_words=1, min_chars=4):
            errs.append(f"{w}.topic: assente o segnaposto")
        if not meaningful(n.get("reason"), min_words=3, min_chars=15):
            errs.append(f"{w}.reason: motivo assente o segnaposto")
        extra = set(n) - {"topic", "reason"}
        if extra:
            errs.append(f"{w}: campi non previsti {sorted(extra)}")
    allowed_referral = set(_repos(data, "referral")) | (set(data["referral_repos"]) if isinstance(data.get("referral_repos"), dict) else set())
    for i, r in enumerate(referrals):
        w = f"referrals[{i}]"
        if not isinstance(r, dict):
            errs.append(f"{w}: deve essere un oggetto"); continue
        repo, rskill = r.get("repo"), r.get("skill")
        if not meaningful(repo, min_chars=4):
            errs.append(f"{w}.repo: nome del repo assente o segnaposto")
        elif repo.strip() in step_repos:
            errs.append(f"{w}.repo: '{repo}' è coperto da questo orchestratore: la skill è un passo, non un rinvio")
        elif data.get("referral_repos") is not None and repo.strip() not in allowed_referral:
            errs.append(f"{w}.repo: '{repo}' non è nell'elenco dei repo di rinvio della mappa (referral_repos e repo con role "
                        f"'referral'): niente nomi dalla memoria")
        elif data.get("referral_repos") is not None and rskill is not None and repo in data["referral_repos"] \
                and rskill not in data["referral_repos"][repo] and ref(repo, rskill) not in referral_refs:
            errs.append(f"{w}.skill: '{ref(repo, rskill)}' non è elencata per il repo nella mappa (non è nello snapshot dei rinvii: usare null)")
        elif repo in _repos(data, "referral") and rskill is not None and ref(repo, rskill) not in referral_refs:
            errs.append(f"{w}.skill: '{ref(repo, rskill)}' non è nello snapshot dei rinvii (aggiornare lo snapshot o usare null)")
        if rskill is not None and not meaningful(rskill, min_chars=3):
            errs.append(f"{w}.skill: nome assente/segnaposto (usare null se ignoto)")
        if not meaningful(r.get("note"), min_words=3, min_chars=15):
            errs.append(f"{w}.note: motivo del rinvio assente o segnaposto")
        extra = set(r) - {"repo", "skill", "note"}
        if extra:
            errs.append(f"{w}: campi non previsti {sorted(extra)} (un rinvio è solo testo: niente ready, ordine o link)")
    for i, r in enumerate(refusals):
        w = f"refusals[{i}]"
        if not isinstance(r, dict):
            errs.append(f"{w}: deve essere un oggetto"); continue
        if not meaningful(r.get("request"), min_words=2, min_chars=8):
            errs.append(f"{w}.request: richiesta rifiutata assente o segnaposto")
        if not meaningful(r.get("reason"), min_words=3, min_chars=15):
            errs.append(f"{w}.reason: motivo del rifiuto assente o segnaposto")
        extra = set(r) - {"request", "reason"}
        if extra:
            errs.append(f"{w}: campi non previsti {sorted(extra)}")

    # --- fatti legati a un passo (mappa: step_facts): compaiono solo se quel passo è nel piano
    sfacts = data.get("step_facts") if isinstance(data.get("step_facts"), dict) else {}
    for i, st in enumerate(steps):
        if not (isinstance(st, dict) and _is_list(st.get("prerequisites"))):
            continue
        for j, p in enumerate(st["prerequisites"]):
            fid = p.get("id") if isinstance(p, dict) else None
            if fid in sfacts and step_keys.get(i) != sfacts[fid]:
                errs.append(f"steps[{i}].prerequisites[{j}]: il fatto '{fid}' appartiene al passo '{sfacts[fid]}' e compare solo se quel passo è nel piano")

    # --- avvertenza sui dati personali (mappa: personal_data_note): passo dell'incidente nel piano senza il rinvio
    pdn = data.get("personal_data_note") if isinstance(data.get("personal_data_note"), dict) else None
    if pdn and pdn["step"] in step_keys.values():
        has_ref = any(isinstance(r, dict) and isinstance(r.get("repo"), str) and isinstance(r.get("skill"), str)
                      and ref(r["repo"], r["skill"]) == pdn["referral"] for r in referrals)
        sid = next((st.get("id") for i, st in enumerate(steps) if step_keys.get(i) == pdn["step"]), None)
        if not has_ref and not any(isinstance(n, dict) and isinstance(n.get("text"), str)
                                   and n.get("step") in (None, sid) and pdn["token"] in n["text"].lower() for n in notes):
            errs.append(f"notes: il passo {sid} è nel piano e il rinvio '{pdn['referral']}' no: aggiungere in notes un'avvertenza "
                        f"che cita «{pdn['token']}» (non dichiarati: li registra la skill; esclusi dall'utente: lo dice)")

        # con il rinvio presente, un'avvertenza che dice i dati personali «non dichiarati» si contraddice
        if has_ref:
            for k, n in enumerate(notes):
                if not (isinstance(n, dict) and isinstance(n.get("text"), str)):
                    continue
                for sentence in re.split(r"(?<=[.;!?])\s+", n["text"]):
                    low = sentence.lower()
                    if pdn["token"] in low and re.search(r"\bnon\s+(?:\w+\s+){0,3}dichiarat\w*", low):
                        errs.append(f"notes[{k}]: il piano ha il rinvio '{pdn['referral']}' (dati personali dichiarati) e una nota "
                                    f"che li dice non dichiarati: le due cose si contraddicono")
                        break

    # --- repo di rinvio nominati nei testi liberi (plan_rules: named_repo_needs_referral)
    if rules.get("named_repo_needs_referral"):
        used = {r.get("repo") for r in referrals if isinstance(r, dict)}
        for name_ in sorted(allowed_referral - used):
            pat = re.compile(r"(?<![\w-])" + re.escape(name_) + r"(?![\w-])", re.IGNORECASE)
            for path, text in _free_texts(plan):
                if pat.search(text):
                    errs.append(f"{path}: il testo nomina il repo '{name_}' ma referrals non ha un rinvio a quel repo "
                                f"(aggiungere il rinvio oppure non nominarlo)")
                    break

    # --- coerenza dell'esito
    n_ready = sum(1 for s in steps if isinstance(s, dict) and s.get("ready") is True)
    n_not_ready = sum(1 for s in steps if isinstance(s, dict) and s.get("ready") is False)
    leftovers = bool(not_covered or referrals or refusals)
    if not steps and not questions and not leftovers:
        errs.append("piano vuoto: nessun passo, domanda, tema non coperto, rinvio o rifiuto")
    if outcome == "COMPLETO":
        if not steps or n_not_ready or questions:
            errs.append("outcome COMPLETO: servono passi e tutti pronti, senza domande aperte")
        if leftovers:
            errs.append("outcome COMPLETO: con temi non coperti, rinvii o rifiuti l'esito è PARZIALE")
    elif outcome == "PARZIALE":
        if steps and n_ready == 0:
            errs.append("outcome PARZIALE: serve almeno un passo pronto (altrimenti BLOCCATO_DA_DATI)")
        if steps and n_ready and n_not_ready == 0 and not leftovers:
            errs.append("outcome PARZIALE: nessun passo in attesa né tema non coperto, rinvio o rifiuto (sarebbe COMPLETO)")
        if not steps and questions:
            errs.append("outcome PARZIALE: un piano senza passi ma con domande è BLOCCATO_DA_DATI")
    elif outcome == "BLOCCATO_DA_DATI":
        if n_ready:
            errs.append("outcome BLOCCATO_DA_DATI: nessun passo può essere pronto (usare PARZIALE)")
        if not questions:
            errs.append("outcome BLOCCATO_DA_DATI: servono domande (massimo 3); senza domande, un piano senza passi per rifiuto, "
                        "tema non coperto o rinvio è PARZIALE")
    return errs


def main(argv):
    paths = argv[1:]
    if not paths:
        print("Uso: python3 scripts/validate_routing_plan.py piano.json [altro.json ...]", file=sys.stderr)
        return 2
    failed = 0
    cache = {}
    for p in paths:
        try:
            plan = json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as e:
            print(f"ERRORE lettura piano {p}: {e}", file=sys.stderr)
            return 2
        errs = []
        name = plan.get("orchestrator") if isinstance(plan, dict) else None
        data = None
        try:
            data = cache.get(name) or load_map(name)
            cache[name] = data
            errs += check_map(data, name)
        except (ValueError, OSError, json.JSONDecodeError) as e:
            errs.append(f"orchestrator: {e}")
        if data is not None:
            errs += validate(plan, data=data)
        for e in errs:
            print("ERRORE", p, e)
        print("FAIL" if errs else "PASS", p, f"({len(errs)} errori)")
        failed += bool(errs)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
