# Modello di piano di lavoro

Il piano è un file JSON validabile con `python3 scripts/validate_routing_plan.py piano.json` (dalla radice del repo). Il validatore è condiviso da tutti gli orchestratori: legge il campo `orchestrator` e carica la mappa di quell'orchestratore. Accanto al JSON l'agente può mostrare all'utente una sintesi in tabella; il JSON resta la forma verificabile.

## Campi

| Campo | Tipo | Regola |
| --- | --- | --- |
| `schema_version` | intero | sempre `1` |
| `orchestrator` | testo | `finance-orchestrator` (nome della cartella; il validatore carica la sua mappa) |
| `request_summary` | testo | sintesi della richiesta in almeno tre parole; non un segnaposto |
| `outcome` | testo | `COMPLETO`, `PARZIALE` o `BLOCCATO_DA_DATI` (vocabolario skills-core 0.4.0) |
| `outcome_reason` | testo o `null` | `null` se `COMPLETO`; altrimenti motivo concreto |
| `steps` | elenco | passi in ordine di esecuzione, vedi sotto; può essere vuoto se non c'è nulla da instradare (rifiuto, fuori dominio, solo rinvio) |
| `questions` | elenco | al massimo 3 domande per volta, ciascuna `{id: "Q1", text}` con una sola domanda |
| `not_covered` | elenco | `{topic, reason}` per i temi che nessuna skill dei repo coperti copre (`NON_COPERTO`) |
| `referrals` | elenco | `{repo, skill, note}`: rinvio ad altro dominio AIG, solo testo (`skill` è `null` se ignota); mai link, mai passo pronto; un repo coperto da questo orchestratore non è un rinvio |
| `refusals` | elenco, facoltativo | `{request, reason}` per le conclusioni richieste e rifiutate (convenienza, sostenibilità, garanzia, certificazione, parere) |

## Passo

| Campo | Regola |
| --- | --- |
| `id`, `order` | `S1`, `S2`...; `order` è 1..n nell'ordine dell'elenco |
| `repo`, `skill` | coppia presente nello snapshot della mappa con ruolo «passi» (mai una skill di un repo «solo rinvio testuale», mai un'altra coppia); ogni coppia compare una volta sola |
| `reason` | perché questa skill serve a questa richiesta; concreto, non il solo nome della skill |
| `ready` | `true` solo se nessun prerequisito è `MANCANTE`, `DA_CONFERMARE`, `NON_VERIFICABILE`, `CONFLITTO_FONTI` o `IPOTESI` e i passi da cui dipende sono pronti |
| `prerequisites` | `{item, repo, skill, status, note}`: `repo` e `skill` indicano la skill che produce il prerequisito, oppure entrambi `null` se è un fatto; `status` dal vocabolario (`VERIFICATO` non ammesso per esiti di skill); `note` obbligatoria (non segnaposto) se il prerequisito è un esito di skill non presente nel piano e già noto, altrimenti `null` |
| `waits_for` | elenco di id domanda; vuoto se `ready`, non vuoto se non pronto |
| `condition` | facoltativo: quando il passo si esegue solo secondo l'esito di un passo precedente; la valutazione resta alla skill |
| `overlap` | obbligatorio sul primo passo di un gruppo di sovrapposizione della mappa, facoltativo (ma validato) sugli altri: `{group, status: "PROPOSTA", reason, alternatives: [{repo, skill}]}`; le alternative coprono ogni altro candidato del gruppo e non sono passi del piano |

Gli esiti già in possesso dell'utente sono `DICHIARATO` (l'orchestratore non li verifica). Un fatto non fornito è `MANCANTE`; un fatto ambiguo è `DA_CONFERMARE`; una stima è `IPOTESI`.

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
  "questions": [{"id": "Q1", "text": "…?"}],
  "not_covered": [],
  "referrals": [],
  "refusals": []
}
```

## Coerenza dell'esito

- `COMPLETO`: almeno un passo, tutti pronti, nessuna domanda, nessun tema non coperto, rinvio o rifiuto.
- `PARZIALE`: con passi, almeno un passo pronto e (almeno un passo non pronto, oppure temi non coperti, rinvii o rifiuti); senza passi, nessuna domanda e almeno un tema non coperto, rinvio o rifiuto (rifiuto, fuori dominio, solo rinvio).
- `BLOCCATO_DA_DATI`: nessun passo pronto e almeno una domanda (massimo 3).
- Un piano senza passi, domande, temi non coperti, rinvii o rifiuti è vuoto e non è valido.

Scelta di policy: i due orchestratori già fusi differiscono sul piano senza passi (l'AI Act orchestrator usa `BLOCCATO_DA_DATI`, il GDPR orchestrator `PARZIALE`); qui vale la regola del GDPR orchestrator, perché `BLOCCATO_DA_DATI` indica dati mancanti e richiede una domanda. Da confermare.

## Cosa il piano non contiene

Nessun campo di conclusione: né convenienza, né sostenibilità, né VAN o TIR, né rating, né ammissibilità, né parere, né certificazione, né classe di rischio. Quelle valutazioni spettano alle skill dedicate e, per le conclusioni professionali, a un professionista abilitato. Nessun link: le skill altrui si citano per nome.
