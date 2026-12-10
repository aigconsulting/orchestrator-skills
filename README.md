# Orchestrator Skills

Orchestratori **trasversali** per agenti e workflow AIG: skill di instradamento che attraversano più repo di skill AIG (che non si possono collegare con link relativi). Un orchestratore decide, dato il messaggio dell'utente, quali skill di quali repo usare, in che ordine e con quali prerequisiti, e produce un **piano di lavoro verificabile** in JSON.

## Principio: le skill restano autonome

Un orchestratore NON svolge l'analisi di merito, NON duplica le regole delle skill, NON dà conclusioni giuridiche, finanziarie o di ammissibilità né certificazioni. Le skill dei repo AIG restano autonome: non dipendono dagli orchestratori e si possono invocare direttamente. Le skill altrui si citano per nome `repo/skill`, come testo; nessun link relativo fra repo.

## Orchestratori

| Orchestratore | Dominio | Repo coperti (passi) | Rinvii testuali | Stato |
| --- | --- | --- | --- | --- |
| [`finance-orchestrator`](finance-orchestrator/SKILL.md) | analisi economico-finanziaria, simulazione di investimento, rischio d'impresa, venture capital | `investment-simulation-skills` (7 skill), `financial-analysis-skills` (5), `risk-management-skills` (5), `venture-capital-skills` (5) | `business-funding-skills`, `eu-funding-skills` | pronto, casi di prova non ancora eseguiti con un agente isolato |
| `funding-orchestrator` | finanziamenti e bandi | previsto sullo stesso ramo, dopo il finance-orchestrator | | non ancora presente |

## Struttura di un orchestratore

```
<nome>-orchestrator/
  SKILL.md                      istruzioni dell'agente
  references/routing-map.md     tabelle leggibili + blocco JSON `routing-data` (snapshot, ordine, sovrapposizioni)
  references/plan-template.md   modello del piano
  references/example-plan*.json esempi validi (validati in CI)
  references/test-cases.md      10 scenari con «Atteso»
scripts/                        strumenti condivisi da tutti gli orchestratori
tests/                          test del validatore, del catalogo e dello snapshot
```

Aggiungere un orchestratore significa aggiungere una cartella con questa struttura (con `orchestrator` uguale al nome della cartella nei suoi piani), una riga alla tabella sopra e, in CI, i checkout dei repo nuovi dello snapshot. Il validatore condiviso non cambia.

## Lo snapshot

Il blocco `routing-data` della routing-map fissa, per ogni repo coperto, il **commit di `main`** (SHA completo) e l'elenco dei **nomi delle skill** (cartelle con `SKILL.md`). Ogni repo ha un ruolo: `steps` (le sue skill possono essere passi del piano) oppure `referral` (solo rinvio testuale o alternativa di una sovrapposizione). Il validatore del piano accetta solo passi con `repo` e `skill` presenti nello snapshot; ordine e prerequisiti vengono dalla mappa. Lo snapshot contiene anche i gruppi di sovrapposizione derivati dalla [matrice di skills-core](https://github.com/aigconsulting/skills-core) (bozza non approvata: ogni scelta è `PROPOSTA`).

### Aggiornare lo snapshot

1. Aggiornare i clone dei repo (`git pull` su `main`) e leggere lo SHA: `git -C <clone> rev-parse HEAD`.
2. Elencare le skill: `ls -d <clone>/*/SKILL.md`.
3. Nella routing-map dell'orchestratore, aggiornare `commit` e `skills` del repo nel blocco `routing-data`; per una skill nuova decidere ruolo, `requires`, `recommends` e un'eventuale sovrapposizione leggendo la sua `SKILL.md`; aggiornare le tabelle leggibili.
4. Aggiornare lo stesso SHA nei passi di checkout di `.github/workflows/ci.yml` (un test confronta CI e snapshot).
5. Verificare: `python3 scripts/check_snapshot.py --repos-dir <cartella dei clone> --strict-commit`, poi i test.

## Comandi

Dalla radice del repo (solo libreria standard di Python 3):

```
python3 scripts/validate_routing_plan.py piano.json            # validatore condiviso (anche più file)
python3 scripts/validate_routing_plan.py finance-orchestrator/references/example-plan*.json
python3 scripts/check_snapshot.py --repos-dir <cartella con i checkout dei repo> [--strict-commit]
python3 scripts/check_skills.py                                 # struttura delle SKILL.md e dei link
python3 -m unittest discover -s tests -v
```

`check_snapshot.py` confronta lo snapshot con i checkout: è un errore se una skill dello snapshot non esiste (e, con `--strict-commit`, se HEAD è diverso dal commit fissato); le skill nuove dei repo `steps` non presenti nello snapshot sono un avviso non bloccante. La CI esegue i test, `check_skills.py`, la validazione degli esempi, `check_snapshot.py` sui checkout pinned e il controllo del vocabolario skills-core.

## Regole del validatore condiviso

Struttura e campi del piano; `orchestrator` esistente; `repo` e `skill` di ogni passo nello snapshot (mai un repo «solo rinvio», mai duplicati); ordine rispetto a `requires` e `recommends` della mappa; prerequisiti già noti con nota sulla fonte, `VERIFICATO` non ammesso per esiti di skill; passo `ready` solo senza prerequisiti `MANCANTE`, `DA_CONFERMARE`, `NON_VERIFICABILE`, `CONFLITTO_FONTI` o `IPOTESI`; massimo 3 domande, una per voce, nessuna orfana; sovrapposizioni: una sola skill per gruppo, con `overlap` `PROPOSTA`, motivo e alternative; temi non coperti e rinvii come testo (nessun link, nessun repo coperto); nessun campo né frase di conclusione; coerenza dell'esito (`COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI`). Un piano senza passi (rifiuto, fuori dominio, solo rinvio) è `PARZIALE` con motivo.

## Limiti

- Il validatore controlla forma e coerenza del piano, non che l'instradamento sia quello giusto, che il messaggio sia stato capito, che i fatti dichiarati dall'utente siano veri, né il merito finanziario o giuridico; il filtro sulle frasi di conclusione è un'euristica.
- Lo snapshot è una fotografia: non si aggiorna da solo e non vede le modifiche alle skill dopo lo SHA fissato (lo si verifica con `check_snapshot.py` e la CI).
- La matrice delle sovrapposizioni è una bozza non approvata, ricavata da nomi e descrizioni: le scelte sono proposte da confermare.
- I rinvii a repo fuori dallo snapshot sono testo libero: il validatore non ne verifica l'esistenza.
- I casi di prova non sono ancora stati eseguiti con un agente isolato.
