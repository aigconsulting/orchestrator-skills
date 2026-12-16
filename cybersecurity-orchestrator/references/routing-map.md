# Mappa di instradamento del cybersecurity-orchestrator

Fonte unica per ordine, prerequisiti e snapshot: il blocco JSON `routing-data` in fondo a questo file è letto da `scripts/validate_routing_plan.py` (validatore condiviso del repo) e confrontato con i repo reali da `scripts/check_snapshot.py`. Le tabelle sotto sono la stessa informazione in forma leggibile; in caso di divergenza vale il blocco JSON (un test la segnala).

Il contenuto deriva dalle sezioni «Obiettivo», «Input», «Procedura» e «Rinvii» delle `SKILL.md` reali di `cybersecurity-skills`, lette sullo snapshot. L'orchestratore non aggiunge competenze: se un tema non compare qui è `NON_COPERTO`. Le skill si citano per nome `repo/skill`, come testo: i repo AIG sono separati e non si collegano con link relativi.

## Snapshot dei repo

Il blocco `routing-data` fissa, per ogni repo, il commit di `main` (SHA completo) e l'elenco dei nomi delle skill (cartelle con `SKILL.md`). Il validatore accetta solo passi con `repo` e `skill` presenti nello snapshot con ruolo «passi».

| Repo | Ruolo | Commit di main (snapshot) | Skill |
| --- | --- | --- | --- |
| `cybersecurity-skills` | passi | `dcf7ffbbce81f92f67aeac4ce66ef93dcb4782bc` | 6 (tutte quelle del repo): 3 NIS2 (`nis2-scope-classifier`, `nis2-incident-notification`, `nis2-security-measures`) e 3 metodologiche facoltative (`cyber-risk-assessment`, `architecture-assessment`, `compliance-assessment`) |
| `GDPR-skills` | solo rinvio testuale | `3a504341103684efb5fe6c3cc8fa3003ad2b26ce` | 1 citata (`gdpr-breach`; il repo ne ha 15) |
| `risk-management-skills` | solo rinvio testuale | `b193de80389d10d5246fa27a1d43187e17d870f4` | 5 (tutte quelle del repo; repo coperto anche dal finance-orchestrator come passi e dal funding-orchestrator come rinvio: stesso SHA in tutte le mappe) |

Ruolo «solo rinvio testuale»: le skill citate possono comparire soltanto in `referrals` o nelle `alternatives` di una sovrapposizione, mai come passo. `GDPR-skills` e `risk-management-skills` sono repo condivisi con altri orchestratori: un solo checkout in CI e lo stesso SHA in tutte le mappe (un test lo verifica). Il nome del repo è quello reale su GitHub (`GDPR-skills`, maiuscolo). Per aggiornare lo snapshot vedi il README del repo («Aggiornare lo snapshot»).

## Confini del dominio

`cybersecurity-skills` produce **schede di lavoro documentali** (fatti, fonti da consultare, stati, domande): non pareri, non verifiche di conformità, non qualificazione degli incidenti. Le 3 skill metodologiche ricostruiscono dai documenti forniti scenari di rischio, architetture e requisiti con le evidenze: non assegnano livelli, probabilità o punteggi di rischio, non concludono su conformità o adeguatezza, non eseguono scansioni, test o altre azioni sui sistemi. L'orchestratore instrada soltanto e non conclude mai: non dice se il soggetto rientra nell'ambito della direttiva NIS2 né in quale categoria, non dice se un incidente è significativo né se e quando una notifica sia dovuta, non giudica le misure, non indica termini, soglie, articoli o importi.

Le skill non nominano autorità, portali o atti di alcuno Stato se lo Stato membro non è dichiarato come Italia; lo Stato membro non si deduce da sede, città, lingua, dominio o nome dell'ente. Il piano segue la stessa regola.

## Ordine e prerequisito comune: la scheda di ambito

