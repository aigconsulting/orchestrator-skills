import copy, importlib.util, json, pathlib, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vrp", ROOT / "scripts" / "validate_routing_plan.py")
vrp = importlib.util.module_from_spec(spec); spec.loader.exec_module(vrp)
ORCH = "finance-orchestrator"
REFS = ROOT / ORCH / "references"
EXAMPLES = sorted(REFS.glob("example-plan*.json"))
DATA = vrp.load_map(ORCH, ROOT)

IS, FA, RM, VC = "investment-simulation-skills", "financial-analysis-skills", "risk-management-skills", "venture-capital-skills"
BF, EU = "business-funding-skills", "eu-funding-skills"


def base():
    return json.loads((REFS / "example-plan.json").read_text(encoding="utf-8"))


def fact(item="Descrizione del progetto e dell'orizzonte", status="DICHIARATO", note=None):
    return {"item": item, "repo": None, "skill": None, "status": status, "note": note}


def known(repo, skill, status="DICHIARATO", note="Esito riferito dall'utente nel messaggio"):
    return {"item": f"Esito già noto di {skill}", "repo": repo, "skill": skill, "status": status, "note": note}


def step(sid, order, repo, skill, ready=True, prereqs=None, waits=None, overlap=None,
         reason="Motivo concreto legato alla richiesta dell'utente."):
    s = {"id": sid, "order": order, "repo": repo, "skill": skill, "reason": reason, "ready": ready,
         "prerequisites": [fact()] if prereqs is None else prereqs, "waits_for": waits or []}
    if overlap is not None:
        s["overlap"] = overlap
    return s


def ov(group, repo, skill, reason="Proposta della matrice in bozza, da confermare dall'utente."):
    return {"group": group, "status": "PROPOSTA", "reason": reason, "alternatives": [{"repo": repo, "skill": skill}]}


STMT = (FA, "financial-statement-analyzer")
PLAN = (FA, "financial-business-plan-designer")
PERF = (FA, "financial-performance-reviewer")
DEBT = (FA, "financial-debt-sustainability")


def simple(steps, outcome="COMPLETO", reason=None, questions=None, **extra):
    plan = {"schema_version": 1, "orchestrator": ORCH, "request_summary": "Richiesta di prova su un singolo tema",
            "outcome": outcome, "outcome_reason": reason, "steps": steps, "questions": questions or [],
            "not_covered": [], "referrals": [], "refusals": []}
    plan.update(extra)
    return plan


def errors(plan, data=DATA):
    return vrp.validate(copy.deepcopy(plan), data=data)


Q1 = [{"id": "Q1", "text": "Qual è il dato essenziale che manca per instradare?"}]


class Rule(unittest.TestCase):
    def assertRejected(self, plan, fragment, data=DATA):
        errs = errors(plan, data)
        self.assertTrue(any(fragment in e for e in errs), f"atteso '{fragment}' in {errs}")

    def assertValid(self, plan, data=DATA):
        self.assertEqual(errors(plan, data), [])


