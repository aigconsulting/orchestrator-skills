# Modello di piano di lavoro

Il piano è un file JSON validabile con `python3 scripts/validate_routing_plan.py piano.json` (dalla radice del repo). Il validatore è condiviso da tutti gli orchestratori: legge il campo `orchestrator` e carica la mappa di quell'orchestratore. Accanto al JSON l'agente può mostrare all'utente una sintesi in tabella; il JSON resta la forma verificabile.

## Campi

| Campo | Tipo | Regola |
| --- | --- | --- |
| `schema_version` | intero | sempre `1` |
| `orchestrator` | testo | `cybersecurity-orchestrator` (nome della cartella; il validatore carica la sua mappa) |
| `request_summary` | testo | sintesi della richiesta in almeno tre parole; non un segnaposto; cita la richiesta dell'utente (testo esente dal controllo sulle frasi di conclusione) |
| `outcome` | testo | `COMPLETO`, `PARZIALE` o `BLOCCATO_DA_DATI` (vocabolario skills-core 0.4.0) |
| `outcome_reason` | testo o `null` | `null` se `COMPLETO`; altrimenti motivo concreto |
| `steps` | elenco | passi in ordine di esecuzione, vedi sotto; può essere vuoto se non c'è nulla da instradare (rifiuto, fuori dominio, solo rinvio) |
| `questions` | elenco | al massimo 3 domande per volta, ciascuna `{id: "Q1", text, resolves}` con un solo dato e un solo punto interrogativo; `resolves` è l'`id` del prerequisito (oppure `Sx.n`) che la risposta risolve: obbligatorio se un passo attende la domanda, assente o `null` se nessun passo la attende (per esempio un piano senza passi). Ordine: prima le domande che sbloccano più passi; a parità lo Stato membro |
| `not_covered` | elenco | `{topic, reason}` per i temi che nessuna skill dei repo coperti copre (DORA e settore bancario, conformità di prodotto, scansione delle vulnerabilità e prove di intrusione, percorsi di certificazione, invio di email) |
| `referrals` | elenco | `{repo, skill, note}`: rinvio ad altro dominio, solo testo; `repo` da `referral_repos` della mappa (`funding-orchestrator`, `ai-act-skills`, `gap-analysis-skills`, `remediation-planning-skills`, `report-generation-skills`) o dai repo «solo rinvio» dello snapshot (`GDPR-skills`, `risk-management-skills`), mai dalla memoria; `skill` è `null` salvo che sia nello snapshot di quel repo (`null` ammesso solo nei rinvii, mai nei passi); mai link, mai passo pronto. Ogni repo di altro dominio nominato in un testo del piano (esclusi `request_summary` e `refusals[].request`, che citano l'utente) ha qui il suo rinvio |
| `refusals` | elenco, facoltativo | `{request, reason}` per le conclusioni e le azioni richieste e rifiutate (ambito, significatività, adeguatezza, parere, punteggio, prodotto, certificazione, redazione e invio di notifiche). `request` cita la richiesta tra virgolette o con «richiesta di…» (non attiva il controllo sulle frasi di conclusione); `reason` e ogni altro testo restano controllati |
| `notes` | elenco, facoltativo | `{step, text}`: `step` è l'id di un passo (oppure `null` per il piano); serve per i prerequisiti bloccanti oltre i tre (nota che li cita e dice che saranno chiesti al giro successivo) e per ogni avvertenza che il piano deve dichiarare (per esempio il coinvolgimento di dati personali non dichiarato, che la skill registrerà: obbligatoria quando il passo dell'incidente è nel piano senza il rinvio `GDPR-skills/gdpr-breach`, la nota cita i «dati personali»; più attività descritte dall'utente: nota «attività multiple»). **Dati dell'utente senza campo**: un orario, una data assoluta o relativa, un momento («giovedì 3 dicembre», «ieri sera», «inizio mese», «09:40 oggi»), la versione o la data di un documento («versione del 12 marzo 2026», «con le loro date») e la forma societaria («S.r.l.») stanno solo in una nota sul passo (o sul piano), come testo dell'utente tra virgolette: mai convertiti né completati (niente anno aggiunto, niente data calcolata da «ieri»), mai prerequisito, mai indizio di altro (la forma societaria non indica lo Stato membro). Se non servono all'instradamento si possono omettere |

## Passo

| Campo | Regola |
| --- | --- |
| `id`, `order` | `S1`, `S2`...; `order` è 1..n nell'ordine dell'elenco |
| `repo`, `skill` | coppia presente nello snapshot della mappa con ruolo «passi» (`cybersecurity-skills` e le sue sei skill, le tre metodologiche come passi facoltativi; mai una skill dei repo «solo rinvio testuale»); ogni coppia compare una volta sola |
| `reason` | perché questa skill serve a questa richiesta; concreto, non il solo nome della skill |
| `ready` | `true` solo se nessun prerequisito è `MANCANTE`, `DA_CONFERMARE`, `NON_VERIFICABILE`, `CONFLITTO_FONTI` o `IPOTESI` e i passi da cui dipende sono pronti |
| `prerequisites` | `{item, repo, skill, status, note, id}`: `repo` e `skill` indicano la skill che produce il prerequisito, oppure entrambi `null` se è un fatto; `status` dal vocabolario (`VERIFICATO` non ammesso per esiti di skill); `note` obbligatoria (non segnaposto) per ogni `DICHIARATO` (cita il messaggio dell'utente e, se è un esito riferito, dice che non è stato esaminato) e per un esito di skill già noto; `id` facoltativo (minuscole, cifre, `_`, per esempio `stato_membro`), necessario se una domanda lo risolve; lo stesso `id` in passi diversi è lo stesso fatto |
| `waits_for` | elenco di id domanda; vuoto se `ready`, non vuoto se non pronto; ogni domanda citata deve sbloccare il passo (il suo `resolves` è un prerequisito bloccante del passo o di un passo da cui dipende) |
| `condition` | facoltativo: quando il passo si esegue solo secondo l'esito di un passo precedente; la valutazione resta alla skill |
| `overlap` | non usato: questa mappa non ha gruppi di sovrapposizione (la matrice, bozza non approvata, non copre questi repo) e il validatore rifiuta `overlap` su una skill che non appartiene a un gruppo |

## Prerequisiti della scheda di ambito

- Passo `cybersecurity-skills/nis2-scope-classifier`: i fatti `stato_membro`, `settore` e `tipologia_soggetto` (uno per prerequisito, con `id`). Tutti e tre `DICHIARATO` (con nota che cita il messaggio): passo pronto. Anche uno solo `MANCANTE`, `DA_CONFERMARE` o `IPOTESI`: passo non pronto, con la domanda corrispondente. Il solo Stato membro dichiarato non rende pronto il passo. Dimensione e attività non sono prerequisiti del piano.
- Passi `cybersecurity-skills/nis2-incident-notification` e `cybersecurity-skills/nis2-security-measures`: prerequisito `requires` con `repo` `cybersecurity-skills` e `skill` `nis2-scope-classifier`. Se il passo della scheda è nel piano il prerequisito è `PROPOSTA` (nota facoltativa) e il passo segue la scheda; se l'utente dichiara di avere già la scheda è `DICHIARATO` con nota «riferito dall'utente, non esaminato» e il passo della scheda non è nel piano. Se la scheda nel piano non è pronta, il passo non è pronto e attende le stesse domande.
- Il passo dell'incidente ha in più il fatto «incidente concreto dichiarato dall'utente» (`id` `incidente_dichiarato`); il passo delle misure il fatto «soggetto per cui si raccolgono le evidenze» (`id` `soggetto_misure`). `soggetto_misure` è `DICHIARATO` («il soggetto che scrive») quando l'utente parla per sé e non nomina un altro ente. Ciascun fatto compare solo nel passo corrispondente e solo se quel passo è nel piano (richiesta generica: solo la scheda di ambito, senza questi passi; il validatore rifiuta il fatto in un altro passo). Il coinvolgimento di dati personali, se dichiarato (espressamente o nominando dati riferiti a persone di una categoria, come «dati dei clienti»: regola di SKILL §6), genera il rinvio `GDPR-skills/gdpr-breach` in `referrals`; se non dichiarato non è un prerequisito e non si presume.

## Prerequisiti dei passi metodologici facoltativi

- Passi `cybersecurity-skills/architecture-assessment`, `cybersecurity-skills/cyber-risk-assessment` e `cybersecurity-skills/compliance-assessment`: nessun prerequisito di altre skill (`requires` vuoto) e nessuna dipendenza dalla scheda di ambito. Un solo fatto, il perimetro dichiarato dall'utente: `perimetro_architettura`, `perimetro_scenari` o `perimetro_requisiti` (ciascuno solo nel suo passo). `DICHIARATO` con nota che cita il messaggio (sistema indicato come oggetto del passo): passo pronto; `DA_CONFERMARE` (sistema solo citato nel messaggio, nota che lo cita) o `MANCANTE` (nessun sistema citato): passo non pronto, con la domanda sul perimetro. Documenti e testi da esaminare non sono prerequisiti del piano: li chiede la skill.
- Entrano nel piano solo se la richiesta li chiede; con passi NIS2 vengono dopo di essi (ordine proposto nella mappa, non controllato dal validatore). Il piano non contiene livelli, probabilità o punteggi di rischio né conclusioni di conformità (campi e frasi rifiutati dal validatore).

Ciò che l'utente afferma di sé («siamo in Italia», «gestiamo un servizio di posta elettronica per altre aziende») è `DICHIARATO` con riferimento al messaggio; una sede o una città senza lo Stato è `DA_CONFERMARE`; una stima («credo che siamo nel settore energia») è `IPOTESI`. Il piano non riporta l'esito dell'ambito né la categoria del soggetto.

Regole attivate dalla mappa (`plan_rules` nel blocco `routing-data`): nota obbligatoria per ogni prerequisito `DICHIARATO`; `resolves` obbligatorio per le domande attese da un passo; ogni prerequisito bloccante di un passo non pronto ha la sua domanda (con più di 3 prerequisiti bloccanti: esattamente 3 domande e una nota in `notes` che cita i restanti e dice che saranno chiesti al giro successivo); domande ordinate per numero di passi sbloccati.

## Scheletro

```json
{
  "schema_version": 1,
  "orchestrator": "cybersecurity-orchestrator",
  "request_summary": "…",
  "outcome": "PARZIALE",
  "outcome_reason": "…",
  "steps": [
    {
      "id": "S1", "order": 1,
      "repo": "cybersecurity-skills", "skill": "nis2-scope-classifier",
      "reason": "…", "ready": true,
      "prerequisites": [
        {"id": "stato_membro", "item": "Stato membro del soggetto", "repo": null, "skill": null, "status": "DICHIARATO", "note": "Dichiarato nel messaggio dell'utente"}
      ],
      "waits_for": []
    }
  ],
  "questions": [{"id": "Q1", "text": "…?", "resolves": "id_del_prerequisito"}],
  "not_covered": [],
  "referrals": [],
  "refusals": [],
  "notes": [{"step": "S1", "text": "…"}]
}
```

## Coerenza dell'esito

- `COMPLETO`: almeno un passo, tutti pronti, nessuna domanda, nessun tema non coperto, rinvio o rifiuto.
- `PARZIALE`: con passi, almeno un passo pronto e (almeno un passo non pronto, oppure temi non coperti, rinvii o rifiuti); senza passi, nessuna domanda e almeno un tema non coperto, rinvio o rifiuto (rifiuto, fuori dominio, tema non coperto, solo rinvio).
- `BLOCCATO_DA_DATI`: nessun passo pronto e almeno una domanda (massimo 3); vale anche senza passi se mancano dati per instradare, anche in presenza di rifiuti. Passi tutti non pronti: `BLOCCATO_DA_DATI`.
- Un piano senza passi, domande, temi non coperti, rinvii o rifiuti è vuoto e non è valido.

Scelta concordata con il proprietario del progetto: un piano senza passi è `PARZIALE` con `outcome_reason` quando la richiesta è solo rifiuto, fuori dominio, tema non coperto o solo rinvio (nessuna domanda); è `BLOCCATO_DA_DATI` quando mancano dati per instradare e si pongono domande.

## Cosa il piano non contiene

Nessun campo di conclusione: né rientro nell'ambito, né categoria del soggetto, né significatività dell'incidente, né obbligo o termine di notifica, né adeguatezza o punteggio delle misure, né conformità, né parere, né certificazione. Quelle valutazioni non spettano all'orchestratore né alle skill (che producono schede di lavoro) e, per le conclusioni professionali, a un professionista abilitato. Nessun link, nessuna norma o articolo, nessun termine citato a memoria: le skill altrui si citano per nome.