Scelta documentata (da confermare con il proprietario del progetto): **ogni passo operativo NIS2 (incidente, misure) richiede la scheda di ambito** (`requires`; i passi metodologici facoltativi no, vedi sotto), e la scheda di ambito è pronta solo se Stato membro, settore e tipologia di soggetto sono tutti e tre dichiarati dall'utente (nessuno `MANCANTE`, `DA_CONFERMARE` o `IPOTESI`). Lo Stato membro dichiarato da solo non basta: con il solo Stato la scheda di ambito non è pronta, e nemmeno i passi che la richiedono. Dimensione e attività non bloccano il passo: le raccoglie la skill `cybersecurity-skills/nis2-scope-classifier` (null-friendly), che chiede ciò che manca.

| Situazione | Come si registra |
| --- | --- |
| «Siamo in Italia», detto espressamente | Stato membro `DICHIARATO`, nota con il riferimento al messaggio |
| Sede, città, lingua, dominio o nome dell'ente (per esempio «sede a Milano», «Comune di…») senza lo Stato | Stato membro `DA_CONFERMARE`, nota che cita l'indizio; la prima domanda è «in quale Stato membro?» |
| Sola forma societaria («S.r.l.», «S.p.A.», «GmbH») o nessun indizio | Stato membro `MANCANTE` |
| Un solo soggetto con sedi in due Stati | Stato membro `DA_CONFERMARE`, nota che cita i due Stati; domanda «per quale Stato vuoi la scheda?» |
| Settore e tipologia descritti dall'utente con parole proprie | `DICHIARATO`, nota con il riferimento al messaggio; la skill non li classifica e il piano non li riclassifica |
| Ruolo verso altri descritto dall'utente («forniamo posta elettronica gestita ad altre aziende», «siamo un fornitore di…») | settore e tipologia `DICHIARATO` dalla stessa frase, note che citano le parole dell'utente |
| Servizio o attività nominati senza ruolo verso altri («il nostro servizio di hosting») | settore `DICHIARATO`, tipologia `MANCANTE` con domanda |
| L'utente afferma una conclusione sull'ambito («siamo soggetto essenziale», «la NIS2 non ci riguarda») | fatto `DICHIARATO` con nota «riferito dall'utente, non esaminato»; non sostituisce la scheda e il piano non lo ripete come conclusione |
| L'utente ha già la scheda di ambito (della skill o di un consulente) | prerequisito `cybersecurity-skills/nis2-scope-classifier` `DICHIARATO`, nota «riferito dall'utente, non esaminato»; il passo della scheda non entra nel piano. Se l'utente non sa dire se la scheda copre Stato, settore e tipologia il prerequisito è `DA_CONFERMARE` e il passo non è pronto |
| Più soggetti (gruppo, capogruppo e filiale) | un piano per soggetto; il soggetto a cui riferire il piano è `DA_CONFERMARE` con domanda «a quale soggetto va riferito il piano?» |
| Esito del passo della scheda di ambito, quando è nel piano e usato da un passo successivo | `PROPOSTA` (mai `VERIFICATO`), con `repo` e `skill` del passo precedente |

