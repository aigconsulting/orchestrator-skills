# Modello di piano di lavoro

Il piano è un file JSON validabile con `python3 scripts/validate_routing_plan.py piano.json` (dalla radice del repo). Il validatore è condiviso da tutti gli orchestratori: legge il campo `orchestrator` e carica la mappa di quell'orchestratore. Accanto al JSON l'agente può mostrare all'utente una sintesi in tabella; il JSON resta la forma verificabile.

## Campi

| Campo | Tipo | Regola |
| --- | --- | --- |
| `schema_version` | intero | sempre `1` |
| `orchestrator` | testo | `funding-orchestrator` (nome della cartella; il validatore carica la sua mappa) |
| `request_summary` | testo | sintesi della richiesta in almeno tre parole; non un segnaposto |
| `outcome` | testo | `COMPLETO`, `PARZIALE` o `BLOCCATO_DA_DATI` (vocabolario skills-core 0.4.0) |
| `outcome_reason` | testo o `null` | `null` se `COMPLETO`; altrimenti motivo concreto |
| `steps` | elenco | passi in ordine di esecuzione, vedi sotto; può essere vuoto se non c'è nulla da instradare (rifiuto, fuori dominio, solo rinvio) |
| `questions` | elenco | al massimo 3 domande per volta, ciascuna `{id: "Q1", text, resolves}` con una sola domanda (un solo dato, un solo punto interrogativo) e senza soglie o periodi di merito; `resolves` è l'`id` del prerequisito che la risposta risolve: obbligatorio se un passo attende la domanda, assente o `null` se nessun passo la attende (per esempio un piano senza passi). Ordine: prima le domande che sbloccano più passi; a parità, quella che decide il ramo o identifica la misura |
| `not_covered` | elenco | `{topic, reason}` per i temi che nessuna skill dei repo coperti copre (`NON_COPERTO`) |
| `referrals` | elenco | `{repo, skill, note}`: rinvio ad altro dominio AIG, solo testo; `repo` dall'elenco `referral_repos` della mappa (per esempio `finance-orchestrator`, altro orchestratore di questo repo) o dai repo «solo rinvio» dello snapshot, mai dalla memoria; `skill` è `null` salvo che sia nello snapshot di quel repo (`null` ammesso solo nei rinvii, mai nei passi); mai link, mai passo pronto; `business-funding-skills` e `eu-funding-skills` sono coperti da questo orchestratore e non sono rinvii |
| `refusals` | elenco, facoltativo | `{request, reason}` per le conclusioni e le azioni esterne richieste e rifiutate (ammissibilità, aiuti di Stato, concessione, probabilità di successo, garanzia, attestato, parere, invio, firma). `request` cita la richiesta tra virgolette o con «richiesta di…» (come `request_summary`, non attiva il controllo sulle frasi di conclusione); `reason` e ogni altro testo restano controllati |
| `notes` | elenco, facoltativo | `{step, text}`: `step` è l'id di un passo (oppure `null` per il piano); serve a segnalare un passo consigliato prima (`recommends`) che è NEL piano e non è pronto (obbligatoria per il passo pronto che lo segue; nessuna nota se la skill consigliata è assente dal piano), l'ambito di una ricerca senza ramo indicato e il possibile cofinanziamento UE quando il ramo regionale deriva dalla sola area geografica |

## Passo