class ExamplesAndMap(Rule):
    def test_examples_are_valid(self):
        self.assertGreaterEqual(len(EXAMPLES), 2)
        for f in EXAMPLES:
            self.assertEqual(vrp.validate(json.loads(f.read_text(encoding="utf-8")), ROOT), [], f.name)

    def test_cli_pass_and_fail(self):
        cmd = [sys.executable, "-I", str(ROOT / "scripts" / "validate_routing_plan.py")]
        ok = subprocess.run(cmd + [str(f) for f in EXAMPLES], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(ok.returncode, 0, ok.stdout)
        self.assertIn("PASS", ok.stdout)
        with tempfile.TemporaryDirectory() as d:
            bad = base(); bad["steps"][0]["skill"] = "financial-inesistente"
            f = pathlib.Path(d) / "p.json"; f.write_text(json.dumps(bad))
            r = subprocess.run(cmd + [str(f)], cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(r.returncode, 1); self.assertIn("FAIL", r.stdout)
            self.assertEqual(subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True).returncode, 2)
            f.write_text("{non json")
            self.assertEqual(subprocess.run(cmd + [str(f)], cwd=ROOT, capture_output=True, text=True).returncode, 2)

    def test_map_is_consistent(self):
        self.assertEqual(vrp.check_map(DATA, ORCH), [])
        self.assertEqual(len(vrp.refs_of(DATA, "steps")), 22)
        self.assertEqual(sorted(DATA["skills"]), sorted(vrp.refs_of(DATA, "steps")))

    def test_map_declares_matrix_as_draft(self):
        self.assertEqual(DATA["overlap_matrix"]["status"], "bozza_non_approvata")
        self.assertTrue(all(g["status"] == "PROPOSTA" for g in DATA["overlaps"]))
        text = (REFS / "routing-map.md").read_text(encoding="utf-8").lower()
        self.assertIn("bozza non approvata", text)

    def test_map_rejections(self):
        def broken(fn):
            d = copy.deepcopy(DATA); fn(d); return vrp.check_map(d, ORCH)
        cases = [
            (lambda d: d["repos"][IS].__setitem__("commit", "abc123"), "SHA completo"),
            (lambda d: d["repos"][IS].__setitem__("role", "altro"), "role"),
            (lambda d: d["repos"][IS]["skills"].append("investment-nuova"), "non mappata"),
            (lambda d: d["skills"].__setitem__(f"{IS}/fantasma", {"requires": [], "recommends": []}), "assente dai repo"),
            (lambda d: d["skills"][f"{RM}/risk-identification"]["requires"].append(f"{RM}/inesistente"), "non mappata"),
            (lambda d: d["skills"][f"{RM}/risk-context-designer"]["requires"].append(f"{RM}/risk-assessment"), "ciclo"),
            (lambda d: d["overlap_matrix"].__setitem__("status", "approvata"), "bozza_non_approvata"),
            (lambda d: d["overlaps"][0].__setitem__("status", "DECISIONE_APPROVATA"), "PROPOSTA"),
            (lambda d: d["overlaps"][0].__setitem__("relation", "Distinta"), "relation"),
            (lambda d: d["overlaps"][0].__setitem__("proposed", f"{BF}/business-venture-capital"), "proposed"),
            (lambda d: d["overlaps"][1]["candidates"][0]["refs"].append(f"{VC}/vc-investor-scout"), "già in un altro gruppo"),
            (lambda d: d["overlaps"][0]["candidates"][1]["refs"].append(f"{BF}/inesistente"), "non presente nello snapshot"),
            (lambda d: d["repos"].pop(BF), "non presente nello snapshot"),
        ]
        for fn, frag in cases:
            self.assertTrue(any(frag in e for e in broken(fn)), frag)

    def test_orchestrator_field(self):
        for bad in (None, "", "finance", "../finance-orchestrator", "ghost-orchestrator", 5):
            p = base(); p["orchestrator"] = bad
            errs = vrp.validate(p, ROOT)
            self.assertTrue(any(e.startswith("orchestrator") for e in errs), (bad, errs))
        p = base(); p["orchestrator"] = "other-orchestrator"
        self.assertTrue(any("diverso" in e for e in vrp.validate(p, data=DATA)))

    def test_table_in_map_lists_every_skill(self):
        text = (REFS / "routing-map.md").read_text(encoding="utf-8")
        for k in vrp.refs_of(DATA, "steps"):
            self.assertIn(f"`{k}`", text)


class SnapshotRules(Rule):
    def test_accepted(self):
        self.assertValid(simple([step("S1", 1, *STMT)]))

    def test_rejected_unknown_skill_or_repo(self):
        self.assertRejected(simple([step("S1", 1, FA, "financial-inesistente")]), "non è nello snapshot")
        self.assertRejected(simple([step("S1", 1, "GDPR-skills", "gdpr-dpia")]), "non è nello snapshot")

    def test_rejected_skill_in_wrong_repo(self):
        self.assertRejected(simple([step("S1", 1, VC, "financial-statement-analyzer")]), "non è nello snapshot")

    def test_rejected_referral_skill_as_step(self):
        self.assertRejected(simple([step("S1", 1, BF, "business-funding-financial-comparator")]), "rinvio testuale")

    def test_rejected_orchestrator_as_step(self):
        self.assertRejected(simple([step("S1", 1, "orchestrator-skills", ORCH)]), "non è nello snapshot")

    def test_rejected_missing_or_non_string_repo(self):
        s = step("S1", 1, *STMT); del s["repo"]
        self.assertRejected(simple([s]), "due stringhe")

    def test_rejected_duplicate_step(self):
        self.assertRejected(simple([step("S1", 1, *STMT), step("S2", 2, *STMT)]), "più volte")

    def test_accepted_same_skill_name_other_repo_is_distinct_key(self):
        # la chiave è repo/skill: lo stesso nome in un altro repo non è lo stesso passo (qui non esiste: rifiutato)
        self.assertRejected(simple([step("S1", 1, IS, "financial-statement-analyzer")]), "non è nello snapshot")


class Ordering(Rule):
    def test_accepted_recommended_before(self):
        self.assertValid(simple([step("S1", 1, *STMT), step("S2", 2, *PLAN, overlap=ov("OV-C4-plan", BF, "business-application-drafter")), step("S3", 3, *PERF)]))

    def test_rejected_recommended_after(self):
        self.assertRejected(simple([step("S1", 1, *PLAN, overlap=ov("OV-C4-plan", BF, "business-application-drafter")), step("S2", 2, *STMT)]), "ordine errato")

    def test_rejected_cross_repo_recommended_after(self):
        self.assertRejected(simple([step("S1", 1, VC, "vc-pitch-designer"), step("S2", 2, *PLAN)]), "ordine errato")

    def test_accepted_risk_chain(self):
        steps = [step(f"S{i}", i, RM, n) for i, n in enumerate(
            ("risk-context-designer", "risk-identification", "risk-assessment", "risk-treatment-planner"), 1)]
        steps[0]["overlap"] = ov("OV-C5-risk", EU, "eu-funding-risk-manager")
        self.assertValid(simple(steps))

    def test_rejected_required_after(self):
        steps = [step("S1", 1, RM, "risk-assessment"), step("S2", 2, RM, "risk-identification"),
                 step("S3", 3, RM, "risk-context-designer")]
        self.assertRejected(simple(steps), "ordine errato")

    def test_rejected_missing_required_not_declared(self):
        s = step("S1", 1, RM, "risk-treatment-planner", overlap=ov("OV-C5-risk", EU, "eu-funding-risk-manager"))
        self.assertRejected(simple([s]), "né nel piano né dichiarato")

    def test_accepted_required_declared_by_user(self):
        s = step("S1", 1, RM, "risk-treatment-planner", prereqs=[known(RM, "risk-assessment")],
                 overlap=ov("OV-C5-risk", EU, "eu-funding-risk-manager"))
        self.assertValid(simple([s]))

    def test_rejected_declared_without_source_note(self):
        s = step("S1", 1, RM, "risk-treatment-planner", prereqs=[known(RM, "risk-assessment", note=None)],
                 overlap=ov("OV-C5-risk", EU, "eu-funding-risk-manager"))
        self.assertRejected(simple([s]), "nota sulla fonte")

    def test_rejected_order_numbers(self):
        self.assertRejected(simple([step("S1", 2, *STMT)]), "steps.order")


class PrerequisiteRules(Rule):
    def test_rejected_placeholder_reason(self):
        for bad in ("n.d.", "non indicato", "TBD", "", "financial-statement-analyzer", f"{FA}/financial-statement-analyzer"):
            self.assertRejected(simple([step("S1", 1, *STMT, reason=bad)]), "reason")

    def test_rejected_status_outside_vocabulary(self):
        for bad in ("NON" + "_VERIFICATO", "DICHIARAT" + "A", "ok"):
            self.assertRejected(simple([step("S1", 1, *STMT, prereqs=[fact(status=bad)])]), "fuori dal vocabolario")

    def test_accepted_non_blocking_statuses_for_facts(self):
        for st in sorted(vrp.STATUSES - vrp.BLOCKING):
            self.assertValid(simple([step("S1", 1, *STMT, prereqs=[fact(status=st)])]))

    def test_rejected_verified_skill_outcome(self):
        s = step("S1", 1, RM, "risk-treatment-planner", prereqs=[known(RM, "risk-assessment", status="VERIFICATO")],
                 overlap=ov("OV-C5-risk", EU, "eu-funding-risk-manager"))
        self.assertRejected(simple([s]), "VERIFICATO non ammesso")

    def test_rejected_repo_without_skill_in_prerequisite(self):
        p = fact(); p["repo"] = RM
        self.assertRejected(simple([step("S1", 1, *STMT, prereqs=[p])]), "insieme")

    def test_rejected_prerequisite_skill_outside_snapshot(self):
        p = known(RM, "risk-fantasma")
        self.assertRejected(simple([step("S1", 1, *STMT, prereqs=[p])]), "non è nello snapshot")

    def test_rejected_placeholder_note_instead_of_null(self):
        self.assertRejected(simple([step("S1", 1, *STMT, prereqs=[fact(note="n.d.")])]), "usare null")

    def test_condition(self):
        s = step("S1", 1, *STMT); s["condition"] = "TBD"
        self.assertRejected(simple([s]), "condition")
        s["condition"] = "Solo se l'utente conferma di avere i bilanci"
        self.assertValid(simple([s]))


class ReadyRules(Rule):
    def blocked(self, status, ready, waits):
        return simple([step("S1", 1, *STMT, ready=ready, prereqs=[fact("Dato essenziale richiesto", status)], waits=waits)],
                      outcome="BLOCCATO_DA_DATI", reason="Manca il dato essenziale per instradare.", questions=Q1)

    def test_accepted_not_ready_with_question_for_every_blocking_status(self):
        for st in sorted(vrp.BLOCKING):
            self.assertValid(self.blocked(st, False, ["Q1"]))

    def test_rejected_ready_with_every_blocking_status(self):
        self.assertEqual(vrp.BLOCKING, {"MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI", "IPOTESI"})
        for st in sorted(vrp.BLOCKING):
            self.assertRejected(self.blocked(st, True, []), "ready=true con prerequisito")

    def test_rejected_not_ready_without_question(self):
        self.assertRejected(self.blocked("MANCANTE", False, []), "senza domanda")

    def test_rejected_waits_for_unknown_question(self):
        self.assertRejected(self.blocked("MANCANTE", False, ["Q9"]), "inesistente")

    def test_rejected_not_ready_without_blocking_reason(self):
        plan = simple([step("S1", 1, *STMT, ready=False, waits=["Q1"])], outcome="BLOCCATO_DA_DATI",
                      reason="Serve una conferma dell'utente.", questions=Q1)
        self.assertRejected(plan, "senza prerequisito bloccante")

    def test_rejected_ready_depending_on_not_ready_step(self):
        steps = [step("S1", 1, RM, "risk-context-designer"),
                 step("S2", 2, RM, "risk-identification", ready=False, prereqs=[fact("Documenti sui processi", "MANCANTE")], waits=["Q1"]),
                 step("S3", 3, RM, "risk-assessment", ready=True)]
        plan = simple(steps, outcome="PARZIALE", reason="Mancano i documenti sui processi.", questions=Q1)
        self.assertRejected(plan, "non è pronto")

    def test_accepted_not_ready_because_previous_step_not_ready(self):
        steps = [step("S1", 1, RM, "risk-context-designer"),
                 step("S2", 2, RM, "risk-identification", ready=False, prereqs=[fact("Documenti sui processi", "MANCANTE")], waits=["Q1"]),
                 step("S3", 3, RM, "risk-assessment", ready=False, prereqs=[], waits=["Q1"])]
        steps[0]["overlap"] = ov("OV-C5-risk", EU, "eu-funding-risk-manager")
        self.assertValid(simple(steps, outcome="PARZIALE", reason="Mancano i documenti sui processi.", questions=Q1))

    def test_rejected_ready_true_with_waits_for(self):
        self.assertRejected(simple([step("S1", 1, *STMT, waits=["Q1"])], questions=Q1), "non può attendere")


class Questions(Rule):
    def plan(self, n):
        qs = [{"id": f"Q{i}", "text": f"Domanda numero {i} sul progetto in esame?"} for i in range(1, n + 1)]
        return simple([step("S1", 1, *STMT, ready=False, prereqs=[fact("Dato essenziale richiesto", "MANCANTE")],
                            waits=[q["id"] for q in qs])],
                      outcome="BLOCCATO_DA_DATI", reason="Mancano dati essenziali sul progetto.", questions=qs)

    def test_accepted_three(self):
        self.assertValid(self.plan(3))

    def test_rejected_four(self):
        self.assertRejected(self.plan(4), "massimo 3")

    def test_rejected_placeholder_question(self):
        p = self.plan(1); p["questions"][0]["text"] = "TBD"
        self.assertRejected(p, "domanda assente")

    def test_rejected_two_questions_in_one(self):
        p = self.plan(1); p["questions"][0]["text"] = "Chi è il fornitore? E chi usa il sistema?"
        self.assertRejected(p, "una sola domanda")

    def test_rejected_orphan_question(self):
        p = self.plan(1); p["questions"].append({"id": "Q2", "text": "Altra domanda non attesa da nessuno?"})
        self.assertRejected(p, "non è attesa")

    def test_rejected_duplicate_question_id(self):
        p = self.plan(2); p["questions"][1]["id"] = "Q1"
        self.assertRejected(p, "duplicato")


class OverlapRules(Rule):
    CASH_A = (FA, "financial-cash-management")
    CASH_B = (IS, "cash-flow-simulator")
    FIN = (IS, "financing-scenario-comparator")

    def fin(self, **kw):
        o = ov("OV-C4-financing", BF, "business-funding-financial-comparator")
        o.update(kw)
        return simple([step("S1", 1, *self.FIN, overlap=o)], referrals=[])

    def test_accepted_one_candidate_with_alternative_text_only(self):
        self.assertValid(self.fin())

    def test_rejected_missing_overlap_on_first_step_of_group(self):
        self.assertRejected(simple([step("S1", 1, *self.FIN)]), "serve overlap")

    def test_rejected_status_not_proposta(self):
        for st in ("DECISIONE_APPROVATA", "VERIFICATO", "DICHIARATO"):
            self.assertRejected(self.fin(status=st), "sempre 'PROPOSTA'")

    def test_rejected_placeholder_reason(self):
        self.assertRejected(self.fin(reason="TBD"), "overlap.reason")

    def test_rejected_alternatives_missing_or_empty(self):
        self.assertRejected(self.fin(alternatives=[]), "alternatives")
        o = self.fin(); del o["steps"][0]["overlap"]["alternatives"]
        self.assertRejected(o, "alternatives")

    def test_rejected_alternative_not_in_group(self):
        self.assertRejected(self.fin(alternatives=[{"repo": BF, "skill": "business-grants"}]), "non è un candidato alternativo")

    def test_rejected_alternative_not_covering_other_candidate(self):
        # unico altro candidato non coperto: l'alternativa indicata appartiene allo stesso candidato del passo
        self.assertRejected(self.fin(alternatives=[{"repo": IS, "skill": "financing-scenario-comparator"}]), "non è un candidato alternativo")

    def test_rejected_wrong_group(self):
        self.assertRejected(self.fin(group="OV-C4-plan"), "overlap.group")

    def test_rejected_extra_overlap_keys(self):
        self.assertRejected(self.fin(extra=1), "campi non previsti")

    def test_rejected_overlap_on_skill_without_group(self):
        s = step("S1", 1, *STMT, overlap=ov("OV-C4-plan", BF, "business-application-drafter"))
        self.assertRejected(simple([s]), "nessun gruppo")

    def test_rejected_both_candidates_as_steps(self):
        a = step("S1", 1, *self.CASH_A, overlap=ov("OV-C4-cash", *self.CASH_B))
        b = step("S2", 2, *self.CASH_B, overlap=ov("OV-C4-cash", *self.CASH_A))
        self.assertRejected(simple([a, b]), "entrambi come passi")

    def test_rejected_alternative_that_is_also_a_step(self):
        a = step("S1", 1, *self.CASH_A, overlap=ov("OV-C4-cash", *self.CASH_B))
        b = step("S2", 2, *self.CASH_B)
        self.assertRejected(simple([a, b]), "duplicat")

    def test_accepted_proposal_between_two_own_skills(self):
        self.assertValid(simple([step("S1", 1, *self.CASH_A, overlap=ov("OV-C4-cash", *self.CASH_B))]))
        self.assertValid(simple([step("S1", 1, *self.CASH_B, overlap=ov("OV-C4-cash", *self.CASH_A))]))

    def test_candidate_with_many_skills_needs_overlap_only_on_first_step(self):
        steps = [step("S1", 1, IS, "investment-return-analyzer", overlap=ov("OV-C4-costbenefit", EU, "eu-funding-cost-benefit-analysis")),
                 step("S2", 2, IS, "sensitivity-analyzer")]
        self.assertValid(simple(steps))
        steps[0].pop("overlap")
        self.assertRejected(simple(steps), "serve overlap")

    def test_same_referral_alternative_in_two_groups_is_allowed(self):
        steps = [step("S1", 1, VC, "vc-investor-scout", overlap=ov("OV-C3-scout", BF, "business-venture-capital")),
                 step("S2", 2, VC, "vc-cap-table-simulator", overlap=ov("OV-C3-captable", BF, "business-venture-capital"))]
        self.assertValid(simple(steps))

    def test_referral_for_normative_side_with_step_is_allowed(self):
        p = self.fin()
        p["referrals"] = [{"repo": BF, "skill": "business-funding-financial-comparator",
                           "note": "Lato normativo e di ammissibilità del confronto, di competenza del funding-orchestrator."}]
        p["outcome"], p["outcome_reason"] = "PARZIALE", "L'ammissibilità all'agevolazione è fuori da questo piano."
        self.assertValid(p)


class NoConclusions(Rule):
    KEYS = ("conformita", "certificazione", "parere_legale", "risk_class", "classificazione_rischio", "compliance_status",
            "livello_rischio", "legal_opinion", "risk_level", "van", "npv", "tir", "irr", "roi", "dscr", "rendimento",
            "rating", "ammissibilita", "bancabilita", "punteggio", "ranking", "raccomandazione", "decisione")

    def test_rejected_conclusion_fields(self):
        for key in self.KEYS:
            p = base(); p[key] = "x"
            self.assertRejected(p, "campo di conclusione")
            p = base(); p["steps"][0][key] = "x"
            self.assertRejected(p, "campo di conclusione")

    def test_rejected_conclusion_sentences(self):
        for text in ("Il progetto è conveniente e va finanziato.", "Il debito è sostenibile per l'impresa.",
                     "L'investimento è redditizio rispetto all'alternativa.", "Il progetto è bancabile.",
                     "Il VAN è positivo e il TIR superiore al tasso.", "La liquidità è sufficiente per l'anno.",
                     "La società è finanziabile con un contributo.", "Garantiamo il rendimento dell'operazione.",
                     "Il rischio è alto e va ridotto.", "Il sistema è ad alto rischio.", "Il progetto è conforme.",
                     "Certifico la sostenibilità del debito.", "La valutazione pre-money è congrua.",
                     "L'impresa otterrà il finanziamento richiesto."):
            p = base(); p["steps"][0]["reason"] = text + " Motivo aggiuntivo per la prova."
            self.assertRejected(p, "conclusione di merito")

    def test_accepted_verification_wording(self):
        for text in ("Serve verificare se il debito è sostenibile con la skill dedicata.",
                     "La skill stabilisce se il progetto è conveniente nel contesto descritto.",
                     "Valutare se la liquidità è sufficiente per l'orizzonte indicato.",
                     "Il progetto è conveniente? La domanda spetta alla skill di analisi."):
            p = base(); p["steps"][0]["reason"] = text
            self.assertValid(p)

    def test_refusal_is_accepted(self):
        plan = simple([], outcome="PARZIALE", reason="Richiesta di certificazione non instradabile.",
                      refusals=[{"request": "Certificazione di sostenibilità del debito", "reason": "Le skill non rilasciano certificazioni né pareri."}])
        self.assertValid(plan)

    def test_rejected_links_in_plan_text(self):
        for text in ("Vedi https://github.com/aigconsulting/risk-management-skills per i dettagli.",
                     "Usare [la skill](../risk-management-skills/risk-assessment/SKILL.md) per il registro.",
                     "Consultare ../financial-analysis-skills/ per gli indici."):
            p = base(); p["steps"][0]["reason"] = "Il passo serve a questo scopo. " + text
            self.assertRejected(p, "link, URL o percorsi")


class OutcomeRules(Rule):
    def test_completo_accepted(self):
        self.assertValid(simple([step("S1", 1, *STMT)]))

    def test_completo_with_reason_rejected(self):
        self.assertRejected(simple([step("S1", 1, *STMT)], reason="Nessun motivo necessario qui."), "deve essere null")

    def test_completo_without_steps_rejected(self):
        self.assertRejected(simple([]), "piano vuoto")
        self.assertRejected(simple([], not_covered=[{"topic": "Fiscalità", "reason": "Nessuna skill copre il tema."}]), "outcome COMPLETO")

    def test_completo_with_not_ready_rejected(self):
        p = base(); p["outcome"] = "COMPLETO"; p["outcome_reason"] = None
        self.assertRejected(p, "outcome COMPLETO")

    def test_completo_with_questions_rejected(self):
        p = simple([step("S1", 1, *STMT)], questions=Q1)
        self.assertRejected(p, "outcome COMPLETO")

    def test_parziale_requires_reason(self):
        for bad in (None, "n.d.", "breve"):
            p = base(); p["outcome_reason"] = bad
            self.assertRejected(p, "outcome_reason")

    def test_parziale_needs_ready_step_when_steps_exist(self):
        p = base()
        for s in p["steps"]:
            s["ready"] = False; s["waits_for"] = ["Q1"]
            s["prerequisites"] = [fact("Dato non ancora fornito", "MANCANTE")]
            s.pop("overlap", None)
        self.assertRejected(p, "almeno un passo pronto")

    def test_parziale_without_waiting_rejected(self):
        p = simple([step("S1", 1, *STMT)], outcome="PARZIALE", reason="Tutto pronto, nessuna attesa.")
        self.assertRejected(p, "sarebbe COMPLETO")

    def test_parziale_with_not_covered_accepted(self):
        p = simple([step("S1", 1, *STMT)], outcome="PARZIALE", reason="Un tema della richiesta non è coperto.",
                   not_covered=[{"topic": "Fiscalità d'impresa", "reason": "Nessuna skill dei repo coperti copre il tema."}])
        self.assertValid(p)

    def test_completo_with_not_covered_or_referral_or_refusal_rejected(self):
        for extra in ({"not_covered": [{"topic": "Fiscalità d'impresa", "reason": "Nessuna skill dei repo coperti copre il tema."}]},
                      {"referrals": [{"repo": BF, "skill": None, "note": "Bandi di competenza di un altro orchestratore."}]},
                      {"refusals": [{"request": "Certificazione richiesta", "reason": "Le skill non rilasciano certificazioni."}]}):
            self.assertRejected(simple([step("S1", 1, *STMT)], **extra), "PARZIALE")

    def test_no_steps_policy_is_parziale(self):
        nc = [{"topic": "Fiscalità d'impresa", "reason": "Nessuna skill dei repo coperti copre il tema."}]
        self.assertValid(simple([], outcome="PARZIALE", reason="Nessuna skill instradabile per il tema.", not_covered=nc))
        self.assertRejected(simple([], outcome="BLOCCATO_DA_DATI", reason="Nessuna skill instradabile per il tema.", not_covered=nc),
                            "servono domande")

    def test_parziale_without_steps_but_with_questions_rejected(self):
        self.assertRejected(simple([], outcome="PARZIALE", reason="Mancano i dati minimi per instradare.", questions=Q1),
                            "BLOCCATO_DA_DATI")

    def test_bloccato_without_questions_rejected(self):
        self.assertRejected(simple([], outcome="BLOCCATO_DA_DATI", reason="Mancano i dati minimi per instradare."), "piano vuoto")

    def test_bloccato_with_ready_step_rejected(self):
        p = simple([step("S1", 1, *STMT)], outcome="BLOCCATO_DA_DATI", reason="Mancano dati minimi.", questions=Q1)
        self.assertRejected(p, "nessun passo può essere pronto")

    def test_bloccato_da_fonti_not_allowed(self):
        self.assertRejected(simple([], outcome="BLOCCATO_DA_FONTI", reason="Fonti non disponibili."), "outcome")

    def test_bloccato_only_questions_accepted(self):
        self.assertValid(simple([], outcome="BLOCCATO_DA_DATI", reason="Mancano i dati minimi per instradare.",
                                questions=[{"id": "Q1", "text": "Che cosa si vuole valutare e per quale soggetto?"}]))

    def test_bloccato_with_refusal_and_questions_accepted(self):
        p = simple([step("S1", 1, *DEBT, ready=False, prereqs=[fact("Scadenziario del debito", "MANCANTE")], waits=["Q1"])],
                   outcome="BLOCCATO_DA_DATI", reason="Mancano scadenziario e flussi per l'analisi del debito.", questions=Q1,
                   refusals=[{"request": "Certificazione di sostenibilità", "reason": "Le skill non rilasciano certificazioni."}])
        self.assertValid(p)


class NotCoveredAndReferrals(Rule):
    def out(self, **kw):
        return simple([], outcome="PARZIALE", reason="Nessuna skill dei repo coperti è instradabile.", **kw)

    def test_not_covered_accepted(self):
        self.assertValid(self.out(not_covered=[{"topic": "Fiscalità d'impresa", "reason": "Nessuna skill copre questo tema."}]))

    def test_not_covered_placeholder_rejected(self):
        self.assertRejected(self.out(not_covered=[{"topic": "Fiscalità", "reason": "TBD"}]), "motivo assente")
        self.assertRejected(self.out(not_covered=[{"topic": "n.d.", "reason": "Nessuna skill copre questo tema."}]), "topic")

    def test_referral_text_only_accepted(self):
        for skill in (None, "business-soft-loans"):
            self.assertValid(self.out(referrals=[{"repo": BF, "skill": skill, "note": "Tema di competenza di un altro orchestratore AIG."}]))
        self.assertValid(self.out(referrals=[{"repo": "GDPR-skills", "skill": "gdpr-dpia", "note": "La DPIA è trattata in un altro repo AIG."}]))

    def test_referral_to_snapshot_repo_with_unlisted_skill_rejected(self):
        self.assertRejected(self.out(referrals=[{"repo": BF, "skill": "business-skill-inventata", "note": "Tema di un altro orchestratore AIG."}]),
                            "non è nello snapshot dei rinvii")

    def test_referral_with_link_or_extra_fields_rejected(self):
        r = {"repo": BF, "skill": None, "note": "Tema di competenza di un altro orchestratore AIG."}
        self.assertRejected(self.out(referrals=[dict(r, ready=True)]), "solo testo")
        self.assertRejected(self.out(referrals=[dict(r, skill="../business-funding-skills/x/SKILL.md")]), "link, URL o percorsi")
        self.assertRejected(self.out(referrals=[dict(r, note="Vedi https://github.com/aigconsulting/business-funding-skills per il tema.")]), "link, URL o percorsi")

    def test_referral_to_covered_repo_rejected(self):
        r = {"repo": FA, "skill": "financial-statement-analyzer", "note": "Skill di un repo coperto: dovrebbe essere un passo."}
        self.assertRejected(self.out(referrals=[r]), "è coperto da questo orchestratore")

    def test_referral_placeholder_rejected(self):
        self.assertRejected(self.out(referrals=[{"repo": BF, "skill": "n.d.", "note": "Tema di un altro orchestratore AIG."}]), "usare null")
        self.assertRejected(self.out(referrals=[{"repo": "n.d.", "skill": None, "note": "Tema di un altro orchestratore AIG."}]), "repo")


class Structure(Rule):
    def test_rejected_unknown_top_level_field(self):
        p = base(); p["extra"] = 1
        self.assertRejected(p, "campi non previsti")

    def test_rejected_unknown_step_field(self):
        p = base(); p["steps"][0]["ready_by"] = "x"
        self.assertRejected(p, "campi non previsti")

    def test_rejected_bad_schema_version_and_summary(self):
        p = base(); p["schema_version"] = 2
        self.assertRejected(p, "schema_version")
        p = base(); p["request_summary"] = "TBD"
        self.assertRejected(p, "request_summary")

    def test_rejected_non_object(self):
        self.assertEqual(vrp.validate([], ROOT), ["il piano deve essere un oggetto JSON"])

    def test_rejected_steps_not_a_list(self):
        p = base(); p["steps"] = "nessuno"
        self.assertRejected(p, "steps: deve essere un elenco")

    def test_gitignore_has_pycache_rules(self):
        gi = (ROOT / ".gitignore").read_text()
        self.assertIn("__pycache__/", gi); self.assertIn("*.pyc", gi)


class SecondOrchestratorWithoutChangingTheValidator(Rule):
    """Un secondo orchestratore si aggiunge con una cartella e la sua mappa: il validatore non cambia."""

    def make(self, root, name, repo, skills, role_extra=None):
        d = root / name / "references"; d.mkdir(parents=True)
        data = {"version": 1, "orchestrator": name,
                "overlap_matrix": {"source": "x", "status": "bozza_non_approvata", "choices": "PROPOSTA"},
                "repos": {repo: {"role": "steps", "commit": "a" * 40, "skills": skills}},
                "skills": {f"{repo}/{s}": {"requires": [], "recommends": []} for s in skills}, "overlaps": []}
        (d / "routing-map.md").write_text("```json routing-data\n" + json.dumps(data) + "\n```\n")
        (root / name / "SKILL.md").write_text("x")

    def test_two_orchestrators_one_validator(self):
        with tempfile.TemporaryDirectory() as t:
            root = pathlib.Path(t)
            self.make(root, "alpha-orchestrator", "alpha-skills", ["a-uno"])
            self.make(root, "beta-orchestrator", "beta-skills", ["b-uno"])
            self.assertEqual(vrp.discover_orchestrators(root), ["alpha-orchestrator", "beta-orchestrator"])
            def plan(orch, repo, skill):
                return simple([step("S1", 1, repo, skill)], orchestrator=orch)
            self.assertEqual(vrp.validate(plan("alpha-orchestrator", "alpha-skills", "a-uno"), root), [])
            self.assertEqual(vrp.validate(plan("beta-orchestrator", "beta-skills", "b-uno"), root), [])
            errs = vrp.validate(plan("alpha-orchestrator", "beta-skills", "b-uno"), root)
            self.assertTrue(any("non è nello snapshot" in e for e in errs), errs)
            self.assertTrue(any("non esiste" in e for e in vrp.validate(plan("gamma-orchestrator", "x", "y"), root)))


if __name__ == "__main__":
    unittest.main()
