# Orchestrator Skills

Orchestratori **trasversali** per agenti e workflow AIG: skill di instradamento che attraversano più repo di skill AIG (che non si possono collegare con link relativi). Un orchestratore decide, dato il messaggio dell'utente, quali skill di quali repo usare, in che ordine e con quali prerequisiti, e produce un **piano di lavoro verificabile** in JSON.

## Principio: le skill restano autonome

Un orchestratore NON svolge l'analisi di merito, NON duplica le regole delle skill, NON dà conclusioni giuridiche, finanziarie o di ammissibilità né certificazioni. Le skill dei repo AIG restano autonome: non dipendono dagli orchestratori e si possono invocare direttamente. Le skill altrui si citano per nome `repo/skill`, come testo; nessun link relativo fra repo.

## Orchestratori

| Orchestratore | Dominio | Repo coperti (passi) | Rinvii testuali | Stato |
| --- | --- | --- | --- | --- |
| [`finance-orchestrator`](finance-orchestrator/SKILL.md) | analisi economico-finanziaria, simulazione di investimento, rischio d'impresa, venture capital | `investment-simulation-skills` (7 skill), `financial-analysis-skills` (5), `risk-management-skills` (5), `venture-capital-skills` (5) | `business-funding-skills`, `eu-funding-skills`, `funding-orchestrator` | pronto, prima prova con agente isolato su 8 scenari ([esiti](finance-orchestrator/references/eval-results.md)); i 10 casi di prova non ancora eseguiti |
| [`funding-orchestrator`](funding-orchestrator/SKILL.md) | finanziamenti, agevolazioni e bandi: ciclo di vita dall'opportunità alla chiusura, con ammissibilità prima di progetto e domanda (screening degli aiuti di Stato consigliato, non bloccante) | `business-funding-skills` (20 skill: agevolazioni nazionali, regionali e private), `eu-funding-skills` (43: programmi e call UE) | `finance-orchestrator`, `internationalization-skills`, `innovation-skills`, `intellectual-property-skills`, `risk-management-skills` | pronto, prima prova con agente isolato (otto scenari, vedi `funding-orchestrator/references/eval-results.md`); i dieci casi di prova non sono stati eseguiti |
| [`cybersecurity-orchestrator`](cybersecurity-orchestrator/SKILL.md) | cybersicurezza e direttiva NIS2: ambito, notifica degli incidenti, misure di sicurezza, con la scheda di ambito prima dei passi NIS2 operativi; come passi facoltativi, architetture, scenari di rischio e requisiti ricostruiti dai documenti | `cybersecurity-skills` (6 skill: `nis2-scope-classifier`, `nis2-incident-notification`, `nis2-security-measures`; facoltative `architecture-assessment`, `cyber-risk-assessment`, `compliance-assessment`) | `GDPR-skills/gdpr-breach` (violazione dei dati personali), `risk-management-skills` (analisi dei rischi), `funding-orchestrator`, `ai-act-skills`, `gap-analysis-skills`, `remediation-planning-skills`, `report-generation-skills` | pronto, prima prova con agente isolato su 8 scenari (prima dei passi metodologici) e prova cieca sui 14 casi di prova del 2026-12-16 (14/14 PASS, 10/14 come atteso; [esiti](cybersecurity-orchestrator/references/eval-results.md)); le correzioni che ne sono seguite non sono ancora state riprovate |

## Struttura di un orchestratore

```
<nome>-orchestrator/
  SKILL.md                      istruzioni dell'agente
  references/routing-map.md     tabelle leggibili + blocco JSON `routing-data` (snapshot, ordine, sovrapposizioni)
  references/plan-template.md   modello del piano
  references/example-plan*.json esempi validi (validati in CI)
  references/test-cases.md      almeno 10 scenari con «Atteso»
scripts/                        strumenti condivisi da tutti gli orchestratori
tests/                          test del validatore, del catalogo e dello snapshot
```

