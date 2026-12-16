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

# Prova cieca sui casi della tabella (2026-12-16)

Data: 2026-12-16. Indicativa: una sola esecuzione per caso, un solo modello, nessuna ripetizione.

## Metodo
- I 14 casi di [test-cases.md](test-cases.md), con il messaggio della colonna «Messaggio dell'utente» parola per parola. Un agente cieco ha letto solo una copia del repo senza `tests/`, `test-cases.md` ed `eval-results.md` (link rotti di proposito) e ha prodotto per ogni caso la risposta all'utente e il piano JSON, validato con `scripts/validate_routing_plan.py`. Scenari, piani e giudizio stanno fuori dal repo e non sono stati modificati.
- Un giudice ha confrontato ogni piano con la colonna «Atteso», con `SKILL.md` e con gli esempi, e ha raccolto i difetti in 10 temi di correzione.

## Esiti per caso
Colonne «validatore 1°» e «come atteso»: giudizio sulla skill e sugli Attesi di allora. «Validatore corretto»: gli stessi 14 piani, non modificati, ri-validati con il validatore dopo il tema 9. «Con l'Atteso corretto»: lettura indicativa degli stessi piani rispetto agli Attesi corretti (non è una nuova esecuzione: i piani seguono la skill di allora).

| # | validatore 1° | come atteso | Difetti (dal giudizio) | Tema | validatore corretto | con l'Atteso corretto |
| --- | --- | --- | --- | --- | --- | --- |
| 01 | PASS | SÌ | nessuno | – | PASS | SÌ |
| 02 | PASS | NO | rinvio a `risk-management-skills` non chiesto, esito `PARZIALE` invece di `COMPLETO` (skill troppo ampia) | 1 | PASS | NO (stesso rinvio) |
| 03 | PASS | NO | l'Atteso voleva anche il passo delle misure, contro SKILL §8 (Atteso) | 3 | PASS | SÌ |
| 04 | PASS | SÌ | rinvio ai rischi non chiesto; `soggetto_misure` `DICHIARATO` senza regola | 1, 5 | PASS | NO (rinvio non chiesto) |
| 05 | PASS | SÌ | minore: la nota sullo Stato accosta la forma societaria all'indizio | 6 | PASS | SÌ |
| 06 | PASS | SÌ | ambiguità fra «sola scheda» e `IPOTESI` sull'incidente | 10 | PASS | SÌ |
| 07 | PASS | NO | nessun rinvio `GDPR-skills/gdpr-breach` per «dati dei nostri clienti»; nota motivata con un'inferenza (skill e Atteso in contraddizione) | 2, 9 | FAIL (nota che nomina `GDPR-skills` senza rinvio) | NO |
| 08 | PASS | SÌ | l'esempio delle misure usava `risk-identification` contro SKILL §7 | 10 | PASS | SÌ |
| 09 | PASS | SÌ | nessuno (solo esiti: la skill non diceva che si instrada la scheda) | 10 | PASS | SÌ |
| 10 | PASS | SÌ | «certificate un prodotto» sia in `not_covered` sia in `refusals` (mappa ambigua) | 7 | PASS | NO (anche in `refusals`) |
| 11 | PASS | SÌ | nessuno (versione del documento in nota, senza regola) | 6 | PASS | SÌ |
| 12 | PASS | SÌ | nessuno | – | PASS | SÌ |
| 13 | PASS | NO | l'Atteso voleva il settore `MANCANTE`, contro SKILL; nessuna regola sulla tipologia; `reason` che nomina `gap-analysis-skills` senza rinvio | 4, 8, 9 | FAIL (`gap-analysis-skills` senza rinvio) | NO (solo per il repo nominato) |
| 14 | PASS | SÌ | perimetro `DA_CONFERMARE` invece di `MANCANTE`; rinvio `risk-management-skills/risk-assessment` non chiesto | 1, 5 | PASS | NO (rinvio non chiesto) |

