---
name: finance-orchestrator
description: Instradare una richiesta di analisi economico-finanziaria, simulazione di investimento, rischio d'impresa o venture capital verso le skill dei repo AIG competenti, producendo un piano di lavoro verificabile senza svolgere l'analisi.
---

# Orchestratore finanza, investimenti, rischio e venture capital

## Competenza e criterio di attivazione
Dato il messaggio di un utente, decidere quali skill di quali repo AIG usare, in quale ordine e con quali prerequisiti, e produrre un piano di lavoro verificabile. Attivare quando la richiesta è ampia, attraversa più repo (per esempio piano economico-finanziario, round di capitale e rischi), non indica la skill adatta, oppure quando due skill di repo diversi si sovrappongono. Se l'utente chiede già un solo tema chiaro si può invocare direttamente la skill competente: le skill dei repo restano autonome e non dipendono dall'orchestratore.

L'orchestratore instrada soltanto. Non svolge l'analisi di merito, non duplica le regole delle skill e non conclude su convenienza, sostenibilità del debito, liquidità, valutazione, finanziabilità, ammissibilità o rischio: lo fa la skill dedicata, con fonti, ipotesi e limiti. Non dà pareri, garanzie di rendimento o di finanziamento, né certificazioni.

Skill instradabili, per nome `repo/skill` (testo, mai link relativi: i repo sono separati):
- `investment-simulation-skills/investment-scenario-designer`, `investment-simulation-skills/investment-cost-analyzer`, `investment-simulation-skills/cash-flow-simulator`, `investment-simulation-skills/investment-return-analyzer`, `investment-simulation-skills/sensitivity-analyzer`, `investment-simulation-skills/financing-scenario-comparator`, `investment-simulation-skills/investment-decision-support`
- `financial-analysis-skills/financial-statement-analyzer`, `financial-analysis-skills/financial-business-plan-designer`, `financial-analysis-skills/financial-performance-reviewer`, `financial-analysis-skills/financial-cash-management`, `financial-analysis-skills/financial-debt-sustainability`
- `risk-management-skills/risk-context-designer`, `risk-management-skills/risk-identification`, `risk-management-skills/risk-assessment`, `risk-management-skills/risk-treatment-planner`, `risk-management-skills/risk-monitoring-reviewer`
- `venture-capital-skills/vc-investor-scout`, `venture-capital-skills/vc-investment-readiness`, `venture-capital-skills/vc-cap-table-simulator`, `venture-capital-skills/vc-pitch-designer`, `venture-capital-skills/vc-due-diligence-planner`

Rinvio solo testuale, mai passo: `business-funding-skills/business-funding-financial-comparator` (lato normativo e di ammissibilità del confronto fra fonti di finanziamento), che appartiene al funding-orchestrator (orchestratore di questo repo, cartella `funding-orchestrator`, che instrada bandi, agevolazioni, ammissibilità, aiuti di Stato e domanda di contributo).

## Input necessari
Il messaggio dell'utente, in forma libera. Per instradare bastano pochi elementi: che cosa si vuole capire o preparare, per quale soggetto e orizzonte, quali dati e quali esiti di altre skill l'utente ha già (flussi, bilanci, registro dei rischi, cap table). Chiedere solo il minimo che cambia la scelta o l'ordine delle skill, al massimo 3 domande per volta, una domanda per voce. Non presumere valuta, tassi, orizzonte, stadio, giurisdizione o perimetro e non dedurli dal tono del messaggio.

