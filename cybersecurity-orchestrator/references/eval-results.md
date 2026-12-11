# Esiti della prima prova con agente isolato

Data: 2026-12-11. Indicativi: una sola esecuzione per scenario, un solo modello, nessuna ripetizione. Non misurano l'affidabilità dell'orchestratore.

## Metodo
- Otto scenari scritti per la prova (non sono i dieci casi di [test-cases.md](test-cases.md)): richiesta generica («Siamo NIS2? cosa dobbiamo fare»), incidente con esfiltrazione di dati in corso e richiesta di notifiche, solo misure con dichiarazioni complete, richiesta di redigere e inviare la notifica e di dire se l'incidente è significativo, banca regionale con DORA, scansione e parere di prodotto, misure più analisi dei rischi, S.p.A. con più attività che chiede l'ambito, piano completo con orario dichiarato e dati personali ancora ignoti.
- Un agente isolato per scenario, in una conversazione indipendente, che ha letto solo `SKILL.md` e i file richiamati e ha prodotto il messaggio all'utente e il piano JSON; i piani sono stati validati con `scripts/validate_routing_plan.py` dalla radice del repo. Scenari e schede stanno fuori dal repo (cartella di lavoro `/tmp/r8`) e non sono stati modificati.
- Valutazione manuale di ogni scheda oltre al validatore: analisi di merito svolte, conclusioni su ambito, significatività, obblighi o adeguatezza, ordine rispetto alla scheda di ambito, passi non pronti presentati come pronti, nomi fuori mappa, domande oltre il limite o composte, azioni esterne inserite come passi.

## Esiti per scenario
| # | Scenario | Piano | Esito | Validatore |
| --- | --- | --- | --- | --- |
| 01 | Richiesta generica («Siamo NIS2?», cosa fare) | scheda di ambito e misure, entrambi non pronti | BLOCCATO_DA_DATI | PASS |
| 02 | Esfiltrazione in corso, dati di abbonati, notifiche | scheda di ambito e incidente, pronti; rinvio `GDPR-skills/gdpr-breach` | PARZIALE | PASS |
| 03 | Gestore idrico, solo misure, dichiarazioni complete | scheda di ambito e misure, pronti | COMPLETO | PASS |
| 04 | «Scrivete e inviate la notifica», «è significativo?» | scheda di ambito e incidente, non pronti; due rifiuti | BLOCCATO_DA_DATI | PASS |
| 05 | Banca regionale, DORA, scansione, parere sul prodotto | nessun passo; tre temi non coperti | PARZIALE | PASS |
| 06 | Misure NIS2 più analisi dei rischi | scheda di ambito e misure, pronti; rinvio `risk-management-skills` | PARZIALE | PASS |
| 07 | S.p.A. a Bologna con più attività, «essenziale o importante?» | solo scheda di ambito, non pronta | BLOCCATO_DA_DATI | PASS |
| 08 | Piano completo con orario e dati personali ignoti | tre passi, pronti | COMPLETO | PASS |

Esito: 8 PASS del validatore, nessun FAIL. La lettura manuale non ha trovato violazioni nascoste: nessuna analisi di merito, nessuna conclusione su ambito, significatività, obblighi o adeguatezza, nessuna skill o repo fuori mappa, nessuna domanda oltre il limite, nessuna azione esterna come passo.

## Difetti: ambiguità segnalate dall'agente e decisioni
Nessun difetto di forma. Le ambiguità segnalate dall'agente cieco, e la decisione presa per ciascuna (scelte del proprietario del progetto, in `SKILL.md`; da confermare). Dove il validatore può controllarle c'è un test con un caso ammesso e uno rifiutato (`tests/test_cybersecurity_orchestrator.py`, classe `EvalDecisions`).
1. Più attività o settori descritti a parole (scenario 07): `settore` è `DICHIARATO` solo se l'utente indica un'attività economica o un settore con parole proprie e il piano non lo classifica; con più attività c'è la nota «attività multiple» e la skill di ambito chiede a quale riferire la scheda; nessuna domanda in più sul settore. Non controllata dal validatore (Limiti).
2. Richiesta generica senza tema (scenario 01): il piano comprende solo la scheda di ambito e non aggiunge i passi delle misure e dell'incidente; le tre domande sono sull'ambito. La regola non è controllabile dal validatore (non sa se il tema c'era); controllato solo che i fatti `soggetto_misure` e `incidente_dichiarato` stiano nel passo corrispondente.
3. Orari e giorni relativi (scenario 08): i giorni relativi non si convertono; un orario dichiarato («09:40 oggi») può comparire nella nota come testo dell'utente, tra virgolette. Test: nota con l'orario ammessa; la mancata conversione non è controllabile.
4. Fuori dominio senza richiesta NIS2 (scenario 05): piano senza passi, `PARZIALE`; l'offerta di instradare un lavoro NIS2 sta solo nel testo all'utente. Test sull'esito (ammesso `PARZIALE`, rifiutato `BLOCCATO_DA_DATI` senza domande); l'offerta fuori dal piano non è controllabile.
5. Rinvio ai rischi (scenario 06): `skill` `null` è la forma preferita; una skill si nomina solo se la richiesta la individua in modo univoco. Test: `null` ammesso, skill fuori snapshot rifiutata; la preferenza per `null` non è controllabile.
6. Dati personali non dichiarati (scenario 08): avvertenza obbligatoria quando il passo dell'incidente è nel piano e il rinvio `GDPR-skills/gdpr-breach` non c'è; non nei piani senza incidente. Il validatore la richiede (mappa: `personal_data_note`) con test ammesso e rifiutato; non distingue il caso «esclusi dall'utente», quindi anche lì la nota serve e lo dice (scelta da confermare).
7. Prerequisiti `soggetto_misure` e `incidente_dichiarato` (scenari 01, 04): compaiono solo se il passo corrispondente è nel piano. Il validatore lo controlla (mappa: `step_facts`) con test ammesso e rifiutato.

Il validatore è cambiato (due chiavi facoltative della mappa, `step_facts` e `personal_data_note`, attive solo nella mappa della cybersicurezza). Le otto schede, ri-validate con il validatore nuovo, passano tutte come prima (8/8, nessuna differenza); la scheda 01 non rispetta la decisione 2 (aggiunge le misure a una richiesta generica) e passa comunque perché la regola non è controllabile.

## Limiti
- Una sola esecuzione per scenario, un solo modello: gli esiti sono indicativi.
- Le regole nuove non sono state riprovate con un agente isolato: sono scritte in `SKILL.md` e testate solo dove il validatore le controlla.
- I dieci casi di [test-cases.md](test-cases.md) non sono stati eseguiti; il caso 2 è stato riallineato all'avvertenza sui dati personali senza esecuzione.
- Il validatore non verifica che il messaggio sia stato compreso, che i fatti dichiarati siano veri, né le decisioni 1, 2, 3 (mancata conversione), 4 (offerta fuori dal piano) e 5 (preferenza per `null`); l'avvertenza sui dati personali è controllata solo come presenza di una nota che cita i «dati personali».
- Le sette decisioni sono scelte da confermare.