Aggiungere un orchestratore significa aggiungere una cartella con questa struttura (con `orchestrator` uguale al nome della cartella nei suoi piani), una riga alla tabella sopra e, in CI, i checkout dei repo nuovi dello snapshot (i repo condivisi fra orchestratori hanno un solo checkout e lo stesso SHA in tutte le mappe: un test lo verifica). Il validatore condiviso non cambia, salvo i filtri sulle frasi di conclusione (additivi, circoscritti ai termini del dominio e con test): quelli della cybersicurezza e della NIS2 sono stati aggiunti con il `cybersecurity-orchestrator`.

Il `funding-orchestrator` instrada due repo di un ciclo di vita (opportunità, ammissibilità, progetto, domanda, revisione, invio, post-invio, contratto, esecuzione, chiusura): l'ammissibilità è prerequisito obbligatorio di progetto e domanda nella mappa e lo screening degli aiuti di Stato è un passo consigliato, non bloccante, e il piano non conclude mai su ammissibilità, concessione o probabilità di successo. Un piano riguarda un ramo (nazionale, regionale e privato oppure UE); una richiesta sui due rami dà due piani.

Il `cybersecurity-orchestrator` instrada un solo repo di passi, il repo `cybersecurity-skills` (tutte le 6 skill: 3 NIS2 e 3 metodologiche, `architecture-assessment`, `cyber-risk-assessment` e `compliance-assessment`, come passi facoltativi senza prerequisiti; snapshot al commit `dcf7ffbbce81f92f67aeac4ce66ef93dcb4782bc`, aggiunto anche al catalogo, `catalog/CATALOG.md`). La scheda di ambito (`nis2-scope-classifier`) è prerequisito dei passi su incidente e misure e vale solo con Stato membro, settore e tipologia tutti dichiarati; i passi metodologici non la richiedono, entrano nel piano solo se la richiesta li chiede e, con passi NIS2, vengono dopo di essi. Il piano non conclude mai su ambito, significatività degli incidenti, obblighi di notifica, adeguatezza delle misure, conformità o livelli di rischio, e non esegue scansioni. `gap-analysis-skills`, `remediation-planning-skills` e `report-generation-skills` sono rinvii testuali in `referral_repos` (nomi di repo, `skill` `null`), non nello snapshot. `GDPR-skills` (skill `gdpr-breach`) e `risk-management-skills` compaiono nella sua mappa con ruolo `referral`: solo rinvio testuale, mai passo. La matrice delle sovrapposizioni di skills-core (bozza non approvata) non copre i repo di cybersicurezza, quindi la mappa non ha gruppi di sovrapposizione. Per i repo condivisi fra orchestratori (`risk-management-skills`) c'è un solo checkout in CI e lo stesso SHA in tutte le mappe.

## Lo snapshot

