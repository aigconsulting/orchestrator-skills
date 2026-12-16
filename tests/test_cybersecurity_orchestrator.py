"""Test del cybersecurity-orchestrator: mappa, scheda di ambito come prerequisito, rinvii, domande, esiti, conclusioni vietate.

Il validatore è quello condiviso (scripts/validate_routing_plan.py): qui si verifica che la mappa del
cybersecurity-orchestrator produca le regole volute. Per ogni regola specifica c'è almeno un caso ammesso e uno rifiutato.
"""
import copy, importlib.util, json, pathlib, subprocess, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


vrp = load("validate_routing_plan")
ORCH = "cybersecurity-orchestrator"
REFS = ROOT / ORCH / "references"
DATA = vrp.load_map(ORCH, ROOT)
CS = "cybersecurity-skills"
SCOPE, INC, MEAS = (CS, "nis2-scope-classifier"), (CS, "nis2-incident-notification"), (CS, "nis2-security-measures")
ARCH, RISK, COMP = (CS, "architecture-assessment"), (CS, "cyber-risk-assessment"), (CS, "compliance-assessment")
METHOD = (ARCH, RISK, COMP)
SHA_CS = "dcf7ffbbce81f92f67aeac4ce66ef93dcb4782bc"
SHA_GDPR = "3a504341103684efb5fe6c3cc8fa3003ad2b26ce"
SHA_RISK = "b193de80389d10d5246fa27a1d43187e17d870f4"


def pre(pid, item, status="DICHIARATO", note="Dichiarato nel messaggio dell'utente", skill=None):
    return {"id": pid, "item": item, "repo": skill[0] if skill else None, "skill": skill[1] if skill else None,
            "status": status, "note": note}


def stato(status="DICHIARATO", note="Dichiarato nel messaggio dell'utente"):
    return pre("stato_membro", "Stato membro del soggetto", status, note if status != "MANCANTE" else None)


def settore(status="DICHIARATO"):
    return pre("settore", "Settore del soggetto", status, "Dichiarato nel messaggio dell'utente" if status != "MANCANTE" else None)


def tipologia(status="DICHIARATO"):
    return pre("tipologia_soggetto", "Tipologia di soggetto", status, "Dichiarata nel messaggio dell'utente" if status != "MANCANTE" else None)


def scope_facts(s="DICHIARATO", se="DICHIARATO", t="DICHIARATO"):
    return [stato(s), settore(se), tipologia(t)]


def scope_card(status="PROPOSTA", note="Esito del passo S1, non ancora eseguito"):
    return pre("scheda_ambito", "Scheda di ambito (Stato membro, settore, tipologia di soggetto)", status, note, SCOPE)


def incident_fact(status="DICHIARATO"):
    return pre("incidente_dichiarato", "Incidente concreto dichiarato dall'utente", status,
               "Dichiarato nel messaggio dell'utente" if status != "MANCANTE" else None)


def measures_fact():
    return pre("soggetto_misure", "Soggetto per cui si raccolgono le evidenze sulle misure")


def step(sid, order, skill, ready=True, prereqs=None, waits=None, reason="Motivo concreto legato alla richiesta dell'utente su NIS2."):
    return {"id": sid, "order": order, "repo": skill[0], "skill": skill[1], "reason": reason, "ready": ready,
            "prerequisites": copy.deepcopy(prereqs if prereqs is not None else []), "waits_for": waits or []}


def q(qid, resolves=None, text="Qual è il dato essenziale che manca per instradare?"):
    d = {"id": qid, "text": text}
    if resolves:
        d["resolves"] = resolves
    return d


def plan(steps, outcome="COMPLETO", reason=None, questions=None, **extra):
    p = {"schema_version": 1, "orchestrator": ORCH, "request_summary": "Richiesta di prova su cybersicurezza e NIS2",
         "outcome": outcome, "outcome_reason": reason, "steps": steps, "questions": questions or [],
         "not_covered": [], "referrals": [], "refusals": []}
    p.update(extra)
    # avvertenza sui dati personali non dichiarati: obbligatoria con il passo dell'incidente e senza il rinvio (i test
    # che la verificano passano `notes` esplicito)
    if "notes" not in extra and any(s.get("skill") == INC[1] for s in steps) and not p["referrals"]:
        p["notes"] = [{"step": None, "text": "L'utente non dichiara se siano coinvolti dati personali: il piano non lo presume e lo registra la skill."}]
    return p


def errors(p, data=DATA):
    return vrp.validate(copy.deepcopy(p), data=data)


def ready_scope(sid="S1", order=1):
    return step(sid, order, SCOPE, True, scope_facts())


def ready_incident(sid="S2", order=2):
    return step(sid, order, INC, True, [incident_fact(), scope_card()])


def ready_measures(sid="S2", order=2):
    return step(sid, order, MEAS, True, [measures_fact(), scope_card()])


class Rule(unittest.TestCase):
    def assertRejected(self, p, fragment, data=DATA):
        errs = errors(p, data)
        self.assertTrue(any(fragment in e for e in errs), f"atteso '{fragment}' in {errs}")

    def assertValid(self, p, data=DATA):
        self.assertEqual(errors(p, data), [])


def wrap(note_text="Motivo del rinvio, solo testo e senza link.", repo="GDPR-skills", skill="gdpr-breach"):
    return {"repo": repo, "skill": skill, "note": note_text}


