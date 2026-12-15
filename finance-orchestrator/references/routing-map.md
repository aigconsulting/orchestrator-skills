# Mappa di instradamento del finance-orchestrator

Fonte unica per ordine, prerequisiti e snapshot: il blocco JSON `routing-data` in fondo a questo file è letto da `scripts/validate_routing_plan.py` (validatore condiviso del repo) e confrontato con i repo reali da `scripts/check_snapshot.py`. Le tabelle sotto sono la stessa informazione in forma leggibile; in caso di divergenza vale il blocco JSON (un test la segnala).

Il contenuto deriva dalle sezioni «Scopo e perimetro», «Input» e «Procedura» delle `SKILL.md` reali dei repo coperti, lette sullo snapshot. L'orchestratore non aggiunge competenze: se un tema non compare qui è `NON_COPERTO`. Le skill si citano per nome `repo/skill`, come testo: i repo AIG sono separati e non si collegano con link relativi.

## Snapshot dei repo

Il blocco `routing-data` fissa, per ogni repo, il commit di `main` (SHA completo) e l'elenco dei nomi delle skill (cartelle con `SKILL.md`). Il validatore accetta solo passi con `repo` e `skill` presenti nello snapshot.

| Repo | Ruolo | Commit di main (snapshot) | Skill |
| --- | --- | --- | --- |
| `investment-simulation-skills` | passi | `3b1ada041a53aea91de3347ac9fe2399c88befce` | 7 |
| `financial-analysis-skills` | passi | `16d2d2426398159242de6d4d75da44d0b4535a81` | 5 |
| `risk-management-skills` | passi | `3aed8c7df9c0364946753d555c30c5eb93281ff6` | 5 |
| `venture-capital-skills` | passi | `536b52c5f0f1def0c6dda1a5002d36b163280435` | 5 |
| `business-funding-skills` | solo rinvio testuale | `ba366486305b29bf2bc8ae073f58ff8436260f7c` | 6 citate (il repo ne ha 20, tutte instradate come passi dal funding-orchestrator di questo repo) |
| `eu-funding-skills` | solo rinvio testuale | `21993586f68140f0d4be79c0067237b60a385e2b` | 2 citate |

Ruolo «solo rinvio testuale»: le skill citate possono comparire soltanto in `referrals` o nelle `alternatives` di una sovrapposizione, mai come passo. Per aggiornare lo snapshot vedi il README del repo («Aggiornare lo snapshot»).

## Tema → skill