Il blocco `routing-data` della routing-map fissa, per ogni repo coperto, il **commit di `main`** (SHA completo) e l'elenco dei **nomi delle skill** (cartelle con `SKILL.md`). Ogni repo ha un ruolo: `steps` (le sue skill possono essere passi del piano) oppure `referral` (solo rinvio testuale o alternativa di una sovrapposizione). Un repo può avere nello snapshot solo le skill citate (ruolo `referral`) oppure tutte (ruolo `steps`). Lo snapshot elenca **solo le cartelle con `SKILL.md`**: le altre cartelle dei repo (per esempio `core/` e `jurisdictions/` di `business-funding-skills`, `dossier/` di `eu-funding-skills`, `scripts/`, `assets/`) non sono skill, non compaiono nello snapshot, non sono passi e `check_snapshot.py` le ignora senza avvisi. Il validatore del piano accetta solo passi con `repo` e `skill` presenti nello snapshot; ordine e prerequisiti vengono dalla mappa. Lo snapshot contiene anche i gruppi di sovrapposizione derivati dalla [matrice di skills-core](https://github.com/aigconsulting/skills-core) (bozza non approvata: ogni scelta è `PROPOSTA`).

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
python3 scripts/validate_routing_plan.py */references/example-plan*.json   # tutti gli esempi
python3 scripts/check_snapshot.py --repos-dir <cartella> --orchestrator funding-orchestrator
python3 scripts/check_snapshot.py --repos-dir <cartella con i checkout dei repo> [--strict-commit]
python3 scripts/check_skills.py                                 # struttura delle SKILL.md e dei link
python3 scripts/build_catalog.py --repos-dir <cartella> [--check]   # catalogo (vedi «Catalogo e deriva»)
python3 scripts/check_drift.py --repos-dir <cartella> [--fail-on-drift]
python3 -m unittest discover -s tests -v
```

`check_snapshot.py` confronta lo snapshot con i checkout: è un errore se una skill dello snapshot non esiste (e, con `--strict-commit`, se HEAD è diverso dal commit fissato); le skill nuove dei repo `steps` non presenti nello snapshot sono un avviso non bloccante. La CI esegue i test, `check_skills.py`, la validazione degli esempi, `check_snapshot.py` sui checkout pinned e il controllo del vocabolario skills-core.

## Catalogo e deriva

Il **catalogo** (`catalog/catalog.json` e `catalog/CATALOG.md`) elenca i repo di skill AIG: ruolo (`skills`, `core` per `skills-core`, `orchestrators` per questo repo), numero e nomi delle skill, SHA di `main` e orchestratori che li includono come `steps` o `referral` (letti dalle routing-map). Non contiene date: è deterministico dai dati. Lo SHA e le skill sono letti dall'albero git di `main` di ogni clone (non dalla working copy). Per `orchestrator-skills` lo SHA non è registrato (`main: null`, «-» nella tabella), perché sarebbe sempre in ritardo di un commit rispetto al merge che lo aggiorna: le sue skill sono lette da `main` di questo clone, e per un tag si usa lo SHA di `main` del repo; se un repo non ha cartelle `*/SKILL.md` si usa `skills/*/SKILL.md` (campo `skills_path`, oggi `training-skills`). I repo non presenti in `--repos-dir` sono omessi dal catalogo e segnalati, mai inventati.

La **deriva** dice quando una mappa è invecchiata: per ogni repo dello snapshot confronta lo SHA pinned con `main` del clone e riporta i commit in più, le skill nuove (solo repo `steps`), rimosse e rinominate; se il pinned non è nel clone lo segnala. La CI non può eseguirli sul catalogo completo (ha solo i repo pinned): si usano in locale.

```
python3 scripts/build_catalog.py --repos-dir <cartella con i clone>            # riscrive il catalogo
python3 scripts/build_catalog.py --repos-dir <cartella con i clone> --check    # exit 1 se il catalogo scritto non coincide
python3 scripts/check_drift.py --repos-dir <cartella con i clone> [--orchestrator NAME] [--fail-on-drift]
```

`check_drift.py` è un report: exit 0 anche con deriva; con `--fail-on-drift` exit 1 se c'è deriva, clone mancante o pinned assente. Nessun accesso di rete: i clone vanno aggiornati prima.

Aggiornamento periodico (per esempio a ogni rilascio di un repo di skill o una volta al mese):

1. `git -C <clone> checkout main && git -C <clone> pull` per ogni repo (solo se il clone è pulito).
2. `python3 scripts/check_drift.py --repos-dir <cartella>`: se il report non è vuoto, aggiornare lo snapshot delle mappe interessate seguendo «Aggiornare lo snapshot» e rivedere le skill nuove, rimosse o rinominate.
3. `python3 scripts/build_catalog.py --repos-dir <cartella>` e commit del catalogo rigenerato; `--check` deve poi dare exit 0.
4. Un tag `v0.1.0` (o successivo) di un repo si crea a mano sullo SHA di `main` indicato dal catalogo: gli script non creano tag né rilasci.

## Regole del validatore condiviso

Struttura e campi del piano; `orchestrator` esistente; `repo` e `skill` di ogni passo nello snapshot (mai un repo «solo rinvio», mai duplicati); ordine rispetto a `requires` e `recommends` della mappa; prerequisiti già noti con nota sulla fonte, `VERIFICATO` non ammesso per esiti di skill; passo `ready` solo senza prerequisiti `MANCANTE`, `DA_CONFERMARE`, `NON_VERIFICABILE`, `CONFLITTO_FONTI` o `IPOTESI`; massimo 3 domande, una per voce, nessuna orfana; sovrapposizioni: una sola skill per gruppo, con `overlap` `PROPOSTA`, motivo e alternative; temi non coperti e rinvii come testo (nessun link, nessun repo coperto); nessun campo né frase di conclusione (l'euristica sulle frasi comprende anche concessione, probabilità di successo, diritto al contributo, eleggibilità e idoneità); coerenza dell'esito (`COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI`). Un piano senza passi (rifiuto, fuori dominio, tema non coperto, solo rinvio, senza domande) è `PARZIALE` con motivo; con domande perché mancano dati è `BLOCCATO_DA_DATI`.

Regole facoltative, attivate dalla mappa dell'orchestratore e verificate solo per chi le dichiara: `referral_repos` (i rinvii usano solo i repo dell'elenco; `skill` `null` ammessa nei rinvii, mai nei passi) e `plan_rules` (`declared_needs_note`: nota su ogni `DICHIARATO`; `questions_resolve`: `questions[].resolves` indica il prerequisito che la risposta risolve, identificato da `prerequisites[].id` oppure, dove i prerequisiti non hanno id, da un riferimento `Sx.n` (n-esimo prerequisito del passo Sx; una stringa o un elenco), e ogni passo cita solo domande che lo sbloccano; `blocking_needs_question`: ogni prerequisito bloccante di un passo non pronto ha una domanda che lo risolve, salvo se le domande sono esattamente 3 e una nota del passo o del piano cita il prerequisito (più di 3 prerequisiti bloccanti: gli altri si chiedono al giro successivo); `question_order`: prima le domande che sbloccano più passi; `named_repo_needs_referral`: un repo di rinvio, da `referral_repos` o con ruolo `referral`, nominato in un testo libero del piano, esclusi i testi che citano l'utente, ha il suo rinvio in `referrals`; attiva solo nella mappa della cybersicurezza). Con `personal_data_note` (mappa della cybersicurezza) il validatore rifiuta anche un piano che ha il rinvio sui dati personali e una nota che li dice «non dichiarati». Sempre attive: un prerequisito non può essere la skill del passo stesso (un esito già in possesso dell'utente è un fatto con repo e skill null); etichette brevi ammesse per `item` e note; `notes` (un passo pronto che segue una skill consigliata prima, presente nel piano e non pronta, lo segnala in una nota che cita la skill; se la skill consigliata è assente dal piano nessuna nota) e l'esclusione della richiesta citata (`request_summary`, `refusals[].request`) dal controllo sulle frasi di conclusione; una parola di verifica («se», «verificare», «quale»…) esenta una frase di conclusione solo se la precede nella stessa proposizione, oppure se la proposizione è una domanda (dal 2026-12-16; prima bastava in qualsiasi punto della frase); i segnaposto sono rifiutati sul valore intero del campo.

## Limiti

- Il validatore controlla forma e coerenza del piano (ordine e prerequisiti della mappa, compreso il cancello di ammissibilità prima della progettazione; lo screening degli aiuti di Stato è solo consigliato), non che l'instradamento sia quello giusto, che il ramo (nazionale o UE) sia stato scelto bene, che il piano copra un solo ramo per tema (lo impone solo il gruppo di sovrapposizione), che il messaggio sia stato capito, che i fatti dichiarati dall'utente siano veri, né il merito finanziario o giuridico; il filtro sulle frasi di conclusione è un'euristica.
- Lo snapshot è una fotografia: non si aggiorna da solo e non vede le modifiche alle skill dopo lo SHA fissato (lo si verifica con `check_snapshot.py` e la CI).
- La matrice delle sovrapposizioni è una bozza non approvata, ricavata da nomi e descrizioni: le scelte sono proposte da confermare.
- I rinvii a repo fuori dallo snapshot sono testo libero: il validatore non ne verifica l'esistenza.
- I casi di prova di finance-orchestrator e funding-orchestrator (dieci ciascuno) non sono stati eseguiti con un agente isolato; i quattordici di cybersecurity-orchestrator sono stati eseguiti una volta con un agente cieco il 2026-12-16 e le correzioni che ne sono seguite non sono state riprovate. Per finance-orchestrator e funding-orchestrator sono state fatte due prove da otto scenari, per cybersecurity-orchestrator una, precedente ai passi metodologici (indicative: una sola esecuzione per scenario, un solo modello; le regole nate dalle prove non sono state riprovate), vedi `references/eval-results.md` di ciascuno.