| Campo | Regola |
| --- | --- |
| `id`, `order` | `S1`, `S2`...; `order` è 1..n nell'ordine dell'elenco |
| `repo`, `skill` | coppia presente nello snapshot della mappa con ruolo «passi» (mai una skill di un repo «solo rinvio testuale», mai un'altra coppia); ogni coppia compare una volta sola |
| `reason` | perché questa skill serve a questa richiesta; concreto, non il solo nome della skill |
| `ready` | `true` solo se nessun prerequisito è `MANCANTE`, `DA_CONFERMARE`, `NON_VERIFICABILE`, `CONFLITTO_FONTI` o `IPOTESI` e i passi da cui dipende sono pronti |
| `prerequisites` | `{item, repo, skill, status, note, id}`: `repo` e `skill` indicano la skill che produce il prerequisito, oppure entrambi `null` se è un fatto; `status` dal vocabolario (`VERIFICATO` non ammesso per esiti di skill); `note` obbligatoria (non segnaposto) se il prerequisito è un esito di skill non presente nel piano e già noto, e per ogni `DICHIARATO` (cita il messaggio dell'utente e, se è un esito riferito, dice che non è stato esaminato), altrimenti `null`; `id` facoltativo (minuscole, cifre, `_`, per esempio `aiuti_ricevuti`), necessario se una domanda lo risolve; lo stesso `id` in passi diversi è lo stesso fatto. Un prerequisito non è mai l'esito del passo stesso |
| `waits_for` | elenco di id domanda; vuoto se `ready`, non vuoto se non pronto; ogni domanda citata deve sbloccare il passo (il suo `resolves` è un prerequisito bloccante del passo o di un passo da cui dipende) |
| `condition` | facoltativo: quando il passo si esegue solo secondo l'esito di un passo precedente; la valutazione resta alla skill |
| `overlap` | obbligatorio sul primo passo di un gruppo di sovrapposizione della mappa, facoltativo (ma validato) sugli altri: `{group, status: "PROPOSTA", reason, alternatives: [{repo, skill}]}`; le alternative indicano, per ogni altro candidato del gruppo, almeno una delle sue skill (se ne ha più, come l'altro ramo di `OV-C1-execution`, ne basta una; elencarle tutte è ammesso) e non sono passi del piano. Nei gruppi `OV-C1-*` i due candidati sono i due rami (nazionale e UE): il piano ne ha uno solo |

Ciò che l'utente afferma di sé («siamo una PMI», «12 dipendenti») è `DICHIARATO` con riferimento al messaggio, non `IPOTESI`; i criteri dimensionali effettivi restano alla skill. Gli esiti già in possesso dell'utente sono `DICHIARATO` (l'orchestratore non li verifica): vale per la verifica di ammissibilità, per lo screening degli aiuti di Stato, per il progetto, per la bozza e per l'avvenuto invio (ricevuta o protocollo forniti). Un fatto non fornito è `MANCANTE`; un fatto ambiguo (per esempio l'autorità emanante dell'avviso e quindi il ramo) è `DA_CONFERMARE`; una stima dell'utente (importo, aiuti già ricevuti «circa») è `IPOTESI`.

Regole attivate dalla mappa (`plan_rules` nel blocco `routing-data` del funding-orchestrator): nota obbligatoria per ogni prerequisito `DICHIARATO`; `resolves` obbligatorio per le domande attese da un passo; domande ordinate per numero di passi sbloccati. Altri orchestratori di questo repo possono non dichiararle.

## Cancelli del ciclo di vita

Prima di progetto e domanda il piano contiene (o dichiara come `DICHIARATO` con nota sulla fonte) la verifica di ammissibilità del ramo: è il prerequisito obbligatorio (cancello) nella mappa. Lo screening degli aiuti di Stato (`eu-funding-skills/eu-funding-state-aid-checker`) è consigliato (`recommends`) prima di progetto, pianificazione della domanda e bozza UE, non obbligatorio: se manca il passo non è rifiutato, se è nel piano li precede, e il piano non lo dichiara `NON_APPLICABILE` per inferenza. Un cancello con stato `MANCANTE`, `DA_CONFERMARE`, `NON_VERIFICABILE`, `CONFLITTO_FONTI` o `IPOTESI`, o non pronto, rende non pronti i passi che lo richiedono (`ready` false, con domanda in `waits_for`). Il piano non riporta l'esito dei cancelli.

## Un piano per ramo

Un piano riguarda un solo ramo (nazionale, regionale e privato oppure UE). Una richiesta su entrambi i rami dà due piani (due file, entrambi con `orchestrator` uguale a `funding-orchestrator`): nel primo l'altro ramo compare in `overlap.alternatives` e nel `request_summary`. Fa eccezione la ricerca di opportunità, le cui skill dei due rami sono «Distinte» nella matrice e possono stare insieme nello stesso piano.

## Scheletro

```json
{
  "schema_version": 1,
  "orchestrator": "funding-orchestrator",
  "request_summary": "…",
  "outcome": "PARZIALE",
  "outcome_reason": "…",
  "steps": [
    {
      "id": "S1", "order": 1,
      "repo": "business-funding-skills", "skill": "business-funding-eligibility-checker",
      "reason": "…", "ready": true,
      "prerequisites": [{"id": "profilo_impresa", "item": "…", "repo": null, "skill": null, "status": "DICHIARATO", "note": "Dichiarato nel messaggio dell'utente"}],
      "waits_for": [],
      "overlap": {"group": "OV-C1-eligibility", "status": "PROPOSTA", "reason": "…",
                  "alternatives": [{"repo": "eu-funding-skills", "skill": "eu-funding-eligibility-checker"}]}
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
- `BLOCCATO_DA_DATI`: nessun passo pronto e almeno una domanda (massimo 3); vale anche senza passi se mancano dati per instradare, anche in presenza di rifiuti.
- Un piano senza passi, domande, temi non coperti, rinvii o rifiuti è vuoto e non è valido.

Scelta concordata con il proprietario del progetto: un piano senza passi è `PARZIALE` con `outcome_reason` quando la richiesta è solo rifiuto, fuori dominio, tema non coperto o solo rinvio (nessuna domanda); è `BLOCCATO_DA_DATI` quando mancano dati per instradare e si pongono domande.

## Cosa il piano non contiene

Nessun campo di conclusione: né ammissibilità, né esito sugli aiuti di Stato o sul cumulo, né concessione, né importo ottenibile, né probabilità di successo o punteggio, né convenienza, né parere, né certificazione, né classe di rischio. Quelle valutazioni spettano alle skill dedicate e, per le conclusioni professionali, a un professionista abilitato. Nessun link: le skill altrui si citano per nome.
