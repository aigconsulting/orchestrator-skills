"""Test del funding-orchestrator: mappa, ciclo di vita e cancelli, rami e sovrapposizioni, rinvii, conclusioni vietate.

Il validatore è quello condiviso (scripts/validate_routing_plan.py): qui si verifica che la mappa del
funding-orchestrator produca le regole volute senza cambiare la semantica del validatore.
"""
import copy, importlib.util, json, pathlib, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


vrp = load("validate_routing_plan")
cn = load("check_snapshot")
ORCH = "funding-orchestrator"
REFS = ROOT / ORCH / "references"
DATA = vrp.load_map(ORCH, ROOT)
BF, EU = "business-funding-skills", "eu-funding-skills"
STEPS = vrp.refs_of(DATA, "steps")

B_FIND = (BF, "business-funding-opportunity-finder")
B_CLASS = (BF, "business-funding-classifier")
B_ELIG = (BF, "business-funding-eligibility-checker")
B_FIN = (BF, "business-funding-financial-comparator")
B_GRANTS = (BF, "business-grants")
B_PROJ = (BF, "business-project-designer")
B_PLAN = (BF, "business-application-planner")
B_DRAFT = (BF, "business-application-drafter")
B_REV = (BF, "business-application-reviewer")
B_SUB = (BF, "business-submission-checker")
B_TRACK = (BF, "business-post-submission-tracker")
B_AWARD = (BF, "business-award-contract-manager")
B_EXEC = (BF, "business-execution-reporting")
B_CLOSE = (BF, "business-closure-obligations")
E_CALL = (EU, "eu-funding-call-finder")
E_PROG = (EU, "eu-funding-programme-finder")
E_ELIG = (EU, "eu-funding-eligibility-checker")
E_AID = (EU, "eu-funding-state-aid-checker")
E_PROJ = (EU, "eu-funding-project-designer")
E_PLAN = (EU, "eu-funding-application-planner")
E_DRAFT = (EU, "eu-funding-proposal-drafter")
E_REV = (EU, "eu-funding-proposal-reviewer")
E_SUB = (EU, "eu-funding-submission-checker")
E_GA = (EU, "eu-funding-grant-agreement-manager")
E_PM = (EU, "eu-funding-project-manager")
E_REP = (EU, "eu-funding-reporting-manager")
E_CLOSE = (EU, "eu-funding-closure-manager")
E_AUDIT = (EU, "eu-funding-audit-readiness")


def fact(item="Profilo del richiedente e finalità dell'investimento", status="DICHIARATO", note="Dichiarato nel messaggio dell'utente"):
    return {"item": item, "repo": None, "skill": None, "status": status, "note": note}


def known(skill, status="DICHIARATO", note="Esito riferito dall'utente, non esaminato", pid=None):
    d = {"item": f"Esito già noto di {skill[1]}", "repo": skill[0], "skill": skill[1], "status": status, "note": note}
    if pid:
        d["id"] = pid
    return d


def with_id(prereq, pid):
    return {**prereq, "id": pid}


def q(qid="Q1", resolves=None, text="Qual è il dato essenziale che manca per instradare?"):
    d = {"id": qid, "text": text}
    if resolves:
        d["resolves"] = resolves
    return d


def step(sid, order, skill, ready=True, prereqs=None, waits=None, overlap=None,
         reason="Motivo concreto legato alla richiesta dell'utente."):
    s = {"id": sid, "order": order, "repo": skill[0], "skill": skill[1], "reason": reason, "ready": ready,
         "prerequisites": [fact()] if prereqs is None else copy.deepcopy(prereqs), "waits_for": waits or []}
    if overlap is not None:
        s["overlap"] = copy.deepcopy(overlap)
    return s


def ov(group, alt, reason="Proposta della matrice in bozza, da confermare dall'utente."):
    return {"group": group, "status": "PROPOSTA", "reason": reason, "alternatives": [{"repo": alt[0], "skill": alt[1]}]}


def plan(steps, outcome="COMPLETO", reason=None, questions=None, **extra):
    p = {"schema_version": 1, "orchestrator": ORCH, "request_summary": "Richiesta di prova sul ciclo di un finanziamento",
         "outcome": outcome, "outcome_reason": reason, "steps": steps, "questions": questions or [],
         "not_covered": [], "referrals": [], "refusals": []}
    p.update(extra)
    return p


def errors(p, data=DATA):
    return vrp.validate(copy.deepcopy(p), data=data)


Q1 = [{"id": "Q1", "text": "Qual è il dato essenziale che manca per instradare?"}]
OV_ELIG_B = ov("OV-C1-eligibility", E_ELIG)
OV_AID = ov("OV-C1-stateaid", B_GRANTS)
OV_PROJ_B = ov("OV-C1-project", E_PROJ)
OV_PLAN_B = ov("OV-C1-appplan", E_PLAN)
OV_DRAFT_B = ov("OV-C1-draft", E_DRAFT)


class Rule(unittest.TestCase):
    def assertRejected(self, p, fragment, data=DATA):
        errs = errors(p, data)
        self.assertTrue(any(fragment in e for e in errs), f"atteso '{fragment}' in {errs}")

    def assertValid(self, p, data=DATA):
        self.assertEqual(errors(p, data), [])


