# Modello di piano di lavoro

Il piano è un file JSON validabile con `python3 scripts/validate_routing_plan.py piano.json` (dalla radice del repo). Il validatore è condiviso da tutti gli orchestratori: legge il campo `orchestrator` e carica la mappa di quell'orchestratore. Accanto al JSON l'agente può mostrare all'utente una sintesi in tabella; il JSON resta la forma verificabile.

## Campi

| Campo | Tipo | Regola |
| --- | --- | --- |
| `schema_version` | intero | sempre `1` |
| `orchestrator` | testo | `finance-orchestrator` (nome della cartella; il validatore carica la sua mappa) |
| `request_summary` | testo | sintesi della richiesta in almeno tre parole; non un segnaposto; può citare la richiesta dell'utente tra virgolette (non è soggetto al filtro sulle frasi di conclusione) |
| `outcome` | testo | `COMPLETO`, `PARZIALE` o `BLOCCATO_DA_DATI` (vocabolario skills-core 0.4.0) |
| `outcome_reason` | testo o `null` | `null` se `COMPLETO`; altrimenti motivo concreto |
| `steps` | elenco | passi in ordine di esecuzione, vedi sotto; vuoto se non c'è nulla da instradare (rifiuto, fuori dominio, solo rinvio) o se mancano i dati per scegliere anche solo la prima skill (allora `BLOCCATO_DA_DATI` con domande) |
| `questions` | elenco | al massimo 3 domande per volta, ciascuna `{id: "Q1", text, resolves}` con una sola domanda su un solo dato; `resolves` elenca i prerequisiti bloccanti che la risposta sblocca, come `Sx.n` (`S2.1` = primo prerequisito del passo S2): obbligatorio se il piano ha passi, vuoto o assente se non ne ha; lo stesso dato richiesto da più passi ha una sola domanda che li elenca tutti; ogni prerequisito bloccante ha la sua domanda e il passo la attende in `waits_for`; se i prerequisiti bloccanti sono più di 3: esattamente 3 domande (quelle che sbloccano più passi e prerequisiti) e una nota in `notes` che cita ogni prerequisito rimasto senza domanda (`Sx.n` o l'etichetta) e dice che sarà chiesto al giro successivo |
| `not_covered` | elenco | `{topic, reason}` per i temi che nessuna skill dei repo coperti copre (`NON_COPERTO`) |
| `referrals` | elenco | `{repo, skill, note}`: rinvio ad altro dominio AIG, solo testo. `repo` obbligatorio, scelto fra i destinatari dichiarati nella mappa (`funding-orchestrator` per bandi, agevolazioni, ammissibilità, aiuti di Stato e domanda di contributo; i repo `referral` e `referral_repos`): un nome non in elenco è rifiutato. `skill` è `null` (caso normale; sempre `null` per gli orchestratori) oppure una skill elencata per quel repo nello snapshot; mai nei passi. Mai link, mai passo pronto; un repo coperto da questo orchestratore non è un rinvio |
| `refusals` | elenco, facoltativo | `{request, reason}` per le conclusioni richieste e rifiutate (convenienza, sostenibilità, garanzia, certificazione, parere, rating). `request` cita la richiesta («garantiscimi il rendimento» o «richiesta di garanzia di rendimento»), non è soggetto al filtro sulle frasi di conclusione; `reason` non riformula la richiesta come conclusione |
| `notes` | elenco, facoltativo | `{step, text}`: nota su un passo (`step` è l'id del passo, `null` per il piano). Obbligatoria in due casi: per un passo pronto quando un passo consigliato prima (`recommends`) è NEL piano e non è pronto (il testo cita la skill; se la skill consigliata è assente dal piano nessuna nota); per ogni prerequisito bloccante rimasto senza domanda perché le domande sono già 3 (il testo cita il prerequisito e dice che sarà chiesto al giro successivo) |

## Passo

| Campo | Regola |
| --- | --- |
| `id`, `order` | `S1`, `S2`...; `order` è 1..n nell'ordine dell'elenco |
| `repo`, `skill` | coppia presente nello snapshot della mappa con ruolo «passi» (mai una skill di un repo «solo rinvio testuale», mai un'altra coppia); ogni coppia compare una volta sola |
| `reason` | perché questa skill serve a questa richiesta; concreto, non il solo nome della skill |
| `ready` | regola unica: `true` solo se nessun prerequisito è `MANCANTE`, `DA_CONFERMARE`, `NON_VERIFICABILE`, `CONFLITTO_FONTI` o `IPOTESI` e i passi obbligatori da cui dipende sono pronti. Una skill solo consigliata (`recommends`) non blocca `ready`: se è nel piano e non è pronta serve la nota in `notes`; se è assente dal piano nessuna nota. I dati necessari alla skill sono fatti (`repo` e `skill` null) e bloccano |
| `prerequisites` | `{item, repo, skill, status, note}`: `repo` e `skill` indicano la skill che produce il prerequisito (mai la skill del passo stesso), oppure entrambi `null` se è un fatto; `item` può essere un'etichetta breve («Cap table», «CFADS»), mai un segnaposto intero («n.d.», «da verificare»); `status` dal vocabolario (`VERIFICATO` non ammesso per esiti di skill); `note` obbligatoria (non segnaposto) se il prerequisito è un esito di skill non presente nel piano e già noto, con il riferimento della dichiarazione dell'utente (messaggio, data), altrimenti `null` |
| `waits_for` | elenco di id domanda; vuoto se `ready`, non vuoto se non pronto: contiene le domande che risolvono i prerequisiti bloccanti del passo (un passo che dipende solo da un passo precedente non pronto attende le domande di quel passo) |
| `condition` | facoltativo: quando il passo si esegue solo secondo l'esito di un passo precedente; la valutazione resta alla skill |
| `overlap` | obbligatorio sul primo passo di un gruppo di sovrapposizione della mappa, facoltativo (ma validato) sugli altri: `{group, status: "PROPOSTA", reason, alternatives: [{repo, skill}]}`; le alternative indicano, per ogni altro candidato del gruppo, almeno una delle sue skill (ne basta una per candidato) e non sono passi del piano |

Gli esiti già in possesso dell'utente sono `DICHIARATO` (l'orchestratore non li verifica). Un fatto non fornito è `MANCANTE`; un fatto ambiguo è `DA_CONFERMARE`; una stima è `IPOTESI`. L'esito di un passo del piano non ancora eseguito, usato come prerequisito di un passo successivo, è `PROPOSTA` se non c'è dichiarazione dell'utente (mai `VERIFICATO`).

| Come lo dice l'utente | Stato |
| --- | --- |
| Fatto preciso (importo, data completa, periodo, valuta) | `DICHIARATO` con nota |
| Fatto vago («in scadenza a marzo», senza anno né importo) | `DA_CONFERMARE` |
| Stima dell'utente su costi, ricavi, tassi («stimato», «circa») | `IPOTESI` |
| Non citato | `MANCANTE` |
| Esito di un passo del piano non ancora eseguito | `PROPOSTA` |

Rifiuto o instradamento: `refusals` solo se la richiesta chiede un parere, una decisione o un giudizio di merito («cosa facciamo?», «è sostenibile?», «dimmi se conviene»); «come impostiamo l'analisi», «vogliamo capire la sostenibilità», «come verifichiamo…» sono instradamento.

## Scheletro

```json
{
  "schema_version": 1,
  "orchestrator": "finance-orchestrator",
  "request_summary": "…",
  "outcome": "PARZIALE",
  "outcome_reason": "…",
  "steps": [
    {
      "id": "S1", "order": 1,
      "repo": "financial-analysis-skills", "skill": "financial-business-plan-designer",
      "reason": "…", "ready": true,
      "prerequisites": [{"item": "…", "repo": null, "skill": null, "status": "DICHIARATO", "note": null}],
      "waits_for": [],
      "overlap": {"group": "OV-C4-plan", "status": "PROPOSTA", "reason": "…",
                  "alternatives": [{"repo": "business-funding-skills", "skill": "business-application-drafter"}]}
    }
  ],
  "questions": [{"id": "Q1", "text": "…?", "resolves": ["S2.1"]}],
  "not_covered": [],
  "referrals": [{"repo": "funding-orchestrator", "skill": null, "note": "…"}],
  "refusals": [{"request": "«…» (richiesta citata)", "reason": "…"}],
  "notes": [{"step": "S1", "text": "… repo/skill consigliata prima non pronta …"}]
}
```

## Coerenza dell'esito

- `COMPLETO`: almeno un passo, tutti pronti, nessuna domanda, nessun tema non coperto, rinvio o rifiuto; `outcome_reason` è `null`.
- `PARZIALE`: con passi, almeno un passo pronto e (almeno un passo non pronto, oppure temi non coperti, rinvii o rifiuti); senza passi, nessuna domanda e almeno un tema non coperto, rinvio o rifiuto (rifiuto, fuori dominio, tema non coperto, solo rinvio). Con `outcome_reason`.
- `BLOCCATO_DA_DATI`: nessun passo pronto e almeno una domanda (massimo 3), con passi tutti non pronti oppure senza passi (mancano i dati per scegliere anche solo la prima skill). Con `outcome_reason`.
- Un piano senza passi, domande, temi non coperti, rinvii o rifiuti è vuoto e non è valido.

Scelta concordata sul piano senza passi: `PARZIALE` con motivo se la richiesta è solo rifiuto, fuori dominio, tema non coperto o solo rinvio (nessuna domanda); `BLOCCATO_DA_DATI` se mancano i dati per instradare e si pongono domande. È la regola del GDPR orchestrator; l'AI Act orchestrator, nella versione precedente, usava `BLOCCATO_DA_DATI` anche per il primo caso.

Esempi: `example-plan.json` (round seed, passi pronti e uno in attesa, rinvio a `funding-orchestrator`), `example-plan-rischio.json` (catena dei rischi), `example-plan-bloccato.json` (nessun passo, tre domande), `example-plan-rifiuto.json` (rifiuto con richiesta citata, nota su un esito consigliato non pronto, rinvio), `example-plan-oltre-tre.json` (quattro prerequisiti bloccanti, tre domande, nota sul quarto).

## Cosa il piano non contiene

Nessun campo di conclusione: né convenienza, né sostenibilità, né VAN o TIR, né rating, né ammissibilità, né parere, né certificazione, né classe di rischio. Quelle valutazioni spettano alle skill dedicate e, per le conclusioni professionali, a un professionista abilitato. Nessun link: le skill altrui si citano per nome.
