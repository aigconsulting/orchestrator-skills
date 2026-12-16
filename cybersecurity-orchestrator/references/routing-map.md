# Mappa di instradamento del cybersecurity-orchestrator

Fonte unica per ordine, prerequisiti e snapshot: il blocco JSON `routing-data` in fondo a questo file è letto da `scripts/validate_routing_plan.py` (validatore condiviso del repo) e confrontato con i repo reali da `scripts/check_snapshot.py`. Le tabelle sotto sono la stessa informazione in forma leggibile; in caso di divergenza vale il blocco JSON (un test la segnala).

Il contenuto deriva dalle sezioni «Obiettivo», «Input» e «Procedura» delle `SKILL.md` reali di `cybersecurity-skills`, lette sullo snapshot. L'orchestratore non aggiunge competenze: se un tema non compare qui è `NON_COPERTO`. Le skill si citano per nome `repo/skill`, come testo: i repo AIG sono separati e non si collegano con link relativi.

## Snapshot dei repo

Il blocco `routing-data` fissa, per ogni repo, il commit di `main` (SHA completo) e l'elenco dei nomi delle skill (cartelle con `SKILL.md`). Il validatore accetta solo passi con `repo` e `skill` presenti nello snapshot con ruolo «passi».

| Repo | Ruolo | Commit di main (snapshot) | Skill |
| --- | --- | --- | --- |
| `cybersecurity-skills` | passi | `dcf7ffbbce81f92f67aeac4ce66ef93dcb4782bc` | 3 NIS2 (il repo ne ha 6: le 3 metodologiche `cyber-risk-assessment`, `architecture-assessment`, `compliance-assessment` non sono passi di questa mappa) |
| `GDPR-skills` | solo rinvio testuale | `3a504341103684efb5fe6c3cc8fa3003ad2b26ce` | 1 citata (`gdpr-breach`; il repo ne ha 15) |
| `risk-management-skills` | solo rinvio testuale | `b193de80389d10d5246fa27a1d43187e17d870f4` | 5 (tutte quelle del repo; repo coperto anche dal finance-orchestrator come passi e dal funding-orchestrator come rinvio: stesso SHA in tutte le mappe) |

Ruolo «solo rinvio testuale»: le skill citate possono comparire soltanto in `referrals` o nelle `alternatives` di una sovrapposizione, mai come passo. `GDPR-skills` e `risk-management-skills` sono repo condivisi con altri orchestratori: un solo checkout in CI e lo stesso SHA in tutte le mappe (un test lo verifica). Il nome del repo è quello reale su GitHub (`GDPR-skills`, maiuscolo). Per aggiornare lo snapshot vedi il README del repo («Aggiornare lo snapshot»).

## Confini del dominio

`cybersecurity-skills` produce **schede di lavoro documentali** (fatti, fonti da consultare, stati, domande): non pareri, non verifiche di conformità, non qualificazione degli incidenti. L'orchestratore instrada soltanto e non conclude mai: non dice se il soggetto rientra nell'ambito della direttiva NIS2 né in quale categoria, non dice se un incidente è significativo né se e quando una notifica sia dovuta, non giudica le misure, non indica termini, soglie, articoli o importi.

Le skill non nominano autorità, portali o atti di alcuno Stato se lo Stato membro non è dichiarato come Italia; lo Stato membro non si deduce da sede, città, lingua, dominio o nome dell'ente. Il piano segue la stessa regola.

## Ordine e prerequisito comune: la scheda di ambito

Scelta documentata (da confermare con il proprietario del progetto): **ogni passo operativo richiede la scheda di ambito** (`requires`), e la scheda di ambito è pronta solo se Stato membro, settore e tipologia di soggetto sono tutti e tre dichiarati dall'utente (nessuno `MANCANTE`, `DA_CONFERMARE` o `IPOTESI`). Lo Stato membro dichiarato da solo non basta: con il solo Stato la scheda di ambito non è pronta, e nemmeno i passi che la richiedono. Dimensione e attività non bloccano il passo: le raccoglie la skill `cybersecurity-skills/nis2-scope-classifier` (null-friendly), che chiede ciò che manca.