class MapAndExamples(Rule):
    def test_orchestrator_exists_and_is_discovered(self):
        found = vrp.discover_orchestrators(ROOT)
        for n in (ORCH, "finance-orchestrator", "funding-orchestrator"):
            self.assertIn(n, found)

    def test_map_is_consistent(self):
        self.assertEqual(vrp.check_map(DATA, ORCH), [])
        self.assertEqual(vrp.refs_of(DATA, "steps"), {vrp.ref(*s) for s in (SCOPE, INC, MEAS) + METHOD})
        self.assertEqual(sorted(DATA["skills"]), sorted(vrp.refs_of(DATA, "steps")))

    def test_snapshot_repos_roles_and_shas(self):
        repos = DATA["repos"]
        self.assertEqual({k: v["role"] for k, v in repos.items()},
                         {CS: "steps", "GDPR-skills": "referral", "risk-management-skills": "referral"})
        self.assertEqual(repos[CS]["commit"], SHA_CS)
        self.assertEqual(repos["GDPR-skills"]["commit"], SHA_GDPR)
        self.assertEqual(repos["GDPR-skills"]["skills"], ["gdpr-breach"])
        self.assertEqual(repos["risk-management-skills"]["commit"], SHA_RISK)
        self.assertEqual(len(repos["risk-management-skills"]["skills"]), 5)
        self.assertEqual(sorted(repos[CS]["skills"]), sorted(["nis2-scope-classifier", "nis2-incident-notification", "nis2-security-measures",
                                                       "architecture-assessment", "cyber-risk-assessment", "compliance-assessment"]))

    def test_shared_repos_have_the_same_sha_in_every_map(self):
        for other in ("finance-orchestrator", "funding-orchestrator"):
            od = vrp.load_map(other, ROOT)
            self.assertEqual(od["repos"]["risk-management-skills"]["commit"], DATA["repos"]["risk-management-skills"]["commit"], other)

    def test_matrix_is_draft_and_no_overlap_groups(self):
        self.assertEqual(DATA["overlap_matrix"]["status"], "bozza_non_approvata")
        self.assertEqual(DATA["overlap_matrix"]["choices"], "PROPOSTA")
        self.assertEqual(DATA["overlaps"], [])
        text = (REFS / "routing-map.md").read_text(encoding="utf-8")
        self.assertIn("bozza non approvata", text)
        self.assertIn("non contiene i repo di cybersicurezza", text)

    def test_requires_and_recommends_in_the_map(self):
        sk = DATA["skills"]
        self.assertEqual(sk[vrp.ref(*SCOPE)], {"requires": [], "recommends": []})
        for s in (INC, MEAS):
            self.assertEqual(sk[vrp.ref(*s)]["requires"], [vrp.ref(*SCOPE)])
            self.assertEqual(sk[vrp.ref(*s)]["recommends"], [])

    def test_examples_are_valid(self):
        examples = sorted(REFS.glob("example-plan*.json"))
        self.assertEqual([f.name for f in examples], ["example-plan-fuori-dominio.json", "example-plan-incidente.json",
                                                      "example-plan-metodologico.json", "example-plan-misure.json", "example-plan.json"])
        for f in examples:
            self.assertEqual(vrp.validate(json.loads(f.read_text(encoding="utf-8")), ROOT), [], f.name)

    def test_cli_validates_every_example_in_one_call(self):
        cmd = [sys.executable, "-I", str(ROOT / "scripts" / "validate_routing_plan.py")]
        files = [str(f) for f in sorted(ROOT.glob("*/references/example-plan*.json"))]
        r = subprocess.run(cmd + files, cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(r.stdout.count("PASS"), len(files))

    def test_examples_cover_the_three_required_shapes(self):
        ex = {f.name: json.loads(f.read_text(encoding="utf-8")) for f in REFS.glob("example-plan*.json")}
        unknown = ex["example-plan.json"]
        self.assertTrue(unknown["questions"] and unknown["outcome"] == "BLOCCATO_DA_DATI")
        inc = ex["example-plan-incidente.json"]
        self.assertTrue(any(r["repo"] == "GDPR-skills" and r["skill"] == "gdpr-breach" for r in inc["referrals"]))
        self.assertTrue(inc["refusals"])
        self.assertEqual(len(ex["example-plan-misure.json"]["referrals"]), 2)

    def test_cases_state_and_atteso(self):
        text = (REFS / "test-cases.md").read_text(encoding="utf-8")
        rows = [l for l in text.splitlines() if l[:1] == "|" and l.split("|")[1].strip().isdigit()]
        self.assertEqual(len(rows), 14)
        self.assertIn("i 14 casi di questo file", text)
        for s in METHOD:
            self.assertTrue(any(f"`{vrp.ref(*s)}`" in r for r in rows[10:]), s)
        self.assertIn("Atteso", text)
        self.assertIn("eseguiti una volta con agente isolato, in una prova cieca del 2026-12-16", text)
        results = (REFS / "eval-results.md").read_text(encoding="utf-8")
        for needle in ("2026-12-11", "8 PASS", "scheda di ambito", "Limiti", "non sono stati eseguiti"):
            self.assertIn(needle, results, needle)
        self.assertIn("8 scenari", (ROOT / "README.md").read_text(encoding="utf-8"))
        # prova cieca sui casi della tabella: nuova sezione, la precedente resta
        self.assertIn("# Prova cieca sui casi della tabella (2026-12-16)", results)
        self.assertLess(results.index("2026-12-11"), results.index("# Prova cieca sui casi della tabella (2026-12-16)"))
        for needle in ("10/14", "12/14", "Temi e correzioni", "da confermare"):
            self.assertIn(needle, results, needle)
        self.assertIn("prova cieca sui 14 casi di prova del 2026-12-16", (ROOT / "README.md").read_text(encoding="utf-8"))


def method_step(sid, order, skill, ready=True, perimeter_status="DICHIARATO", waits=None):
    fid = {ARCH: "perimetro_architettura", RISK: "perimetro_scenari", COMP: "perimetro_requisiti"}[skill]
    note = "Dichiarato nel messaggio dell'utente" if perimeter_status == "DICHIARATO" else None
    return step(sid, order, skill, ready, [pre(fid, "Perimetro dichiarato dall'utente", perimeter_status, note)], waits,
                reason="L'utente chiede di ricostruire dai documenti forniti il quadro richiesto, senza giudizi né livelli.")


class MethodologicalSteps(Rule):
    """Le 3 skill metodologiche sono passi facoltativi: nessun requires, indipendenti dalla scheda di ambito."""

    def test_map_rules_are_empty_and_perimeter_facts_belong_to_their_step(self):
        for s in METHOD:
            self.assertEqual(DATA["skills"][vrp.ref(*s)], {"requires": [], "recommends": []}, s)
        self.assertEqual(DATA["step_facts"]["perimetro_architettura"], vrp.ref(*ARCH))
        self.assertEqual(DATA["step_facts"]["perimetro_scenari"], vrp.ref(*RISK))
        self.assertEqual(DATA["step_facts"]["perimetro_requisiti"], vrp.ref(*COMP))
        # i piani NIS2 non cambiano: incidente e misure richiedono ancora la scheda di ambito
        for s in (INC, MEAS):
            self.assertEqual(DATA["skills"][vrp.ref(*s)]["requires"], [vrp.ref(*SCOPE)])

    def test_each_methodological_step_alone_is_admitted_without_scope(self):
        for s in METHOD:
            self.assertValid(plan([method_step("S1", 1, s)]))

    def test_all_three_together_are_admitted_in_any_order(self):
        self.assertValid(plan([method_step("S1", 1, ARCH), method_step("S2", 2, RISK), method_step("S3", 3, COMP)]))
        self.assertValid(plan([method_step("S1", 1, COMP), method_step("S2", 2, RISK), method_step("S3", 3, ARCH)]))

    def test_after_nis2_steps_and_ready_even_if_scope_is_blocked(self):
        facts = scope_facts("MANCANTE", "MANCANTE", "MANCANTE")
        qs = [q("Q1", "stato_membro", "In quale Stato membro opera il soggetto?"),
              q("Q2", "settore", "In quale settore opera il soggetto?"),
              q("Q3", "tipologia_soggetto", "Che tipo di soggetto è?")]
        p = plan([step("S1", 1, SCOPE, False, facts, ["Q1", "Q2", "Q3"]), method_step("S2", 2, COMP)], "PARZIALE",
                 "La scheda di ambito attende tre dati; il passo dei requisiti è pronto.", qs)
        self.assertValid(p)
        # il passo metodologico non può attendere domande che non lo sbloccano
        bad = copy.deepcopy(p); bad["steps"][1]["ready"] = False; bad["steps"][1]["waits_for"] = ["Q1"]; bad["outcome"] = "BLOCCATO_DA_DATI"
        self.assertTrue(errors(bad))

    def test_missing_perimeter_blocks_with_a_question(self):
        p = plan([ready_scope(), method_step("S2", 2, RISK, False, "MANCANTE", ["Q1"])], "PARZIALE",
                 "Manca il perimetro degli scenari.", [q("Q1", "perimetro_scenari", "Quali sistemi o servizi vanno considerati negli scenari?")])
        self.assertValid(p)
        bad = copy.deepcopy(p); bad["steps"][1]["ready"] = True; bad["steps"][1]["waits_for"] = []
        self.assertTrue(errors(bad))
        no_q = copy.deepcopy(p); no_q["questions"] = []; no_q["steps"][1]["waits_for"] = []
        self.assertTrue(errors(no_q))

    def test_perimeter_fact_only_in_its_step(self):
        s = method_step("S1", 1, ARCH)
        s["prerequisites"].append(pre("perimetro_scenari", "Perimetro degli scenari"))
        self.assertRejected(plan([s]), "appartiene al passo")

    def test_scope_card_is_not_a_requirement_of_methodological_steps(self):
        # nessun requires: un passo metodologico pronto non ha bisogno della scheda né deve seguirla
        self.assertValid(plan([method_step("S1", 1, RISK), ready_scope("S2", 2)]))

    def test_methodological_referrals_are_text_only(self):
        for repo in ("gap-analysis-skills", "remediation-planning-skills", "report-generation-skills"):
            self.assertIn(repo, DATA["referral_repos"])
            self.assertEqual(DATA["referral_repos"][repo], [])
            self.assertNotIn(repo, DATA["repos"])
            ok = plan([method_step("S1", 1, COMP)], "PARZIALE", "Il passo è pronto; il resto è rinvio.", referrals=[wrap(repo=repo, skill=None)])
            self.assertValid(ok)
            bad = copy.deepcopy(ok); bad["referrals"][0]["skill"] = repo.replace("-skills", "")
            self.assertTrue(errors(bad), repo)
            as_step = plan([step("S1", 1, (repo, repo.replace("-skills", "")))])
            self.assertRejected(as_step, "non è nello snapshot")
        ok = plan([method_step("S1", 1, RISK)], "PARZIALE", "Il passo è pronto; la valutazione è un rinvio.",
                  referrals=[wrap(repo="risk-management-skills", skill="risk-assessment")])
        self.assertValid(ok)

    def test_risk_levels_and_conformity_conclusions_rejected(self):
        for key in ("livello_rischio", "risk_level", "conformita", "compliance", "punteggio", "score"):
            p = plan([method_step("S1", 1, RISK)]); p["steps"][0][key] = "x"
            self.assertTrue(errors(p), key)
            p = plan([method_step("S1", 1, COMP)]); p[key] = "x"
            self.assertTrue(errors(p), key)
        for text in ("Il rischio è alto per il gestionale.", "Il rischio risulta critico.", "Il servizio è conforme al contratto.",
                     "Il soggetto non è conforme.", "I controlli risultano adeguati.", "L'architettura è adeguata."):
            p = plan([method_step("S1", 1, RISK)], "PARZIALE", "Il passo è pronto.", refusals=[{"request": "«Una richiesta di prova»", "reason": text}])
            self.assertRejected(p, "conclusione di merito")
            p = plan([method_step("S1", 1, COMP)], notes=[{"step": "S1", "text": text}])
            self.assertRejected(p, "conclusione di merito")
        for text in ("La scheda riporta gli scenari a parole, senza livelli né probabilità.",
                     "La skill registra requisiti ed evidenze senza dire se il servizio rispetti la norma.",
                     "La valutazione con probabilità e impatto si chiede con il rinvio a risk-management-skills."):
            # un repo di rinvio nominato in un testo ha il suo rinvio in referrals (tema 8 della prova cieca 2026-12-16)
            self.assertValid(plan([method_step("S1", 1, RISK)], "PARZIALE", "Il passo è pronto; la valutazione è un rinvio.",
                                  referrals=[wrap(repo="risk-management-skills", skill="risk-assessment")],
                                  notes=[{"step": "S1", "text": text}]))

    def test_quoted_request_for_risk_level_is_a_refusal(self):
        p = plan([method_step("S1", 1, RISK)], "PARZIALE", "Il passo è pronto; il livello di rischio è rifiutato.",
                 refusals=[{"request": "«Diteci che il rischio è alto e che siamo conformi»",
                            "reason": "La skill cyber-risk-assessment non assegna livelli e non conclude sulla conformità: si rinvia a risk-management-skills."}],
                 referrals=[wrap(repo="risk-management-skills", skill="risk-assessment")])
        self.assertValid(p)

    def test_methodological_example_shape(self):
        ex = json.loads((REFS / "example-plan-metodologico.json").read_text(encoding="utf-8"))
        self.assertEqual([(s["repo"], s["skill"]) for s in ex["steps"]], [ARCH, RISK])
        self.assertTrue(all(s["ready"] and len(s["prerequisites"]) == 1 for s in ex["steps"]))
        self.assertFalse(any(p["skill"] == SCOPE[1] for s in ex["steps"] for p in s["prerequisites"]))
        self.assertTrue(any(r["repo"] == "risk-management-skills" and r["skill"] == "risk-assessment" for r in ex["referrals"]))
        self.assertTrue(ex["refusals"] and ex["not_covered"])
        self.assertEqual(ex["outcome"], "PARZIALE")

    def test_documents_state_independence_and_boundaries(self):
        m = (REFS / "routing-map.md").read_text(encoding="utf-8")
        s = (ROOT / ORCH / "SKILL.md").read_text(encoding="utf-8")
        for needle in ("passi facoltativi", "indipendenti dalla scheda di ambito", "**non sostituisce** `nis2-scope-classifier`",
                       "`gap-analysis-skills`", "`remediation-planning-skills`", "`report-generation-skills`",
                       "`risk-management-skills/risk-assessment`", "il validatore non lo controlla"):
            self.assertIn(needle, m, needle)
        for needle in ("passi facoltativi", "non sostituisce `nis2-scope-classifier` né `nis2-security-measures`",
                       "`perimetro_scenari`", "example-plan-metodologico.json"):
            self.assertIn(needle, s, needle)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("le 3 metodologiche aggiunte dopo non sono passi", readme)


class ScopeIsThePrerequisite(Rule):
    """La scheda di ambito è `requires` di incidente e misure e vale solo con Stato, settore e tipologia tutti dichiarati."""

    def test_all_three_facts_make_scope_ready(self):
        self.assertValid(plan([ready_scope()]))
        self.assertValid(plan([ready_scope(), ready_incident(), step("S3", 3, MEAS, True, [measures_fact(), scope_card()])]))

    def test_state_alone_is_not_enough(self):
        facts = scope_facts("DICHIARATO", "MANCANTE", "MANCANTE")
        p = plan([step("S1", 1, SCOPE, False, facts, ["Q1", "Q2"]),
                  step("S2", 2, MEAS, False, [measures_fact(), scope_card()], ["Q1", "Q2"])],
                 "BLOCCATO_DA_DATI", "Mancano settore e tipologia: la scheda di ambito non è pronta e nemmeno le misure.",
                 [q("Q1", "settore"), q("Q2", "tipologia_soggetto")])
        self.assertValid(p)
        bad = copy.deepcopy(p); bad["steps"][0]["ready"] = True; bad["steps"][0]["waits_for"] = []
        self.assertRejected(bad, "ready=true con prerequisito MANCANTE")

    def test_each_scope_fact_blocks(self):
        for idx, st in ((0, "DA_CONFERMARE"), (0, "MANCANTE"), (1, "IPOTESI"), (2, "MANCANTE"), (1, "DA_CONFERMARE")):
            facts = scope_facts(); facts[idx] = [stato, settore, tipologia][idx](st)
            if facts[idx]["note"] is None and st != "MANCANTE":
                facts[idx]["note"] = "Indizio citato nel messaggio dell'utente"
            self.assertRejected(plan([step("S1", 1, SCOPE, True, facts)]), "ready=true con prerequisito", DATA)

    def test_dependent_steps_require_a_ready_scope_in_the_plan(self):
        facts = scope_facts("DICHIARATO", "MANCANTE", "DICHIARATO")
        base = [step("S1", 1, SCOPE, False, facts, ["Q1"]), ready_measures()]
        self.assertRejected(plan(base, "PARZIALE", "Un passo è pronto, uno no.", [q("Q1", "settore")]),
                            "un prerequisito del piano non è pronto")
        ok = [base[0], step("S2", 2, MEAS, False, [measures_fact(), scope_card()], ["Q1"])]
        self.assertValid(plan(ok, "BLOCCATO_DA_DATI", "Manca il settore: la scheda di ambito non è pronta.", [q("Q1", "settore")]))

    def test_scope_must_precede_incident_and_measures(self):
        for dep in (ready_incident("S1", 1), ready_measures("S1", 1)):
            self.assertRejected(plan([dep, ready_scope("S2", 2)]), "deve precedere")

    def test_dependent_step_without_scope_in_plan_or_declared_is_rejected(self):
        for dep in (INC, MEAS):
            p = plan([step("S1", 1, dep, True, [incident_fact() if dep == INC else measures_fact()])])
            self.assertRejected(p, "né nel piano né dichiarato in prerequisites")

    def test_declared_scope_card_replaces_the_step(self):
        card = scope_card("DICHIARATO", "Scheda di ambito riferita dall'utente nel messaggio, non esaminata")
        self.assertValid(plan([step("S1", 1, MEAS, True, [measures_fact(), card])]))
        no_note = copy.deepcopy(card); no_note["note"] = None
        self.assertRejected(plan([step("S1", 1, MEAS, True, [measures_fact(), no_note])]), "nota")
        verified = copy.deepcopy(card); verified["status"] = "VERIFICATO"
        self.assertRejected(plan([step("S1", 1, MEAS, True, [measures_fact(), verified])]), "VERIFICATO non ammesso")

    def test_declared_scope_card_unsure_blocks(self):
        card = scope_card("DA_CONFERMARE", "L'utente non sa se la scheda copre Stato, settore e tipologia")
        self.assertRejected(plan([step("S1", 1, MEAS, True, [measures_fact(), card])]), "ready=true con prerequisito")
        ok = plan([step("S1", 1, MEAS, False, [measures_fact(), card], ["Q1"])], "BLOCCATO_DA_DATI",
                  "La scheda di ambito dichiarata va confermata prima di procedere.",
                  [q("Q1", "scheda_ambito", "La scheda di ambito che hai copre Stato, settore e tipologia?")])
        self.assertValid(ok)

    def test_scope_outcome_used_by_next_step_is_proposed_never_verified(self):
        verified = scope_card("VERIFICATO", "Esito del passo S1")
        self.assertRejected(plan([ready_scope(), step("S2", 2, MEAS, True, [measures_fact(), verified])]), "VERIFICATO non ammesso")

    def test_user_claim_about_scope_is_a_declared_fact_not_a_card(self):
        claim = pre("esito_ambito_riferito", "Il consulente ha riferito all'utente che la NIS2 si applica: dichiarazione dell'utente", "DICHIARATO",
                    "Riferito dall'utente nel messaggio, non esaminato")
        p = plan([step("S1", 1, MEAS, True, [measures_fact(), claim])])
        self.assertRejected(p, "né nel piano né dichiarato in prerequisites")

    def test_declared_facts_need_a_note(self):
        facts = scope_facts(); facts[0]["note"] = None
        self.assertRejected(plan([step("S1", 1, SCOPE, True, facts)]), "prerequisito DICHIARATO: la nota")

    def test_incident_fact_blocks_the_incident_step(self):
        p = plan([ready_scope(), step("S2", 2, INC, False, [incident_fact("MANCANTE"), scope_card()], ["Q1"])],
                 "PARZIALE", "La scheda di ambito è pronta; l'incidente da gestire non è dichiarato.",
                 [q("Q1", "incidente_dichiarato", "Si è già verificato un incidente da gestire?")])
        self.assertValid(p)
        bad = copy.deepcopy(p); bad["steps"][1]["ready"] = True; bad["steps"][1]["waits_for"] = []
        self.assertRejected(bad, "ready=true con prerequisito MANCANTE")

    def test_vague_incident_is_a_hypothesis_and_blocks(self):
        p = plan([ready_scope(), step("S2", 2, INC, True, [incident_fact("IPOTESI"), scope_card()])])
        p["steps"][1]["prerequisites"][0]["note"] = "Forse un incidente, detto nel messaggio"
        self.assertRejected(p, "ready=true con prerequisito")


class RecommendsAndReferrals(Rule):
    """`recommends` non blocca `ready`; `requires` blocca; i rinvii sono solo testo."""

    def modified_map(self):
        d = copy.deepcopy(DATA)
        d["skills"][vrp.ref(*MEAS)]["recommends"] = [vrp.ref(*INC)]
        return d

    def test_recommended_step_not_ready_needs_a_note_only_if_in_plan(self):
        d = self.modified_map()
        inc_not_ready = step("S2", 2, INC, False, [incident_fact("MANCANTE"), scope_card()], ["Q1"])
        meas = step("S3", 3, MEAS, True, [measures_fact(), scope_card()])
        qs = [q("Q1", "incidente_dichiarato", "Si è già verificato un incidente da gestire?")]
        p = plan([ready_scope(), inc_not_ready, meas], "PARZIALE", "Un passo è in attesa di una domanda.", qs)
        self.assertRejected(p, "ready=true ma il passo consigliato prima", d)
        p["notes"] = [{"step": "S3", "text": "Il passo consigliato prima, nis2-incident-notification, non è ancora pronto."},
                      {"step": None, "text": "I dati personali non sono dichiarati: li registra la skill dell'incidente."}]
        self.assertValid(p, d)

    def test_recommended_step_absent_needs_no_note(self):
        d = self.modified_map()
        self.assertValid(plan([ready_scope(), step("S2", 2, MEAS, True, [measures_fact(), scope_card()])]), d)

    def test_recommended_step_must_precede(self):
        d = self.modified_map()
        p = plan([ready_scope(), step("S2", 2, MEAS, True, [measures_fact(), scope_card()]), ready_incident("S3", 3)])
        self.assertRejected(p, "ordine errato", d)

    def test_requires_blocks_while_recommends_does_not(self):
        d = self.modified_map()
        # il fatto del passo delle misure resta l'unico bloccante possibile; l'esito consigliato MANCANTE non blocca
        rec = pre("esito_incidente", "Esito già noto della scheda dell'incidente", "MANCANTE", None, INC)
        p = plan([ready_scope(), step("S2", 2, MEAS, True, [measures_fact(), scope_card(), rec])])
        self.assertValid(p, d)
        card = scope_card("MANCANTE", None)
        self.assertRejected(plan([step("S1", 1, MEAS, True, [measures_fact(), card])]), "ready=true con prerequisito MANCANTE")

    def test_gdpr_breach_referral_admitted(self):
        p = plan([ready_scope(), ready_incident()], "PARZIALE", "Un rinvio per i dati personali dichiarati.",
                 referrals=[wrap()])
        self.assertValid(p)

    def test_gdpr_breach_as_step_rejected(self):
        p = plan([ready_scope(), step("S2", 2, ("GDPR-skills", "gdpr-breach"), True, [])])
        self.assertRejected(p, "rinvio testuale")

    def test_gdpr_skill_outside_snapshot_rejected(self):
        p = plan([], "PARZIALE", "Solo un rinvio.", referrals=[wrap(skill="gdpr-dpia")])
        self.assertRejected(p, "gdpr-dpia")

    def test_risk_referral_admitted_with_null_or_snapshot_skill(self):
        for skill in (None, "risk-identification", "risk-treatment-planner"):
            p = plan([ready_scope(), ready_measures()], "PARZIALE", "Un rinvio per l'analisi dei rischi.",
                     referrals=[wrap(repo="risk-management-skills", skill=skill)])
            self.assertValid(p)

    def test_risk_referral_with_unknown_skill_or_as_step_rejected(self):
        p = plan([], "PARZIALE", "Solo un rinvio.", referrals=[wrap(repo="risk-management-skills", skill="risk-dashboard")])
        self.assertRejected(p, "risk-dashboard")
        p2 = plan([ready_scope(), step("S2", 2, ("risk-management-skills", "risk-identification"), True, [])])
        self.assertRejected(p2, "rinvio testuale")

    def test_other_referral_repos_from_the_map_only(self):
        for repo in ("funding-orchestrator", "ai-act-skills"):
            self.assertValid(plan([], "PARZIALE", "Solo un rinvio.", referrals=[wrap(repo=repo, skill=None)]))
        for repo in ("dora-skills", "finance-orchestrator", "cybersecurity-skills", "gdpr-skills"):
            self.assertRejected(plan([], "PARZIALE", "Solo un rinvio.", referrals=[wrap(repo=repo, skill=None)]), "rinvio")

    def test_referral_never_blocks_ready_and_never_has_links(self):
        p = plan([ready_scope(), ready_measures()], "PARZIALE", "Due rinvii testuali per i temi di altri domini.",
                 referrals=[wrap(repo="risk-management-skills", skill=None), wrap(repo="funding-orchestrator", skill=None)])
        self.assertValid(p)
        bad = copy.deepcopy(p); bad["referrals"][0]["note"] = "Vedi https://example.org/gdpr per il dettaglio"
        self.assertRejected(bad, "link")

    def test_null_skill_only_in_referrals(self):
        p = plan([ready_scope()])
        p["steps"][0]["skill"] = None
        self.assertTrue(errors(p))


class Questions(Rule):
    def blocked_scope_plan(self, n_questions=3):
        facts = scope_facts("MANCANTE", "MANCANTE", "MANCANTE")
        qs = [q("Q1", "stato_membro", "In quale Stato membro opera il soggetto?"),
              q("Q2", "settore", "In quale settore opera il soggetto?"),
              q("Q3", "tipologia_soggetto", "Che tipo di soggetto è?")][:n_questions]
        waits = [x["id"] for x in qs]
        return plan([step("S1", 1, SCOPE, False, facts, waits),
                     step("S2", 2, MEAS, False, [measures_fact(), scope_card()], waits)],
                    "BLOCCATO_DA_DATI", "Mancano Stato membro, settore e tipologia di soggetto.", qs)

    def test_three_questions_one_per_fact_admitted(self):
        self.assertValid(self.blocked_scope_plan())

    def test_missing_question_for_a_blocking_fact_rejected(self):
        p = self.blocked_scope_plan(2)
        self.assertRejected(p, "prerequisito bloccante senza domanda")

    def test_more_than_three_questions_rejected(self):
        p = self.blocked_scope_plan()
        p["questions"].append(q("Q4", "settore", "Quale altro dato serve?"))
        self.assertTrue(errors(p))

    def test_resolves_required_when_a_step_waits(self):
        p = self.blocked_scope_plan()
        del p["questions"][0]["resolves"]
        self.assertRejected(p, "resolves: obbligatorio")

    def test_resolves_must_unlock_the_step(self):
        p = self.blocked_scope_plan()
        p["steps"][1]["prerequisites"].append(incident_fact("MANCANTE"))
        p["questions"][0]["resolves"] = "incidente_dichiarato"
        self.assertRejected(p, "non sblocca il passo")

    def test_question_must_have_one_datum(self):
        p = self.blocked_scope_plan()
        p["questions"][1]["text"] = "In quale settore opera il soggetto? Qual è la tipologia?"
        self.assertTrue(errors(p))

    def test_more_than_three_blocking_prerequisites_with_exactly_three_questions_and_note(self):
        facts = scope_facts("MANCANTE", "MANCANTE", "MANCANTE")
        inc = step("S2", 2, INC, False, [incident_fact("IPOTESI"), scope_card()], ["Q1", "Q2", "Q3"])
        inc["prerequisites"][0]["note"] = "Forse un incidente, detto nel messaggio dell'utente"
        qs = [q("Q1", "stato_membro", "In quale Stato membro opera il soggetto?"), q("Q2", "settore", "In quale settore opera il soggetto?"),
              q("Q3", "tipologia_soggetto", "Che tipo di soggetto è?")]
        p = plan([step("S1", 1, SCOPE, False, facts, ["Q1", "Q2", "Q3"]), inc], "BLOCCATO_DA_DATI",
                 "I prerequisiti bloccanti sono più di tre: oggi si pongono tre domande.", qs)
        self.assertRejected(p, "prerequisito bloccante senza domanda")
        p["notes"] = [{"step": "S2", "text": "Il prerequisito S2.1 (incidente concreto dichiarato dall'utente) resta IPOTESI e sarà chiesto al giro successivo."},
                      {"step": None, "text": "I dati personali non sono dichiarati: li registra la skill dell'incidente."}]
        self.assertValid(p)
        p["questions"].append(q("Q4", "incidente_dichiarato", "Si è davvero verificato un incidente?"))
        p["steps"][1]["waits_for"].append("Q4")
        self.assertTrue(errors(p))

    def test_questions_ordered_by_steps_unlocked(self):
        facts = scope_facts("MANCANTE", "DICHIARATO", "DICHIARATO")
        inc = step("S2", 2, INC, False, [incident_fact("MANCANTE"), scope_card()], ["Q2", "Q1"])
        scope = step("S1", 1, SCOPE, False, facts, ["Q1"])
        qs_ok = [q("Q1", "stato_membro", "In quale Stato membro opera il soggetto?"),
                 q("Q2", "incidente_dichiarato", "Si è già verificato un incidente da gestire?")]
        p = plan([scope, inc], "BLOCCATO_DA_DATI", "Mancano lo Stato membro e l'incidente.", qs_ok)
        self.assertValid(p)
        swapped = copy.deepcopy(p); swapped["questions"] = [dict(qs_ok[1], id="Q1"), dict(qs_ok[0], id="Q2")]
        swapped["steps"][0]["waits_for"] = ["Q2"]; swapped["steps"][1]["waits_for"] = ["Q2", "Q1"]
        self.assertRejected(swapped, "ordine errato")

    def test_question_attested_by_no_step_rejected(self):
        p = plan([ready_scope()], "PARZIALE", "Un passo è pronto e resta una domanda.", [q("Q1", "settore")])
        self.assertRejected(p, "non è attesa da alcun passo")


class Outcomes(Rule):
    def test_refusal_only_plan_without_steps_is_partial(self):
        refusal = [{"request": "«Dimmi se rientriamo nella NIS2»", "reason": "L'orchestratore non conclude sull'ambito: la skill nis2-scope-classifier raccoglie fatti e fonti."}]
        self.assertValid(plan([], "PARZIALE", "Richiesta di sola conclusione, rifiutata.", refusals=refusal))
        self.assertRejected(plan([], "BLOCCATO_DA_DATI", "Solo rifiuto.", refusals=refusal), "BLOCCATO_DA_DATI")
        self.assertRejected(plan([], "COMPLETO", None, refusals=refusal), "COMPLETO")

    def test_not_covered_and_referral_only_plans_are_partial(self):
        nc = [{"topic": "DORA e settore bancario", "reason": "Nessuna skill dei repo coperti tratta DORA."}]
        self.assertValid(plan([], "PARZIALE", "Nessuna skill instradabile per il tema richiesto.", not_covered=nc))
        self.assertValid(plan([], "PARZIALE", "Solo un rinvio testuale.", referrals=[wrap()]))

    def test_no_steps_with_questions_is_blocked(self):
        self.assertValid(plan([], "BLOCCATO_DA_DATI", "Mancano i dati per instradare.", [q("Q1", None, "Su quale tema serve il piano?")]))
        self.assertRejected(plan([], "PARZIALE", "Mancano i dati per instradare.", [q("Q1")]), "PARZIALE")

    def test_empty_plan_is_invalid(self):
        self.assertTrue(errors(plan([], "PARZIALE", "Piano vuoto senza nulla da dire.")))

    def test_all_steps_not_ready_is_blocked_not_partial(self):
        p = BlockedHelper.plan()
        self.assertValid(p)
        p["outcome"] = "PARZIALE"
        self.assertRejected(p, "PARZIALE")

    def test_partial_requires_a_ready_step(self):
        p = plan([ready_scope(), step("S2", 2, INC, False, [incident_fact("MANCANTE"), scope_card()], ["Q1"])],
                 "PARZIALE", "La scheda di ambito è pronta, l'incidente no.",
                 [q("Q1", "incidente_dichiarato", "Si è già verificato un incidente da gestire?")])
        self.assertValid(p)
        blocked = BlockedHelper.plan()
        blocked["outcome"] = "PARZIALE"
        blocked["referrals"] = [wrap()]
        self.assertRejected(blocked, "PARZIALE")

    def test_complete_with_a_referral_or_refusal_is_rejected(self):
        self.assertRejected(plan([ready_scope()], "COMPLETO", None, referrals=[wrap()]), "COMPLETO")
        self.assertValid(plan([ready_scope()], "PARZIALE", "Un passo pronto e un rinvio testuale.", referrals=[wrap()]))


class BlockedHelper:
    @staticmethod
    def plan():
        facts = scope_facts("MANCANTE", "DICHIARATO", "DICHIARATO")
        return plan([step("S1", 1, SCOPE, False, facts, ["Q1"]), step("S2", 2, INC, False, [incident_fact(), scope_card()], ["Q1"])],
                    "BLOCCATO_DA_DATI", "Manca lo Stato membro: nessun passo è pronto.", [q("Q1", "stato_membro", "In quale Stato membro opera il soggetto?")])


class NoConclusions(Rule):
    REJECTED = [
        "Il soggetto rientra nell'ambito della NIS2.",
        "Il soggetto non rientra nella NIS2.",
        "Voi rientrate tra i soggetti della direttiva.",
        "Siete un soggetto importante.",
        "La società è un soggetto essenziale.",
        "La società è soggetta alla direttiva.",
        "L'incidente è significativo.",
        "L'incidente non è significativo.",
        "Si tratta di un incidente significativo.",
        "L'evento si qualifica come significativo.",
        "La notifica è obbligatoria.",
        "La notifica è dovuta.",
        "Dovete notificare l'autorità competente.",
        "Notificate entro 24 ore.",
        "Il termine scade domani.",
        "Siete in ritardo con la notifica.",
        "Le misure sono adeguate.",
        "Le misure risultano insufficienti.",
        "Le misure sono in regola.",
        "Il soggetto è conforme alla direttiva.",
    ]
    ADMITTED = [
        "L'utente chiede una valutazione sulla significatività: rifiutata.",
        "Il soggetto dichiara di aver riconosciuto l'incidente come significativo; la skill non lo valuta.",
        "La skill non stabilisce se la notifica sia dovuta.",
        "L'orchestratore non valuta se il soggetto rientra nell'ambito della direttiva.",
        "L'utente chiede un giudizio sul rispetto dei termini: rifiutata.",
        "I termini sono quelli letti nelle fonti esaminate dalla skill.",
        "Il soggetto dichiara di essere un soggetto importante: riferito dall'utente, non esaminato.",
        "La scheda ordina lo stato delle evidenze per area, senza giudizio.",
    ]

    def with_text(self, text, where="outcome_reason"):
        p = plan([], "PARZIALE", "Nessuna skill instradabile.", not_covered=[{"topic": "DORA e settore bancario", "reason": "Nessuna skill dei repo coperti tratta DORA."}])
        if where == "outcome_reason":
            p["outcome_reason"] = "Nessuna skill instradabile. " + text
        elif where == "note":
            p["steps"] = [ready_scope()]; p["outcome"] = "PARZIALE"; p["notes"] = [{"step": "S1", "text": text}]
        elif where == "refusal_reason":
            p["refusals"] = [{"request": "«Una richiesta di prova»", "reason": text}]
        elif where == "question":
            p["questions"] = [q("Q1", None, text)]; p["outcome"] = "BLOCCATO_DA_DATI"
        return p

    def test_conclusions_rejected_in_every_free_text(self):
        for text in self.REJECTED:
            for where in ("outcome_reason", "note", "refusal_reason"):
                self.assertRejected(self.with_text(text, where), "conclusione di merito")

    def test_neutral_formulations_admitted(self):
        for text in self.ADMITTED:
            for where in ("outcome_reason", "note", "refusal_reason"):
                p = self.with_text(text, where)
                self.assertFalse([e for e in errors(p) if "conclusione" in e], (text, where))

    def test_quoted_request_is_exempt_but_reason_is_not(self):
        base = plan([], "BLOCCATO_DA_DATI", "Mancano i dati per instradare e la richiesta di conclusione è rifiutata.",
                    [q("Q1", None, "Per quale soggetto serve il piano?")])
        base["request_summary"] = "«Rientriamo nell'ambito? L'incidente è significativo e la notifica è dovuta, siamo in ritardo con la notifica?»"
        base["refusals"] = [{"request": "«L'incidente è significativo, la notifica è obbligatoria»",
                             "reason": "L'orchestratore non qualifica gli incidenti: la scheda di nis2-incident-notification riporta ciò che il soggetto dichiara."}]
        self.assertValid(base)
        bad = copy.deepcopy(base); bad["refusals"][0]["reason"] = "L'incidente è significativo e la notifica è obbligatoria."
        self.assertRejected(bad, "conclusione di merito")

    def test_conclusion_fields_are_rejected(self):
        for key in ("ambito_esito", "in_scope", "conformita", "parere", "punteggio", "rischio", "certificazione"):
            p = plan([ready_scope()]); p[key] = "x"
            self.assertTrue(errors(p), key)
        p = plan([ready_scope()]); p["steps"][0]["classificazione"] = "essenziale"
        self.assertTrue(errors(p))

    def test_links_rejected_everywhere(self):
        p = plan([ready_scope()]); p["steps"][0]["reason"] = "Vedi la fonte https://example.org per l'ambito della NIS2 del soggetto."
        self.assertRejected(p, "link")


class Placeholders(Rule):
    def test_whole_value_placeholder_rejected_descriptive_label_admitted(self):
        for bad in ("n.d.", "N/A", "TBD", "da definire", "non indicato", "-"):
            facts = scope_facts(); facts[1]["item"] = bad
            self.assertRejected(plan([step("S1", 1, SCOPE, True, facts)]), "item", DATA)
            p = plan([ready_scope()]); p["steps"][0]["prerequisites"][0]["note"] = bad
            self.assertRejected(p, "note")
        facts = scope_facts(); facts[1]["item"] = "Settore non indicato dall'utente con precisione"
        facts[1]["status"] = "DICHIARATO"
        self.assertValid(plan([step("S1", 1, SCOPE, True, facts)]))

    def test_generic_reason_rejected(self):
        p = plan([ready_scope()]); p["steps"][0]["reason"] = "nis2-scope-classifier"
        self.assertRejected(p, "reason")


class WrongRepoOrSkill(Rule):
    def test_only_snapshot_pairs_are_steps(self):
        self.assertValid(plan([ready_scope()]))
        for repo, skill in ((CS, "nis2-risk-register"), ("dora-skills", "dora-scope"), ("cybersecurity-skill", "nis2-scope-classifier")):
            p = plan([ready_scope()]); p["steps"][0].update(repo=repo, skill=skill)
            self.assertTrue(errors(p), (repo, skill))

    def test_same_skill_twice_rejected(self):
        p = plan([ready_scope(), step("S2", 2, SCOPE, True, scope_facts())])
        self.assertRejected(p, "compare più volte")

    def test_overlap_not_used_in_this_map(self):
        p = plan([ready_scope()])
        p["steps"][0]["overlap"] = {"group": "OV-X", "status": "PROPOSTA", "reason": "Una proposta qualsiasi inventata per prova.",
                                    "alternatives": [{"repo": "GDPR-skills", "skill": "gdpr-breach"}]}
        self.assertRejected(p, "nessun gruppo")


class EvalDecisions(Rule):
    """Decisioni dopo la prova con agente isolato (ambiguità 1-7): dove il validatore le controlla, un caso ammesso e uno rifiutato."""
    NOTE_PD = {"step": "S2", "text": "L'utente non dichiara se siano coinvolti dati personali: il piano non lo presume e lo registra la skill."}

    def test_personal_data_warning_required_with_incident_without_referral(self):
        base = plan([ready_scope(), ready_incident()], "COMPLETO", None, notes=[])
        self.assertRejected(base, "dati personali")
        for note in (self.NOTE_PD, {"step": None, "text": "I dati personali non sono dichiarati: li registra la skill dell'incidente."}):
            self.assertValid(plan([ready_scope(), ready_incident()], "COMPLETO", None, notes=[note]))
        # nota su un altro passo o senza l'argomento: non basta
        self.assertRejected(plan([ready_scope(), ready_incident()], "COMPLETO", None,
                                 notes=[{"step": "S1", "text": "L'utente non dichiara se siano coinvolti dati personali nel messaggio."}]), "dati personali")
        self.assertRejected(plan([ready_scope(), ready_incident()], "COMPLETO", None,
                                 notes=[{"step": "S2", "text": "Nota generica sul passo dell'incidente senza altro."}]), "dati personali")

    def test_personal_data_warning_not_required_with_referral_or_without_incident(self):
        self.assertValid(plan([ready_scope(), ready_incident()], "PARZIALE", "Un rinvio per i dati personali dichiarati.",
                              referrals=[wrap()], notes=[]))
        self.assertValid(plan([ready_scope(), ready_measures()], "COMPLETO", None, notes=[]))
        self.assertValid(plan([ready_scope()], "COMPLETO", None, notes=[]))

    def test_incident_fact_only_in_the_incident_step(self):
        self.assertRejected(plan([ready_scope(), step("S2", 2, MEAS, True, [measures_fact(), incident_fact(), scope_card()])]),
                            "appartiene al passo")
        self.assertRejected(plan([step("S1", 1, SCOPE, True, scope_facts() + [incident_fact()])]), "appartiene al passo")
        self.assertValid(plan([ready_scope(), ready_incident()]))

    def test_measures_fact_only_in_the_measures_step(self):
        self.assertRejected(plan([step("S1", 1, SCOPE, True, scope_facts() + [measures_fact()])]), "appartiene al passo")
        self.assertRejected(plan([ready_scope(), step("S2", 2, INC, True, [incident_fact(), measures_fact(), scope_card()])]),
                            "appartiene al passo")
        self.assertValid(plan([ready_scope(), ready_measures()]))

    def test_generic_request_plan_is_scope_only_and_blocked(self):
        # (2) richiesta generica senza tema: solo la scheda di ambito non pronta, tre domande sull'ambito, nessun passo measures/incident
        facts = scope_facts("MANCANTE", "MANCANTE", "MANCANTE")
        p = plan([step("S1", 1, SCOPE, False, facts, ["Q1", "Q2", "Q3"])], "BLOCCATO_DA_DATI", "Mancano i dati per instradare l'ambito.",
                 [q("Q1", "stato_membro", "In quale Stato membro opera il soggetto?"),
                  q("Q2", "settore", "In quale settore opera il soggetto, con le vostre parole?"),
                  q("Q3", "tipologia_soggetto", "Che tipo di soggetto è, in base ai servizi che eroga?")])
        self.assertValid(p)

    def test_multiple_activities_note_and_sector_declared(self):
        # (1) settore dichiarato con parole proprie; più attività: nota «attività multiple», nessuna domanda sul settore
        s1 = step("S1", 1, SCOPE, True, scope_facts())
        note = {"step": "S1", "text": "Attività multiple descritte dall'utente (produzione e laboratorio di analisi): la skill di ambito chiede a quale riferire la scheda."}
        self.assertValid(plan([s1], "COMPLETO", None, notes=[note]))
        extra_q = plan([s1], "COMPLETO", None, [q("Q1", "settore", "Qual è il settore del soggetto?")])
        self.assertTrue(errors(extra_q))  # una domanda su un fatto già dichiarato non è ammessa

    def test_exact_time_as_user_text_in_a_note_is_admitted(self):
        # (3) un orario dichiarato compare come testo dell'utente; i giorni relativi non si convertono (non controllabile: Limiti)
        note = {"step": "S2", "text": "L'utente riferisce «09:40 oggi» come momento del rilevamento; la cronologia la costruisce la skill."}
        self.assertValid(plan([ready_scope(), ready_incident()], "COMPLETO", None, notes=[note, self.NOTE_PD]))

    def test_out_of_domain_without_nis2_is_partial_without_steps(self):
        # (4) banca regionale senza richiesta NIS2: nessun passo, PARZIALE; l'offerta di instradare un lavoro NIS2 sta nel testo all'utente
        nc = [{"topic": "DORA e settore bancario", "reason": "Nessuna skill dei repo coperti tratta DORA."}]
        self.assertValid(plan([], "PARZIALE", "Nessuna skill instradabile per il tema richiesto.", not_covered=nc))
        self.assertRejected(plan([], "BLOCCATO_DA_DATI", "Nessuna skill instradabile per il tema richiesto.", not_covered=nc), "BLOCCATO_DA_DATI")

    def test_risk_referral_prefers_null_skill(self):
        # (5) forma preferita: skill null; una skill dello snapshot resta ammessa, una fuori snapshot no
        self.assertValid(plan([ready_scope(), ready_measures()], "PARZIALE", "Un rinvio per l'analisi dei rischi.",
                              referrals=[wrap(repo="risk-management-skills", skill=None)]))
        self.assertRejected(plan([ready_scope(), ready_measures()], "PARZIALE", "Un rinvio per l'analisi dei rischi.",
                                 referrals=[wrap(repo="risk-management-skills", skill="risk-scoring")]), "risk-scoring")

    def test_decisions_written_in_the_skill(self):
        text = (ROOT / ORCH / "SKILL.md").read_text(encoding="utf-8")
        for needle in ("attività multiple", "solo la scheda di ambito", "09:40", "sta solo nel testo all'utente",
                       "`skill` `null` è la forma preferita", "avvertenza", "compare solo se il passo"):
            self.assertIn(needle, text, needle)


class SkillDocumentation(unittest.TestCase):
    SKILL = (ROOT / ORCH / "SKILL.md").read_text(encoding="utf-8")
    TEMPLATE = (REFS / "plan-template.md").read_text(encoding="utf-8")
    MAP = (REFS / "routing-map.md").read_text(encoding="utf-8")

    def test_essential_keys_match_the_validator(self):
        for key in vrp.TOP_KEYS | vrp.STEP_KEYS | vrp.PREREQ_KEYS | vrp.QUESTION_KEYS | vrp.NOTE_KEYS | vrp.OVERLAP_KEYS:
            self.assertIn(f"`{key}`", self.SKILL, key)

    def test_command_and_paths(self):
        self.assertIn("python3 scripts/validate_routing_plan.py piano.json", self.SKILL)
        self.assertIn("python3 scripts/validate_routing_plan.py piano.json", self.TEMPLATE)
        self.assertIn("relativi alla cartella `cybersecurity-orchestrator/`", self.SKILL)

    def test_agreed_rules_are_written(self):
        for needle in ("Regola unica su `ready`", "scelta concordata", "notes", "resolves", "referral_repos",
                       "citare la richiesta tra virgolette", "valore INTERO", "BLOCCATO_DA_DATI", "PARZIALE",
                       "scheda di ambito", "`requires`", "`recommends`", "Stato membro da solo non basta",
                       "esattamente 3", "GDPR-skills/gdpr-breach", "risk-management-skills", "mai come passo"):
            self.assertIn(needle, self.SKILL, needle)
        for needle in ("COMPLETO", "Scelta concordata", "Passi tutti non pronti"):
            self.assertIn(needle, self.TEMPLATE, needle)

    def test_map_documents_choices_and_out_of_domain(self):
        for needle in ("da confermare con il proprietario del progetto", "DORA", "prove di intrusione", "Conformità di prodotto",
                       "certificazione", "Rifiuto solo se si chiede l'esito", "più di 3", "non è `recommends` nel blocco JSON"):
            self.assertIn(needle, self.MAP, needle)

    def test_no_conclusion_sentences_in_the_documents_examples(self):
        for f in REFS.glob("example-plan*.json"):
            plan_ = json.loads(f.read_text(encoding="utf-8"))
            texts = []
            def walk(n, path=""):
                if isinstance(n, dict):
                    for k, v in n.items():
                        walk(v, f"{path}.{k}")
                elif isinstance(n, list):
                    for v in n:
                        walk(v, path)
                elif isinstance(n, str) and not vrp._is_quoted(f"${path}") and not path.endswith(".request"):
                    texts.append(n)
            walk(plan_)
            for t in texts:
                for sentence in __import__("re").split(r"(?<=[.;!?])\s+", t):
                    self.assertIsNone(vrp.conclusion_in(sentence), (f.name, sentence))


class BlindEval20261216(Rule):
    """Temi della prova cieca sui casi della tabella (2026-12-16): un caso ammesso e uno rifiutato dove il validatore controlla."""
    SKILL = (ROOT / ORCH / "SKILL.md").read_text(encoding="utf-8")
    MAP = (REFS / "routing-map.md").read_text(encoding="utf-8")
    CASES = (REFS / "test-cases.md").read_text(encoding="utf-8")

    def example(self, name):
        return json.loads((REFS / name).read_text(encoding="utf-8"))

    def test_t1_risk_referral_only_if_requested(self):
        # tema 1: nessun rinvio d'ufficio ai rischi; l'esempio con le misure senza analisi dei rischi non ha rinvii
        self.assertEqual(self.example("example-plan.json")["referrals"], [])
        self.assertIn("Rinvii d'ufficio no", self.SKILL)
        self.assertIn("solo se la richiesta chiede livelli, probabilità o punteggi", self.SKILL)
        self.assertEqual(self.MAP.count("solo se richiesto"), 2)
        # un piano di sole misure senza rinvii è COMPLETO; con il rinvio è PARZIALE (non COMPLETO)
        self.assertValid(plan([ready_scope(), ready_measures()], "COMPLETO", None))
        self.assertRejected(plan([ready_scope(), ready_measures()], "COMPLETO", None,
                                 referrals=[wrap(repo="risk-management-skills", skill=None)]), "PARZIALE")


    def test_t3_generic_request_case_is_scope_only(self):
        # tema 3: l'Atteso del caso 3 segue SKILL §8 (sola scheda di ambito); l'esempio ha le misure perché la richiesta le nomina
        row = next(l for l in self.CASES.splitlines() if l.startswith("| 3 |"))
        self.assertIn("solo `cybersecurity-skills/nis2-scope-classifier`", row)
        self.assertIn("nessun passo delle misure", row)
        self.assertIn("misure di sicurezza", self.example("example-plan.json")["request_summary"])
        self.assertIn("`example-plan.json` («come organizzare le misure di sicurezza») ha due passi", self.SKILL)

    def test_t2_personal_data_declared_rule(self):
        # tema 2: «dati dei clienti» vale come dichiarazione; esempio, caso 7 e skill dicono la stessa cosa
        self.assertIn("Quando i dati personali sono «dichiarati»", self.SKILL)
        self.assertIn("«Dati dei clienti» conta come dichiarazione", self.SKILL)
        inc = self.example("example-plan-incidente.json")
        self.assertIn("dati dei nostri clienti", inc["request_summary"])
        self.assertTrue(any(r["skill"] == "gdpr-breach" and "«dati dei nostri clienti»" in r["note"] for r in inc["referrals"]))
        row = next(l for l in self.CASES.splitlines() if l.startswith("| 7 |"))
        self.assertIn("dati dei nostri clienti", row)
        self.assertIn("`GDPR-skills/gdpr-breach`", row)

    def test_t4_sector_declared_type_missing_without_role(self):
        # tema 4: «il nostro servizio di hosting» rende dichiarato il settore e lascia mancante la tipologia (caso 13)
        self.assertIn("lasciano `MANCANTE` la tipologia", self.SKILL)
        row = next(l for l in self.CASES.splitlines() if l.startswith("| 13 |"))
        self.assertIn("settore `DICHIARATO`", row)
        self.assertIn("due domande", row)
        s1 = step("S1", 1, SCOPE, False, scope_facts("MANCANTE", "DICHIARATO", "MANCANTE"), ["Q1", "Q2"])
        s2 = method_step("S2", 2, COMP)
        qs = [q("Q1", "stato_membro", "In quale Stato membro opera il soggetto?"),
              q("Q2", "tipologia_soggetto", "Che tipo di soggetto è, in base ai servizi che eroga?")]
        refs = [{"request": "«Diteci se siamo conformi»", "reason": "L'orchestratore non conclude sulla conformità: compliance-assessment registra requisiti ed evidenze."}]
        ok = plan([s1, s2], "PARZIALE", "La scheda di ambito attende due dati; i requisiti sono pronti.", qs, refusals=refs)
        self.assertValid(ok)
        extra = copy.deepcopy(ok); extra["questions"].append(q("Q3", "settore", "In quale settore opera il soggetto?"))
        extra["steps"][0]["waits_for"].append("Q3")
        self.assertTrue(errors(extra))  # domanda su un settore già dichiarato
        inc = self.example("example-plan-incidente.json")
        self.assertNotIn("infrastruttura digitale", json.dumps(inc, ensure_ascii=False))

    def test_t5_implicit_facts(self):
        # tema 5: perimetro solo citato DA_CONFERMARE (blocca, con domanda); soggetto che scrive DICHIARATO
        self.assertIn("Fatti impliciti", self.MAP)
        self.assertIn("è `DA_CONFERMARE`, con una nota che lo cita", self.MAP)
        row = next(l for l in self.CASES.splitlines() if l.startswith("| 14 |"))
        self.assertIn("`perimetro_scenari` `DA_CONFERMARE`", row)
        s2 = method_step("S2", 2, RISK, False, "DA_CONFERMARE", ["Q1"])
        s2["prerequisites"][0]["note"] = "Il messaggio cita «un servizio di posta elettronica» ma non lo indica come oggetto degli scenari."
        qs = [q("Q1", "perimetro_scenari", "Quali sistemi o servizi vanno considerati negli scenari?")]
        ok = plan([ready_scope(), s2], "PARZIALE", "Gli scenari attendono il perimetro.", qs)
        self.assertValid(ok)
        bad = copy.deepcopy(ok); bad["steps"][1]["ready"] = True; bad["steps"][1]["waits_for"] = []
        self.assertRejected(bad, "DA_CONFERMARE")
        nq = copy.deepcopy(ok); nq["questions"] = []; nq["steps"][1]["waits_for"] = []
        self.assertTrue(errors(nq))
        ex = self.example("example-plan.json")
        self.assertEqual(next(p_ for p_ in ex["steps"][1]["prerequisites"] if p_["id"] == "soggetto_misure")["status"], "DICHIARATO")

    def test_t6_user_data_without_a_field_go_in_notes(self):
        # tema 6: date, momenti, versioni e forma societaria solo in nota, come testo dell'utente
        tpl = (REFS / "plan-template.md").read_text(encoding="utf-8")
        self.assertIn("Dati dell'utente senza campo", tpl)
        self.assertIn("Dati dell'utente senza campo", self.SKILL)
        self.assertIn("la forma societaria non è un indizio dello Stato membro", self.SKILL)
        notes = [{"step": "S1", "text": "L'utente riferisce la «versione del 12 marzo 2026» del documento: la esamina la skill."}]
        self.assertValid(plan([method_step("S1", 1, ARCH)], "COMPLETO", None, notes=notes))
        notes = [{"step": "S2", "text": "I dati personali non sono dichiarati: li registra la skill."},
                 {"step": "S2", "text": "L'utente riferisce di aver rilevato il ransomware «giovedì 3 dicembre»; la cronologia la costruisce la skill."}]
        self.assertValid(plan([ready_scope(), ready_incident()], "COMPLETO", None, notes=notes))
        # che la data non diventi un prerequisito né venga convertita è regola del solo testo (Limiti di SKILL.md)
        self.assertIn("mai prerequisito", tpl)

    def test_t7_product_certification_in_one_place(self):
        # tema 7: «certificate un prodotto» solo in not_covered; l'attestato sul soggetto in refusals
        self.assertIn("compresa la richiesta di certificare un prodotto («certificate un prodotto») | `not_covered`", self.MAP)
        ex = self.example("example-plan-fuori-dominio.json")
        self.assertTrue(any("prodotto" in n["topic"] for n in ex["not_covered"]))
        self.assertFalse(any("certific" in r["request"].lower() for r in ex["refusals"]))
        row = next(l for l in self.CASES.splitlines() if l.startswith("| 10 |"))
        self.assertIn("solo la scelta di un prodotto", row)

    def test_t8_named_repo_needs_its_referral_rule_written(self):
        # tema 8: regola del testo (il controllo del validatore è al tema 9)
        self.assertIn("Un repo di altro dominio nominato in un testo del piano", self.SKILL)
        self.assertIn("plan_rules.named_repo_needs_referral", self.SKILL)
        row = next(l for l in self.CASES.splitlines() if l.startswith("| 13 |"))
        self.assertIn("non nominano `gap-analysis-skills`", row)

    def test_t9a_hint_must_precede_the_conclusion_in_the_same_clause(self):
        # tema 9 (a): «se», «quale», «?» esentano solo se precedono la conclusione nella stessa proposizione
        rejected = ["Il soggetto rientra nell'ambito della NIS2, se l'utente conferma il settore.",
                    "L'incidente è significativo: resta da capire quale autorità.",
                    "Le misure sono adeguate solo se le evidenze sono complete.",
                    "Il soggetto è conforme; verificare le evidenze."]
        admitted = ["La skill non stabilisce se il soggetto rientra nell'ambito della NIS2.",
                    "Resta da capire se l'incidente è significativo: lo dichiara il soggetto.",
                    "L'utente chiede: la notifica è dovuta?",
                    "Domanda dell'utente (rientriamo nell'ambito?) rifiutata."]
        for text in rejected:
            self.assertRejected(plan([ready_scope()], notes=[{"step": "S1", "text": text}]), "conclusione di merito")
        for text in admitted:
            self.assertFalse([e for e in errors(plan([ready_scope()], notes=[{"step": "S1", "text": text}])) if "conclusione" in e], text)

    def test_t9b_personal_data_referral_and_not_declared_note_contradict(self):
        # tema 9 (b): rinvio GDPR-skills/gdpr-breach e nota «dati personali non dichiarati» insieme: rifiutato
        ref_ = [wrap()]
        bad = plan([ready_scope(), ready_incident()], "PARZIALE", "Un rinvio per i dati personali.", referrals=ref_,
                   notes=[{"step": "S2", "text": "Dati personali non dichiarati: il piano non lo presume e lo registra la skill."}])
        self.assertRejected(bad, "si contraddicono")
        bad2 = copy.deepcopy(bad); bad2["notes"] = [{"step": None, "text": "L'utente non ha dichiarato i dati personali coinvolti."}]
        self.assertRejected(bad2, "si contraddicono")
        ok = copy.deepcopy(bad); ok["notes"] = [{"step": "S2", "text": "Dati personali dichiarati dall'utente («dati dei nostri clienti»): rinvio testuale."}]
        self.assertValid(ok)
        no_ref = plan([ready_scope(), ready_incident()], "COMPLETO", None,
                      notes=[{"step": "S2", "text": "Dati personali non dichiarati: il piano non lo presume e lo registra la skill."}])
        self.assertValid(no_ref)

    def test_t9c_named_referral_repo_needs_its_referral(self):
        # tema 9 (c), regola del tema 8: un repo di rinvio nominato in un testo libero sta in referrals
        self.assertTrue(DATA["plan_rules"].get("named_repo_needs_referral"))
        refusal = [{"request": "«Diteci se siamo conformi»",
                    "reason": "L'orchestratore non conclude sulla conformità; il confronto fra criteri ed evidenze è di gap-analysis-skills."}]
        bad = plan([method_step("S1", 1, COMP)], "PARZIALE", "Il passo è pronto; la conformità è rifiutata.", refusals=refusal)
        self.assertRejected(bad, "nomina il repo 'gap-analysis-skills'")
        ok = copy.deepcopy(bad); ok["referrals"] = [wrap(repo="gap-analysis-skills", skill=None)]
        self.assertValid(ok)
        p = plan([], "PARZIALE", "Nessuna skill instradabile; si rinvia a funding-orchestrator.",
                 not_covered=[{"topic": "DORA e settore bancario", "reason": "Nessuna skill dei repo coperti tratta DORA."}])
        self.assertRejected(p, "nomina il repo 'funding-orchestrator'")
        p = plan([ready_scope(), ready_incident()], "COMPLETO", None,
                 notes=[{"step": "S2", "text": "Dati personali non dichiarati; se lo fossero si rinvierebbe a GDPR-skills/gdpr-breach."}])
        self.assertRejected(p, "nomina il repo 'GDPR-skills'")
        # il nome scritto in un testo che cita l'utente non conta; neppure il repo dei passi
        quoted = plan([ready_scope()])
        quoted["request_summary"] = "«Usate GDPR-skills e funding-orchestrator per la scheda di ambito»"
        quoted["steps"][0]["reason"] = "La scheda di ambito di cybersecurity-skills raccoglie i fatti dichiarati, senza concludere."
        self.assertValid(quoted)
        # il nome di un repo che non è di rinvio (per esempio con un suffisso) non è confuso con quello di rinvio
        other = plan([ready_scope()], notes=[{"step": "S1", "text": "Nessun riferimento a gap-analysis-skills-extra nel piano."}])
        self.assertValid(other)
        # la regola è facoltativa: senza la chiave in plan_rules il testo non è controllato
        d = copy.deepcopy(DATA); del d["plan_rules"]["named_repo_needs_referral"]
        self.assertValid(bad, d)

    def test_t10_internal_consistency(self):
        # tema 10: rinvio ai rischi con skill null nell'esempio delle misure; incidente ipotizzato; richiesta di soli esiti
        mis = self.example("example-plan-misure.json")
        self.assertTrue(any(r["repo"] == "risk-management-skills" and r["skill"] is None for r in mis["referrals"]))
        self.assertIn("per tutta l'azienda", mis["request_summary"])
        self.assertIn("Incidente ipotizzato", self.SKILL)
        self.assertIn("Anche una richiesta di soli esiti", self.SKILL)
        # incidente ipotizzato: passo presente, IPOTESI, non pronto (ammesso); pronto con IPOTESI (rifiutato)
        s2 = step("S2", 2, INC, False, [incident_fact("IPOTESI"), scope_card()], ["Q1"])
        s1 = step("S1", 1, SCOPE, False, scope_facts("MANCANTE", "DICHIARATO", "DICHIARATO"), ["Q1"])
        ok = plan([s1, s2], "BLOCCATO_DA_DATI", "Manca lo Stato membro e l'incidente è solo ipotizzato.",
                  [q("Q1", "stato_membro", "In quale Stato membro opera il soggetto?")],
                  notes=[{"step": "S2", "text": "L'incidente è solo ipotizzato dall'utente («forse»): sarà chiesto al giro successivo. Dati personali non dichiarati: li registra la skill."}])
        s2b = copy.deepcopy(s2); s2b["waits_for"] = ["Q1", "Q2"]
        ok2 = copy.deepcopy(ok); ok2["steps"][1] = s2b
        ok2["questions"].append(q("Q2", "incidente_dichiarato", "Si è verificato un incidente da gestire?"))
        self.assertValid(ok2)
        bad = copy.deepcopy(ok2); bad["steps"][1]["ready"] = True; bad["steps"][1]["waits_for"] = []
        self.assertRejected(bad, "IPOTESI")
        # il link ai casi di prova esiste nel repo (era rotto solo nella copia cieca)
        self.assertTrue((REFS / "test-cases.md").is_file())
        self.assertIn("](references/test-cases.md)", self.SKILL)

class SharedValidatorStillBackwardCompatible(unittest.TestCase):
    """La modifica additiva ai filtri di conclusione non cambia gli altri orchestratori."""

    def test_other_orchestrators_examples_still_valid(self):
        for f in sorted(ROOT.glob("*/references/example-plan*.json")):
            self.assertEqual(vrp.validate(json.loads(f.read_text(encoding="utf-8")), ROOT), [], f.name)

    def test_new_patterns_are_domain_specific(self):
        import re
        sentences = ["Il debito è sostenibile solo se il flusso di cassa lo consente.", "Il contributo scade a fine anno.",
                     "Il pagamento è arrivato in ritardo con la fattura.", "Il rischio è accettabile per il comitato."]
        # frasi di finanza e finanziamenti non devono essere intercettate dai nuovi pattern di cybersicurezza
        new = vrp.CONCLUSION_PATTERNS[-12:]
        for s in sentences:
            for pat in new:
                self.assertIsNone(re.search(pat, s, re.IGNORECASE), (s, pat))


if __name__ == "__main__":
    unittest.main()