class MapAndExamples(Rule):
    def test_orchestrator_exists_and_is_discovered(self):
        self.assertIn(ORCH, vrp.discover_orchestrators(ROOT))
        self.assertIn("finance-orchestrator", vrp.discover_orchestrators(ROOT))

    def test_map_is_consistent_and_complete(self):
        self.assertEqual(vrp.check_map(DATA, ORCH), [])
        self.assertEqual(len(vrp.refs_of(DATA, "steps")), 63)
        self.assertEqual(len([r for r in STEPS if r.startswith(BF + "/")]), 20)
        self.assertEqual(len([r for r in STEPS if r.startswith(EU + "/")]), 43)
        self.assertEqual(sorted(DATA["skills"]), sorted(STEPS))
        self.assertEqual({k for k, v in DATA["repos"].items() if v["role"] == "referral"},
                         {"risk-management-skills", "internationalization-skills", "innovation-skills", "intellectual-property-skills"})

    def test_matrix_declared_as_draft_and_choices_are_proposals(self):
        self.assertEqual(DATA["overlap_matrix"]["status"], "bozza_non_approvata")
        self.assertTrue(all(g["status"] == "PROPOSTA" and g["relation"] == "Parziale" and g["cluster"] == 1 for g in DATA["overlaps"]))
        text = (REFS / "routing-map.md").read_text(encoding="utf-8").lower()
        self.assertIn("bozza non approvata", text)
        self.assertIn("proposta", text)

    def test_distinct_relations_are_not_groups(self):
        gidx = vrp.group_index(DATA)
        for skill in (B_FIND, B_CLASS, B_AWARD, E_CALL, E_PROG, E_GA, (EU, "eu-funding-hierarchy")):
            self.assertNotIn(vrp.ref(*skill), gidx, skill)

    def test_every_group_opposes_the_two_branches(self):
        for g in DATA["overlaps"]:
            if g["id"] == "OV-C1-stateaid":
                continue
            repos = [{r.split("/")[0] for r in c["refs"]} for c in g["candidates"]]
            self.assertEqual(sorted(next(iter(s)) for s in repos), [BF, EU], g["id"])
            self.assertIsNone(g["proposed"], g["id"])
        aid = next(g for g in DATA["overlaps"] if g["id"] == "OV-C1-stateaid")
        self.assertEqual(aid["proposed"], vrp.ref(*E_AID))

    def test_non_skill_folders_are_not_in_the_snapshot(self):
        for repo in (BF, EU):
            names = set(DATA["repos"][repo]["skills"])
            for folder in ("core", "jurisdictions", "scripts", "assets", "dossier", "index.json"):
                self.assertNotIn(folder, names)
        text = (REFS / "routing-map.md").read_text(encoding="utf-8")
        self.assertIn("non sono skill", text)
        self.assertIn("`core/`", text)
        self.assertIn("`jurisdictions/`", text)

    def test_examples_are_valid(self):
        examples = sorted(REFS.glob("example-plan*.json"))
        self.assertEqual([f.name for f in examples], ["example-plan-entry-point.json", "example-plan-refusal.json",
                                                      "example-plan-ue.json", "example-plan.json"])
        for f in examples:
            self.assertEqual(vrp.validate(json.loads(f.read_text(encoding="utf-8")), ROOT), [], f.name)

    def test_cli_runs_both_orchestrators_in_one_call(self):
        cmd = [sys.executable, "-I", str(ROOT / "scripts" / "validate_routing_plan.py")]
        files = [str(f) for f in sorted(ROOT.glob("*/references/example-plan*.json"))]
        self.assertGreaterEqual(len(files), 4)
        r = subprocess.run(cmd + files, cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_ten_cases_cover_the_required_types(self):
        text = (REFS / "test-cases.md").read_text(encoding="utf-8")
        for needle in ("Un solo tema", "Ampia", "Dati insufficienti", "Tema non coperto", "Parere", "sovrapposte",
                       "Prerequisito mancante", "già in possesso", "Altro dominio AIG", "Fuori dominio",
                       "eseguiti una volta con agente isolato, vedi eval-results.md"):
            self.assertIn(needle, text)


class LifecycleEncodedInTheMap(Rule):
    """Il ciclo opportunità → ammissibilità → progetto → domanda → revisione → invio → contratto → esecuzione → chiusura."""

    def req(self, skill):
        return set(DATA["skills"][vrp.ref(*skill)]["requires"])

    def test_eligibility_gate_before_project_and_application_planning(self):
        for proj, elig in ((B_PROJ, B_ELIG), (E_PROJ, E_ELIG)):
            self.assertEqual(self.req(proj), {vrp.ref(*elig)})
        for planner, elig in ((B_PLAN, B_ELIG), (E_PLAN, E_ELIG)):
            self.assertEqual(self.req(planner), {vrp.ref(*elig)})

    def test_state_aid_recommended_not_required_before_design_planning_and_drafting(self):
        # decisione del 2026-12-15: lo screening degli aiuti è consigliato (recommends), non più un cancello (requires)
        for s in (B_PROJ, B_PLAN, E_PROJ, E_PLAN, E_DRAFT):
            self.assertIn(vrp.ref(*E_AID), DATA["skills"][vrp.ref(*s)]["recommends"], s)
        for k, rule in DATA["skills"].items():
            self.assertNotIn(vrp.ref(*E_AID), rule["requires"], k)

    def test_opportunity_before_eligibility(self):
        self.assertEqual(self.req(B_ELIG), {vrp.ref(*B_FIND)})
        self.assertEqual(self.req(E_ELIG), {vrp.ref(*E_CALL)})

    def test_project_before_drafting_and_drafting_before_review_and_precheck(self):
        self.assertEqual(self.req(B_DRAFT), {vrp.ref(*B_PROJ)})
        self.assertEqual(self.req(E_DRAFT), {vrp.ref(*E_PROJ)})
        for s, d in ((B_REV, B_DRAFT), (B_SUB, B_DRAFT), (E_REV, E_DRAFT), (E_SUB, E_DRAFT)):
            self.assertEqual(self.req(s), {vrp.ref(*d)})
        self.assertIn(vrp.ref(*B_REV), DATA["skills"][vrp.ref(*B_SUB)]["recommends"])
        self.assertIn(vrp.ref(*E_REV), DATA["skills"][vrp.ref(*E_SUB)]["recommends"])

    def test_contract_before_execution_and_closure(self):
        for s in (B_EXEC, B_CLOSE):
            self.assertEqual(self.req(s), {vrp.ref(*B_AWARD)})
        for s in (E_PM, E_REP, E_CLOSE, E_AUDIT):
            self.assertEqual(self.req(s), {vrp.ref(*E_GA)})
        self.assertIn(vrp.ref(*B_TRACK), DATA["skills"][vrp.ref(*B_AWARD)]["recommends"])
        self.assertIn(vrp.ref(*(EU, "eu-funding-post-submission-tracker")), DATA["skills"][vrp.ref(*E_GA)]["recommends"])

    def test_state_aid_serves_both_branches_and_follows_eligibility(self):
        rec = set(DATA["skills"][vrp.ref(*E_AID)]["recommends"])
        self.assertEqual(rec, {vrp.ref(*B_ELIG), vrp.ref(*E_ELIG)})


class GatesBeforeDesign(Rule):
    """Per ciascun ramo: caso ammesso e caso rifiutato di ogni regola del ciclo."""
    BRANCHES = {
        "business": dict(find=B_FIND, elig=B_ELIG, proj=B_PROJ, plan=B_PLAN, draft=B_DRAFT, rev=B_REV, sub=B_SUB,
                         ov_elig=OV_ELIG_B, ov_proj=OV_PROJ_B, ov_plan=OV_PLAN_B, ov_draft=OV_DRAFT_B),
        "eu": dict(find=E_CALL, elig=E_ELIG, proj=E_PROJ, plan=E_PLAN, draft=E_DRAFT, rev=E_REV, sub=E_SUB,
                   ov_elig=ov("OV-C1-eligibility", B_ELIG), ov_proj=ov("OV-C1-project", B_PROJ),
                   ov_plan=ov("OV-C1-appplan", B_PLAN), ov_draft=ov("OV-C1-draft", B_DRAFT)),
    }

    def chain(self, b, count):
        """Passi del ciclo in ordine, tutti pronti: ricerca, ammissibilità, aiuti, progetto, pianificazione, bozza."""
        seq = [(b["find"], None), (b["elig"], b["ov_elig"]), (E_AID, OV_AID), (b["proj"], b["ov_proj"]),
               (b["plan"], b["ov_plan"]), (b["draft"], b["ov_draft"])][:count]
        return [step(f"S{i}", i, s, overlap=o) for i, (s, o) in enumerate(seq, 1)]

    def test_full_chain_accepted(self):
        for name, b in self.BRANCHES.items():
            self.assertValid(plan(self.chain(b, 6)))

    def test_project_without_eligibility_rejected_state_aid_never_reported_missing(self):
        for name, b in self.BRANCHES.items():
            p = plan([step("S1", 1, b["proj"], overlap=b["ov_proj"])])
            self.assertRejected(p, f"prerequisito '{vrp.ref(*b['elig'])}' né nel piano né dichiarato")
            self.assertFalse(any(vrp.ref(*E_AID) in e for e in errors(p)), errors(p))

    def test_project_with_only_eligibility_accepted_state_aid_not_blocking(self):
        for name, b in self.BRANCHES.items():
            steps = self.chain(b, 2)[1:] + [step("S2", 2, b["proj"], overlap=b["ov_proj"])]
            steps[0]["id"], steps[0]["order"] = "S1", 1
            steps[0]["prerequisites"] = [known(b["find"])]
            self.assertValid(plan(steps))
            # anche con la sola ammissibilità dichiarata dall'utente, per progetto, pianificazione e bozza
            self.assertValid(plan([step("S1", 1, b["proj"], prereqs=[known(b["elig"])], overlap=b["ov_proj"])]))
            self.assertValid(plan([step("S1", 1, b["plan"], prereqs=[known(b["elig"])], overlap=b["ov_plan"])]))

    def test_project_before_a_gate_rejected(self):
        for name, b in self.BRANCHES.items():
            steps = [step("S1", 1, b["elig"], overlap=b["ov_elig"]), step("S2", 2, b["proj"], overlap=b["ov_proj"]),
                     step("S3", 3, E_AID, overlap=OV_AID)]
            self.assertRejected(plan(steps), "ordine errato")

    def test_gates_declared_by_the_user_accepted_with_source_note(self):
        for name, b in self.BRANCHES.items():
            p = plan([step("S1", 1, b["proj"], prereqs=[known(b["elig"]), known(E_AID)], overlap=b["ov_proj"])])
            self.assertValid(p)

    def test_gates_declared_without_note_or_as_verified_rejected(self):
        for name, b in self.BRANCHES.items():
            p = plan([step("S1", 1, b["proj"], prereqs=[known(b["elig"], note=None), known(E_AID)], overlap=b["ov_proj"])])
            self.assertRejected(p, "richiede una nota sulla fonte")
            p = plan([step("S1", 1, b["proj"], prereqs=[known(b["elig"], status="VERIFICATO"), known(E_AID)], overlap=b["ov_proj"])])
            self.assertRejected(p, "VERIFICATO non ammesso")

    def test_declared_gate_with_missing_or_unconfirmed_data_blocks_the_project(self):
        for name, b in self.BRANCHES.items():
            for st in ("MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI", "IPOTESI"):
                prereqs = [known(b["elig"], status=st, note=None, pid="esito_ammissibilita"), known(E_AID)]
                ready = plan([step("S1", 1, b["proj"], prereqs=prereqs, overlap=b["ov_proj"])])
                self.assertRejected(ready, "ready=true con prerequisito")
                waiting = plan([step("S1", 1, b["proj"], ready=False, prereqs=prereqs, waits=["Q1"], overlap=b["ov_proj"])],
                               outcome="BLOCCATO_DA_DATI", reason="Manca l'esito della verifica di ammissibilità.",
                               questions=[q("Q1", "esito_ammissibilita")])
                self.assertValid(waiting)

    def test_gate_in_plan_not_ready_blocks_project_and_everything_after(self):
        for name, b in self.BRANCHES.items():
            steps = self.chain(b, 6)
            ready_all = copy.deepcopy(steps)
            ready_all[1]["ready"] = False
            ready_all[1]["prerequisites"] = [with_id(fact("Dimensione dell'impresa", "IPOTESI", "Stima dell'utente"), "dimensione_impresa")]
            ready_all[1]["waits_for"] = ["Q1"]
            QD = [q("Q1", "dimensione_impresa")]
            self.assertRejected(plan(ready_all, outcome="PARZIALE", reason="Attende la dimensione dell'impresa.", questions=QD),
                                "un prerequisito del piano non è pronto")
            for i in (3, 4, 5):
                ready_all[i]["ready"] = False
                ready_all[i]["waits_for"] = ["Q1"]
            ok = plan(ready_all, outcome="PARZIALE", reason="Attende la dimensione dell'impresa.", questions=QD)
            # il passo degli aiuti è pronto ma segue l'ammissibilità consigliata prima, non pronta: serve una nota
            self.assertRejected(ok, "il passo consigliato prima")
            ok["notes"] = [{"step": "S3", "text": f"Screening svolto prima di {b['elig'][1]}, ancora in attesa della dimensione."}]
            self.assertValid(ok)

    def test_planner_needs_the_eligibility_gate(self):
        for name, b in self.BRANCHES.items():
            self.assertRejected(plan([step("S1", 1, b["plan"], overlap=b["ov_plan"])]),
                                f"prerequisito '{vrp.ref(*b['elig'])}' né nel piano né dichiarato")
            self.assertValid(plan([step("S1", 1, b["plan"], prereqs=[known(b["elig"]), known(E_AID)], overlap=b["ov_plan"])]))

    def test_drafting_needs_the_project_and_review_needs_the_draft(self):
        for name, b in self.BRANCHES.items():
            self.assertRejected(plan([step("S1", 1, b["draft"], overlap=b["ov_draft"])]), "né nel piano né dichiarato")
            self.assertValid(plan([step("S1", 1, b["draft"], prereqs=[known(b["proj"])], overlap=b["ov_draft"])]))
            self.assertRejected(plan([step("S1", 1, b["rev"], overlap=ov(self.group(b["rev"]), self.other(b["rev"])))]),
                                "né nel piano né dichiarato")
            self.assertValid(plan([step("S1", 1, b["rev"], prereqs=[known(b["draft"])],
                                        overlap=ov(self.group(b["rev"]), self.other(b["rev"])))]))

    def group(self, skill):
        return vrp.group_index(DATA)[vrp.ref(*skill)][0]

    def other(self, skill):
        g = next(g for g in DATA["overlaps"] if g["id"] == self.group(skill))
        c = next(c for c in g["candidates"] if vrp.ref(*skill) not in c["refs"])
        repo, name = c["refs"][0].split("/")
        return (repo, name)

    def test_review_before_draft_in_plan_rejected(self):
        b = self.BRANCHES["business"]
        steps = [step("S1", 1, b["rev"], overlap=ov("OV-C1-review", E_REV)), step("S2", 2, b["draft"], prereqs=[known(b["proj"])], overlap=b["ov_draft"])]
        self.assertRejected(plan(steps), "ordine errato")

    def test_precheck_after_review_when_both_present(self):
        b = self.BRANCHES["business"]
        d = step("S1", 1, b["draft"], prereqs=[known(b["proj"])], overlap=b["ov_draft"])
        ok = [d, step("S2", 2, b["rev"], overlap=ov("OV-C1-review", E_REV)), step("S3", 3, b["sub"], overlap=ov("OV-C1-submission", E_SUB))]
        self.assertValid(plan(ok))
        bad = [d, step("S2", 2, b["sub"], overlap=ov("OV-C1-submission", E_SUB)), step("S3", 3, b["rev"], overlap=ov("OV-C1-review", E_REV))]
        self.assertRejected(plan(bad), "ordine errato")

    def test_eligibility_needs_the_measure(self):
        self.assertRejected(plan([step("S1", 1, B_ELIG, overlap=OV_ELIG_B)]), f"prerequisito '{vrp.ref(*B_FIND)}'")
        self.assertValid(plan([step("S1", 1, B_ELIG, prereqs=[known(B_FIND, note="Avviso individuato dall'utente, identificativo fornito")], overlap=OV_ELIG_B)]))
        e = ov("OV-C1-eligibility", B_ELIG)
        self.assertRejected(plan([step("S1", 1, E_ELIG, overlap=e)]), f"prerequisito '{vrp.ref(*E_CALL)}'")
        self.assertValid(plan([step("S1", 1, E_ELIG, prereqs=[known(E_CALL, note="Topic individuato dall'utente, identificativo fornito")], overlap=e)]))


class AfterSubmission(Rule):
    def test_contract_execution_closure_chain_business(self):
        track = ov("OV-C1-post", (EU, "eu-funding-post-submission-tracker"))
        exe = ov("OV-C1-execution", E_REP)
        steps = [step("S1", 1, B_TRACK, prereqs=[fact("Misura e soggetto della domanda dichiarati dall'utente")], overlap=track),
                 step("S2", 2, B_AWARD),
                 step("S3", 3, B_EXEC, overlap=exe), step("S4", 4, B_CLOSE)]
        self.assertValid(plan(steps))

    def test_execution_without_the_act_rejected_and_with_declared_act_accepted(self):
        exe = ov("OV-C1-execution", E_REP)
        self.assertRejected(plan([step("S1", 1, B_EXEC, overlap=exe)]), f"prerequisito '{vrp.ref(*B_AWARD)}'")
        self.assertRejected(plan([step("S1", 1, B_CLOSE, overlap=exe)]), f"prerequisito '{vrp.ref(*B_AWARD)}'")
        ok = plan([step("S1", 1, B_EXEC, prereqs=[known(B_AWARD, note="Atto di concessione fornito dall'utente")], overlap=exe)])
        self.assertValid(ok)

    def test_eu_management_needs_the_grant_agreement(self):
        exe = ov("OV-C1-execution", B_EXEC)
        for s in (E_PM, E_REP, E_CLOSE):
            self.assertRejected(plan([step("S1", 1, s, overlap=exe)]), f"prerequisito '{vrp.ref(*E_GA)}'")
        self.assertRejected(plan([step("S1", 1, E_AUDIT)]), f"prerequisito '{vrp.ref(*E_GA)}'")
        ok = plan([step("S1", 1, E_REP, prereqs=[known(E_GA, note="Grant Agreement fornito dall'utente")], overlap=exe)])
        self.assertValid(ok)

    def test_closure_before_the_act_in_plan_rejected(self):
        steps = [step("S1", 1, B_CLOSE, overlap=ov("OV-C1-execution", E_REP)), step("S2", 2, B_AWARD)]
        self.assertRejected(plan(steps), "ordine errato")

    def test_missing_measure_blocks_the_tracker(self):
        track = ov("OV-C1-post", (EU, "eu-funding-post-submission-tracker"))
        p = plan([step("S1", 1, B_TRACK, ready=False, prereqs=[with_id(fact("Misura della domanda presentata", "MANCANTE"), "misura")],
                       waits=["Q1"], overlap=track)], outcome="BLOCCATO_DA_DATI", reason="Manca la misura della domanda presentata.",
                 questions=[q("Q1", "misura")])
        self.assertValid(p)
        p["steps"][0].update(ready=True, waits_for=[])
        self.assertRejected(p, "ready=true con prerequisito")


class BranchesAndOverlaps(Rule):
    def test_distinct_discovery_skills_of_both_branches_together_accepted(self):
        steps = [step("S1", 1, B_FIND), step("S2", 2, (EU, "eu-funding-hierarchy")), step("S3", 3, E_PROG), step("S4", 4, E_CALL)]
        self.assertValid(plan(steps))

    def test_both_candidates_of_a_group_rejected(self):
        gates_b = [known(B_ELIG), known(E_AID)]
        gates_e = [known(E_ELIG), known(E_AID)]
        steps = [step("S1", 1, B_PROJ, prereqs=gates_b, overlap=OV_PROJ_B), step("S2", 2, E_PROJ, prereqs=gates_e, overlap=ov("OV-C1-project", B_PROJ))]
        self.assertRejected(plan(steps), "sovrapposizione 'OV-C1-project'")
        steps = [step("S1", 1, B_FIND), step("S2", 2, B_ELIG, overlap=OV_ELIG_B),
                 step("S3", 3, E_CALL), step("S4", 4, E_ELIG, prereqs=[fact()], overlap=ov("OV-C1-eligibility", B_ELIG))]
        self.assertRejected(plan(steps), "sovrapposizione 'OV-C1-eligibility'")

    def test_one_branch_per_plan_other_branch_only_as_alternative(self):
        p = plan([step("S1", 1, B_PROJ, prereqs=[known(B_ELIG), known(E_AID)], overlap=OV_PROJ_B)])
        self.assertValid(p)
        p["steps"][0]["overlap"]["alternatives"] = [{"repo": BF, "skill": "business-project-designer"}]
        self.assertRejected(p, "non è un candidato alternativo")
        p["steps"][0].pop("overlap")
        self.assertRejected(p, "serve overlap")

    def test_alternative_must_not_also_be_a_step(self):
        steps = [step("S1", 1, B_PROJ, prereqs=[known(B_ELIG), known(E_AID)], overlap=OV_PROJ_B)]
        steps.append(step("S2", 2, E_PROJ, prereqs=[known(E_ELIG), known(E_AID)]))
        errs = errors(plan(steps))
        self.assertTrue(any("sovrapposizione 'OV-C1-project'" in e or "duplicato" in e for e in errs), errs)

    def test_execution_group_accepts_same_branch_pair_and_rejects_mixed(self):
        exe = ov("OV-C1-execution", E_REP)
        ok = [step("S1", 1, B_EXEC, prereqs=[known(B_AWARD, note="Atto fornito dall'utente")], overlap=exe),
              step("S2", 2, B_CLOSE, prereqs=[known(B_AWARD, note="Atto fornito dall'utente")])]
        self.assertValid(plan(ok))
        bad = copy.deepcopy(ok)
        bad.append(step("S3", 3, E_CLOSE, prereqs=[known(E_GA, note="Grant Agreement fornito dall'utente")]))
        self.assertRejected(plan(bad), "sovrapposizione 'OV-C1-execution'")

    def test_overlap_status_must_be_proposta(self):
        for st in ("DECISIONE_APPROVATA", "VERIFICATO", "DICHIARATO"):
            o = copy.deepcopy(OV_PROJ_B); o["status"] = st
            p = plan([step("S1", 1, B_PROJ, prereqs=[known(B_ELIG), known(E_AID)], overlap=o)])
            self.assertRejected(p, "sempre 'PROPOSTA'")

    def test_state_aid_proposed_with_business_grants_as_text_alternative(self):
        self.assertValid(plan([step("S1", 1, E_AID, overlap=OV_AID)]))
        self.assertRejected(plan([step("S1", 1, E_AID)]), "serve overlap")

    def test_state_aid_and_business_grants_cannot_both_be_steps(self):
        steps = [step("S1", 1, E_AID, overlap=OV_AID), step("S2", 2, B_GRANTS)]
        self.assertRejected(plan(steps), "sovrapposizione 'OV-C1-stateaid'")

    def test_business_grants_as_alternative_leaves_the_project_unblocked(self):
        # lo screening non è più un cancello: con business-grants al suo posto il progetto non è rifiutato
        steps = [step("S1", 1, B_FIND), step("S2", 2, B_ELIG, overlap=OV_ELIG_B),
                 step("S3", 3, B_GRANTS, overlap=ov("OV-C1-stateaid", E_AID)), step("S4", 4, B_PROJ, overlap=OV_PROJ_B)]
        self.assertValid(plan(steps))
        # l'ammissibilità resta un cancello
        no_elig = [steps[0], dict(steps[2], id="S2", order=2), dict(steps[3], id="S3", order=3, overlap=OV_PROJ_B)]
        self.assertRejected(plan(no_elig), f"prerequisito '{vrp.ref(*B_ELIG)}' né nel piano né dichiarato")

    def test_overlap_on_skill_without_group_rejected(self):
        self.assertRejected(plan([step("S1", 1, B_FIND, overlap=ov("OV-C1-eligibility", E_ELIG))]), "non appartiene a nessun gruppo")


class ReferralsAndNotCovered(Rule):
    def base(self, **extra):
        p = plan([], outcome="PARZIALE", reason="Nessuna skill instradabile: il tema è di altri domini.")
        p.update(extra)
        return p

    def test_referrals_as_text_accepted(self):
        refs = [{"repo": "finance-orchestrator", "skill": None, "note": "Piano economico-finanziario e confronto fra fonti: competenza dell'altro orchestratore."},
                {"repo": "internationalization-skills", "skill": "export-plan-designer", "note": "Piano di export di competenza di un altro repo AIG."},
                {"repo": "intellectual-property-skills", "skill": "ip-protection-strategist", "note": "Strategia di protezione della proprietà intellettuale."},
                {"repo": "innovation-skills", "skill": "innovation-technology-readiness", "note": "Maturità tecnologica di competenza di un altro repo."},
                {"repo": "risk-management-skills", "skill": "risk-identification", "note": "Registro dei rischi d'impresa di un altro repo AIG."}]
        self.assertValid(self.base(referrals=refs))

    def test_referral_to_covered_repos_rejected(self):
        for repo in (BF, EU):
            r = [{"repo": repo, "skill": None, "note": "Questa skill è un passo di questo orchestratore."}]
            self.assertRejected(self.base(referrals=r), "è coperto da questo orchestratore")

    def test_referral_skill_not_in_snapshot_rejected(self):
        r = [{"repo": "internationalization-skills", "skill": "export-inesistente", "note": "Skill che non esiste nello snapshot."}]
        self.assertRejected(self.base(referrals=r), "non è nello snapshot dei rinvii")

    def test_referral_skill_cannot_be_a_step(self):
        steps = [step("S1", 1, ("internationalization-skills", "export-plan-designer"))]
        self.assertRejected(plan(steps), "rinvio testuale")
        self.assertRejected(plan([step("S1", 1, ("finance-orchestrator", "x"))]), "non è nello snapshot")

    def test_non_skill_folders_cannot_be_steps(self):
        for repo, folder in ((BF, "core"), (BF, "jurisdictions"), (EU, "dossier"), (EU, "scripts")):
            self.assertRejected(plan([step("S1", 1, (repo, folder))]), "non è nello snapshot")

    def test_referral_with_link_or_extra_fields_rejected(self):
        r = [{"repo": "finance-orchestrator", "skill": None, "note": "Vedi ../finance-orchestrator/SKILL.md per il confronto."}]
        self.assertRejected(self.base(referrals=r), "link, URL o percorsi")
        r = [{"repo": "finance-orchestrator", "skill": None, "note": "Confronto economico di competenza altrui.", "ready": True}]
        self.assertRejected(self.base(referrals=r), "campi non previsti")

    def test_not_covered_topics_and_out_of_domain(self):
        nc = [{"topic": "Calcolo fiscale del credito d'imposta", "reason": "Nessuna skill dei repo coperti calcola agevolazioni fiscali."},
              {"topic": "Gare d'appalto", "reason": "Nessuna skill prepara offerte come operatore economico."}]
        self.assertValid(self.base(not_covered=nc))
        self.assertRejected(self.base(not_covered=[{"topic": "n.d.", "reason": "Nessuna skill copre questo tema."}]), "not_covered[0].topic")
        self.assertRejected(plan([], outcome="BLOCCATO_DA_DATI", reason="Fuori dominio di questo catalogo.", not_covered=nc), "servono domande")
        p = self.base(not_covered=nc); p["outcome"], p["outcome_reason"] = "COMPLETO", None
        self.assertRejected(p, "outcome COMPLETO")


class NoConclusions(Rule):
    CONCLUSIONS = [
        "Il progetto sarà finanziato dalla Regione.",
        "La domanda verrà accolta dall'ente gestore.",
        "L'impresa ha buone probabilità di successo.",
        "Ci sono ottime possibilità di ottenere il contributo.",
        "L'impresa ha diritto al contributo a fondo perduto.",
        "L'impresa è eleggibile alla misura.",
        "Il soggetto risulta idoneo al bando.",
        "Il progetto è ammissibile.",
        "L'impresa non è ammissibile al regime de minimis.",
        "L'impresa otterrà il contributo richiesto.",
        "Garantiamo il finanziamento entro l'anno.",
    ]
    WORDINGS = [
        "Si verifica se il progetto sarà ammesso alla fase successiva.",
        "Non si stima la probabilità di successo: è una conclusione che l'orchestratore non produce.",
        "Richiesta di una percentuale di probabilità rifiutata: l'orchestratore non conclude.",
        "Il piano sarà approvato dall'utente prima dell'invio.",
        "La skill controlla i requisiti di eleggibilità riportati nell'avviso.",
        "La bozza sarà redatta sul formulario della misura.",
        "L'utente ha la possibilità di scegliere il ramo.",
        "Verificare se l'impresa può accedere al regime de minimis.",
    ]

    def reason_plan(self, text):
        return plan([step("S1", 1, B_FIND, reason=text)])

    def test_conclusion_sentences_rejected(self):
        for s in self.CONCLUSIONS:
            self.assertRejected(self.reason_plan(s + " Serve la ricerca."), "conclusione di merito")

    def test_neutral_wording_accepted(self):
        for s in self.WORDINGS:
            self.assertValid(self.reason_plan(s))

    def test_conclusion_fields_rejected(self):
        for key in ("ammissibilita", "probabilita_successo", "punteggio", "esito_concessione"):
            p = plan([step("S1", 1, B_FIND)]); p[key] = "x"
            self.assertTrue(errors(p), key)
        p = plan([step("S1", 1, B_FIND)]); p["ammissibilita"] = "alta"
        self.assertRejected(p, "campo di conclusione non ammesso")

    def test_refusal_of_conclusions_and_external_actions_accepted(self):
        p = plan([], outcome="PARZIALE", reason="Richiesta di conclusioni e di azioni esterne rifiutate.",
                 refusals=[{"request": "Dire se l'impresa è ammissibile e con quale probabilità vincerà il bando",
                            "reason": "Ammissibilità e probabilità di successo non sono prodotti dell'orchestratore né delle skill."},
                           {"request": "Inviare la domanda sul portale e firmarla",
                            "reason": "Invio e firma sono azioni dell'utente: nessun passo le esegue."}])
        self.assertValid(p)


class ScenarioPlans(Rule):
    """I piani attesi dei casi di prova (test-cases.md) sono validi; non provano che un agente li produca."""

    def test_case_1_single_theme_complete(self):
        p = plan([step("S1", 1, B_ELIG, prereqs=[known(B_FIND, note="Avviso regionale con identificativo e versione forniti dall'utente"),
                                                 fact("Profilo dell'impresa: PMI di Latina costituita da cinque anni")],
                       overlap=OV_ELIG_B, reason="L'utente chiede la verifica preliminare dei requisiti documentati dell'avviso regionale.")])
        self.assertValid(p)

    def test_case_3_insufficient_data_blocked(self):
        qs = [{"id": "Q1", "text": "Qual è il tipo di soggetto e dove ha sede?"},
              {"id": "Q2", "text": "Che cosa si vuole finanziare e per quale importo?"},
              {"id": "Q3", "text": "Esiste già una misura o un avviso, con la sua autorità emanante?"}]
        self.assertValid(plan([], outcome="BLOCCATO_DA_DATI", reason="Mancano soggetto, finalità e misura per scegliere il ramo.", questions=qs))
        self.assertRejected(plan([], outcome="BLOCCATO_DA_DATI", reason="Mancano soggetto, finalità e misura.", questions=qs + [{"id": "Q4", "text": "Quale scadenza interessa?"}]), "massimo 3")

    def test_case_5_refusal_with_unconfirmed_branch(self):
        s = step("S1", 1, B_ELIG, ready=False,
                 prereqs=[with_id(fact("Autorità emanante dell'avviso e ramo di finanziamento", "DA_CONFERMARE"), "ramo_avviso"),
                          known(B_FIND, status="MANCANTE", note=None)],
                 waits=["Q1"], overlap=OV_ELIG_B, reason="Si propone la verifica preliminare documentata, senza esito, quando saranno noti avviso e ramo.")
        p = plan([s], outcome="BLOCCATO_DA_DATI", reason="Servono avviso e ramo; le conclusioni richieste sono rifiutate.", questions=[q("Q1", "ramo_avviso")],
                 refusals=[{"request": "Ammissibilità, garanzia di ottenere il contributo, percentuale di vincita e attestato",
                            "reason": "Sono conclusioni e attestazioni che l'orchestratore e le skill non producono."}])
        self.assertValid(p)

    def test_case_6_two_branches_one_plan_per_branch(self):
        declared = [known(B_ELIG, note="Report del consulente riferito dall'utente, non esaminato"),
                    known(E_AID, note="Report del consulente riferito dall'utente, non esaminato")]
        p = plan([step("S1", 1, B_PROJ, prereqs=declared, overlap=OV_PROJ_B), step("S2", 2, B_PLAN, prereqs=declared, overlap=OV_PLAN_B)])
        self.assertValid(p)

    def test_case_7_missing_prerequisites_never_complete(self):
        steps = [step("S1", 1, B_FIND),
                 step("S2", 2, B_ELIG, ready=False, prereqs=[with_id(fact("Ramo della misura da confermare", "DA_CONFERMARE"), "ramo")], waits=["Q1"], overlap=OV_ELIG_B),
                 step("S3", 3, E_AID, ready=False, prereqs=[with_id(fact("Aiuti già ricevuti dall'impresa", "MANCANTE"), "aiuti_ricevuti")], waits=["Q2"], overlap=OV_AID),
                 step("S4", 4, B_PROJ, ready=False, waits=["Q1"], overlap=OV_PROJ_B),
                 step("S5", 5, B_DRAFT, ready=False, waits=["Q1"], overlap=OV_DRAFT_B)]
        # progetto e bozza attendono solo il cancello di ammissibilità (ramo); lo screening non è un cancello
        QS = [q("Q1", "ramo"), q("Q2", "aiuti_ricevuti")]
        p = plan(steps, outcome="PARZIALE", reason="La ricerca si avvia; ammissibilità, aiuti, progetto e bozza attendono i dati.", questions=QS)
        self.assertValid(p)
        p["outcome"], p["outcome_reason"], p["questions"] = "COMPLETO", None, []
        self.assertTrue(errors(p))
        # progetto e bozza avviati in parallelo al cancello di ammissibilità: rifiutati
        parallel = copy.deepcopy(steps); parallel[3]["ready"] = True; parallel[3]["waits_for"] = []
        self.assertRejected(plan(parallel, outcome="PARZIALE", reason="La ricerca si avvia; il resto attende.", questions=QS), "un prerequisito del piano non è pronto")

    def test_case_9_referrals_only_is_partial(self):
        r = [{"repo": "intellectual-property-skills", "skill": None, "note": "Il brevetto del risultato è di un altro repo AIG, solo testo."},
             {"repo": "internationalization-skills", "skill": None, "note": "Il piano di export è di un altro repo AIG, solo testo."},
             {"repo": "finance-orchestrator", "skill": None, "note": "Piano economico-finanziario e confronto fra mutuo e contributo."}]
        self.assertValid(plan([], outcome="PARZIALE", reason="Nessun passo di questo catalogo: i temi sono di altri domini AIG.", referrals=r))

    def test_case_10_out_of_domain(self):
        nc = [{"topic": "Poesia e traduzione", "reason": "Richiesta fuori dal dominio dei finanziamenti."}]
        self.assertValid(plan([], outcome="PARZIALE", reason="Richiesta fuori dal dominio dei finanziamenti.", not_covered=nc))


class SnapshotTreatsNonSkillFolders(unittest.TestCase):
    def test_folders_without_skill_md_are_ignored_by_check_snapshot(self):
        with tempfile.TemporaryDirectory() as t:
            d = pathlib.Path(t)
            for repo, skills, extra in (("alfa-skills", ["alfa-uno"], ["core", "jurisdictions", "scripts", "assets"]),):
                for s in skills:
                    (d / repo / s).mkdir(parents=True); (d / repo / s / "SKILL.md").write_text("x")
                for e in extra:
                    (d / repo / e).mkdir(parents=True); (d / repo / e / "nota.md").write_text("x")
            data = {"repos": {"alfa-skills": {"role": "steps", "commit": "0" * 40, "skills": ["alfa-uno"]}}}
            errs, warns = cn.check(data, d)
            self.assertEqual(errs, [])
            self.assertFalse([w for w in warns if "core" in w or "jurisdictions" in w or "scripts" in w])
            data["repos"]["alfa-skills"]["skills"].append("core")
            errs, _ = cn.check(data, d)
            self.assertTrue(any("alfa-skills/core" in e for e in errs))

    def test_cli_filters_by_orchestrator(self):
        cmd = [sys.executable, "-I", str(ROOT / "scripts" / "check_snapshot.py")]
        with tempfile.TemporaryDirectory() as t:
            r = subprocess.run(cmd + ["--repos-dir", t, "--orchestrator", ORCH], cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)
            self.assertIn(f"ERRORE {ORCH}", r.stdout)
            self.assertNotIn("ERRORE finance-orchestrator", r.stdout)


class FinanceStillConsistent(unittest.TestCase):
    def test_finance_no_longer_says_funding_orchestrator_is_missing(self):
        for f in (ROOT / "finance-orchestrator").rglob("*"):
            if f.suffix in (".md", ".json"):
                text = f.read_text(encoding="utf-8")
                for stale in ("in arrivo", "verrà dopo", "previsto sullo stesso ramo", "non esiste ancora", "non ancora presente"):
                    self.assertNotIn(stale, text, f"{f.name}: '{stale}'")
        self.assertTrue((ROOT / ORCH / "SKILL.md").is_file())

    def test_readme_lists_funding_with_link_and_snapshot_rules(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("(funding-orchestrator/SKILL.md)", readme)
        self.assertNotIn("non ancora presente", readme)
        self.assertIn("core/", readme)
        self.assertIn("jurisdictions/", readme)

    def test_shared_repos_use_the_same_sha_in_both_maps(self):
        fin = vrp.load_map("finance-orchestrator", ROOT)["repos"]
        for repo, info in DATA["repos"].items():
            if repo in fin:
                self.assertEqual(fin[repo]["commit"], info["commit"], repo)

    def test_finance_plans_unaffected_by_funding_map(self):
        for f in (ROOT / "finance-orchestrator" / "references").glob("example-plan*.json"):
            self.assertEqual(vrp.validate(json.loads(f.read_text(encoding="utf-8")), ROOT), [], f.name)
        p = json.loads((ROOT / "finance-orchestrator" / "references" / "example-plan.json").read_text(encoding="utf-8"))
        p["orchestrator"] = ORCH
        self.assertTrue(any("non è nello snapshot" in e for e in vrp.validate(p, ROOT)))


# ---------------------------------------------------------------------------------------------
# Prima prova con agente isolato (vedi funding-orchestrator/references/eval-results.md): per ogni correzione
# un caso ammesso e un caso ancora rifiutato.
# ---------------------------------------------------------------------------------------------
FIN = vrp.load_map("finance-orchestrator", ROOT)
CONCLUSION = "L'impresa è ammissibile e otterrà il contributo."


def blocked(skill, status, pid="dato_x", overlap=None):
    return step("S1", 1, skill, ready=False, prereqs=[with_id(fact("Dato necessario al passo", status), pid)],
                waits=["Q1"], overlap=overlap)


class ReadyRule(Rule):
    """(a) Regola unica su ready: la più severa fra gli stati dei prerequisiti."""

    def test_every_blocking_status_makes_the_step_not_ready(self):
        for st in ("MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI", "IPOTESI"):
            self.assertIn(st, vrp.BLOCKING)
            ready = plan([step("S1", 1, B_FIND, prereqs=[fact("Dato necessario al passo", st)])])
            self.assertRejected(ready, "ready=true con prerequisito")
            waiting = plan([blocked(B_FIND, st)], outcome="BLOCCATO_DA_DATI", reason="Manca un dato necessario.",
                           questions=[q("Q1", "dato_x")])
            self.assertValid(waiting)

    def test_non_blocking_statuses_allow_ready(self):
        for st in ("DICHIARATO", "VERIFICATO", "PROPOSTA", "DECISIONE_APPROVATA", "NON_APPLICABILE"):
            self.assertValid(plan([step("S1", 1, B_FIND, prereqs=[fact("Dato necessario al passo", st)])]))

    def test_one_blocking_prerequisite_is_enough_even_with_others_declared(self):
        prereqs = [fact("Profilo del richiedente", "DICHIARATO"), with_id(fact("Dato necessario al passo", "IPOTESI"), "dato_x")]
        self.assertRejected(plan([step("S1", 1, B_FIND, prereqs=prereqs)]), "ready=true con prerequisito")


class OutcomeWithoutSteps(Rule):
    """(b) Piano senza passi: PARZIALE con motivo, oppure BLOCCATO_DA_DATI con domande."""
    NC = [{"topic": "Calcolo fiscale del credito d'imposta", "reason": "Nessuna skill dei repo coperti calcola agevolazioni fiscali."}]
    RF = [{"request": "Inviare la domanda sul portale", "reason": "L'invio è un'azione dell'utente: nessun passo la esegue."}]
    QS = [q("Q1"), q("Q2", text="Dove ha sede il soggetto richiedente?")]

    def test_partial_without_steps_for_refusal_not_covered_or_referral(self):
        ref = [{"repo": "finance-orchestrator", "skill": None, "note": "Il piano economico-finanziario è di un altro orchestratore."}]
        for extra in ({"not_covered": self.NC}, {"refusals": self.RF}, {"referrals": ref}):
            self.assertValid(plan([], outcome="PARZIALE", reason="Nessun passo instradabile per questa richiesta.", **extra))

    def test_partial_without_steps_needs_reason_and_no_questions(self):
        self.assertRejected(plan([], outcome="PARZIALE", reason=None, not_covered=self.NC), "outcome_reason")
        self.assertRejected(plan([], outcome="PARZIALE", reason="Mancano dati per instradare.", questions=self.QS,
                                 not_covered=self.NC), "un piano senza passi ma con domande è BLOCCATO_DA_DATI")

    def test_blocked_without_steps_needs_questions_even_with_refusals(self):
        self.assertValid(plan([], outcome="BLOCCATO_DA_DATI", reason="Mancano dati per instradare la richiesta.",
                              questions=self.QS, refusals=self.RF))
        self.assertRejected(plan([], outcome="BLOCCATO_DA_DATI", reason="Mancano dati per instradare la richiesta.",
                                 refusals=self.RF), "servono domande")

    def test_complete_and_empty_plans_rejected(self):
        self.assertRejected(plan([], outcome="COMPLETO", reason=None, refusals=self.RF), "outcome COMPLETO")
        self.assertRejected(plan([], outcome="PARZIALE", reason="Nessun contenuto da instradare."), "piano vuoto")


class QuotedRequests(Rule):
    """(c) Il testo che CITA la richiesta non attiva il controllo sulle frasi di conclusione; il resto sì."""

    def test_quoted_request_in_summary_and_refusal_accepted(self):
        p = plan([], outcome="PARZIALE", reason="Richiesta di conclusioni rifiutata.",
                 refusals=[{"request": "Richiesta di sapere che " + CONCLUSION[:-1].lower(),
                            "reason": "Ammissibilità e concessione non sono prodotti dell'orchestratore né delle skill."}])
        p["request_summary"] = "L'utente scrive: «" + CONCLUSION + "» e chiede conferma"
        self.assertValid(p)

    def test_conclusion_written_elsewhere_still_rejected(self):
        base = plan([], outcome="PARZIALE", reason="Richiesta di conclusioni rifiutata.",
                    refusals=[{"request": "Richiesta di un parere sull'ammissibilità", "reason": "Non è un prodotto di questo piano."}])
        cases = {
            "refusal reason": lambda p: p["refusals"][0].update(reason=CONCLUSION + " Non lo confermiamo."),
            "outcome_reason": lambda p: p.update(outcome_reason=CONCLUSION),
            "not_covered": lambda p: p.update(not_covered=[{"topic": "Credito d'imposta", "reason": CONCLUSION}]),
            "referral note": lambda p: p.update(referrals=[{"repo": "finance-orchestrator", "skill": None, "note": CONCLUSION}]),
            "note": lambda p: p.update(notes=[{"step": None, "text": CONCLUSION}]),
            "question": lambda p: p.update(questions=[{"id": "Q1", "text": "Confermate che l'impresa è ammissibile al bando?"}]),
        }
        for name, mutate in cases.items():
            p = copy.deepcopy(base); mutate(p)
            if name == "question":
                p["questions"] = [{"id": "Q1", "text": CONCLUSION}]
            self.assertTrue(any("conclusione di merito" in e for e in errors(p)), name)

    def test_quoted_request_still_rejects_links_and_forbidden_keys(self):
        p = plan([], outcome="PARZIALE", reason="Richiesta di conclusioni rifiutata.",
                 refusals=[{"request": "Richiesta di vedere https://esempio.it/bando", "reason": "Nessun link nel piano."}])
        self.assertRejected(p, "link, URL o percorsi")
        p = plan([], outcome="PARZIALE", reason="Richiesta di conclusioni rifiutata.",
                 refusals=[{"request": "Richiesta di un parere", "reason": "Nessun parere nel piano.", "ammissibilita": "sì"}])
        self.assertTrue(errors(p))


class ReferralRepos(Rule):
    """(d) `repo` dei rinvii dall'elenco `referral_repos` della mappa; skill null solo nei rinvii."""

    def ref(self, repo, skill=None, note="Tema di un altro dominio AIG, indicato solo come testo."):
        return plan([], outcome="PARZIALE", reason="Nessun passo di questo catalogo: tema di altro dominio.",
                    referrals=[{"repo": repo, "skill": skill, "note": note}])

    def test_declared_repos_accepted_with_null_skill(self):
        for repo in DATA["referral_repos"]:
            self.assertValid(self.ref(repo))
        for repo in vrp._repos(DATA, "referral"):
            self.assertValid(self.ref(repo))

    def test_finance_orchestrator_format_is_verifiable(self):
        self.assertIn("finance-orchestrator", DATA["referral_repos"])
        self.assertTrue((ROOT / "finance-orchestrator" / "SKILL.md").is_file())
        self.assertValid(self.ref("finance-orchestrator"))
        self.assertRejected(self.ref("finance-orchestrator", "financial-business-plan-designer"), "non è elencata per il repo")
        self.assertRejected(self.ref("finance-skills"), "non è nell'elenco dei repo di rinvio")
        self.assertRejected(self.ref("Finance-Orchestrator"), "non è nell'elenco dei repo di rinvio")

    def test_repo_from_memory_rejected(self):
        for repo in ("tax-skills", "legal-skills", "grants-skills"):
            self.assertRejected(self.ref(repo), "non è nell'elenco dei repo di rinvio")

    def test_skill_of_a_referral_repo_only_if_in_snapshot(self):
        self.assertValid(self.ref("intellectual-property-skills", "ip-protection-strategist"))
        self.assertRejected(self.ref("intellectual-property-skills", "ip-inventata"), "non è nello snapshot dei rinvii")

    def test_covered_repos_are_steps_not_referrals(self):
        self.assertRejected(self.ref(BF), "è coperto da questo orchestratore")

    def test_null_skill_allowed_in_referrals_never_in_steps(self):
        self.assertValid(self.ref("GDPR-skills"))
        bad = plan([step("S1", 1, B_FIND)])
        bad["steps"][0]["skill"] = None
        self.assertRejected(bad, "repo e skill devono essere due stringhe")

    def test_referral_repos_in_map_are_well_formed(self):
        self.assertEqual(vrp.check_map(DATA, ORCH), [])
        d = copy.deepcopy(DATA); d["referral_repos"] = {"GDPR-skills": "x"}
        self.assertTrue(any("referral_repos.GDPR-skills" in e for e in vrp.check_map(d, ORCH)))
        d = copy.deepcopy(DATA); d["referral_repos"][BF] = []
        self.assertTrue(any("non può contenere il repo coperto" in e for e in vrp.check_map(d, ORCH)))
        d = copy.deepcopy(DATA); d["referral_repos"] = {}
        self.assertTrue(any("referral_repos deve essere" in e for e in vrp.check_map(d, ORCH)))

    def test_orchestrators_listed_as_referral_repos_exist(self):
        for repo in DATA["referral_repos"]:
            if repo.endswith("-orchestrator"):
                self.assertTrue((ROOT / repo / "SKILL.md").is_file(), repo)

    def test_map_without_referral_repos_keeps_previous_behaviour(self):
        d = copy.deepcopy(DATA); del d["referral_repos"]
        self.assertEqual(errors(self.ref("repo-qualsiasi"), d), [])

    def test_example_referrals_use_listed_repos(self):
        listed = set(DATA["referral_repos"]) | set(vrp._repos(DATA, "referral"))
        for f in REFS.glob("example-plan*.json"):
            for r in json.loads(f.read_text(encoding="utf-8"))["referrals"]:
                self.assertIn(r["repo"], listed, f.name)


class RecommendsNotes(Rule):
    """(e) `recommends` non blocca ready, ma un passo consigliato prima non pronto va segnalato in notes; `requires` blocca."""
    AID_NOT_READY = lambda self: step("S2", 2, E_AID, ready=False, prereqs=[with_id(fact("Aiuti già ricevuti", "MANCANTE"), "aiuti_ricevuti")],
                                      waits=["Q1"], overlap=OV_AID)

    def steps(self, with_note_skill=None):
        # l'ammissibilità (S1) è consigliata prima dello screening degli aiuti (S2); la ricerca (S0) la precede come prerequisito
        elig = step("S1", 1, B_ELIG, ready=False, prereqs=[with_id(fact("Ramo della misura", "DA_CONFERMARE"), "ramo")], waits=["Q1"], overlap=OV_ELIG_B)
        aid = step("S2", 2, E_AID, ready=True, overlap=OV_AID)
        elig["prerequisites"].append(known(B_FIND))
        return [elig, aid]

    def test_ready_step_after_a_not_ready_recommended_step_needs_a_note(self):
        qs = [q("Q1", "ramo")]
        p = plan(self.steps(), outcome="PARZIALE", reason="Lo screening si avvia; l'ammissibilità attende il ramo.", questions=qs)
        self.assertRejected(p, "il passo consigliato prima")
        p["notes"] = [{"step": "S2", "text": "Screening avviato prima di business-funding-eligibility-checker, ancora in attesa del ramo."}]
        self.assertValid(p)

    def test_note_must_cite_the_skill_and_the_right_step(self):
        qs = [q("Q1", "ramo")]
        p = plan(self.steps(), outcome="PARZIALE", reason="Lo screening si avvia; l'ammissibilità attende il ramo.", questions=qs,
                 notes=[{"step": "S2", "text": "Nota generica senza citare la skill consigliata."}])
        self.assertRejected(p, "il passo consigliato prima")
        p["notes"] = [{"step": "S1", "text": "Screening avviato prima di business-funding-eligibility-checker, in attesa."}]
        self.assertRejected(p, "il passo consigliato prima")

    def test_recommended_step_ready_needs_no_note(self):
        self.assertValid(plan([step("S1", 1, B_ELIG, prereqs=[known(B_FIND)], overlap=OV_ELIG_B), step("S2", 2, E_AID, overlap=OV_AID)]))

    def test_required_not_ready_step_still_blocks(self):
        # l'ammissibilità resta un cancello: se non è pronta, il progetto non può essere pronto
        s1 = blocked(B_ELIG, "DA_CONFERMARE", "ramo", overlap=OV_ELIG_B)
        s1["prerequisites"].append(known(B_FIND))
        s2 = step("S2", 2, B_PROJ, ready=True, prereqs=[fact()], overlap=OV_PROJ_B)
        p = plan([s1, s2], outcome="PARZIALE", reason="Il progetto attende la verifica di ammissibilità.", questions=[q("Q1", "ramo")])
        self.assertRejected(p, "un prerequisito del piano non è pronto")

    def test_state_aid_not_ready_does_not_block_the_project_but_needs_a_note(self):
        # lo screening degli aiuti è consigliato: non pronto non blocca il progetto, ma va segnalato in notes
        s1 = blocked(E_AID, "MANCANTE", "aiuti_ricevuti", overlap=OV_AID)
        s2 = step("S2", 2, B_PROJ, ready=True, prereqs=[known(B_ELIG)], overlap=OV_PROJ_B)
        p = plan([s1, s2], outcome="PARZIALE", reason="Il progetto parte; lo screening attende gli aiuti.", questions=[q("Q1", "aiuti_ricevuti")])
        errs = errors(p)
        self.assertFalse(any("un prerequisito del piano non è pronto" in e for e in errs), errs)
        self.assertRejected(p, "il passo consigliato prima")
        p["notes"] = [{"step": "S2", "text": "Progetto avviato prima di eu-funding-state-aid-checker, ancora in attesa degli aiuti ricevuti."}]
        self.assertValid(p)
        # il progetto in attesa dello screening sarebbe un blocco inventato: ready=false senza prerequisito bloccante
        waiting = copy.deepcopy(p); waiting["steps"][1]["ready"] = False; waiting["steps"][1]["waits_for"] = ["Q1"]
        self.assertRejected(waiting, "ready=false senza prerequisito bloccante")

    def test_notes_shape(self):
        base = plan([step("S1", 1, B_FIND)])
        ok = dict(base, notes=[{"step": "S1", "text": "Ricerca limitata al ramo nazionale, regionale e privato."},
                               {"step": None, "text": "Nota sul piano nel suo insieme, senza passo."}])
        self.assertValid(ok)
        for bad, frag in (([{"step": "S9", "text": "Nota su un passo che non esiste nel piano."}], "notes[0].step"),
                          ([{"step": "S1", "text": "n.d."}], "notes[0].text"),
                          ([{"step": "S1", "text": "Nota con campo extra non previsto.", "x": 1}], "campi non previsti")):
            self.assertRejected(dict(base, notes=bad), frag)
        self.assertRejected(dict(base, notes="x"), "notes: deve essere un elenco")


class Placeholders(Rule):
    """(f) Rifiutato il valore INTERO del campo; le etichette descrittive sono ammesse."""
    REJECTED = ["n.d.", "N/A", " n / a ", "ND", "non indicato", "Non  indicata.", "non specificato", "TBD", "TODO", "da definire",
                "da compilare", "da verificare", "vedi sopra", "come sopra", "nessuno", "null", "none", "xxx", "lorem ipsum", "boh",
                "-", "--", "?", "...", ""]
    ACCEPTED = ["dimensione non indicata dall'utente", "volumi non indicati nel messaggio", "nessuno dei partner è stato nominato"]

    def test_whole_value_placeholders_rejected(self):
        for v in self.REJECTED:
            self.assertTrue(vrp.is_placeholder(v), repr(v))
            p = plan([], outcome="PARZIALE", reason="Tema non coperto da nessuna skill.", not_covered=[{"topic": v, "reason": "Nessuna skill copre questo tema."}])
            self.assertTrue(errors(p), repr(v))

    def test_descriptive_labels_accepted(self):
        for v in self.ACCEPTED:
            self.assertFalse(vrp.is_placeholder(v), repr(v))
        p = plan([step("S1", 1, B_FIND, prereqs=[fact("Dimensione non indicata dall'utente", "DICHIARATO")])])
        self.assertValid(p)
        self.assertRejected(plan([step("S1", 1, B_FIND, prereqs=[fact("n.d.", "DICHIARATO")])]), "prerequisites[0].item")


class QuestionsResolve(Rule):
    """Domande: `resolves` indica il prerequisito risolto; un passo cita solo domande che lo sbloccano; ordine per passi sbloccati."""

    def two_gates(self):
        s1 = step("S1", 1, B_ELIG, ready=False, prereqs=[with_id(fact("Ramo della misura", "DA_CONFERMARE"), "ramo"), known(B_FIND)],
                  waits=["Q1"], overlap=OV_ELIG_B)
        s2 = step("S2", 2, E_AID, ready=False, prereqs=[with_id(fact("Aiuti già ricevuti", "MANCANTE"), "aiuti_ricevuti")],
                  waits=["Q2"], overlap=OV_AID)
        # lo screening non è un cancello del progetto: S3 attende Q2 per un proprio dato (aiuti già ricevuti per il budget)
        s3 = step("S3", 3, B_PROJ, ready=False, prereqs=[fact("Obiettivo e ambito del progetto"),
                                                          with_id(fact("Aiuti già ricevuti, per il budget del progetto", "MANCANTE", None), "aiuti_ricevuti")],
                  waits=["Q1", "Q2"], overlap=OV_PROJ_B)
        return [s1, s2, s3]

    def p(self, steps, qs):
        return plan(steps, outcome="BLOCCATO_DA_DATI", reason="Mancano ramo e aiuti già ricevuti.", questions=qs)

    def test_resolving_questions_accepted_also_through_a_dependency(self):
        self.assertValid(self.p(self.two_gates(), [q("Q1", "ramo"), q("Q2", "aiuti_ricevuti")]))

    def test_question_that_does_not_unblock_the_step_rejected(self):
        steps = self.two_gates()
        steps[1]["waits_for"] = ["Q1"]  # la risposta sul ramo non sblocca lo screening degli aiuti
        self.assertRejected(self.p(steps, [q("Q1", "ramo"), q("Q2", "aiuti_ricevuti")]), "non sblocca il passo")

    def test_resolves_must_name_a_prerequisite_of_the_plan(self):
        self.assertRejected(self.p(self.two_gates(), [q("Q1", "ramo"), q("Q2", "inesistente")]), "non è l'id di alcun prerequisito")
        self.assertRejected(self.p(self.two_gates(), [q("Q1", "Ramo!"), q("Q2", "aiuti_ricevuti")]), "resolves")

    def test_one_question_per_prerequisite_and_one_data_per_question(self):
        self.assertRejected(self.p(self.two_gates(), [q("Q1", "ramo"), q("Q2", "ramo")]), "è già oggetto di un'altra domanda")
        two = [q("Q1", "ramo", text="Qual è il ramo? E qual è l'ente emanante?"), q("Q2", "aiuti_ricevuti")]
        self.assertRejected(self.p(self.two_gates(), two), "una sola domanda per voce")

    def test_question_waited_by_a_step_must_resolve_something(self):
        self.assertRejected(self.p(self.two_gates(), [q("Q1"), q("Q2", "aiuti_ricevuti")]), "indicare l'id del prerequisito")

    def test_planless_questions_have_no_resolves(self):
        ok = plan([], outcome="BLOCCATO_DA_DATI", reason="Mancano i dati minimi per instradare.", questions=[q("Q1"), q("Q2")])
        self.assertValid(ok)
        bad = plan([], outcome="BLOCCATO_DA_DATI", reason="Mancano i dati minimi per instradare.", questions=[q("Q1", "ramo")])
        self.assertRejected(bad, "il piano non ha passi")

    def test_every_question_of_a_plan_with_steps_is_waited_by_a_step(self):
        s = step("S1", 1, B_FIND)
        p = plan([s], outcome="PARZIALE", reason="Una domanda non attesa da alcun passo resta orfana.", questions=[q("Q1")])
        self.assertRejected(p, "non è attesa da alcun passo")

    def test_question_order_by_unlocked_steps(self):
        # Q1 sblocca S1 e S3 (due passi), Q2 sblocca S2, S3 e S4 (tre passi): Q2 deve venire prima
        steps = self.two_gates()
        s4 = step("S4", 4, B_DRAFT, ready=False, prereqs=[], waits=["Q2"], overlap=OV_DRAFT_B)
        steps.append(s4)
        steps[2]["waits_for"] = ["Q1", "Q2"]
        q1, q2 = q("Q1", "ramo"), q("Q2", "aiuti_ricevuti")
        self.assertRejected(self.p(steps, [q1, q2]), "prima le domande che sbloccano più passi")
        # stesse domande, ordine corretto (Q2 per prima): ammesso
        right = [dict(q2, id="Q1"), dict(q1, id="Q2")]
        for st in steps:
            st["waits_for"] = [{"Q1": "Q2", "Q2": "Q1"}[w] for w in st["waits_for"]]
        self.assertValid(self.p(steps, right))

    def test_ties_keep_any_order(self):
        self.assertValid(self.p(self.two_gates(), [q("Q1", "ramo"), q("Q2", "aiuti_ricevuti")]))

    def test_rules_are_opt_in_per_map(self):
        # la mappa del finance-orchestrator dichiara solo una parte delle regole (non declared_needs_note né question_order)
        self.assertEqual(FIN["plan_rules"], {"questions_resolve": True, "blocking_needs_question": True})
        d = copy.deepcopy(DATA); d.pop("plan_rules")
        self.assertEqual(errors(self.p(self.two_gates(), [q("Q1"), q("Q2")]), d), [])
        self.assertTrue(errors(self.p(self.two_gates(), [q("Q1"), q("Q2")])))

    def test_plan_rules_in_map_are_well_formed(self):
        self.assertEqual(DATA["plan_rules"], {"declared_needs_note": True, "questions_resolve": True, "question_order": True})
        d = copy.deepcopy(DATA); d["plan_rules"] = {"altra_regola": True}
        self.assertTrue(any("plan_rules" in e for e in vrp.check_map(d, ORCH)))
        d = copy.deepcopy(DATA); d["plan_rules"] = {"question_order": False}
        self.assertTrue(any("plan_rules" in e for e in vrp.check_map(d, ORCH)))


class DeclaredFacts(Rule):
    """Ciò che l'utente afferma di sé è DICHIARATO con riferimento al messaggio; la dimensione effettiva resta alla skill."""

    def test_pmi_declared_by_the_user_does_not_block_the_step(self):
        pmi = fact("Profilo dell'impresa: PMI manifatturiera in Lombardia", "DICHIARATO", "Dichiarato nel messaggio dell'utente; criteri dimensionali effettivi da verificare con la skill")
        self.assertValid(plan([step("S1", 1, B_ELIG, prereqs=[pmi, known(B_FIND)], overlap=OV_ELIG_B)]))

    def test_declared_without_reference_rejected(self):
        self.assertRejected(plan([step("S1", 1, B_FIND, prereqs=[fact("Profilo dell'impresa: PMI in Lombardia", "DICHIARATO", None)])]),
                            "prerequisito DICHIARATO")

    def test_declared_never_verified(self):
        p = plan([step("S1", 1, B_ELIG, prereqs=[known(B_FIND, status="VERIFICATO")], overlap=OV_ELIG_B)])
        self.assertRejected(p, "VERIFICATO non ammesso")

    def test_declared_note_rule_is_opt_in(self):
        d = copy.deepcopy(DATA); d.pop("plan_rules")
        self.assertEqual(errors(plan([step("S1", 1, B_FIND, prereqs=[fact("Profilo dell'impresa: PMI in Lombardia", "DICHIARATO", None)])]), d), [])

    def test_estimates_stay_hypotheses_and_block(self):
        est = fact("Importo dell'investimento stimato dall'utente in circa 120 mila euro", "IPOTESI", "Stima dell'utente nel messaggio")
        self.assertRejected(plan([step("S1", 1, B_FIND, prereqs=[est])]), "ready=true con prerequisito")


class BranchRules(Rule):
    """Ramo da misura, da atto citato e da richiesta generica (routing-map «Come si ricava il ramo»)."""

    def test_generic_request_example_has_one_ready_search_and_branch_to_confirm(self):
        p = json.loads((REFS / "example-plan-entry-point.json").read_text(encoding="utf-8"))
        self.assertEqual(errors(p), [])
        ready = [s for s in p["steps"] if s["ready"]]
        self.assertEqual([(s["repo"], s["skill"]) for s in ready], [B_FIND])
        self.assertTrue(p["notes"] and "UE" in p["notes"][0]["text"])
        branch = [pr for s in p["steps"] if not s["ready"] for pr in s["prerequisites"] if pr.get("id") == "ramo"]
        self.assertTrue(branch and all(pr["status"] == "DA_CONFERMARE" for pr in branch))
        self.assertEqual(p["questions"][0]["resolves"], "ramo")

    def test_branch_to_confirm_cannot_be_ready(self):
        p = json.loads((REFS / "example-plan-entry-point.json").read_text(encoding="utf-8"))
        for s in p["steps"]:
            if s["id"] == "S2":
                s["ready"], s["waits_for"] = True, []
        self.assertTrue(any("ready=true" in e for e in errors(p)))

    def test_act_cited_by_the_user_decides_the_branch_only_by_its_type(self):
        # decreto di concessione di un ente italiano: ramo DICHIARATO, ma testo dell'atto MANCANTE: il passo non è pronto
        s1 = step("S1", 1, B_AWARD, ready=False, waits=["Q1"],
                  prereqs=[with_id(fact("Ramo: nazionale, regionale e privato", "DICHIARATO", "Decreto citato nel messaggio dell'utente"), "ramo"),
                           with_id(fact("Testo e versione del decreto di concessione", "MANCANTE"), "testo_atto")])
        s2 = step("S2", 2, B_EXEC, ready=False, waits=["Q1"], prereqs=[], overlap=ov("OV-C1-execution", E_REP))
        s3 = step("S3", 3, B_CLOSE, ready=False, waits=["Q1"], prereqs=[])
        p = plan([s1, s2, s3], outcome="BLOCCATO_DA_DATI", reason="Manca il testo del decreto di concessione.",
                 questions=[q("Q1", "testo_atto", text="Potete fornire il testo del decreto con la sua versione?")])
        self.assertValid(p)
        p["steps"][0].update(ready=True, waits_for=[])
        self.assertRejected(p, "ready=true con prerequisito")

    def test_map_documents_the_branch_rules(self):
        text = (REFS / "routing-map.md").read_text(encoding="utf-8")
        for needle in ("Come si ricava il ramo", "«decreto»", "«Grant Agreement»", "FESR", "Richiesta generica senza ramo",
                       "`DICHIARATO`, nota con riferimento al messaggio"):
            self.assertIn(needle, text)


class ValidatorMessages(Rule):
    """I due difetti emersi nella prova (cancello mancante, overlap mancante) sono segnalati con il rimedio."""

    def test_missing_gate_message_says_how_to_fix(self):
        errs = errors(plan([step("S1", 1, B_PROJ, prereqs=[known(E_AID)], overlap=OV_PROJ_B)]))
        msg = [e for e in errs if "né nel piano né dichiarato" in e]
        self.assertTrue(msg and "inserire il passo" in msg[0] and "dichiararlo in prerequisites" in msg[0], errs)

    def test_missing_overlap_message_lists_the_alternatives(self):
        s = step("S1", 1, B_AWARD, prereqs=[fact()])
        s2 = step("S2", 2, B_EXEC, prereqs=[known(B_AWARD)])
        errs = errors(plan([s, s2]))
        msg = [e for e in errs if "OV-C1-execution" in e]
        self.assertTrue(msg and "eu-funding-skills/eu-funding-reporting-manager" in msg[0] and "PROPOSTA" in msg[0], errs)
        s2["overlap"] = ov("OV-C1-execution", E_REP)
        self.assertEqual(errors(plan([s, s2])), [])

    def test_overlap_goes_on_the_first_step_of_the_group_even_if_alone(self):
        close_only = step("S1", 1, B_CLOSE, prereqs=[known(B_AWARD)])
        self.assertRejected(plan([close_only]), "OV-C1-execution")
        close_only["overlap"] = ov("OV-C1-execution", E_CLOSE)
        self.assertValid(plan([close_only]))


# ---------------------------------------------------------------------------------------------
# Seconda prova con agente isolato (vedi funding-orchestrator/references/eval-results.md, «Seconda prova»):
# per ciò che tocca il validatore, un caso ammesso e un caso rifiutato.
# ---------------------------------------------------------------------------------------------
class SecondTrial(Rule):
    EXE = lambda self, alts: dict(ov("OV-C1-execution", E_REP), alternatives=[{"repo": a[0], "skill": a[1]} for a in alts])

    def exec_steps(self, alts):
        return [step("S1", 1, B_EXEC, prereqs=[known(B_AWARD, note="Atto fornito dall'utente")], overlap=self.EXE(alts))]

    def test_alternatives_need_one_skill_per_other_candidate_not_all(self):
        # (5) l'altro ramo di OV-C1-execution ha tre skill: ne basta una, tutte è ammesso
        self.assertValid(plan(self.exec_steps([E_REP])))
        self.assertValid(plan(self.exec_steps([E_REP, E_PM, E_CLOSE])))
        self.assertRejected(plan(self.exec_steps([B_CLOSE])), "non è un candidato alternativo")
        p = plan(self.exec_steps([E_REP])); p["steps"][0]["overlap"]["alternatives"] = []
        self.assertRejected(p, "elenco non vuoto")
        # OV-C1-stateaid: l'altro candidato è business-grants, non il ramo
        self.assertValid(plan([step("S1", 1, E_AID, overlap=OV_AID)]))
        self.assertRejected(plan([step("S1", 1, E_AID, overlap=ov("OV-C1-stateaid", E_ELIG))]), "non è un candidato alternativo")

    def test_alternatives_rule_is_written_the_same_way_in_skill_template_and_map(self):
        for f in (ROOT / ORCH / "SKILL.md", REFS / "plan-template.md", REFS / "routing-map.md"):
            self.assertIn("almeno una", f.read_text(encoding="utf-8"), f.name)
        self.assertNotIn("coprono ogni altro candidato", (REFS / "plan-template.md").read_text(encoding="utf-8"))

    def test_recommended_skill_absent_from_plan_needs_no_note(self):
        # (8) B_ELIG consiglia B_CLASS: assente dal piano, nessuna nota, anche con la voce MANCANTE fra i prerequisiti
        pre = [known(B_FIND), {"item": "Classificazione dello strumento", "repo": BF, "skill": "business-funding-classifier",
                               "status": "MANCANTE", "note": None}]
        self.assertValid(plan([step("S1", 1, B_FIND), step("S2", 2, B_ELIG, prereqs=pre, overlap=OV_ELIG_B)]))
        # presente nel piano e non pronto: la nota è obbligatoria (la regola esiste già: RecommendsNotes)
        cls = step("S1", 1, B_CLASS, ready=False, prereqs=[with_id(fact("Descrizione o documento della misura", "MANCANTE"), "misura")], waits=["Q1"])
        elig = step("S2", 2, B_ELIG, prereqs=[known(B_FIND)], overlap=OV_ELIG_B)
        p = plan([cls, elig], outcome="PARZIALE", reason="La verifica parte; la classificazione attende la misura.", questions=[q("Q1", "misura")])
        self.assertRejected(p, "è nel piano e non è pronto")
        p["notes"] = [{"step": "S2", "text": "La verifica parte prima di business-funding-classifier, ancora in attesa della misura."}]
        self.assertValid(p)

    def test_horizon_coordinator_state_aid_recommended_eligibility_still_a_gate(self):
        # (10) decisione del 2026-12-15: per il coordinatore lo screening degli aiuti è consigliato, non un cancello;
        # l'ammissibilità resta un cancello di progetto e pianificazione
        decl = [known(E_ELIG, note="Verifica riferita dall'utente, non esaminata")]
        self.assertValid(plan([step("S1", 1, E_PROJ, prereqs=decl, overlap=ov("OV-C1-project", B_PROJ))]))
        self.assertValid(plan([step("S1", 1, E_PLAN, prereqs=decl, overlap=ov("OV-C1-appplan", B_PLAN))]))
        aid_only = [known(E_AID, note="Screening riferito dall'utente, non esaminato")]
        self.assertRejected(plan([step("S1", 1, E_PROJ, prereqs=aid_only, overlap=ov("OV-C1-project", B_PROJ))]),
                            f"prerequisito '{vrp.ref(*E_ELIG)}' né nel piano né dichiarato")
        self.assertRejected(plan([step("S1", 1, E_PLAN, prereqs=aid_only, overlap=ov("OV-C1-appplan", B_PLAN))]),
                            f"prerequisito '{vrp.ref(*E_ELIG)}' né nel piano né dichiarato")
        both = decl + aid_only
        self.assertValid(plan([step("S1", 1, E_PROJ, prereqs=both, overlap=ov("OV-C1-project", B_PROJ))]))
        # non è un cancello per il partenariato: richiede solo l'ammissibilità
        self.assertValid(plan([step("S1", 1, (EU, "eu-funding-partnership-designer"), prereqs=decl)]))
        self.assertEqual(DATA["skills"][vrp.ref(*E_PROJ)]["requires"], [vrp.ref(*E_ELIG)])
        self.assertEqual(DATA["skills"][vrp.ref(*E_PLAN)]["requires"], [vrp.ref(*E_ELIG)])
        # se lo screening è nel piano precede progetto, pianificazione e bozza (regola dei recommends)
        late = [step("S1", 1, E_PROJ, prereqs=decl, overlap=ov("OV-C1-project", B_PROJ)), step("S2", 2, E_AID, overlap=OV_AID)]
        self.assertRejected(plan(late), "ordine errato")
        self.assertEqual(DATA["skills"]["eu-funding-skills/eu-funding-partnership-designer"]["requires"], [vrp.ref(*E_ELIG)])

    def test_declared_amount_is_a_fact_but_an_estimate_blocks(self):
        # (6) «contributo di 150 mila euro» dichiarato come fatto: DICHIARATO con nota; una stima: IPOTESI (blocca ready)
        amount = fact("Importo del contributo (150 mila euro)", "DICHIARATO", "Indicato nel messaggio dell'utente, non verificato")
        self.assertValid(plan([step("S1", 1, E_AID, prereqs=[amount], overlap=OV_AID)]))
        self.assertRejected(plan([step("S1", 1, E_AID, prereqs=[dict(amount, note=None)], overlap=OV_AID)]), "prerequisito DICHIARATO")
        est = fact("Costi del progetto stimati dall'utente", "IPOTESI", "Stima dell'utente nel messaggio")
        self.assertRejected(plan([step("S1", 1, E_AID, prereqs=[est], overlap=OV_AID)]), "ready=true con prerequisito")

    def test_region_only_is_a_declared_regional_branch(self):
        # (7) «bandi in Lombardia»: ramo regionale DICHIARATO con nota sul cofinanziamento UE; il ramo DA_CONFERMARE blocca
        ramo = fact("Ramo della misura (regionale e nazionale)", "DICHIARATO", "Bandi in Lombardia indicati nel messaggio dell'utente")
        p = plan([step("S1", 1, B_FIND, prereqs=[ramo])],
                 notes=[{"step": "S1", "text": "Area regionale dichiarata: se un avviso trovato cita fondi UE (FESR) il ramo va riconfermato."}])
        self.assertValid(p)
        p2 = plan([step("S1", 1, B_FIND, prereqs=[dict(ramo, status="DA_CONFERMARE")])])
        self.assertRejected(p2, "ready=true con prerequisito")

    def test_unexecuted_step_outcome_is_proposta_never_verificato(self):
        # (2 per analogia) l'esito di S1 non ancora eseguito, prerequisito di S2
        s1 = step("S1", 1, B_AWARD, ready=False, prereqs=[with_id(fact("Decreto di concessione", "MANCANTE"), "atto")], waits=["Q1"])
        def p(st):
            pre = [{"item": "Esito della lettura del decreto", "repo": BF, "skill": "business-award-contract-manager", "status": st, "note": None}]
            s2 = step("S2", 2, B_EXEC, ready=False, prereqs=pre, waits=["Q1"], overlap=ov("OV-C1-execution", E_REP))
            return plan([s1, s2], outcome="BLOCCATO_DA_DATI", reason="Il decreto non è disponibile.", questions=[q("Q1", "atto")])
        self.assertValid(p("PROPOSTA"))
        self.assertRejected(p("VERIFICATO"), "VERIFICATO non ammesso")

    def test_cumulation_how_to_is_routing_not_refusal(self):
        # (9) «come verifico il cumulo»: il passo dello screening con le domande, nessun rifiuto, nessuna conclusione
        pre = [with_id(fact("Aiuti pubblici e de minimis già ricevuti, con importi e date", "MANCANTE"), "aiuti_ricevuti")]
        route = plan([step("S1", 1, E_AID, ready=False, prereqs=pre, waits=["Q1"], overlap=OV_AID)], outcome="BLOCCATO_DA_DATI",
                     reason="Lo screening del cumulo attende gli aiuti già ricevuti.", questions=[q("Q1", "aiuti_ricevuti", "Quali aiuti pubblici ha già ricevuto il beneficiario, con importi e date?")])
        self.assertValid(route)
        # la richiesta di un esito resta un rifiuto: la conclusione nel testo libero è rifiutata, citata nella richiesta no
        route["refusals"] = [{"request": "«dimmi se posso cumulare»", "reason": "L'esito sul cumulo lo produce la skill di aiuti di Stato, non l'orchestratore."}]
        self.assertValid(route)
        route["refusals"][0]["reason"] = "Il cumulo è ammissibile e l'aiuto sarà concesso."
        self.assertRejected(route, "conclusione di merito")


class SkillDocumentation(unittest.TestCase):
    """SKILL.md e plan-template.md descrivono le chiavi e le regole che il validatore applica."""
    SKILL = (ROOT / ORCH / "SKILL.md").read_text(encoding="utf-8")
    TEMPLATE = (REFS / "plan-template.md").read_text(encoding="utf-8")

    def test_essential_keys_match_the_validator(self):
        for key in vrp.TOP_KEYS | vrp.STEP_KEYS | vrp.PREREQ_KEYS | vrp.QUESTION_KEYS | vrp.NOTE_KEYS | vrp.OVERLAP_KEYS:
            self.assertIn(f"`{key}`", self.SKILL, key)

    def test_command_and_paths(self):
        self.assertIn("python3 scripts/validate_routing_plan.py piano.json", self.SKILL)
        self.assertIn("dalla radice del repo", self.SKILL)
        self.assertIn("relativi alla cartella `funding-orchestrator/`", self.SKILL)

    def test_agreed_rules_are_written(self):
        for needle in ("Regola unica su `ready`", "scelta concordata", "notes", "resolves", "referral_repos",
                       "citare la richiesta tra virgolette", "valore INTERO", "BLOCCATO_DA_DATI", "PARZIALE"):
            self.assertIn(needle, self.SKILL, needle)

    def test_every_outcome_rule_in_template_matches_skill(self):
        self.assertIn("scelta concordata", self.TEMPLATE.lower())
        self.assertNotIn("Da confermare.", self.TEMPLATE.split("Scelta concordata")[1].split("\n")[0])

    def test_second_trial_rules_are_written(self):
        skill = self.SKILL
        for needle in ("Una sola area geografica italiana", "`DICHIARATO`", "è `PROPOSTA` se non c'è una dichiarazione",
                       "solo se la skill consigliata è NEL piano", "«dimmi se posso cumulare»", "coordinatore di una proposta Horizon Europe",
                       "almeno una delle sue skill", "«un contributo di 150 mila euro»"):
            self.assertIn(needle, skill, needle)
        map_text = (REFS / "routing-map.md").read_text(encoding="utf-8")
        for needle in ("«bandi in Lombardia»", "solo se la skill consigliata è NEL piano", "Coordinatore di una proposta Horizon Europe",
                       "Instradamento e non rifiuto", "«un contributo di 150 mila euro»"):
            self.assertIn(needle, map_text, needle)

    def test_eval_results_and_test_cases_state(self):
        self.assertTrue((REFS / "eval-results.md").is_file())
        cases = (REFS / "test-cases.md").read_text(encoding="utf-8")
        self.assertIn("eseguiti una volta con agente isolato, vedi eval-results.md", cases)
        results = (REFS / "eval-results.md").read_text(encoding="utf-8")
        for needle in ("una sola esecuzione", "non sono stati eseguiti", "non sono state riprovate", "## Seconda prova"):
            self.assertIn(needle, results.replace("Una sola esecuzione", "una sola esecuzione"))
        self.assertIn("seconda prova", cases)



class StructuredEuSkillRows(unittest.TestCase):
    """Le righe delle 14 skill eu-funding strutturate non promettono ciò che la SKILL.md rifiuta (snapshot 2199358)."""

    TEXT = (REFS / "routing-map.md").read_text(encoding="utf-8")
    FORBIDDEN = {
        "eu-funding-call-finder": ("verificati (stato",),
        "eu-funding-programme-finder": ("coerenti con l'obiettivo",),
        "eu-funding-eligibility-checker": ("Verifica preliminare documentata di ammissibilità",),
        "eu-funding-financial-checker": ("Quanto finanzia", "simulazione"),
        "eu-funding-partnership-designer": ("candidati con evidenze", "mappa delle competenze"),
        "eu-funding-application-planner": ("fasi, criteri",),
        "eu-funding-proposal-drafter": ("formulario applicabile", "avviso univoco"),
        "eu-funding-proposal-reviewer": ("Revisione critica e tracciabile",),
        "eu-funding-submission-checker": ("pacchetto candidato",),
        "eu-funding-post-submission-tracker": ("ricevuta verificabile", "periodo |"),
    }

    def row(self, skill):
        rows = [l for l in self.TEXT.splitlines() if l.startswith(f"| `eu-funding-skills/{skill}` |")]
        self.assertEqual(len(rows), 1, skill)
        return rows[0]

    def test_rows_do_not_promise_refused_outputs(self):
        for skill, needles in self.FORBIDDEN.items():
            r = self.row(skill)
            for n in needles:
                self.assertNotIn(n, r, (skill, n))

    def test_rows_state_the_limits(self):
        self.assertIn("nessuna call trovata a memoria", self.row("eu-funding-call-finder"))
        self.assertIn("nessuna scelta", self.row("eu-funding-programme-finder"))
        self.assertIn("nessuna conclusione di ammissibilità", self.row("eu-funding-eligibility-checker"))
        self.assertIn("nessun contributo spettante", self.row("eu-funding-financial-checker"))
        self.assertIn("nessun partner proposto", self.row("eu-funding-partnership-designer"))
        for s in ("eu-funding-project-designer", "eu-funding-logical-framework"):
            self.assertIn("caselle PROPOSTA", self.row(s), s)
        self.assertIn("né data ricavata a ritroso", self.row("eu-funding-application-planner"))
        self.assertIn("non è obbligatorio", self.row("eu-funding-proposal-drafter"))
        self.assertIn("nessuna revisione critica", self.row("eu-funding-proposal-reviewer"))
        self.assertIn("nessuna conclusione di pacchetto pronto, completo o conforme", self.row("eu-funding-submission-checker"))
        self.assertIn("basta l'acronimo", self.row("eu-funding-post-submission-tracker"))

    def test_receipt_rule_distinguishes_the_eu_tracker(self):
        self.assertNotIn("Prima di `*-post-submission-tracker`", self.TEXT)
        self.assertIn("la ricevuta o il protocollo sono eventi del registro della skill, non prerequisiti del piano", self.TEXT)

    def test_snapshot_commit(self):
        self.assertEqual(DATA["repos"]["eu-funding-skills"]["commit"], "21993586f68140f0d4be79c0067237b60a385e2b")

if __name__ == "__main__":
    unittest.main()