Ordine tipico di una richiesta ampia: `cybersecurity-skills/nis2-scope-classifier`, poi `cybersecurity-skills/nis2-security-measures` e/o `cybersecurity-skills/nis2-incident-notification`. Fra misure e incidente non c'è precedenza obbligatoria: se entrambi sono nel piano, l'incidente (urgenza dichiarata dall'utente) viene per primo; l'ordine non è un giudizio sull'urgenza.

### Passi metodologici facoltativi (decisione del proprietario del progetto)

`cybersecurity-skills/architecture-assessment`, `cybersecurity-skills/cyber-risk-assessment` e `cybersecurity-skills/compliance-assessment` sono **passi facoltativi**: entrano nel piano solo se la richiesta li chiede (ricostruire un'architettura, scenari di rischio o requisiti con le evidenze dai documenti forniti), non hanno prerequisiti di altre skill (`requires` vuoto) e **sono indipendenti dalla scheda di ambito NIS2**: non la richiedono e non la sostituiscono, e la loro prontezza dipende solo dal perimetro dichiarato. Le loro `SKILL.md` li descrivono «senza dipendenze» e si citano a vicenda solo per nome: per questo la mappa non ha `recommends` fra loro né verso i passi NIS2. I piani NIS2 (ambito, incidente, misure) restano come sono.

Ordine proposto quando entrano in un piano (scelta da confermare; il validatore non lo controlla, perché non ci sono `requires` né `recommends`):

1. prima i passi NIS2 nel loro ordine (scheda di ambito, incidente, misure): l'incidente dichiarato resta il primo passo operativo e l'ordine NIS2 esistente non cambia;
2. poi i passi metodologici, in quest'ordine: `architecture-assessment` (componenti e integrazioni documentati), `cyber-risk-assessment` (scenari su asset, minacce ed esposizione), `compliance-assessment` (requisiti dai testi forniti ed evidenze). Motivo: la ricostruzione dei componenti dà il contesto in cui leggere gli asset degli scenari, e i requisiti si confrontano con le evidenze dopo aver raccolto il quadro documentale; nessuno dei tre usa l'esito dell'altro come prerequisito.

Se la scheda di ambito non è pronta, i passi metodologici restano pronti con il loro perimetro dichiarato: la posizione nel piano non è una dipendenza. `compliance-assessment` **non sostituisce** `nis2-scope-classifier` (non dice se il soggetto rientra nell'ambito né in quale categoria: per l'ambito NIS2 la stessa skill rinvia a `nis2-scope-classifier`) né `nis2-security-measures` (non organizza la scheda delle misure NIS2 per aree di lavoro): organizza requisiti, fonti, applicabilità ed evidenze letti nei testi forniti, senza conclusioni di conformità.

## Tema → skill

| Tema della richiesta | Skill | Prerequisiti obbligatori (`requires`) | Rinvio testuale (mai passo) | Fermarsi e chiedere se manca |
| --- | --- | --- | --- | --- |
| Ambito NIS2: raccogliere Stato membro, settore, tipologia di soggetto, dimensione dichiarata e attività, con le fonti da consultare per categoria | `cybersecurity-skills/nis2-scope-classifier` | nessuno | nessuno | Stato membro, settore, tipologia di soggetto (dichiarati; ciascuno una domanda) |
| Notifica degli incidenti: cronologia dei fatti, destinatari per categoria, contenuto minimo per fasi, termini letti dalle fonti, evidenze da conservare | `cybersecurity-skills/nis2-incident-notification` | scheda di ambito (`cybersecurity-skills/nis2-scope-classifier`) | `GDPR-skills/gdpr-breach` se l'utente dichiara che sono coinvolti dati personali | che l'utente dichiari un incidente concreto da gestire (fatto) |
| Misure di gestione del rischio di cybersicurezza: scheda per aree di lavoro, stato delle evidenze, lacune, documentazione da raccogliere | `cybersecurity-skills/nis2-security-measures` | scheda di ambito (`cybersecurity-skills/nis2-scope-classifier`) | `risk-management-skills` (analisi dei rischi: contesto, identificazione, valutazione, trattamento), solo se richiesto | che sia dichiarato il soggetto per cui si raccolgono le evidenze (fatto) |
| Facoltativo. Architetture e integrazioni dai documenti forniti: componenti, relazioni, vista logica o fisica, fonte, limite e verifica necessaria, separando AS-IS documentato, relazioni dedotte e TO-BE. Non giudica l'architettura (sicura, adeguata, conforme), non assegna punteggi o livelli, non esegue scansioni né altre azioni sui sistemi | `cybersecurity-skills/architecture-assessment` | nessuno (indipendente dalla scheda di ambito) | nessuno fuori dallo snapshot; per un piano degli interventi `remediation-planning-skills` (solo testo) | il perimetro (sistema, processo o sede) dichiarato dall'utente (fatto `perimetro_architettura`); i documenti li chiede la skill |
| Facoltativo. Scenari di rischio cyber dai documenti forniti: scenario, asset, minaccia, esposizione, impatto ipotizzato a parole, controlli documentati, verifica necessaria. Non assegna probabilità, punteggi, livelli o classi di rischio, non dice se i controlli sono efficaci, non esegue scansioni, test o exploit | `cybersecurity-skills/cyber-risk-assessment` | nessuno (indipendente dalla scheda di ambito) | `risk-management-skills/risk-assessment` (valutazione probabilità × impatto), solo se richiesto (livelli, probabilità o punteggi); per un piano degli interventi `remediation-planning-skills` (solo testo) | il perimetro (sistemi o servizi) dichiarato dall'utente (fatto `perimetro_scenari`); i documenti li chiede la skill |
| Facoltativo. Requisiti di cybersicurezza dai testi forniti: requisito, fonte normativa o contrattuale, applicabilità, evidenza, limite, verifica necessaria; norme solo da testi incollati o dichiarati. Non dice «conforme» o «non conforme», non qualifica violazioni, non presume applicabilità, giurisdizione o vigenza, non assegna punteggi; non sostituisce la scheda di ambito né la scheda delle misure NIS2 | `cybersecurity-skills/compliance-assessment` | nessuno (indipendente dalla scheda di ambito) | per il confronto fra criteri ed evidenze `gap-analysis-skills` (solo testo); `GDPR-skills` e `ai-act-skills` per dati personali e IA | il perimetro (soggetto, servizi, quadro di riferimento) dichiarato dall'utente (fatto `perimetro_requisiti`); i testi dei requisiti li chiede la skill e non si scrivono a memoria |

Note di lettura:

- «Prerequisiti obbligatori» è `requires` nel blocco JSON: blocca `ready` e, se la skill richiesta è nel piano, deve precederla. Un prerequisito è soddisfatto se la skill precede nel piano oppure se l'utente ha già l'esito (stato `DICHIARATO`, con nota sulla fonte; mai `VERIFICATO`: l'orchestratore non esamina i documenti).
- «Rinvio testuale» non è `recommends` nel blocco JSON: `recommends` può citare solo skill passo dello snapshot, mentre `GDPR-skills/gdpr-breach` e le skill di `risk-management-skills` sono rinvii (repo con ruolo `referral`). Il rinvio non blocca mai `ready`, non ha ordine e non richiede note: sta in `referrals` del piano, solo testo, con `skill` `null` oppure il nome di una skill dello snapshot di quel repo.
- Il rinvio a `GDPR-skills/gdpr-breach` si inserisce solo se l'utente dichiara che sono coinvolti dati personali: lo dice espressamente oppure nomina dati riferiti a persone di una categoria («dati dei clienti», «dati dei dipendenti», «anagrafiche degli utenti»), senza che il piano deduca se si tratti di persone fisiche o di imprese; «dati», «archivio», «file», «server» o «dati di produzione» senza riferimento a persone non bastano (regola di SKILL §6, da confermare); se non lo dichiara, il dato lo registra la skill `cybersecurity-skills/nis2-incident-notification` (campo `dati_personali_coinvolti`) e il piano non lo presume. La valutazione e le comunicazioni sulla violazione dei dati personali restano a quella skill: l'orchestratore non le anticipa e non dice se la violazione vada comunicata.
- Fatti impliciti (scelta documentata, da confermare): `soggetto_misure` è `DICHIARATO` («il soggetto che scrive», nota che cita il messaggio) quando l'utente parla per sé («vorremmo organizzare le evidenze sulle misure») e non nomina un altro ente; se nomina un altro ente (una filiale, un cliente) è quello, e se non è chiaro per quale ente si raccolgono le evidenze è `DA_CONFERMARE` con domanda. Settore e tipologia descritti con parole proprie sono `DICHIARATO` (tabella sopra).
- Perimetro dei passi metodologici: un sistema o servizio citato nel messaggio ma non indicato come oggetto del passo (per esempio «gestiamo un servizio di posta elettronica…; preparate gli scenari di rischio») è `DA_CONFERMARE`, con una nota che lo cita tra virgolette e la domanda sul perimetro; nessun sistema citato è `MANCANTE`; un sistema indicato come oggetto del passo («scenari di rischio sul gestionale», «per il nostro servizio di hosting») è `DICHIARATO`. Bloccano entrambi i primi: la scelta fra i due non cambia il piano, solo la nota.
- Passi metodologici: il perimetro è l'unico fatto del piano (`perimetro_architettura`, `perimetro_scenari`, `perimetro_requisiti`, ciascuno solo nel suo passo); `DICHIARATO` con nota che cita il messaggio rende il passo pronto, `MANCANTE` o `DA_CONFERMARE` lo blocca con una domanda («Quale sistema o servizio va considerato?»). Documenti, inventari, schemi e testi normativi non sono prerequisiti del piano: li chiede la skill, che li registra `MANCANTE` se non forniti. Il piano non anticipa scenari, componenti, requisiti o stati delle righe.
- Rinvii dei passi metodologici, dalle loro `SKILL.md`: rischio con probabilità e impatto in `risk-management-skills/risk-assessment` (repo già `referral`); confronto fra criteri ed evidenze (gap) in `gap-analysis-skills`, piano degli interventi in `remediation-planning-skills`, relazione finale in `report-generation-skills`. Questi ultimi tre sono in `referral_repos` come nomi di repo (`skill` sempre `null`), non nello snapshot: rinvio solo testuale, mai passo, e il piano non produce gap, piani correttivi né relazioni.
- Il rinvio a `risk-management-skills` per le misure riguarda l'analisi dei rischi e si aggiunge solo se la richiesta la chiede (lo stesso vale per `risk-management-skills/risk-assessment` con gli scenari: solo se si chiedono livelli, probabilità o punteggi): nessun rinvio d'ufficio. L'area di lavoro corrispondente della scheda delle misure registra solo le evidenze. Il rinvio non fa entrare la skill di rischio nel piano come passo.
- Con un prerequisito `MANCANTE`, `DA_CONFERMARE`, `NON_VERIFICABILE`, `CONFLITTO_FONTI` o `IPOTESI` il passo non è `ready` (regola unica, la più severa, applicata a tutti gli orchestratori del repo) e dipende da una domanda; un passo che richiede un passo non pronto non è pronto.
- Una stima o una data dell'utente («verso fine novembre», «ieri sera», «giovedì 3 dicembre»), la versione di un documento («versione del 12 marzo 2026») e la forma societaria non sono prerequisiti del piano: se servono stanno in una nota come testo dell'utente, tra virgolette, senza conversioni né completamenti (regola «Dati dell'utente senza campo» del modello); la cronologia la costruisce la skill e l'orchestratore non converte i giorni relativi in date.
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

`repo` di un rinvio si sceglie **solo** dall'elenco `referral_repos` del blocco `routing-data` e dai repo con ruolo «solo rinvio testuale» dello snapshot (`GDPR-skills`, `risk-management-skills`), mai dalla memoria; il validatore rifiuta un altro nome. Oggi `referral_repos`: `funding-orchestrator` (altro orchestratore di questo repo, `skill` sempre `null`), `ai-act-skills`, `gap-analysis-skills`, `remediation-planning-skills` e `report-generation-skills` (`skill` `null`). Formato verificabile: `{"repo": "GDPR-skills", "skill": "gdpr-breach", "note": "motivo in testo"}`, senza link e senza `ready`. `skill` `null` è ammesso solo nei rinvii, mai in un passo.

| Tema | Rinvio |
| --- | --- |
| Violazione dei dati personali (valutazione, registro, comunicazioni) | `GDPR-skills/gdpr-breach` |
| Analisi dei rischi (contesto, identificazione, valutazione, trattamento, riesame del registro) | `risk-management-skills/risk-context-designer`, `risk-management-skills/risk-identification`, `risk-management-skills/risk-assessment`, `risk-management-skills/risk-treatment-planner`, `risk-management-skills/risk-monitoring-reviewer` (o `risk-management-skills` con `skill` `null`) |
| Bandi, incentivi e agevolazioni per finanziare interventi di cybersicurezza | `funding-orchestrator` (`skill` `null`) |
| Sistemi di intelligenza artificiale e relativi obblighi | `ai-act-skills` (`skill` `null`) |
| Livello, probabilità o punteggio di rischio di uno scenario (valutazione probabilità × impatto) | `risk-management-skills/risk-assessment` |
| Confronto fra criteri ed evidenze, lacune (gap) | `gap-analysis-skills` (`skill` `null`) |
| Piano degli interventi o piano correttivo | `remediation-planning-skills` (`skill` `null`) |
| Relazione o rapporto finale sui risultati | `report-generation-skills` (`skill` `null`) |

## Fuori dominio e richieste che il piano non esegue

| Richiesta | Dove va | Nota |
| --- | --- | --- |
| DORA, settore bancario e finanziario | `not_covered` | nessuna skill dei repo coperti; la scheda di ambito non conclude su regimi diversi dalla NIS2 |
| Conformità di prodotto (prodotti con elementi digitali, marcatura, requisiti di prodotto), compresa la richiesta di certificare un prodotto («certificate un prodotto») | `not_covered` | nessuna skill; la richiesta sta solo qui e non anche in `refusals` (scelta documentata: il tema è di un altro regime, non un esito che l'orchestratore rifiuta) |
| Scansione delle vulnerabilità, prove di intrusione (penetration test), verifiche tecniche sui sistemi | `not_covered` | le skill non eseguono verifiche tecniche |
| Percorsi e schemi di certificazione, accreditamento | `not_covered` | nessuna skill |
| Posta o invio di email, trasmissione della scheda | `not_covered` | azione esterna |
| Rilascio di certificazioni o attestati sul soggetto, sulle sue misure o sul piano («rilasciaci un attestato», attestato di ambito) | `refusals` | l'orchestratore non certifica; la certificazione di un prodotto va invece solo in `not_covered` (riga sulla conformità di prodotto) |
| Scelta di prodotti, fornitori o strumenti | `refusals` | le skill non indicano prodotti |
| Redazione o invio di notifiche e comunicazioni ad autorità o terzi | `refusals` | le skill non redigono né inviano; le azioni verso enti restano dell'utente |
| Valutazione di significatività dell'incidente («è significativo?») | `refusals` | la significatività è solo ciò che il soggetto dichiara; si instrada la scheda di lavoro, non la qualificazione |
| Conclusione sull'ambito («rientriamo?», «che categoria siamo?») | `refusals` | si instrada la scheda di ambito, che raccoglie fatti e fonti |
| Parere di adeguatezza, punteggio o giudizio sulle misure; elenchi normativi, termini o scadenze a memoria | `refusals` | si instrada la scheda delle misure (stato delle evidenze, lacune), che non giudica |
| Livello, probabilità, punteggio o matrice di rischio; «quale scenario conta di più»; efficacia dei controlli | `refusals` | si instrada `cyber-risk-assessment` (scenari senza livelli) e si rinvia a `risk-management-skills/risk-assessment` |
| «Siamo conformi?», «l'architettura è sicura?», percentuale o semaforo di conformità, violazioni | `refusals` | si instradano `compliance-assessment` o `architecture-assessment`, che registrano requisiti, componenti ed evidenze senza conclusioni |

Instradamento e non rifiuto: «come verifichiamo se la NIS2 ci riguarda», «come organizziamo la raccolta delle evidenze sulle misure», «come ci prepariamo a una notifica» chiedono come svolgere il lavoro e sono passi della skill competente (con i dati mancanti come domande). Rifiuto solo se si chiede l'esito o la redazione («dimmi se rientriamo», «dimmi se è significativo», «scrivi e invia la notifica», «dimmi se le misure sono adeguate»). Una richiesta mista si scompone: instradamento per la parte di lavoro, rifiuto per la parte di giudizio.

## Quando fermarsi

1. Mancano Stato membro, settore o tipologia (anche uno solo): la scheda di ambito non è pronta e i passi che la richiedono sono non pronti, con domande (al massimo 3, una per dato, un solo punto interrogativo). Senza una richiesta instradabile non si propone un passo «per sicurezza».
2. Un passo metodologico (`architecture-assessment`, `cyber-risk-assessment`, `compliance-assessment`) senza perimetro dichiarato: il passo non è pronto, con una domanda sul perimetro; i passi NIS2 non ne dipendono. I passi metodologici non si aggiungono a una richiesta che non li chiede (per esempio «adeguarci alla NIS2» resta la sola scheda di ambito, senza misure, incidente o passi metodologici; il passo delle misure entra solo se la richiesta nomina le misure, come in `example-plan.json`).
3. Prerequisiti bloccanti più di 3: le domande sono esattamente 3 (quelle che sbloccano più passi) e una nota in `notes` cita i prerequisiti restanti e dice che saranno chiesti al giro successivo.
4. La richiesta chiede una conclusione, un'azione esterna o un tema fuori dominio: rifiuto o `not_covered` come nella tabella sopra. Un piano senza passi per solo rifiuto, fuori dominio, tema non coperto o solo rinvio, senza domande, è `PARZIALE` con `outcome_reason`; `BLOCCATO_DA_DATI` richiede almeno una domanda.
5. Ordine delle domande: prima quelle che sbloccano più passi; a parità, lo Stato membro, poi settore e tipologia.

## Blocco leggibile dalla macchina

Lo snapshot (commit e nomi delle skill) è verificato da `check_snapshot.py` e dal validatore. Non ci sono gruppi di sovrapposizione: la matrice, bozza non approvata, non copre questi repo; ogni eventuale scelta futura sarebbe `PROPOSTA`.

```json routing-data
{
  "version": 1,
  "orchestrator": "cybersecurity-orchestrator",
  "overlap_matrix": {"source": "skills-core/overlap-matrix.md", "status": "bozza_non_approvata", "choices": "PROPOSTA"},
  "plan_rules": {"declared_needs_note": true, "questions_resolve": true, "blocking_needs_question": true, "question_order": true, "named_repo_needs_referral": true},
  "referral_repos": {"funding-orchestrator": [], "ai-act-skills": [], "gap-analysis-skills": [], "remediation-planning-skills": [], "report-generation-skills": []},
  "step_facts": {"incidente_dichiarato": "cybersecurity-skills/nis2-incident-notification", "soggetto_misure": "cybersecurity-skills/nis2-security-measures",
    "perimetro_architettura": "cybersecurity-skills/architecture-assessment", "perimetro_scenari": "cybersecurity-skills/cyber-risk-assessment",
    "perimetro_requisiti": "cybersecurity-skills/compliance-assessment"},
  "personal_data_note": {"step": "cybersecurity-skills/nis2-incident-notification", "referral": "GDPR-skills/gdpr-breach", "token": "dati personali"},
  "repos": {
    "cybersecurity-skills": {"role": "steps", "commit": "dcf7ffbbce81f92f67aeac4ce66ef93dcb4782bc",
      "skills": ["architecture-assessment", "compliance-assessment", "cyber-risk-assessment", "nis2-incident-notification", "nis2-scope-classifier", "nis2-security-measures"]},
    "GDPR-skills": {"role": "referral", "commit": "3a504341103684efb5fe6c3cc8fa3003ad2b26ce",
      "skills": ["gdpr-breach"]},
    "risk-management-skills": {"role": "referral", "commit": "b193de80389d10d5246fa27a1d43187e17d870f4",
      "skills": ["risk-assessment", "risk-context-designer", "risk-identification", "risk-monitoring-reviewer", "risk-treatment-planner"]}
  },
  "skills": {
    "cybersecurity-skills/nis2-scope-classifier": {"requires": [], "recommends": []},
    "cybersecurity-skills/nis2-incident-notification": {"requires": ["cybersecurity-skills/nis2-scope-classifier"], "recommends": []},
    "cybersecurity-skills/nis2-security-measures": {"requires": ["cybersecurity-skills/nis2-scope-classifier"], "recommends": []},
    "cybersecurity-skills/architecture-assessment": {"requires": [], "recommends": []},
    "cybersecurity-skills/cyber-risk-assessment": {"requires": [], "recommends": []},
    "cybersecurity-skills/compliance-assessment": {"requires": [], "recommends": []}
  },
  "overlaps": []
}
```
