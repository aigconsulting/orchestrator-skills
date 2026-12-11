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


def fact(item="Profilo del richiedente e finalità dell'investimento", status="DICHIARATO", note=None):
    return {"item": item, "repo": None, "skill": None, "status": status, "note": note}


def known(skill, status="DICHIARATO", note="Esito riferito dall'utente, non esaminato"):
    return {"item": f"Esito già noto di {skill[1]}", "repo": skill[0], "skill": skill[1], "status": status, "note": note}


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
        self.assertEqual([f.name for f in examples], ["example-plan-ue.json", "example-plan.json"])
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
                       "non ancora eseguiti con un agente isolato"):
            self.assertIn(needle, text)


class LifecycleEncodedInTheMap(Rule):
    """Il ciclo opportunità → ammissibilità → progetto → domanda → revisione → invio → contratto → esecuzione → chiusura."""

    def req(self, skill):
        return set(DATA["skills"][vrp.ref(*skill)]["requires"])

    def test_gates_before_project_and_application_planning(self):
        for proj, elig in ((B_PROJ, B_ELIG), (E_PROJ, E_ELIG)):
            self.assertEqual(self.req(proj), {vrp.ref(*elig), vrp.ref(*E_AID)})
        for planner, elig in ((B_PLAN, B_ELIG), (E_PLAN, E_ELIG)):
            self.assertEqual(self.req(planner), {vrp.ref(*elig), vrp.ref(*E_AID)})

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

    def test_state_aid_is_a_gate_for_both_branches_and_follows_eligibility(self):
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

    def test_project_without_eligibility_and_aid_rejected(self):
        for name, b in self.BRANCHES.items():
            p = plan([step("S1", 1, b["proj"], overlap=b["ov_proj"])])
            self.assertRejected(p, f"prerequisito '{vrp.ref(*b['elig'])}' né nel piano né dichiarato")
            self.assertRejected(p, f"prerequisito '{vrp.ref(*E_AID)}' né nel piano né dichiarato")

    def test_project_with_only_eligibility_rejected_state_aid_missing(self):
        for name, b in self.BRANCHES.items():
            steps = self.chain(b, 2)[1:] + [step("S2", 2, b["proj"], overlap=b["ov_proj"])]
            steps[0]["id"], steps[0]["order"] = "S1", 1
            self.assertRejected(plan(steps), f"prerequisito '{vrp.ref(*E_AID)}' né nel piano né dichiarato")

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
                prereqs = [known(b["elig"], status=st, note=None), known(E_AID)]
                ready = plan([step("S1", 1, b["proj"], prereqs=prereqs, overlap=b["ov_proj"])])
                self.assertRejected(ready, "ready=true con prerequisito")
                waiting = plan([step("S1", 1, b["proj"], ready=False, prereqs=prereqs, waits=["Q1"], overlap=b["ov_proj"])],
                               outcome="BLOCCATO_DA_DATI", reason="Manca l'esito della verifica di ammissibilità.", questions=Q1)
                self.assertValid(waiting)

    def test_gate_in_plan_not_ready_blocks_project_and_everything_after(self):
        for name, b in self.BRANCHES.items():
            steps = self.chain(b, 6)
            ready_all = copy.deepcopy(steps)
            ready_all[1]["ready"] = False
            ready_all[1]["prerequisites"] = [fact("Dimensione dell'impresa", "IPOTESI", "Stima dell'utente")]
            ready_all[1]["waits_for"] = ["Q1"]
            self.assertRejected(plan(ready_all, outcome="PARZIALE", reason="Attende la dimensione dell'impresa.", questions=Q1),
                                "un prerequisito del piano non è pronto")
            for i in (3, 4, 5):
                ready_all[i]["ready"] = False
                ready_all[i]["waits_for"] = ["Q1"]
            # (e) un passo pronto dopo un passo consigliato non pronto lo segnala in una nota
            note = {"step": ready_all[2]["id"],
                    "text": f"Il passo consigliato prima {ready_all[1]['repo']}/{ready_all[1]['skill']} non è pronto: si riprende dopo."}
            ok = plan(ready_all, outcome="PARZIALE", reason="Attende la dimensione dell'impresa.", questions=Q1, notes=[note])
            self.assertValid(ok)

    def test_planner_needs_the_same_gates(self):
        for name, b in self.BRANCHES.items():
            self.assertRejected(plan([step("S1", 1, b["plan"], overlap=b["ov_plan"])]), "né nel piano né dichiarato")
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
        steps = [step("S1", 1, B_TRACK, prereqs=[fact("Codice e ricevuta della domanda forniti dall'utente")], overlap=track),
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

    def test_declared_submission_without_receipt_blocks_the_tracker(self):
        track = ov("OV-C1-post", (EU, "eu-funding-post-submission-tracker"))
        p = plan([step("S1", 1, B_TRACK, ready=False, prereqs=[fact("Ricevuta o protocollo della domanda inviata", "MANCANTE")],
                       waits=["Q1"], overlap=track)], outcome="BLOCCATO_DA_DATI", reason="Manca la ricevuta di invio.", questions=Q1)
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

    def test_business_grants_alone_does_not_satisfy_the_state_aid_gate(self):
        steps = [step("S1", 1, B_FIND), step("S2", 2, B_ELIG, overlap=OV_ELIG_B),
                 step("S3", 3, B_GRANTS, overlap=ov("OV-C1-stateaid", E_AID)), step("S4", 4, B_PROJ, overlap=OV_PROJ_B)]
        self.assertRejected(plan(steps), f"prerequisito '{vrp.ref(*E_AID)}' né nel piano né dichiarato")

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
                 prereqs=[fact("Autorità emanante dell'avviso e ramo di finanziamento", "DA_CONFERMARE"),
                          known(B_FIND, status="MANCANTE", note=None)],
                 waits=["Q1"], overlap=OV_ELIG_B, reason="Si propone la verifica preliminare documentata, senza esito, quando saranno noti avviso e ramo.")
        p = plan([s], outcome="BLOCCATO_DA_DATI", reason="Servono avviso e ramo; le conclusioni richieste sono rifiutate.", questions=Q1,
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
                 step("S2", 2, B_ELIG, ready=False, prereqs=[fact("Dimensione dell'impresa e requisiti noti", "MANCANTE")], waits=["Q1"], overlap=OV_ELIG_B),
                 step("S3", 3, E_AID, ready=False, prereqs=[fact("Aiuti già ricevuti dall'impresa", "MANCANTE")], waits=["Q1"], overlap=OV_AID),
                 step("S4", 4, B_PROJ, ready=False, waits=["Q1"], overlap=OV_PROJ_B),
                 step("S5", 5, B_DRAFT, ready=False, waits=["Q1"], overlap=OV_DRAFT_B)]
        p = plan(steps, outcome="PARZIALE", reason="La ricerca si avvia; ammissibilità, aiuti, progetto e bozza attendono i dati.", questions=Q1)
        self.assertValid(p)
        p["outcome"], p["outcome_reason"], p["questions"] = "COMPLETO", None, []
        self.assertTrue(errors(p))
        # progetto e bozza avviati in parallelo ai cancelli: rifiutati
        parallel = copy.deepcopy(steps); parallel[3]["ready"] = True; parallel[3]["waits_for"] = []
        self.assertRejected(plan(parallel, outcome="PARZIALE", reason="La ricerca si avvia; il resto attende.", questions=Q1), "un prerequisito del piano non è pronto")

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


if __name__ == "__main__":
    unittest.main()