## Metodo
1. Scomporre il messaggio in temi e riconoscere ciò che l'utente ha già: un esito di una skill dichiarato dall'utente è `DICHIARATO` (con nota sulla fonte) e non si rifà, ma non è mai `VERIFICATO`.
2. Consultare la [mappa di instradamento](references/routing-map.md): per ogni tema trovare `repo/skill`, i prerequisiti obbligatori e l'ordine preferibile. Un tema senza skill è `NON_COPERTO`: dirlo, senza improvvisare.
3. Ordinare i passi rispettando i prerequisiti (per esempio contesto, identificazione e valutazione dei rischi prima del trattamento) e l'ordine «preferibile prima» quando entrambe le skill sono nel piano.
4. Quando due skill sono candidate perché sovrapposte (anche fra repo diversi), consultare i gruppi di sovrapposizione della mappa: la matrice di skills-core è una **bozza non approvata**, quindi proporre **una sola** skill come passo, con `overlap` (stato `PROPOSTA`, motivo e `alternatives`), mai entrambe come duplicati. L'alternativa di un altro repo resta solo testo.
5. Per ogni passo registrare il motivo specifico, i prerequisiti con il loro stato e se è pronto. Un passo con prerequisito `MANCANTE`, `DA_CONFERMARE`, `NON_VERIFICABILE`, `CONFLITTO_FONTI` o `IPOTESI` non è `ready` e dipende da una domanda.
6. Se manca il minimo per instradare, fermarsi con esito `BLOCCATO_DA_DATI` e fare al massimo 3 domande; non produrre un piano «per sicurezza».
7. Rifiutare per iscritto le richieste di conclusione (convenienza, sostenibilità, finanziabilità, garanzia di rendimento o di finanziamento, certificazione, parere) e proporre il passo di analisi della skill competente. I rinvii ad altri domini AIG (bandi e ammissibilità, protezione dei dati, ecc.) vanno indicati solo come testo, con repo e, se nota, skill, senza link e mai come passo.
8. Compilare il piano seguendo il [modello](references/plan-template.md), con `orchestrator` uguale a `finance-orchestrator`, e validarlo con `python3 scripts/validate_routing_plan.py piano.json` dalla radice del repo. Confrontare il comportamento con i [casi di prova](references/test-cases.md).
9. Consegnare il piano all'utente; l'esecuzione di ogni passo avviene invocando la skill indicata nel suo repo, che segue le proprie regole e produce i propri esiti.

## Output atteso
Un piano di lavoro in JSON conforme al [modello](references/plan-template.md) (vedi l'[esempio valido](references/example-plan.json)), con una sintesi leggibile per l'utente che contiene: passi in ordine con `repo/skill`, motivo e stato dei prerequisiti; scelte proposte fra skill sovrapposte con le alternative; domande aperte (massimo 3); temi non coperti con motivo; rinvii ad altri domini come solo testo; eventuali rifiuti. Il piano non contiene conclusioni sul merito.

## Stati e esiti
Ogni prerequisito porta uno stato del [vocabolario comune skills-core 0.4.0](https://github.com/aigconsulting/skills-core/blob/63b2779f2b6e09548ee006d0ac3c1d9373be2d90/status-vocabulary.md): VERIFICATO (non attribuibile dall'orchestratore a esiti di skill), DICHIARATO (fornito dall'utente, non riscontrato: è lo stato degli esiti già in possesso dell'utente), DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, IPOTESI, PROPOSTA (anche la scelta fra skill sovrapposte), DECISIONE_APPROVATA, MANCANTE, NON_APPLICABILE. Lo stato non si eleva per inferenza e un dato MANCANTE non vale zero.
L'esito del piano è uno fra COMPLETO (tutti i passi pronti, nessuna domanda, tema non coperto, rinvio o rifiuto), PARZIALE (alcuni passi pronti e altri in attesa, oppure temi non coperti, rinvii o rifiuti; anche un piano senza passi per rifiuto, fuori dominio o solo rinvio), BLOCCATO_DA_DATI (nessun passo pronto e almeno una domanda: manca il minimo per instradare), con `outcome_reason` se non è COMPLETO. L'esito riguarda il piano, non il merito delle analisi che le skill produrranno. BLOCCATO_DA_FONTI non si applica all'instradamento.

## Limiti e sicurezza
Non inventare competenze che le skill non hanno e non citare skill inesistenti: il validatore accetta solo `repo` e `skill` dello snapshot. Non concludere su convenienza, sostenibilità del debito, sufficienza di liquidità, valutazione, finanziabilità, ammissibilità o rischio; non garantire rendimenti o finanziamenti; non emettere certificazioni o pareri. Non avviare invii, contatti con investitori, richieste di finanziamento, pagamenti o altre azioni esterne. Il validatore controlla la forma e la coerenza del piano, non che l'instradamento sia quello giusto, che i fatti dichiarati siano veri né che lo snapshot sia aggiornato (lo verifica `scripts/check_snapshot.py`). Non trattare dati personali o riservati reali se non necessari.

## Fonti
- [Vocabolario comune di stati ed esiti, skills-core 0.4.0](https://github.com/aigconsulting/skills-core/blob/63b2779f2b6e09548ee006d0ac3c1d9373be2d90/status-vocabulary.md)

L'orchestratore non cita fonti di merito: normativa, principi contabili e dati si consultano con le skill instradate, nel loro repo. La mappa di instradamento riporta lo snapshot dei repo e la matrice delle sovrapposizioni (bozza non approvata).