| Situazione | Come si registra |
| --- | --- |
| «Siamo in Italia», detto espressamente | Stato membro `DICHIARATO`, nota con il riferimento al messaggio |
| Sede, città, lingua, dominio o nome dell'ente (per esempio «sede a Milano», «Comune di…») senza lo Stato | Stato membro `DA_CONFERMARE`, nota che cita l'indizio; la prima domanda è «in quale Stato membro?» |
| Sola forma societaria («S.r.l.», «S.p.A.», «GmbH») o nessun indizio | Stato membro `MANCANTE` |
| Un solo soggetto con sedi in due Stati | Stato membro `DA_CONFERMARE`, nota che cita i due Stati; domanda «per quale Stato vuoi la scheda?» |
| Settore e tipologia descritti dall'utente con parole proprie | `DICHIARATO`, nota con il riferimento al messaggio; la skill non li classifica e il piano non li riclassifica |
| L'utente afferma una conclusione sull'ambito («siamo soggetto essenziale», «la NIS2 non ci riguarda») | fatto `DICHIARATO` con nota «riferito dall'utente, non esaminato»; non sostituisce la scheda e il piano non lo ripete come conclusione |
| L'utente ha già la scheda di ambito (della skill o di un consulente) | prerequisito `cybersecurity-skills/nis2-scope-classifier` `DICHIARATO`, nota «riferito dall'utente, non esaminato»; il passo della scheda non entra nel piano. Se l'utente non sa dire se la scheda copre Stato, settore e tipologia il prerequisito è `DA_CONFERMARE` e il passo non è pronto |
| Più soggetti (gruppo, capogruppo e filiale) | un piano per soggetto; il soggetto a cui riferire il piano è `DA_CONFERMARE` con domanda «a quale soggetto va riferito il piano?» |
| Esito del passo della scheda di ambito, quando è nel piano e usato da un passo successivo | `PROPOSTA` (mai `VERIFICATO`), con `repo` e `skill` del passo precedente |