| Tema della richiesta | Skill | Prerequisiti obbligatori | Preferibile prima, se nel piano | Fermarsi e chiedere se manca |
| --- | --- | --- | --- | --- |
| Alternative di investimento comparabili, baseline senza intervento, registro delle ipotesi | `investment-simulation-skills/investment-scenario-designer` | nessuno | nessuno | obiettivi, orizzonte, valuta, alternative |
| CAPEX, OPEX e costo totale nominale su un orizzonte comune | `investment-simulation-skills/investment-cost-analyzer` | nessuno | scenario-designer | voci di costo con importo, valuta, periodo e fonte |
| Flussi di cassa incrementali e fabbisogno cumulato per scenario di investimento | `investment-simulation-skills/cash-flow-simulator` | nessuno | scenario-designer, cost-analyzer | incassi e pagamenti per periodo, orizzonte, valuta |
| VAN, TIR, ROI e payback su flussi dichiarati | `investment-simulation-skills/investment-return-analyzer` | nessuno | scenario-designer, cost-analyzer, cash-flow-simulator | flussi dal periodo 0, tasso di sconto per lo stesso periodo |
| Sensibilità del VAN alle ipotesi (analisi deterministica) | `investment-simulation-skills/sensitivity-analyzer` | nessuno | cash-flow-simulator, return-analyzer | flussi base, tasso, variazioni motivate dall'utente |
| Confronto autofinanziamento, credito, leasing e finanza agevolata (lato calcolo) | `investment-simulation-skills/financing-scenario-comparator` | nessuno | scenario-designer, cash-flow-simulator | termini contrattuali, tassi, commissioni, calendario |
| Consolidare risultati e condizioni di fattibilità di alternative (la decisione resta all'impresa) | `investment-simulation-skills/investment-decision-support` | nessuno (ma serve almeno un risultato di altre skill, dichiarato o nel piano) | tutte le skill di simulazione presenti nel piano | quali risultati confrontare, orizzonte e valuta comuni |
| Analisi di bilancio, indicatori, riconciliazioni, serie storiche | `financial-analysis-skills/financial-statement-analyzer` | nessuno | nessuno | bilanci o prospetti identificati, periodo, valuta, perimetro |
| Piano economico-finanziario con ipotesi distinte | `financial-analysis-skills/financial-business-plan-designer` | nessuno | statement-analyzer | bilanci storici o prospetti, ipotesi di ricavi e costi |
| Revisione di proiezioni e sostenibilità economico-finanziaria (rilievi, non giudizi) | `financial-analysis-skills/financial-performance-reviewer` | nessuno | statement-analyzer, business-plan-designer | proiezioni e dati storici da riesaminare |
| Gestione della liquidità aziendale: saldi, incassi e pagamenti attesi, scadenze | `financial-analysis-skills/financial-cash-management` | nessuno | nessuno | saldi con data, flussi attesi, scadenze, orizzonte |
| Capacità di servizio del debito: scadenziario, DSCR da CFADS dichiarato, leva | `financial-analysis-skills/financial-debt-sustainability` | nessuno | statement-analyzer, cash-management | scadenziario del debito, covenant, CFADS con definizione |
| Contesto, perimetro e scale di rischio da approvare | `risk-management-skills/risk-context-designer` | nessuno | nessuno | obiettivi, orizzonte, perimetro, eventuale politica di rischio |
| Identificazione dei rischi come eventi incerti | `risk-management-skills/risk-identification` | context-designer (o contesto già definito) | nessuno | contesto definito, documenti, processi, fornitori |
| Valutazione di rischio inerente, residuo e target | `risk-management-skills/risk-assessment` | risk-identification (o registro già esistente) | context-designer | rischi identificati, controlli con evidenze, scala approvata |
| Opzioni di trattamento come proposte | `risk-management-skills/risk-treatment-planner` | risk-assessment (o registro con rischi valutati) | risk-identification | registro con rischi valutati, vincoli di costo e tempo |
| Riesame del registro dei rischi, controlli e indicatori | `risk-management-skills/risk-monitoring-reviewer` | nessuno (serve un registro esistente) | risk-treatment-planner | registro corrente, nuove evidenze, data del riesame |
| Ricerca di investitori e compatibilità del mandato | `venture-capital-skills/vc-investor-scout` | nessuno | nessuno | profilo, stadio, settore, geografia, capitale richiesto |
| Preparazione preliminare a un round | `venture-capital-skills/vc-investment-readiness` | nessuno | vc-investor-scout | profilo, stadio, giurisdizione, obiettivi, metriche |
| Cap table, pre/post-money, diluizione e pool opzioni di un round equity semplice | `venture-capital-skills/vc-cap-table-simulator` | nessuno | nessuno | cap table, pre-money, importo del round |
| Pitch e materiali per investitori | `venture-capital-skills/vc-pitch-designer` | nessuno | vc-investment-readiness, financial-business-plan-designer | profilo, stadio, obiettivi, proiezioni disponibili |
| Piano di due diligence (legale, finanziaria, tecnica, commerciale, team) | `venture-capital-skills/vc-due-diligence-planner` | nessuno | vc-investment-readiness | società, giurisdizione, tipo di operazione, stadio, documenti |

Note di lettura:

- «Prerequisiti obbligatori» deriva dagli Input dichiarati dalla skill (per esempio `risk-assessment` parte da «rischi già identificati»; `risk-treatment-planner` da un «registro con rischi valutati»). Un prerequisito è soddisfatto se la skill precede nel piano oppure se l'utente ha già l'esito (stato `DICHIARATO`, con nota sulla fonte; mai `VERIFICATO`: l'orchestratore non esamina i documenti).
- «Preferibile prima» non è bloccante per la presenza del prerequisito, ma se entrambe le skill sono nel piano l'ordine indicato è obbligatorio.
- Ordine tipico di una richiesta ampia su un'operazione di investimento: scenario-designer, cost-analyzer, cash-flow-simulator, return-analyzer, sensitivity-analyzer, financing-scenario-comparator, decision-support. Su un round di capitale: business-plan-designer, vc-investor-scout, vc-investment-readiness, vc-cap-table-simulator, vc-pitch-designer, vc-due-diligence-planner. Sui rischi: context-designer, identification, assessment, treatment-planner, monitoring-reviewer.
- Con un prerequisito `MANCANTE`, `DA_CONFERMARE`, `NON_VERIFICABILE`, `CONFLITTO_FONTI` o `IPOTESI` il passo non è `ready` (regola unica, la più severa, applicata a tutti gli orchestratori del repo). Un dato di cui l'utente dà solo una stima è `IPOTESI`: il passo attende la conferma. Vale per i fatti (`repo` e `skill` null) e per gli esiti obbligatori (`requires`); la skill solo consigliata (`recommends`, colonna «Preferibile prima») non blocca `ready`: la nota in `notes` che cita la skill è obbligatoria solo se la skill consigliata è NEL piano come passo non pronto; se è assente dal piano nessuna nota è obbligatoria (anche se l'utente ne registra l'esito fra i prerequisiti); se è nel piano deve precedere. Un dato necessario alla skill (per esempio i flussi per `investment-return-analyzer`) va sempre indicato come fatto: così blocca.
- Le skill di simulazione non scelgono tassi, valute o orizzonti al posto dell'utente: se mancano, il dato è `MANCANTE` e la domanda è una sola per voce.

## Dati dichiarati: stato da assegnare

| Come lo dice l'utente | Stato | Esempio |
| --- | --- | --- |
| Fatto dichiarato in modo preciso (importo, data completa, periodo, valuta, perimetro) | `DICHIARATO`, nota con il riferimento al messaggio | «un debito di 400 mila euro» |
| Fatto con vaghezza (data senza anno, scadenza o importo non precisati, riferimento ambiguo) | `DA_CONFERMARE`, blocca `ready` e ha una domanda | «un prestito in scadenza a marzo» |
| Stima, «circa», «stimato» su costi, ricavi, tassi, esiti | `IPOTESI`, blocca `ready` | «manutenzione stimata 8 mila l'anno» |
| Dato non citato | `MANCANTE` | orizzonte non indicato |
| Esito di un professionista o di una skill riferito a voce | `DICHIARATO`, nota «riferito dall'utente, non esaminato»; fatto con `repo` e `skill` null | «il commercialista dice che…» |
| Esito di un passo del piano non ancora eseguito, prerequisito di un passo successivo (`repo` e `skill` del passo precedente) | `PROPOSTA` se non c'è dichiarazione dell'utente (mai `VERIFICATO`); il validatore lo accetta | esito di `risk-context-designer` per `risk-identification` |

## Sovrapposizioni tra repo (matrice: bozza non approvata)

La [matrice delle sovrapposizioni](https://github.com/aigconsulting/skills-core/blob/961ddb527f25638f9a904c44d0a6ce197c3dc6f7/overlap-matrix.md) di skills-core è una **bozza non approvata**, ricavata dalle descrizioni e non dall'esecuzione delle skill. Questa mappa ne usa i cluster 3 (venture capital), 4 (analisi economico-finanziaria) e 5 (rischio). Ogni scelta fra skill sovrapposte è una **proposta** (stato `PROPOSTA`), da confermare quando la matrice sarà approvata: l'orchestratore non la presenta come regola.

Regola del piano: quando due skill sono candidate, il piano propone **una sola** skill come passo e indica l'altra in `overlap.alternatives` con il motivo (`overlap.reason`); mai entrambe come passi duplicati. La skill alternativa di un altro repo è solo testo.

| Gruppo | Cluster | Proposta (passo) | Alternativa (solo testo o altro passo) | Relazione nella bozza |
| --- | --- | --- | --- | --- |
| `OV-C3-scout` | 3 | `venture-capital-skills/vc-investor-scout` (riferimento proposto dalla matrice: ha il validatore) | `business-funding-skills/business-venture-capital` | Parziale |
| `OV-C3-readiness` | 3 | `venture-capital-skills/vc-investment-readiness` (scelta di questa mappa: la matrice non indica un riferimento) | `business-funding-skills/business-investment-readiness` | Parziale |
| `OV-C3-duediligence` | 3 | `venture-capital-skills/vc-due-diligence-planner` (scelta di questa mappa) | `business-funding-skills/business-investment-due-diligence` | Parziale |
| `OV-C3-captable` | 3 | `venture-capital-skills/vc-cap-table-simulator` (scelta di questa mappa) | `business-funding-skills/business-venture-capital` | Da verificare |
| `OV-C4-cash` | 4 | dipende dalla richiesta: liquidità aziendale `financial-analysis-skills/financial-cash-management`; scenario di investimento `investment-simulation-skills/cash-flow-simulator` | l'altra delle due | Parziale |
| `OV-C4-plan` | 4 | `financial-analysis-skills/financial-business-plan-designer` (la matrice: il piano finanziario dovrebbe rinviare a questa) | `business-funding-skills/business-application-drafter` | Parziale |
| `OV-C4-financing` | 4 | `investment-simulation-skills/financing-scenario-comparator` (riferimento proposto: calcolo) | `business-funding-skills/business-funding-financial-comparator` (lato normativo e di ammissibilità, resta al funding-orchestrator) | Parziale |
| `OV-C4-costbenefit` | 4 | dipende dalla richiesta: analisi costi-benefici di una proposta o di un progetto UE `eu-funding-skills/eu-funding-cost-benefit-analysis` (registro dell'analisi costi-benefici dei progetti UE: parametri e voci come dichiarati o letti, nessun VAN, TIR o rapporto benefici/costi come esito, nessuna sensitività inventata; in questa mappa `eu-funding-skills` ha ruolo `referral`, quindi la skill si indica in `referrals`, come testo); richiesta di calcolo di VAN o TIR `investment-simulation-skills/investment-return-analyzer`; richiesta di sensitività `investment-simulation-skills/sensitivity-analyzer` | l'altra lettura (per un passo di calcolo, `eu-funding-skills/eu-funding-cost-benefit-analysis` come testo) | Parziale |
| `OV-C5-risk` | 5 | catena `risk-management-skills/*` (scale e registro) | `eu-funding-skills/eu-funding-risk-manager` (registro dei rischi specifici di proposte e progetti UE come dichiarati o letti, senza punteggi né livelli di rischio) | Parziale |

Relazione «Distinta» nella matrice, quindi solo rinvio e non gruppo: `financial-analysis-skills/financial-debt-sustainability` e `business-funding-skills/business-soft-loans` (sostenibilità del debito e finanziamenti agevolati) sono temi diversi; il secondo è un rinvio testuale.

Il `proposed` vale se la richiesta non indica altro; una scelta diversa dalla proposta va motivata in `overlap.reason`. Per `OV-C4-cash` e `OV-C4-costbenefit` non c'è proposta fissa: la skill dipende dalla richiesta (per `OV-C4-costbenefit`: progetto UE, registro senza VAN né TIR come esito, oppure calcolo di VAN, TIR o sensitività) e `overlap.reason` indica quale lettura e la sua fonte nel messaggio.

## Rinvii (solo testo, mai passo pronto)

Formato di un rinvio nel piano: `{repo, skill, note}`. `repo` è obbligatorio e va scelto fra i destinatari dichiarati nel blocco `routing-data` (i repo con ruolo `referral` e la chiave `referral_repos`); un nome che non è in elenco è rifiutato, non si scrive a memoria. `skill` è `null` (il caso normale) oppure il nome di una skill elencata per quel repo nello snapshot; per gli orchestratori e per i repo di `referral_targets` è sempre `null`. Un rinvio non ha mai `ready`, ordine, link o percorsi.

Destinatari dichiarati: `funding-orchestrator` (orchestratore di questo repo, cartella `funding-orchestrator`), `business-funding-skills` e `eu-funding-skills` (ruolo `referral`: solo le skill citate), e, solo come repo con `skill` null, `GDPR-skills`, `ai-act-skills`, `intellectual-property-skills`, `strategic-marketing-skills`, `internationalization-skills`.

| Tema | Rinvio (`repo`, `skill`) |
| --- | --- |
| Bandi, incentivi, agevolazioni, ammissibilità, aiuti di Stato, cumulo, domanda di contributo, disponibilità e requisiti di un finanziamento agevolato | `funding-orchestrator`, `null`: è il rinvio da usare per i temi di finanziamento pubblico; il funding-orchestrator sceglie le skill di `business-funding-skills` (agevolazioni nazionali, regionali e private) e di `eu-funding-skills` (fondi UE) |
| Confronto di fonti di finanziamento sul lato normativo | `funding-orchestrator`, `null` (la skill `business-funding-skills/business-funding-financial-comparator` compare solo come alternativa di `OV-C4-financing`) |
| Finanziamenti agevolati e soft loan | `funding-orchestrator`, `null` (o `business-funding-skills`, `business-soft-loans` se si vuole indicare la skill) |
| Registro dell'analisi costi-benefici di progetti UE | `funding-orchestrator`, `null` (o `eu-funding-skills`, `eu-funding-cost-benefit-analysis`; alternativa di `OV-C4-costbenefit`) |
| Registro dei rischi specifici di proposte e progetti UE | `funding-orchestrator`, `null` (o `eu-funding-skills`, `eu-funding-risk-manager`; alternativa di `OV-C5-risk`) |
| Protezione dei dati personali, AI Act, proprietà intellettuale, marketing, internazionalizzazione | `GDPR-skills`, `ai-act-skills`, `intellectual-property-skills`, `strategic-marketing-skills`, `internationalization-skills`, con `skill` `null` |

## Quando fermarsi

1. Mancano i dati minimi per scegliere anche solo la prima skill (o la scelta dipende dalla risposta e una delle letture possibili è `NON_COPERTO`): piano senza passi, esito `BLOCCATO_DA_DATI`, da 1 a 3 domande. Non si instrada alla cieca e non si produce un piano «per sicurezza».
2. La skill è determinata dal messaggio ma un fatto o un esito obbligatorio è `MANCANTE`, `DA_CONFERMARE`, `NON_VERIFICABILE`, `CONFLITTO_FONTI` o `IPOTESI` (regola unica, la più severa): il passo c'è, non è `ready` e dipende da una domanda che lo sblocca (`questions[].resolves`). Se nessun passo è pronto l'esito è `BLOCCATO_DA_DATI`. Una skill solo consigliata (`recommends`) non blocca `ready`; se è nel piano e non è pronta il piano lo segnala in `notes`, se è assente dal piano non serve alcuna nota. Con più di 3 prerequisiti bloccanti: 3 domande (quelle che sbloccano più passi e prerequisiti) e una nota in `notes` che cita ogni prerequisito rimasto senza domanda e dice che sarà chiesto al giro successivo; il validatore accetta l'assenza di domanda solo con domande esattamente 3 e la nota (esempio `references/example-plan-oltre-tre.json`).
3. La richiesta chiede una conclusione (se un investimento conviene, se il debito è sostenibile, se il progetto è finanziabile o ammissibile, una garanzia di rendimento o di finanziamento, una certificazione, un parere): l'orchestratore rifiuta per iscritto (`refusals`: si cita la richiesta tra virgolette o con «richiesta di…», la motivazione non la riformula come conclusione) e propone il passo di analisi della skill competente, il cui esito resta una scheda con fonti, ipotesi e limiti. Rifiuto solo se la richiesta chiede un parere, una decisione o un giudizio di merito («dimmi se conviene», «è sostenibile?», «cosa facciamo?»); «come impostiamo l'analisi», «vogliamo capire la sostenibilità», «come verifichiamo…» sono instradamento (passo della skill, nessun rifiuto).
4. Il tema è `NON_COPERTO` o appartiene ad altro dominio AIG: si indica come testo, nessun passo pronto. Un piano senza passi e senza domande (solo rifiuto, fuori dominio, tema non coperto o solo rinvio) ha esito `PARZIALE` con `outcome_reason` (scelta concordata, allineata al GDPR orchestrator; l'AI Act orchestrator usa `BLOCCATO_DA_DATI` per lo stesso caso nella versione precedente); un piano senza passi con domande è `BLOCCATO_DA_DATI`.

## Temi NON_COPERTO da nessuna skill dei repo coperti (lacune del catalogo)

| Tema | Nota |
| --- | --- |
| Fiscalità e imposte (IRES, IRAP, IVA, trattamento fiscale delle operazioni) | nessuna skill; `investment-cost-analyzer` e `investment-return-analyzer` registrano solo le dichiarazioni dell'utente su imposte e IVA |
| Valutazione d'azienda (DCF, multipli, fairness), M&A, cessione | nessuna skill; `vc-cap-table-simulator` simula solo l'aritmetica di un round con pre-money dato |
| Contabilità, redazione del bilancio, revisione legale, rating o giudizio creditizio | nessuna skill; le skill finanziarie escludono revisione legale e giudizio creditizio |
| Pricing, analisi di mercato, strategia commerciale | altri repo AIG (`strategic-marketing-skills`), solo testo |
| Gestione operativa di tesoreria, pagamenti, investimento di liquidità | nessuna skill; `financial-cash-management` compila solo una scheda di lavoro |
| Strumenti finanziari, mercati quotati, portafogli, consulenza di investimento | nessuna skill; le skill escludono consulenza e promessa di rendimento |
| Crowdfunding, debito privato, SAFE e convertibili, strumenti oltre il round equity semplice | nessuna skill; `vc-cap-table-simulator` esclude SAFE, convertibili e liquidation preference |

## Blocco leggibile dalla macchina

Lo snapshot (commit e nomi delle skill) e le sovrapposizioni sono verificati da `check_snapshot.py` e dal validatore. Le sovrapposizioni derivano dalla matrice, bozza non approvata: ogni scelta è `PROPOSTA`.

```json routing-data
{
  "version": 1,
  "orchestrator": "finance-orchestrator",
  "overlap_matrix": {"source": "skills-core/overlap-matrix.md", "status": "bozza_non_approvata", "choices": "PROPOSTA"},
  "plan_rules": {"questions_resolve": true, "blocking_needs_question": true},
  "referral_repos": {"funding-orchestrator": [], "GDPR-skills": [], "ai-act-skills": [], "intellectual-property-skills": [], "strategic-marketing-skills": [], "internationalization-skills": []},
  "repos": {
    "investment-simulation-skills": {"role": "steps", "commit": "3b1ada041a53aea91de3347ac9fe2399c88befce",
      "skills": ["cash-flow-simulator", "financing-scenario-comparator", "investment-cost-analyzer", "investment-decision-support", "investment-return-analyzer", "investment-scenario-designer", "sensitivity-analyzer"]},
    "financial-analysis-skills": {"role": "steps", "commit": "16d2d2426398159242de6d4d75da44d0b4535a81",
      "skills": ["financial-business-plan-designer", "financial-cash-management", "financial-debt-sustainability", "financial-performance-reviewer", "financial-statement-analyzer"]},
    "risk-management-skills": {"role": "steps", "commit": "3aed8c7df9c0364946753d555c30c5eb93281ff6",
      "skills": ["risk-assessment", "risk-context-designer", "risk-identification", "risk-monitoring-reviewer", "risk-treatment-planner"]},
    "venture-capital-skills": {"role": "steps", "commit": "536b52c5f0f1def0c6dda1a5002d36b163280435",
      "skills": ["vc-cap-table-simulator", "vc-due-diligence-planner", "vc-investment-readiness", "vc-investor-scout", "vc-pitch-designer"]},
    "business-funding-skills": {"role": "referral", "commit": "ba366486305b29bf2bc8ae073f58ff8436260f7c",
      "skills": ["business-application-drafter", "business-funding-financial-comparator", "business-investment-due-diligence", "business-investment-readiness", "business-soft-loans", "business-venture-capital"]},
    "eu-funding-skills": {"role": "referral", "commit": "21993586f68140f0d4be79c0067237b60a385e2b",
      "skills": ["eu-funding-cost-benefit-analysis", "eu-funding-risk-manager"]}
  },
  "skills": {
    "investment-simulation-skills/investment-scenario-designer": {"requires": [], "recommends": []},
    "investment-simulation-skills/investment-cost-analyzer": {"requires": [], "recommends": ["investment-simulation-skills/investment-scenario-designer"]},
    "investment-simulation-skills/cash-flow-simulator": {"requires": [], "recommends": ["investment-simulation-skills/investment-scenario-designer", "investment-simulation-skills/investment-cost-analyzer"]},
    "investment-simulation-skills/investment-return-analyzer": {"requires": [], "recommends": ["investment-simulation-skills/investment-scenario-designer", "investment-simulation-skills/investment-cost-analyzer", "investment-simulation-skills/cash-flow-simulator"]},
    "investment-simulation-skills/sensitivity-analyzer": {"requires": [], "recommends": ["investment-simulation-skills/cash-flow-simulator", "investment-simulation-skills/investment-return-analyzer"]},
    "investment-simulation-skills/financing-scenario-comparator": {"requires": [], "recommends": ["investment-simulation-skills/investment-scenario-designer", "investment-simulation-skills/cash-flow-simulator"]},
    "investment-simulation-skills/investment-decision-support": {"requires": [], "recommends": ["investment-simulation-skills/investment-scenario-designer", "investment-simulation-skills/investment-cost-analyzer", "investment-simulation-skills/cash-flow-simulator", "investment-simulation-skills/investment-return-analyzer", "investment-simulation-skills/sensitivity-analyzer", "investment-simulation-skills/financing-scenario-comparator"]},
    "financial-analysis-skills/financial-statement-analyzer": {"requires": [], "recommends": []},
    "financial-analysis-skills/financial-business-plan-designer": {"requires": [], "recommends": ["financial-analysis-skills/financial-statement-analyzer"]},
    "financial-analysis-skills/financial-performance-reviewer": {"requires": [], "recommends": ["financial-analysis-skills/financial-statement-analyzer", "financial-analysis-skills/financial-business-plan-designer"]},
    "financial-analysis-skills/financial-cash-management": {"requires": [], "recommends": []},
    "financial-analysis-skills/financial-debt-sustainability": {"requires": [], "recommends": ["financial-analysis-skills/financial-statement-analyzer", "financial-analysis-skills/financial-cash-management"]},
    "risk-management-skills/risk-context-designer": {"requires": [], "recommends": []},
    "risk-management-skills/risk-identification": {"requires": ["risk-management-skills/risk-context-designer"], "recommends": []},
    "risk-management-skills/risk-assessment": {"requires": ["risk-management-skills/risk-identification"], "recommends": ["risk-management-skills/risk-context-designer"]},
    "risk-management-skills/risk-treatment-planner": {"requires": ["risk-management-skills/risk-assessment"], "recommends": ["risk-management-skills/risk-identification"]},
    "risk-management-skills/risk-monitoring-reviewer": {"requires": [], "recommends": ["risk-management-skills/risk-treatment-planner"]},
    "venture-capital-skills/vc-investor-scout": {"requires": [], "recommends": []},
    "venture-capital-skills/vc-investment-readiness": {"requires": [], "recommends": ["venture-capital-skills/vc-investor-scout"]},
    "venture-capital-skills/vc-cap-table-simulator": {"requires": [], "recommends": []},
    "venture-capital-skills/vc-pitch-designer": {"requires": [], "recommends": ["venture-capital-skills/vc-investment-readiness", "financial-analysis-skills/financial-business-plan-designer"]},
    "venture-capital-skills/vc-due-diligence-planner": {"requires": [], "recommends": ["venture-capital-skills/vc-investment-readiness"]}
  },
  "overlaps": [
    {"id": "OV-C3-scout", "cluster": 3, "topic": "Scouting di investitori e verifica del mandato", "relation": "Parziale", "status": "PROPOSTA", "proposed": "venture-capital-skills/vc-investor-scout", "candidates": [{"label": "venture-capital", "refs": ["venture-capital-skills/vc-investor-scout"]}, {"label": "business-venture-capital", "refs": ["business-funding-skills/business-venture-capital"]}]},
    {"id": "OV-C3-readiness", "cluster": 3, "topic": "Preparazione preliminare a un round (investment readiness)", "relation": "Parziale", "status": "PROPOSTA", "proposed": "venture-capital-skills/vc-investment-readiness", "candidates": [{"label": "venture-capital", "refs": ["venture-capital-skills/vc-investment-readiness"]}, {"label": "business-investment-readiness", "refs": ["business-funding-skills/business-investment-readiness"]}]},
    {"id": "OV-C3-duediligence", "cluster": 3, "topic": "Pianificazione della due diligence", "relation": "Parziale", "status": "PROPOSTA", "proposed": "venture-capital-skills/vc-due-diligence-planner", "candidates": [{"label": "venture-capital", "refs": ["venture-capital-skills/vc-due-diligence-planner"]}, {"label": "business-investment-due-diligence", "refs": ["business-funding-skills/business-investment-due-diligence"]}]},
    {"id": "OV-C3-captable", "cluster": 3, "topic": "Cap table, diluizione e quota di equity", "relation": "Da verificare", "status": "PROPOSTA", "proposed": "venture-capital-skills/vc-cap-table-simulator", "candidates": [{"label": "venture-capital", "refs": ["venture-capital-skills/vc-cap-table-simulator"]}, {"label": "business-venture-capital", "refs": ["business-funding-skills/business-venture-capital"]}]},
    {"id": "OV-C4-cash", "cluster": 4, "topic": "Flussi di cassa e fabbisogno", "relation": "Parziale", "status": "PROPOSTA", "proposed": null, "candidates": [{"label": "liquidita-aziendale", "refs": ["financial-analysis-skills/financial-cash-management"]}, {"label": "scenario-di-investimento", "refs": ["investment-simulation-skills/cash-flow-simulator"]}]},
    {"id": "OV-C4-plan", "cluster": 4, "topic": "Piano economico-finanziario", "relation": "Parziale", "status": "PROPOSTA", "proposed": "financial-analysis-skills/financial-business-plan-designer", "candidates": [{"label": "financial-analysis", "refs": ["financial-analysis-skills/financial-business-plan-designer"]}, {"label": "business-application-drafter", "refs": ["business-funding-skills/business-application-drafter"]}]},
    {"id": "OV-C4-financing", "cluster": 4, "topic": "Confronto di fonti di finanziamento", "relation": "Parziale", "status": "PROPOSTA", "proposed": "investment-simulation-skills/financing-scenario-comparator", "candidates": [{"label": "calcolo", "refs": ["investment-simulation-skills/financing-scenario-comparator"]}, {"label": "normativo-ammissibilita", "refs": ["business-funding-skills/business-funding-financial-comparator"]}]},
    {"id": "OV-C4-costbenefit", "cluster": 4, "topic": "Analisi costi-benefici e rendimento", "relation": "Parziale", "status": "PROPOSTA", "proposed": null, "candidates": [{"label": "investment-simulation", "refs": ["investment-simulation-skills/investment-return-analyzer", "investment-simulation-skills/sensitivity-analyzer"]}, {"label": "eu-funding-cba", "refs": ["eu-funding-skills/eu-funding-cost-benefit-analysis"]}]},
    {"id": "OV-C5-risk", "cluster": 5, "topic": "Registro e valutazione dei rischi di progetto", "relation": "Parziale", "status": "PROPOSTA", "proposed": "risk-management-skills/risk-identification", "candidates": [{"label": "risk-management", "refs": ["risk-management-skills/risk-context-designer", "risk-management-skills/risk-identification", "risk-management-skills/risk-assessment", "risk-management-skills/risk-treatment-planner", "risk-management-skills/risk-monitoring-reviewer"]}, {"label": "eu-funding-risk", "refs": ["eu-funding-skills/eu-funding-risk-manager"]}]}
  ]
}
```