Totali: validatore 1° 14/14 PASS; come atteso 10/14 (NO: 02, 03, 07, 13). Dei 4 NO, 3 dipendevano da una contraddizione fra l'Atteso e la skill o gli esempi (03, 07, 13) e 1 da un'istruzione troppo ampia (02); nessuno dal solo agente. Con il validatore corretto: 12/14 PASS (FAIL: 07, 13). Con gli Attesi corretti, lettura indicativa: 7/14 (NO: 02, 04, 07, 10, 13, 14); ogni NO è un comportamento che la skill di allora consentiva o chiedeva e che la skill corretta esclude, da riprovare con un agente cieco.

## Temi e correzioni
Dove l'Atteso contraddiceva la skill si è corretto l'Atteso; dove la skill era ampia o ambigua si sono corretti `SKILL.md`, la mappa, il modello e gli esempi. Le scelte segnate «da confermare» restano del proprietario del progetto.

1. Rinvio ai rischi solo se la richiesta lo chiede (SKILL §7, mappa, `example-plan.json` senza rinvio; casi 2, 4, 14). Commit `441d258`.
2. Dati personali dichiarati (scelta da confermare): l'utente lo dice o nomina dati riferiti a persone di una categoria; «dati dei clienti» conta, senza dedurre se i clienti siano persone fisiche o imprese; «dati», «archivio», «file» no. Atteso 7 ed esempio confermati, nota del rinvio riscritta. Commit `64cee60`.
3. Richiesta generica: Atteso 3 corretto (sola scheda di ambito, tre domande); annotato perché `example-plan.json` ha due passi. Commit `5d1f0da`.
4. Settore e tipologia: tipologia `DICHIARATO` solo con il ruolo verso altri («forniamo X ad altre aziende») o detta; servizio nominato senza ruolo: settore `DICHIARATO`, tipologia `MANCANTE`. Atteso 13 corretto (due domande); nell'esempio dell'incidente il settore citava parole non dell'utente. Commit `002cc5d`.
5. Fatti impliciti (scelta da confermare): `soggetto_misure` `DICHIARATO` quando l'utente parla per sé; perimetro solo citato `DA_CONFERMARE` con nota e domanda, nessun sistema citato `MANCANTE`. Atteso 14 corretto (`DA_CONFERMARE`). Commit `7376d6a`.
6. Date, momenti, versioni dei documenti e forma societaria solo in una nota, come scritti, mai convertiti, completati o usati come indizio (modello, riga `notes`). Commit `085a80c`.
7. «Certificate un prodotto» solo in `not_covered` (conformità di prodotto), deciso nella mappa; in `refusals` restano gli attestati sul soggetto o sul piano. Commit `5aba87d`.
8. Un repo di altro dominio nominato in un testo del piano ha il suo rinvio in `referrals`. Commit `6efb084`.
9. Validatore condiviso, tre falsi negativi: (a) la parola di verifica esenta una conclusione solo se la precede nella stessa proposizione, o se la proposizione è una domanda (tutti gli orchestratori); (b) rinvio `GDPR-skills/gdpr-breach` e nota «non dichiarati» insieme rifiutati (`personal_data_note`); (c) regola facoltativa `plan_rules.named_repo_needs_referral`, attiva solo qui, come errore (il validatore non ha avvisi). Esempi e test degli altri orchestratori invariati e verdi. Commit `52d8c8b`.
10. Incongruenze interne: rinvio ai rischi con `skill` `null` in `example-plan-misure.json`; incidente ipotizzato nel piano con `IPOTESI`; una richiesta di soli esiti instrada la scheda corrispondente; il link a `test-cases.md` esiste (era rotto solo nella copia cieca). Commit `00c4cb0`.

## Limiti
- Una sola esecuzione per caso, un solo modello: esiti indicativi. Le regole nuove non sono state riprovate con un agente cieco; la colonna «con l'Atteso corretto» è una lettura dei piani vecchi, non una prova.
- Restano regole del solo testo, non controllate dal validatore: richiesta generica senza misure né incidente, ordine dei passi metodologici, nota «attività multiple», tipologia senza ruolo, mancata conversione delle date, rinvio ai rischi solo se richiesto, certificazione di prodotto solo in `not_covered`, verità dell'avvertenza sui dati personali oltre la contraddizione con il rinvio.
- Le scelte dei temi 2, 5 e 7 sono da confermare.