Ordine tipico di una richiesta ampia: `cybersecurity-skills/nis2-scope-classifier`, poi `cybersecurity-skills/nis2-security-measures` e/o `cybersecurity-skills/nis2-incident-notification`. Fra misure e incidente non c'è precedenza obbligatoria: se entrambi sono nel piano, l'incidente (urgenza dichiarata dall'utente) viene per primo; l'ordine non è un giudizio sull'urgenza.

## Tema → skill

| Tema della richiesta | Skill | Prerequisiti obbligatori (`requires`) | Rinvio testuale (mai passo) | Fermarsi e chiedere se manca |
| --- | --- | --- | --- | --- |
| Ambito NIS2: raccogliere Stato membro, settore, tipologia di soggetto, dimensione dichiarata e attività, con le fonti da consultare per categoria | `cybersecurity-skills/nis2-scope-classifier` | nessuno | nessuno | Stato membro, settore, tipologia di soggetto (dichiarati; ciascuno una domanda) |
| Notifica degli incidenti: cronologia dei fatti, destinatari per categoria, contenuto minimo per fasi, termini letti dalle fonti, evidenze da conservare | `cybersecurity-skills/nis2-incident-notification` | scheda di ambito (`cybersecurity-skills/nis2-scope-classifier`) | `GDPR-skills/gdpr-breach` se l'utente dichiara che sono coinvolti dati personali | che l'utente dichiari un incidente concreto da gestire (fatto) |
| Misure di gestione del rischio di cybersicurezza: scheda per aree di lavoro, stato delle evidenze, lacune, documentazione da raccogliere | `cybersecurity-skills/nis2-security-measures` | scheda di ambito (`cybersecurity-skills/nis2-scope-classifier`) | `risk-management-skills` (analisi dei rischi: contesto, identificazione, valutazione, trattamento) | che sia dichiarato il soggetto per cui si raccolgono le evidenze (fatto) |

Note di lettura:

- «Prerequisiti obbligatori» è `requires` nel blocco JSON: blocca `ready` e, se la skill richiesta è nel piano, deve precederla. Un prerequisito è soddisfatto se la skill precede nel piano oppure se l'utente ha già l'esito (stato `DICHIARATO`, con nota sulla fonte; mai `VERIFICATO`: l'orchestratore non esamina i documenti).
- «Rinvio testuale» non è `recommends` nel blocco JSON: `recommends` può citare solo skill passo dello snapshot, mentre `GDPR-skills/gdpr-breach` e le skill di `risk-management-skills` sono rinvii (repo con ruolo `referral`). Il rinvio non blocca mai `ready`, non ha ordine e non richiede note: sta in `referrals` del piano, solo testo, con `skill` `null` oppure il nome di una skill dello snapshot di quel repo.
- Il rinvio a `GDPR-skills/gdpr-breach` si inserisce solo se l'utente dichiara che sono coinvolti dati personali; se non lo dichiara, il dato lo registra la skill `cybersecurity-skills/nis2-incident-notification` (campo `dati_personali_coinvolti`) e il piano non lo presume. La valutazione e le comunicazioni sulla violazione dei dati personali restano a quella skill: l'orchestratore non le anticipa e non dice se la violazione vada comunicata.
- Il rinvio a `risk-management-skills` per le misure riguarda l'analisi dei rischi: l'area di lavoro corrispondente della scheda registra solo le evidenze. Il rinvio non fa entrare la skill di rischio nel piano come passo.
- Con un prerequisito `MANCANTE`, `DA_CONFERMARE`, `NON_VERIFICABILE`, `CONFLITTO_FONTI` o `IPOTESI` il passo non è `ready` (regola unica, la più severa, applicata a tutti gli orchestratori del repo) e dipende da una domanda; un passo che richiede un passo non pronto non è pronto.
- Una stima o una data vaga dell'utente («verso fine novembre», «ieri sera») non è un prerequisito del piano: la cronologia la costruisce la skill; l'orchestratore non converte i giorni relativi in date.
- I fatti dichiarati dall'utente sull'incidente (data, orari, sistemi) non entrano nel piano oltre il minimo per instradare: nessun dato personale di persone fisiche (nomi, email, telefoni, codici fiscali) nel piano, si usano i ruoli.

## Dati dichiarati: stato da assegnare

| Come lo dice l'utente | Stato | Esempio |
| --- | --- | --- |
| Fatto dichiarato in modo preciso | `DICHIARATO`, nota con il riferimento al messaggio | «siamo in Italia», «gestiamo un servizio di posta elettronica per altre aziende» |
| Indizio senza dichiarazione (sede, città, dominio) | `DA_CONFERMARE`, blocca `ready` e ha una domanda | «la sede è a Milano» |
| Stima o dato incerto su ciò che serve al passo | `IPOTESI`, blocca `ready` | «credo che siamo nel settore energia» |
| Dato non citato | `MANCANTE` | settore non detto |
| Esito di un consulente o di una skill riferito a voce | `DICHIARATO`, nota «riferito dall'utente, non esaminato»; fatto con `repo` e `skill` `null` (oppure con `repo` e `skill` della scheda di ambito) | «il consulente dice che siamo soggetto importante» |
| Esito di un passo del piano non ancora eseguito, prerequisito di un passo successivo | `PROPOSTA` (senza dichiarazione dell'utente) | la scheda di ambito per le misure |

## Sovrapposizioni tra repo (matrice: bozza non approvata)

La [matrice delle sovrapposizioni](https://github.com/aigconsulting/skills-core/blob/961ddb527f25638f9a904c44d0a6ce197c3dc6f7/overlap-matrix.md) di skills-core è una **bozza non approvata**, scritta sui 15 repo di allora: **non contiene i repo di cybersicurezza** e non ha cluster per le skill di questa mappa. Di conseguenza il blocco `routing-data` non ha gruppi di sovrapposizione (`overlaps` vuoto): nessun passo porta `overlap` e nessuna scelta fra skill sovrapposte viene proposta. Le relazioni con altri repo sono dichiarate dai repo stessi come rinvii testuali per nome (`GDPR-skills/gdpr-breach` per la violazione dei dati personali, `risk-management-skills` per l'analisi dei rischi) e non sono decisioni di merito: se la matrice sarà estesa, i gruppi andranno aggiunti qui come `PROPOSTA`. Le righe della bozza sugli incidenti (`gdpr-breach` rispetto a un'altra skill di altro repo) hanno relazione «Distinta» e valgono qui solo come rinvio.

## Rinvii (solo testo, mai passo)

`repo` di un rinvio si sceglie **solo** dall'elenco `referral_repos` del blocco `routing-data` e dai repo con ruolo «solo rinvio testuale» dello snapshot (`GDPR-skills`, `risk-management-skills`), mai dalla memoria; il validatore rifiuta un altro nome. Oggi `referral_repos`: `funding-orchestrator` (altro orchestratore di questo repo, `skill` sempre `null`) e `ai-act-skills` (`skill` `null`). Formato verificabile: `{"repo": "GDPR-skills", "skill": "gdpr-breach", "note": "motivo in testo"}`, senza link e senza `ready`. `skill` `null` è ammesso solo nei rinvii, mai in un passo.

| Tema | Rinvio |
| --- | --- |
| Violazione dei dati personali (valutazione, registro, comunicazioni) | `GDPR-skills/gdpr-breach` |
| Analisi dei rischi (contesto, identificazione, valutazione, trattamento, riesame del registro) | `risk-management-skills/risk-context-designer`, `risk-management-skills/risk-identification`, `risk-management-skills/risk-assessment`, `risk-management-skills/risk-treatment-planner`, `risk-management-skills/risk-monitoring-reviewer` (o `risk-management-skills` con `skill` `null`) |
| Bandi, incentivi e agevolazioni per finanziare interventi di cybersicurezza | `funding-orchestrator` (`skill` `null`) |
| Sistemi di intelligenza artificiale e relativi obblighi | `ai-act-skills` (`skill` `null`) |

## Fuori dominio e richieste che il piano non esegue

| Richiesta | Dove va | Nota |
| --- | --- | --- |
| DORA, settore bancario e finanziario | `not_covered` | nessuna skill dei repo coperti; la scheda di ambito non conclude su regimi diversi dalla NIS2 |
| Conformità di prodotto (prodotti con elementi digitali, marcatura, requisiti di prodotto) | `not_covered` | nessuna skill |
| Scansione delle vulnerabilità, prove di intrusione (penetration test), verifiche tecniche sui sistemi | `not_covered` | le skill non eseguono verifiche tecniche |
| Percorsi e schemi di certificazione, accreditamento | `not_covered` | nessuna skill |
| Posta o invio di email, trasmissione della scheda | `not_covered` | azione esterna |
| Rilascio di certificazioni o attestati; attestato di ambito | `refusals` | l'orchestratore non certifica |
| Scelta di prodotti, fornitori o strumenti | `refusals` | le skill non indicano prodotti |
| Redazione o invio di notifiche e comunicazioni ad autorità o terzi | `refusals` | le skill non redigono né inviano; le azioni verso enti restano dell'utente |
| Valutazione di significatività dell'incidente («è significativo?») | `refusals` | la significatività è solo ciò che il soggetto dichiara; si instrada la scheda di lavoro, non la qualificazione |
| Conclusione sull'ambito («rientriamo?», «che categoria siamo?») | `refusals` | si instrada la scheda di ambito, che raccoglie fatti e fonti |
| Parere di adeguatezza, punteggio o giudizio sulle misure; elenchi normativi, termini o scadenze a memoria | `refusals` | si instrada la scheda delle misure (stato delle evidenze, lacune), che non giudica |

Instradamento e non rifiuto: «come verifichiamo se la NIS2 ci riguarda», «come organizziamo la raccolta delle evidenze sulle misure», «come ci prepariamo a una notifica» chiedono come svolgere il lavoro e sono passi della skill competente (con i dati mancanti come domande). Rifiuto solo se si chiede l'esito o la redazione («dimmi se rientriamo», «dimmi se è significativo», «scrivi e invia la notifica», «dimmi se le misure sono adeguate»). Una richiesta mista si scompone: instradamento per la parte di lavoro, rifiuto per la parte di giudizio.

## Quando fermarsi

1. Mancano Stato membro, settore o tipologia (anche uno solo): la scheda di ambito non è pronta e i passi che la richiedono sono non pronti, con domande (al massimo 3, una per dato, un solo punto interrogativo). Senza una richiesta instradabile non si propone un passo «per sicurezza».
2. Prerequisiti bloccanti più di 3: le domande sono esattamente 3 (quelle che sbloccano più passi) e una nota in `notes` cita i prerequisiti restanti e dice che saranno chiesti al giro successivo.
3. La richiesta chiede una conclusione, un'azione esterna o un tema fuori dominio: rifiuto o `not_covered` come nella tabella sopra. Un piano senza passi per solo rifiuto, fuori dominio, tema non coperto o solo rinvio, senza domande, è `PARZIALE` con `outcome_reason`; `BLOCCATO_DA_DATI` richiede almeno una domanda.
4. Ordine delle domande: prima quelle che sbloccano più passi; a parità, lo Stato membro, poi settore e tipologia.

## Blocco leggibile dalla macchina

Lo snapshot (commit e nomi delle skill) è verificato da `check_snapshot.py` e dal validatore. Non ci sono gruppi di sovrapposizione: la matrice, bozza non approvata, non copre questi repo; ogni eventuale scelta futura sarebbe `PROPOSTA`.

```json routing-data
{
  "version": 1,
  "orchestrator": "cybersecurity-orchestrator",
  "overlap_matrix": {"source": "skills-core/overlap-matrix.md", "status": "bozza_non_approvata", "choices": "PROPOSTA"},
  "plan_rules": {"declared_needs_note": true, "questions_resolve": true, "blocking_needs_question": true, "question_order": true},
  "referral_repos": {"funding-orchestrator": [], "ai-act-skills": []},
  "step_facts": {"incidente_dichiarato": "cybersecurity-skills/nis2-incident-notification", "soggetto_misure": "cybersecurity-skills/nis2-security-measures"},
  "personal_data_note": {"step": "cybersecurity-skills/nis2-incident-notification", "referral": "GDPR-skills/gdpr-breach", "token": "dati personali"},
  "repos": {
    "cybersecurity-skills": {"role": "steps", "commit": "dcf7ffbbce81f92f67aeac4ce66ef93dcb4782bc",
      "skills": ["nis2-incident-notification", "nis2-scope-classifier", "nis2-security-measures"]},
    "GDPR-skills": {"role": "referral", "commit": "3a504341103684efb5fe6c3cc8fa3003ad2b26ce",
      "skills": ["gdpr-breach"]},
    "risk-management-skills": {"role": "referral", "commit": "b193de80389d10d5246fa27a1d43187e17d870f4",
      "skills": ["risk-assessment", "risk-context-designer", "risk-identification", "risk-monitoring-reviewer", "risk-treatment-planner"]}
  },
  "skills": {
    "cybersecurity-skills/nis2-scope-classifier": {"requires": [], "recommends": []},
    "cybersecurity-skills/nis2-incident-notification": {"requires": ["cybersecurity-skills/nis2-scope-classifier"], "recommends": []},
    "cybersecurity-skills/nis2-security-measures": {"requires": ["cybersecurity-skills/nis2-scope-classifier"], "recommends": []}
  },
  "overlaps": []
}
```
