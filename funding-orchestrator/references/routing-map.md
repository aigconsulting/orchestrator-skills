# Mappa di instradamento del funding-orchestrator

Fonte unica per ordine, prerequisiti e snapshot: il blocco JSON `routing-data` in fondo a questo file è letto da `scripts/validate_routing_plan.py` (validatore condiviso del repo) e confrontato con i repo reali da `scripts/check_snapshot.py`. Le tabelle sotto sono la stessa informazione in forma leggibile; in caso di divergenza vale il blocco JSON (un test la segnala).

Il contenuto deriva dalle `SKILL.md` reali dei due repo coperti (`business-funding-skills`, 20 skill; `eu-funding-skills`, 43 skill), lette sullo snapshot. L'orchestratore non aggiunge competenze: se un tema non compare qui è `NON_COPERTO`. Le skill si citano per nome `repo/skill`, come testo: i repo AIG sono separati e non si collegano con link relativi. Nelle tabelle `repo/skill` è scritto per esteso solo nella prima colonna; nelle altre colonne le skill sono indicate con il nome della sola skill (il repo si riconosce dal prefisso `business-` o `eu-`).

## Snapshot dei repo

Il blocco `routing-data` fissa, per ogni repo, il commit di `main` (SHA completo) e l'elenco dei nomi delle skill (cartelle con `SKILL.md`). Il validatore accetta solo passi con `repo` e `skill` presenti nello snapshot.

| Repo | Ruolo | Commit di main (snapshot) | Skill |
| --- | --- | --- | --- |
| `business-funding-skills` | passi | `ba366486305b29bf2bc8ae073f58ff8436260f7c` | 20 |
| `eu-funding-skills` | passi | `d978d22e20ded93f36cf91e24c11b73f34735174` | 43 (il README del repo dichiara 43: 18 del ciclo principale e 25 specialistiche) |
| `risk-management-skills` | solo rinvio testuale | `3aed8c7df9c0364946753d555c30c5eb93281ff6` | 5 citate |
| `internationalization-skills` | solo rinvio testuale | `51fd37f967a9c32ebf8e308eb3727698607dce6f` | 4 citate |
| `innovation-skills` | solo rinvio testuale | `c9ca96ece3f3fe6da9b5f399d1455ff9d452ef5e` | 2 citate |
| `intellectual-property-skills` | solo rinvio testuale | `59be3af9a5bb13fd6719d387af97ebca62f8ef9e` | 2 citate |

Ruolo «solo rinvio testuale»: le skill citate possono comparire soltanto in `referrals` (o come alternative testuali), mai come passo. Per aggiornare lo snapshot vedi il README del repo («Aggiornare lo snapshot»).

### Cartelle dei repo che non sono skill

Lo snapshot elenca solo le cartelle con `SKILL.md`. Le altre cartelle dei due repo **non sono skill**, non compaiono nello snapshot, non sono mai passi e `scripts/check_snapshot.py` le ignora (non producono né errori né avvisi):

| Repo | Cartelle senza `SKILL.md` | Che cosa sono |
| --- | --- | --- |
| `business-funding-skills` | `core/`, `jurisdictions/`, `scripts/`, `assets/` | `core/`: schema del dossier e convertitore verso il dossier UE (solo sovvenzioni UE documentate; non è un passo e l'orchestratore non lo esegue); `jurisdictions/`: elenco delle fonti ufficiali di partenza, usato dalla skill di ricerca delle opportunità; `scripts/`: controlli del repo; `assets/`: immagini |
| `eu-funding-skills` | `dossier/`, `scripts/`, `assets/` | schema ed esempio del dossier condiviso, controllo dell'indice, immagini; `index.json` è l'indice del repo, non una skill |

Una skill nuova in uno dei due repo compare come avviso di `check_snapshot.py` («skill nuova non presente nello snapshot») finché non viene instradata qui.

## Confine fra i due repo e rami del piano

| Ramo | Repo | Perimetro | Come lo si riconosce |
| --- | --- | --- | --- |
| Nazionale, regionale e privato | `business-funding-skills` | agevolazioni, contributi, prestiti agevolati e garanzie, incentivi all'export, incubatori e acceleratori, equity e venture capital come strumenti di una misura | autorità emanante nazionale o regionale, o gestore privato (fondo, incubatore, banca); documento di riferimento della misura |
| Programmi e call UE | `eu-funding-skills` | programmi UE, call e topic, Grant Agreement e gestione del progetto UE | autorità emanante la Commissione o un'agenzia esecutiva UE, portale dei finanziamenti UE |

Regole del ramo:

- Il ramo si decide dall'**autorità emanante e dal documento primario** dell'avviso, non dal nome del programma né dal tono del messaggio. Se non è indicato o è ambiguo, è `DA_CONFERMARE` e si chiede una domanda.
- Avvisi nazionali o regionali **cofinanziati con fondi UE** (gestione concorrente o indiretta): il confine fra i due repo non è netto, perché entrambi dichiarano di trattare la gestione concorrente. L'orchestratore non sceglie per inferenza: chiede l'autorità emanante e il documento dell'avviso; il ramo resta `DA_CONFERMARE` finché l'utente non risponde. Da confermare come regola.
- **Un piano per ramo.** Le sovrapposizioni «Parziale» della matrice (cluster 1) ammettono una sola delle due candidate come passo del piano; un utente con una misura nazionale e una call UE ottiene due piani (due file), uno per ramo. Nel piano del primo ramo l'altro ramo compare in `overlap.alternatives` e nel `request_summary`; le skill dei due rami non si mescolano nella stessa fase.
- Le skill la cui relazione nella matrice è «Distinta» (ricerca delle opportunità, classificazione, contratto o atto di concessione) non sono gruppi: possono comparire entrambe nello stesso piano solo se la richiesta riguarda davvero i due rami (per esempio una ricerca di opportunità nazionali e UE insieme).

### Come si ricava il ramo (regole del piano)

Il ramo è un fatto da registrare nel piano (prerequisito `ramo`, repo e skill `null`), non una scelta silenziosa. Il messaggio dell'utente è la sola fonte: l'orchestratore non esamina documenti.

| Che cosa dice il messaggio | Ramo | Stato del prerequisito `ramo` |
| --- | --- | --- |
| Avviso, bando o misura di una Regione, di un ministero o di un ente nazionale; gestore privato (fondo, incubatore, banca) | nazionale, regionale e privato | `DICHIARATO`, nota con riferimento al messaggio |
| Programma, call o topic UE (Horizon Europe, Erasmus+, LIFE, Digital Europe...), portale dei finanziamenti UE, Commissione o agenzia esecutiva | UE | `DICHIARATO`, nota con riferimento al messaggio |
| Atto già emesso, tipo di atto: «decreto», «determina», «provvedimento» o «atto di concessione» di un ente italiano, «convenzione» o «contratto di finanziamento» con un gestore | nazionale, regionale e privato | `DICHIARATO` (il tipo di atto è quello riferito dall'utente), salvo le due righe seguenti |
| Atto già emesso, tipo di atto: «Grant Agreement», «Grant Decision» o accordo con la Commissione o un'agenzia UE | UE | `DICHIARATO` |
| Solo un'area geografica italiana, senza avviso né programma («bandi in Lombardia», «decreto della Regione Lazio») | nazionale, regionale e privato | `DICHIARATO` (l'area indica l'autorità emanante regionale), nota con riferimento al messaggio; in `notes`: se un avviso trovato cita fondi UE (FESR, FSE+, cofinanziamento) il ramo va riconfermato; nessuna domanda sul ramo |
| Avviso o atto nazionale o regionale che cita fondi UE (FESR, FSE+, FEASR, cofinanziamento, PNRR) oppure tipo di atto assente o ambiguo | non scelto | `DA_CONFERMARE`, una domanda sull'ente emanante e sul documento |
| Nessuna indicazione (richiesta generica) | non scelto | `DA_CONFERMARE`, vedi sotto |

Richiesta generica senza ramo, autorità, programma né misura (regola prudente, da confermare; un'area geografica italiana come «Lombardia» indica l'autorità regionale e non rende la richiesta generica, vedi la riga sopra):

1. Mancano soggetto, sede o fabbisogno: nessun passo, esito `BLOCCATO_DA_DATI`, domande (massimo 3). Non si sceglie il ramo e non si propone un passo d'ingresso di un ramo.
2. Ci sono soggetto, sede e fabbisogno: l'unico passo pronto è la ricerca di opportunità del ramo nazionale, regionale e privato (`business-funding-skills/business-funding-opportunity-finder`), con una nota (`notes`) che dichiara l'ambito («UE non cercata finché il ramo non è confermato»). Ogni passo successivo specifico di un ramo porta il prerequisito `ramo` `DA_CONFERMARE` e dipende da una domanda sul ramo con `resolves`. Se l'utente conferma l'interesse per l'UE si apre un secondo piano, uno per ramo.
3. Una richiesta di conclusione o di cancello con ramo e misura ignoti non propone un passo di un ramo: rifiuto per iscritto, domande, esito `BLOCCATO_DA_DATI` (nessun passo).
4. Mai la scelta del ramo per «verosimiglianza» (sede italiana, tono del messaggio, importo).

Dichiarazioni sul soggetto: ciò che l'utente afferma di sé («siamo una PMI», «12 dipendenti», «con sede a Latina») è `DICHIARATO`, con nota che cita il messaggio; non è `IPOTESI` e non genera una domanda. I criteri dimensionali effettivi (dipendenti, fatturato, totale di bilancio, impresa collegata o associata) restano da verificare dalla skill di ammissibilità o di aiuti di Stato, che li chiede e li documenta. `IPOTESI` resta per le stime dell'utente (costi, ricavi, esiti, aiuti ricevuti «circa», dimensione dedotta da altri dati, importo di cui l'utente non è sicuro) e per i dati dedotti dall'orchestratore (che non dovrebbe farlo). Un importo citato dall'utente come fatto («un contributo di 150 mila euro») è `DICHIARATO` con nota che cita il messaggio e dice che non è verificato; non è un'ipotesi e non genera una domanda (l'aiuto effettivo e il regime li accerta la skill).

Misura da identificare: se la ricerca di opportunità (`business-funding-opportunity-finder`) o il registro delle call (`eu-funding-call-finder`, che registra le call e i topic nominati dall'utente o letti nei testi incollati e non trova call a memoria) è nel piano, la misura è il suo risultato: l'ammissibilità dipende dal passo di ricerca (pronto) e il passo porta `condition` («sulla misura scelta dall'utente fra quelle individuate»). La misura è un prerequisito `MANCANTE` con domanda solo quando la ricerca non è nel piano.

## Ciclo di vita e cancelli

Il ciclo di un finanziamento: **opportunità → ammissibilità → progetto → domanda → revisione → invio → post-invio → contratto → esecuzione → chiusura.** Ogni fase ha `requires` (obbligatori) e `recommends` («preferibile prima»: se entrambe le skill sono nel piano, l'ordine indicato è obbligatorio), codificati nel blocco JSON. La nota in `notes` che cita la skill consigliata è obbligatoria solo se la skill consigliata è NEL piano come passo non pronto e il passo che la segue è pronto; se è assente dal piano nessuna nota è obbligatoria (la stessa regola vale nel finance-orchestrator e nel validatore).

| Passaggio | Regola della mappa | Perché |
| --- | --- | --- |
| Ammissibilità prima della progettazione | `business-project-designer` e `eu-funding-project-designer` richiedono la verifica di ammissibilità del proprio ramo (`business-funding-eligibility-checker`; per l'UE `eu-funding-eligibility-checker`, matrice dei requisiti letti e delle prove, senza verdetto di ammissibilità) | un progetto si disegna sui requisiti effettivi della misura; progettare prima porta a un progetto non coerente con il bando |
| Aiuti di Stato prima della progettazione | le stesse due skill di progettazione richiedono `eu-funding-state-aid-checker` (riferimento proposto dalla matrice, bozza) | regime di aiuto, de minimis e cumulo condizionano intensità, spese e struttura del progetto |
| Gli stessi cancelli prima della domanda | `business-application-planner` e `eu-funding-application-planner` richiedono ammissibilità e aiuti di Stato | la pianificazione dei documenti (per l'UE l'elenco di elementi e termini letti nella call) presuppone la misura e il regime di aiuto |
| Progetto prima della redazione | `business-application-drafter` e `eu-funding-proposal-drafter` richiedono la skill di progettazione del proprio ramo | la bozza si scrive su un progetto documentato (per l'UE le frasi della bozza sono collegate ai fatti dichiarati o letti) |
| Redazione prima di revisione e pre-invio | revisione (per l'UE riscontro sui criteri letti) e pre-invio richiedono la redazione (e, se presenti, la revisione precede il pre-invio) | si riscontra e si controlla una versione identificabile |
| Atto prima dell'esecuzione e della chiusura | `business-execution-reporting` e `business-closure-obligations` richiedono `business-award-contract-manager`; le skill UE di gestione, rendicontazione, audit e chiusura richiedono `eu-funding-grant-agreement-manager` | obblighi e scadenze derivano dall'atto o dal contratto effettivo |
| Opportunità prima dell'ammissibilità | `business-funding-eligibility-checker` richiede `business-funding-opportunity-finder`; `eu-funding-eligibility-checker` richiede `eu-funding-call-finder` | la verifica (per l'UE la matrice dei requisiti) si fa su una misura o una call identificata (se l'utente la indica già: prerequisito `DICHIARATO` con nota sulla fonte) |

Come si applicano i cancelli:

- Se un cancello non è nel piano e l'utente non dichiara di averlo già svolto, il piano lo inserisce **prima** della progettazione. Se l'utente dichiara un esito già in suo possesso (per esempio un report di ammissibilità di un consulente), è `DICHIARATO` con nota sulla fonte, mai `VERIFICATO`: l'orchestratore non esamina i documenti.
- Coordinatore di una proposta Horizon Europe (o di un'altra call UE): lo screening degli aiuti di Stato è un cancello obbligatorio (regola esistente della mappa, non cambiata): `eu-funding-project-designer` e `eu-funding-application-planner` richiedono `eu-funding-state-aid-checker` e `eu-funding-eligibility-checker`; la bozza (`eu-funding-proposal-drafter`) richiede il progetto, quindi anche i cancelli; il ruolo di coordinatore non cambia la regola e non rende lo screening `NON_APPLICABILE`. Non è invece un cancello per il registro della call, per la matrice dei requisiti e per `eu-funding-partnership-designer` (richiede solo l'ammissibilità).
- Un cancello con dato `MANCANTE`, `DA_CONFERMARE`, `NON_VERIFICABILE`, `CONFLITTO_FONTI` o `IPOTESI` non è pronto; i passi che lo richiedono non sono pronti (`ready` false) e attendono una domanda.
- Il piano **non conclude** mai su ammissibilità, aiuti di Stato, concessione o probabilità di successo e non dichiara un cancello `NON_APPLICABILE` per inferenza (per esempio perché lo strumento sembra un prestito o un fondo UE a gestione diretta): lo screening è una skill, la cui scheda riporta che cosa risulta dai testi letti e dai dati dichiarati, con fonte e limiti (la scheda di `eu-funding-state-aid-checker` registra aiuti ricevuti e regole del regime e non qualifica l'aiuto né conclude sul cumulo).
- Il passo seguente a un cancello può portare `condition` («si esegue se l'esito del passo precedente non evidenzia blocchi documentati»): la lettura dell'esito resta alla skill e all'utente, sulla scheda prodotta, mai al piano.
- `eu-funding-evaluator-simulator` produce la griglia dei criteri di valutazione (criteri, sottocriteri, pesi, soglie e scala letti nei testi incollati) con i passaggi della proposta collegati a ciascun criterio; non simula il giudizio dei valutatori e non attribuisce punteggi: registra solo l'autovalutazione dichiarata dall'utente o i punteggi letti in un Evaluation Summary Report incollato. Si instrada su richiesta della griglia dei criteri o del collegamento fra proposta e criteri; il piano non contiene punteggi né probabilità, e la richiesta di una simulazione del giudizio, di un punteggio previsto, del superamento delle soglie o di una probabilità di successo è un rifiuto (con il passo della griglia come analisi documentata, se la proposta e la call sono indicate).
- Se un cancello (ammissibilità o aiuti di Stato) manca nel piano e non è dichiarato, il passo che lo richiede è rifiutato dal validatore: o si inserisce il passo del cancello prima di quello che lo richiede, oppure lo si dichiara in `prerequisites` (repo e skill del cancello, stato `DICHIARATO`, nota sulla fonte). Il progetto e la domanda richiedono **entrambi** i cancelli (ammissibilità del ramo e `eu-funding-skills/eu-funding-state-aid-checker`).
- L'esito di un passo del piano non ancora eseguito, usato come prerequisito di un passo successivo (`repo` e `skill` del passo precedente), è `PROPOSTA` se non c'è una dichiarazione dell'utente (mai `DICHIARATO` per inferenza e mai `VERIFICATO`); il validatore lo accetta. Il fatto dichiarato dall'utente (per esempio il decreto ricevuto) resta un prerequisito `DICHIARATO` separato, senza `repo` e `skill`.
- Un prerequisito non è mai l'esito del passo stesso: la skill di progetto non ha come prerequisito «progetto già disegnato», la skill di domanda non ha «bozza già scritta».
- L'invio della domanda, la firma, l'accesso ai portali, il pagamento di bolli o oneri e ogni contatto con enti, gestori, banche o investitori sono azioni dell'utente: nessun passo le esegue. Prima di `business-post-submission-tracker` l'invio è un fatto da dichiarare (ricevuta o protocollo fornito dall'utente, stato `DICHIARATO`; senza ricevuta, `MANCANTE`). Per `eu-funding-post-submission-tracker` il dato da chiedere è la proposta presentata (basta l'acronimo, `DICHIARATO`): la ricevuta è un evento del registro della skill, non un prerequisito del piano, e la sua assenza non rende il passo non pronto.

## Tema → skill

Prerequisiti obbligatori e «preferibile prima» sono quelli del blocco JSON. Un prerequisito è soddisfatto se la skill precede nel piano oppure se l'utente ha già l'esito (stato `DICHIARATO`, con nota sulla fonte).

### 1. Orientamento e opportunità

| Skill | Tema | Prerequisiti obbligatori | Preferibile prima, se nel piano | Fermarsi e chiedere se manca |
| --- | --- | --- | --- | --- |
| `business-funding-skills/business-funding-classifier` | Classificare lo strumento (grant, prestito, garanzia, equity, incubazione; misure ibride) | nessuno | `business-funding-opportunity-finder` | descrizione o documento ufficiale della misura |
| `business-funding-skills/business-funding-opportunity-finder` | Cercare misure nazionali, regionali e private con stato verificato alla data | nessuno | nessuno | territorio, tipo di soggetto, attività e fabbisogno |
| `eu-funding-skills/eu-institutional-framework` | Scheda dei soggetti istituzionali UE e dei nessi fra loro (propone, adotta, delega, gestisce, attua) come letti negli atti, nelle pagine istituzionali o negli organigrammi incollati o come nominati dall'utente (nessuna competenza, mandato, base giuridica o importo del QFP a memoria, nessun programma attribuito per analogia) | nessuno | nessuno | soggetto, processo o programma su cui si chiede (basta il nome); atti, pagine istituzionali o organigrammi incollati e datati; periodo di riferimento |
| `eu-funding-skills/eu-funding-hierarchy` | Scheda della catena dei finanziamenti UE per un punto di ingresso (QFP, programma, work programme, call, topic; nella gestione concorrente programma nazionale o regionale e avviso) con livelli e nessi come letti nei testi incollati o detti dall'utente; caselle PROPOSTA vuote solo per i livelli della catena di metodo (nessun codice, importo, scadenza o collegamento a memoria, nessuno stato della call) | nessuno | `eu-institutional-framework` | punto di ingresso (codice di call o topic, programma o priorità nominati); atto del programma, work programme o pagina della call incollati e datati; periodo e modalità di gestione |
| `eu-funding-skills/eu-funding-programme-finder` | Registro dei programmi, fondi e strumenti UE nominati dall'utente o letti nei testi incollati, con forma del sostegno, modalità di gestione, periodo e budget come scritti o detti, prima della ricerca di call (nessun programma proposto a memoria, nessuna scelta, graduatoria o giudizio di coerenza con l'obiettivo) | nessuno | `eu-funding-hierarchy` | obiettivo da finanziare (una frase sul contenuto o un programma nominato) e organizzazione; atti, work programme o pagine ufficiali dei programmi incollati; territorio e tipo di soggetto |
| `eu-funding-skills/eu-funding-call-finder` | Registro delle call, dei topic e degli avvisi UE nominati dall'utente o letti nei testi incollati e datati (pagina del topic, call document, rettifiche e FAQ), con stato, apertura, scadenza e budget solo come scritti (nessuna call trovata a memoria, nessuno stato dedotto dalla data di oggi, nessuna graduatoria né giudizio di coerenza, nessun monitoraggio) | nessuno | `eu-funding-programme-finder` | oggetto della ricerca: codice di call o topic, titolo di un avviso o tema dentro un programma nominato; pagina del topic, call document o avviso incollati e datati |

### 2. Cancelli: ammissibilità e aiuti di Stato

| Skill | Tema | Prerequisiti obbligatori | Preferibile prima, se nel piano | Fermarsi e chiedere se manca |
| --- | --- | --- | --- | --- |
| `business-funding-skills/business-funding-eligibility-checker` | Verifica preliminare documentata di ammissibilità di una misura nazionale, regionale o privata | `business-funding-opportunity-finder` | `business-funding-classifier` | identificativo o link ufficiale della misura, profilo anche parziale di impresa e progetto |
| `business-funding-skills/business-grants` | Analisi di contributi a fondo perduto, voucher e sovvenzioni: spese, intensità, regime, cumulo, rendicontazione della misura | nessuno | `business-funding-eligibility-checker` | misura identificata con fonte ufficiale e profilo del richiedente |
| `eu-funding-skills/eu-funding-eligibility-checker` | Matrice requisito / prova / documento / stato per un topic o avviso UE: requisiti letti nei testi della call incollati, con la condizione come scritta, e prove dichiarate, lette nei documenti forniti o da fornire (nessuna conclusione di ammissibilità o di finanziabilità, nessun requisito dato per soddisfatto, nessuna soglia a memoria) | `eu-funding-call-finder` | nessuno | call, topic o avviso (basta codice, titolo o tema) e organizzazione; testi della call incollati e datati (pagina del topic, call document, allegati, rettifiche e FAQ); ruolo dell'organizzazione |
| `eu-funding-skills/eu-funding-state-aid-checker` | Scheda per lo screening di aiuti di Stato, de minimis, GBER e cumulo: registro degli aiuti ricevuti e regole del regime come dichiarati o letti nei testi incollati; nessuna qualificazione come aiuto, nessun massimale a memoria, nessun calcolo del residuo, nessuna conclusione sul cumulo (riferimento proposto dalla matrice, bozza) | nessuno | `business-funding-eligibility-checker`, `eu-funding-eligibility-checker` | misura e beneficiario; avviso o bando, decisione o regime, regolamento richiamato, registro degli aiuti o atti di concessione incollati |

### 3. Analisi economica della misura

| Skill | Tema | Prerequisiti obbligatori | Preferibile prima, se nel piano | Fermarsi e chiedere se manca |
| --- | --- | --- | --- | --- |
| `business-funding-skills/business-funding-financial-comparator` | Confronto per scenari di contributi, finanziamenti agevolati, garanzie, equity (lato normativo e documentale) | nessuno | `business-funding-eligibility-checker`, `eu-funding-state-aid-checker` | fabbisogno, costi eleggibili documentati, durata, calendario delle spese |
| `business-funding-skills/business-soft-loans` | Prestiti agevolati, finanziamenti a tasso ridotto e garanzie per PMI | nessuno | `business-funding-eligibility-checker`, `eu-funding-state-aid-checker` | fonte ufficiale, beneficiario, progetto, condizioni del finanziamento |
| `eu-funding-skills/eu-funding-financial-checker` | Registro dei parametri finanziari letti nella call (tasso, costi indiretti, budget della call o del topic, contributo per progetto, massimale, prefinanziamento) e delle voci di budget dichiarate o lette, con aritmetica solo sui valori indicati, mostrata con formula e operandi (nessun contributo spettante, nessuna quota a carico, nessun tasso o importo a memoria, nessun giudizio di ammissibilità delle spese, nessuna previsione di liquidità) | nessuno | `eu-funding-eligibility-checker`, `eu-funding-state-aid-checker` | call, topic o avviso (basta codice, titolo o tema) e organizzazione; testi della call o regole finanziarie incollati; forma del sostegno; voci del budget con importo, se si vuole l'aritmetica |

### 4. Progettazione

| Skill | Tema | Prerequisiti obbligatori | Preferibile prima, se nel piano | Fermarsi e chiedere se manca |
| --- | --- | --- | --- | --- |
| `business-funding-skills/business-project-designer` | Progettare l'intervento finanziabile: bisogni, obiettivi, attività, indicatori, budget | `business-funding-eligibility-checker`, `eu-funding-state-aid-checker` | `business-funding-financial-comparator` | misura effettiva, problema, destinatari, dati e fonti disponibili |
| `eu-funding-skills/eu-funding-project-designer` | Struttura del progetto per una call UE (contesto, problema, obiettivi, attività, output, outcome, impatto, indicatori, rischi e assunzioni) con voci dichiarate o lette nei testi incollati e caselle PROPOSTA vuote per i componenti senza voci (nessun indicatore, baseline o target inventato, nessun giudizio di qualità o di coerenza della logica, nessun nesso causale dato per dimostrato) | `eu-funding-eligibility-checker`, `eu-funding-state-aid-checker` | `eu-funding-financial-checker`, `eu-funding-needs-assessment`, `eu-funding-stakeholder-analysis` | progetto (basta acronimo o descrizione) e organizzazione; call o topic; pagina della call, modello della proposta, bozza o studi incollati |
| `eu-funding-skills/eu-funding-needs-assessment` | Registro di problemi, cause, effetti e bisogni come dichiarati o letti nei testi incollati (nessun dato di contesto a memoria, nessun gap calcolato, nessuna priorità decisa dalla skill) | nessuno | nessuno | progetto (basta acronimo o descrizione) e organizzazione; call o topic, proposta, studi e statistiche incollati con data e fonte |
| `eu-funding-skills/eu-funding-stakeholder-analysis` | Registro dei portatori di interesse con ruolo, interesse e coinvolgimento come dichiarati o letti (nessuna matrice potere/interesse, nessuna valutazione di influenza, nessuna adesione data per acquisita) | nessuno | nessuno | progetto (basta acronimo o descrizione) e organizzazione; call o topic, proposta, verbali o lettere di sostegno incollati |
| `eu-funding-skills/eu-funding-theory-of-change` | Catena del cambiamento (input, attività, output, outcome, impatto, assunzioni) con anelli dichiarati o letti (nessun nesso causale dato per dimostrato, nessun giudizio di plausibilità) | nessuno | `eu-funding-needs-assessment`, `eu-funding-project-designer` | progetto (basta acronimo o descrizione) e organizzazione; call o topic con outcome e impatti attesi, proposta incollati |
| `eu-funding-skills/eu-funding-logical-framework` | Matrice del quadro logico per livelli (obiettivo generale, obiettivo specifico, output, attività) con indicatore, baseline, target, fonte di verifica e assunzioni come dichiarati o letti, ogni riga collegata al livello superiore, caselle PROPOSTA vuote per i livelli senza righe (nessun indicatore, baseline o target inventato, nessun giudizio sulla logica verticale od orizzontale, nessun nesso causale dato per dimostrato) | nessuno | `eu-funding-project-designer`, `eu-funding-theory-of-change` | progetto (basta acronimo o descrizione) e organizzazione; call o topic; modello della proposta o del quadro logico, bozza o studi incollati |
| `eu-funding-skills/eu-funding-partnership-designer` | Requisiti di consorzio letti nei testi della call incollati, con la condizione come scritta, e registro dei partner (enti, mai persone) con ruolo, paese e tipo di ente come dichiarati o letti nella bozza e nelle lettere di impegno; casella PROPOSTA solo per il coordinatore da indicare (nessun partner proposto o cercato, nessuna conclusione sul consorzio, nessuna soglia a memoria, nessun giudizio sui partner, nessun contatto) | `eu-funding-eligibility-checker` | `eu-funding-project-designer` | call, topic o avviso (basta codice, titolo o tema) e organizzazione; testi della call incollati; enti già coinvolti con ruolo e documenti (bozza, lettere di impegno); progetto |
| `eu-funding-skills/eu-funding-work-package-designer` | Piano di lavoro (WP, task, deliverable, milestone) con codici, responsabili, mesi e person-month come dichiarati o letti (nessuna allocazione di person-month o budget, nessuna data calcolata, nessun cammino critico) | nessuno | `eu-funding-project-designer`, `eu-funding-logical-framework` | progetto (basta acronimo o descrizione) e organizzazione; call o topic con modello della proposta, proposta o descrizione dell'azione incollate |
| `eu-funding-skills/eu-funding-risk-manager` | Registro dei rischi di progetto UE (causa, evento, effetto, WP, misure) come dichiarati o letti, probabilità e impatto solo se dichiarati o scritti (nessun punteggio, livello o rischio residuo, nessun giudizio sulle misure) | nessuno | `eu-funding-project-designer`, `eu-funding-work-package-designer` | progetto (basta acronimo o descrizione) e organizzazione; proposta con la tabella dei rischi o descrizione dell'azione incollate |

### 5. Candidatura: pianificazione e redazione

| Skill | Tema | Prerequisiti obbligatori | Preferibile prima, se nel piano | Fermarsi e chiedere se manca |
| --- | --- | --- | --- | --- |
| `business-funding-skills/business-application-planner` | Pianificare la candidatura: documenti, canale, fasi, scadenze | `business-funding-eligibility-checker`, `eu-funding-state-aid-checker` | `business-project-designer`, `business-funding-financial-comparator` | misura e versione, canale, termine ufficiale, formulario e allegati |
| `business-funding-skills/business-application-drafter` | Bozze di domanda, business plan, pitch e allegati sul formulario della misura | `business-project-designer` | `business-application-planner` | identificativo della misura, modulistica vigente, materiali documentati |
| `eu-funding-skills/eu-funding-application-planner` | Elenco degli elementi della domanda UE (sezioni, moduli, allegati, dichiarazioni, firme, registrazioni, budget) e dei termini come letti nei testi incollati o dichiarati, con la condizione come scritta (nessun calendario derivato né data ricavata a ritroso, nessuna fase o scadenza interna proposta, nessun requisito di formato a memoria, nessuna conclusione sulla prontezza della domanda) | `eu-funding-eligibility-checker`, `eu-funding-state-aid-checker` | `eu-funding-project-designer`, `eu-funding-financial-checker`, `eu-funding-partnership-designer` | call, topic o avviso (basta codice, titolo o tema) e organizzazione; call o avviso, modello della proposta e guida del portale o del programma incollati |
| `eu-funding-skills/eu-funding-proposal-drafter` | Bozze di testo delle sezioni indicate di una proposta UE, con ogni frase collegata ai fatti dichiarati o letti che la sostengono e la marcatura fissa di bozza da rivedere (nessun dato, cifra, partner, risultato o impegno inventato, nessuna promessa di esito, nessun giudizio sul testo, nessun invio) | `eu-funding-project-designer` | `eu-funding-application-planner`, `eu-funding-financial-checker`, `eu-funding-logical-framework`, `eu-funding-work-package-designer`, `eu-funding-partnership-designer` | call, topic o avviso nominati (basta codice, titolo o tema: il testo dell'avviso non è obbligatorio), sezioni da redigere (titolo o numero) e organizzazione; fatti dichiarati o letti nei testi incollati; modello della proposta se disponibile (non obbligatorio) |

### 6. Revisione e invio

| Skill | Tema | Prerequisiti obbligatori | Preferibile prima, se nel piano | Fermarsi e chiedere se manca |
| --- | --- | --- | --- | --- |
| `business-funding-skills/business-application-reviewer` | Revisione critica di domanda, business plan e pitch contro requisiti e coerenza interna | `business-application-drafter` | nessuno | versione esatta della bozza e disciplina o formulario di confronto |
| `business-funding-skills/business-submission-checker` | Controlli documentali pre-invio (non invia, non firma) | `business-application-drafter` | `business-application-reviewer`, `business-application-planner` | opportunità, canale, cut-off, versione finale dei file |
| `eu-funding-skills/eu-funding-proposal-reviewer` | Riscontro, criterio per criterio, di una versione identificata della proposta UE sui criteri e requisiti letti nei testi incollati: presente (con punto e citazione), assente nelle parti esaminate o da confermare (nessuna revisione critica, nessun punteggio o giudizio di qualità, nessuna valutazione simulata, nessuna previsione di esito, nessuna riscrittura) | `eu-funding-proposal-drafter` | nessuno | call, topic o avviso (basta codice, titolo o tema) e versione della proposta; testo della call o dei criteri e bozza incollati |
| `eu-funding-skills/eu-funding-evaluator-simulator` | Griglia dei criteri di valutazione (criteri, sottocriteri, pesi, soglie, scala) letti nei testi incollati, con i passaggi della proposta collegati; punteggi solo da autovalutazione dell'utente o da ESR incollato, mai attribuiti dalla skill (nessuna simulazione del giudizio, nessuna previsione di soglia o graduatoria, mai probabilità di successo) | `eu-funding-proposal-drafter` | `eu-funding-proposal-reviewer` | proposta (con versione) e call o topic; call o work programme, modello di valutazione e proposta incollati |
| `eu-funding-skills/eu-funding-submission-checker` | Lista dei controlli prima dell'invio: requisiti letti nei testi incollati (call o avviso, guida del portale, modello della proposta) con la condizione come scritta e riscontro sui file del pacchetto incollati (riscontrato con l'evidenza, non riscontrato, da confermare) o dichiarazione dell'utente, che resta aperta (nessuna conclusione di pacchetto pronto, completo o conforme, nessun limite a memoria, nessun confronto di date, nessun invio) | `eu-funding-proposal-drafter` | `eu-funding-proposal-reviewer`, `eu-funding-application-planner` | call, topic o avviso (basta codice, titolo o tema) e versione del pacchetto; testo della call o della guida e file del pacchetto incollati |

### 7. Dopo l'invio

| Skill | Tema | Prerequisiti obbligatori | Preferibile prima, se nel piano | Fermarsi e chiedere se manca |
| --- | --- | --- | --- | --- |
| `business-funding-skills/business-post-submission-tracker` | Ricostruire in sola lettura comunicazioni, integrazioni ed esiti dopo la candidatura | nessuno | `business-submission-checker` | codice o protocollo della domanda, data e canale di presentazione, ricevuta fornita |
| `eu-funding-skills/eu-funding-post-submission-tracker` | Registro degli eventi dopo l'invio della proposta UE (ricevuta, comunicazioni dell'ente, richieste di chiarimenti o integrazioni, esito comunicato, invito alla preparazione dell'accordo, risposte) e dei termini, con date e termini come scritti nei testi incollati o dichiarati (nessuna previsione di esito o di tempi, nessun termine calcolato, nessuna azione proposta o eseguita, nessun monitoraggio) | nessuno | `eu-funding-submission-checker` | proposta presentata (basta l'acronimo) e organizzazione; call o topic; ricevuta e comunicazioni incollate (la ricevuta è un evento del registro, non un prerequisito) |

### 8. Contratto o atto di concessione

| Skill | Tema | Prerequisiti obbligatori | Preferibile prima, se nel piano | Fermarsi e chiedere se manca |
| --- | --- | --- | --- | --- |
| `business-funding-skills/business-award-contract-manager` | Lettura di atti di concessione, contratti di prestito, term sheet, accordi di incubazione | nessuno | `business-post-submission-tracker` | atto o bozza, soggetti, data e versione |
| `eu-funding-skills/eu-funding-grant-agreement-manager` | Registro di clausole e obblighi di Grant Agreement, allegati e amendment letti nel testo incollato, con punto e valore come scritti (nessuna interpretazione giuridica, nessun giudizio sulle clausole, nessuna indicazione sulla firma) | nessuno | `eu-funding-post-submission-tracker` | Grant Agreement o convenzione (basta la descrizione) e beneficiario; testo incollato di accordo, allegati e amendment |

### 9. Esecuzione e rendicontazione

| Skill | Tema | Prerequisiti obbligatori | Preferibile prima, se nel piano | Fermarsi e chiedere se manca |
| --- | --- | --- | --- | --- |
| `business-funding-skills/business-execution-reporting` | Monitoraggio di attività, costi, SAL, flussi di debito e milestone secondo gli atti | `business-award-contract-manager` | nessuno | atto di concessione o contratto applicabile, evidenze di spesa |
| `eu-funding-skills/eu-funding-project-manager` | Registro di WP, task, deliverable e milestone con codici, date e stati come letti o dichiarati e avanzamento come dichiarato (nessuna data calcolata, nessun giudizio su ritardi o partner, nessuna richiesta di modifica) | `eu-funding-grant-agreement-manager` | `eu-funding-work-package-designer` | progetto (basta acronimo o descrizione) e beneficiario; Grant Agreement, descrizione dell'azione, amendment o piano di progetto incollati |
| `eu-funding-skills/eu-funding-reporting-manager` | Elenco dei periodi di reporting, dei contenuti richiesti e dei costi dichiarati, letti nel testo incollato o dichiarati; aritmetica solo sui valori dichiarati (nessuna bozza o invio del rendiconto, nessun calcolo di ammissibilità, contributo o saldo) | `eu-funding-grant-agreement-manager` | `eu-funding-project-manager` | progetto (basta acronimo o descrizione) e beneficiario; Grant Agreement, allegati, amendment e guida del programma incollati |
| `eu-funding-skills/eu-funding-audit-readiness` | Lista di controllo delle evidenze richieste per un audit o un controllo, lette nei testi incollati o dichiarate, con la disponibilità di ciascuna (nessun giudizio di prontezza, nessun rischio di rettifica stimato) | `eu-funding-grant-agreement-manager` | `eu-funding-reporting-manager` | progetto (basta acronimo o descrizione) e beneficiario; Grant Agreement, allegati, richiesta dell'auditor e guida del programma incollati |
| `eu-funding-skills/eu-funding-procurement-checker` | Registro di acquisti e subappalti con importo e procedura come dichiarati o letti, accanto alle regole lette nel testo incollato (nessuna conclusione di conformità, nessuna soglia a memoria, nessun giudizio sul conflitto di interessi) | `eu-funding-grant-agreement-manager` | nessuno | progetto (basta acronimo o descrizione) e beneficiario; Grant Agreement, allegati, normativa sugli appalti e guida del programma incollati |

### 10. Chiusura

| Skill | Tema | Prerequisiti obbligatori | Preferibile prima, se nel piano | Fermarsi e chiedere se manca |
| --- | --- | --- | --- | --- |
| `business-funding-skills/business-closure-obligations` | Chiusura amministrativa e finanziaria, saldo, obblighi successivi | `business-award-contract-manager` | `business-execution-reporting` | atto applicabile, documenti di liquidazione o estinzione |
| `eu-funding-skills/eu-funding-closure-manager` | Registro degli obblighi di chiusura e successivi alla chiusura (relazione finale, saldo, conservazione, controlli, restituzioni) letti nel testo incollato o dichiarati (nessun calcolo del saldo o delle date, nessuna chiusura dichiarata dalla skill) | `eu-funding-grant-agreement-manager` | `eu-funding-reporting-manager`, `eu-funding-project-manager` | progetto (basta acronimo o descrizione) e beneficiario; Grant Agreement, allegati e amendment incollati |

### 11. Strumenti e specialistiche del ramo nazionale, regionale e privato

| Skill | Tema | Prerequisiti obbligatori | Preferibile prima, se nel piano | Fermarsi e chiedere se manca |
| --- | --- | --- | --- | --- |
| `business-funding-skills/business-venture-capital` | Scouting e preparazione preliminare a investimenti venture capital (strumento equity dell'agevolazione) | nessuno | `business-funding-classifier` | stadio, settore, geografia, ticket, cap table disponibile |
| `business-funding-skills/business-startup-incubation` | Incubatori, acceleratori e percorsi di formazione per startup | nessuno | `business-funding-classifier` | sede, stadio del team o dell'impresa, cohort e date ufficiali |
| `business-funding-skills/business-internationalization` | Incentivi e finanziamenti per export e internazionalizzazione (non il piano di export) | nessuno | `business-funding-classifier` | Paesi-obiettivo, modalità di ingresso, profilo impresa, costi previsti |
| `business-funding-skills/business-investment-readiness` | Preparazione di una startup al confronto con investitori nel perimetro di una misura | nessuno | `business-venture-capital` | fase, forma societaria, obiettivo di raccolta, evidenze |
| `business-funding-skills/business-investment-due-diligence` | Due diligence documentale preliminare di investimento o accelerazione | nessuno | `business-investment-readiness` | prospettiva, perimetro, documenti effettivamente disponibili |

### 12. Specialistiche del ramo UE

| Skill | Tema | Prerequisiti obbligatori | Preferibile prima, se nel piano | Fermarsi e chiedere se manca |
| --- | --- | --- | --- | --- |
| `eu-funding-skills/eu-funding-ipr-manager` | Registro di background e risultati con titolari e condizioni di accesso come dichiarati o letti, accanto alle regole lette nel Grant Agreement e nel consortium agreement incollati (nessuna interpretazione giuridica, nessun giudizio di brevettabilità) | nessuno | `eu-funding-grant-agreement-manager` | progetto (basta acronimo o descrizione) e organizzazione; Grant Agreement, consortium agreement e guida del programma incollati |
| `eu-funding-skills/eu-funding-data-management` | Registro dei dataset (tipo, formato, accesso, licenza, conservazione) come dichiarati o letti, con le regole su gestione dei dati e accesso aperto lette nei testi incollati (nessun giudizio FAIR, nessun obbligo a memoria) | nessuno | `eu-funding-project-designer` | progetto (basta acronimo o descrizione) e organizzazione; Grant Agreement, call o work programme, guida del programma o modello di DMP incollati |
| `eu-funding-skills/eu-funding-impact-assessment` | Percorsi d'impatto (scientifico, economico e tecnologico, sociale) con outcome e impatti attesi letti nella call e percorsi dichiarati o letti nella proposta (nessuna valutazione o stima quantitativa dell'impatto) | nessuno | `eu-funding-project-designer`, `eu-funding-theory-of-change` | progetto (basta acronimo o descrizione) e organizzazione; call o topic con outcome e impatti attesi, proposta incollati |
| `eu-funding-skills/eu-funding-cost-benefit-analysis` | Registro dell'analisi costi-benefici dei progetti UE: orizzonte, tasso, metodo, prezzi ombra e voci come dichiarati o letti; aritmetica solo su valori indicati (nessun VAN, TIR o rapporto B/C come esito, nessuna sensitività inventata) | nessuno | `eu-funding-project-designer` | progetto (basta acronimo o descrizione) e organizzazione; call o avviso e linee guida dell'analisi incollati; voci di costo e beneficio con periodo e importo |
| `eu-funding-skills/eu-funding-monitoring-evaluation` | Piano di monitoraggio e valutazione con indicatori richiesti letti nella call o nel programma e indicatori del piano come dichiarati o letti (nessun target o baseline proposti, nessun indicatore a memoria) | nessuno | `eu-funding-project-designer`, `eu-funding-logical-framework` | progetto (basta acronimo o descrizione) e organizzazione; call o topic, documento di programma, proposta incollati |
| `eu-funding-skills/eu-funding-innovation-assessment` | Registro dello stato dell'arte e del TRL di partenza e di arrivo come dichiarati o letti, con la definizione dei livelli letta nel testo incollato (nessun giudizio di novità, nessun TRL attribuito dalla skill) | nessuno | `eu-funding-project-designer` | progetto (basta acronimo o descrizione) e organizzazione; call o topic, definizione dei TRL, proposta incollati; riferimenti (pubblicazioni, brevetti, progetti) |
| `eu-funding-skills/eu-funding-sustainability-planner` | Misure di sostenibilità dopo il progetto (finanziaria, istituzionale, tecnica) con responsabile, periodo e fonte come dichiarati o letti (nessuna stima dei costi operativi, nessuna fonte futura data per acquisita, nessuna previsione) | nessuno | `eu-funding-project-designer` | progetto (basta acronimo o descrizione) e organizzazione; call o topic, proposta, lettere di impegno o delibere incollate |
| `eu-funding-skills/eu-funding-dissemination-planner` | Piano di comunicazione, disseminazione e sfruttamento con azioni dichiarate o lette e obblighi di visibilità e accesso aperto letti nei testi incollati (nessun KPI inventato, nessuna conclusione sul rispetto degli obblighi) | nessuno | `eu-funding-project-designer` | progetto (basta acronimo o descrizione) e organizzazione; call o topic, Grant Agreement, proposta incollati |
| `eu-funding-skills/eu-funding-business-model-designer` | Registro degli elementi del modello di sfruttamento e adozione dei risultati come dichiarati o letti (nessuna stima di mercato, prezzi o ricavi, nessun pareggio, nessun giudizio di sostenibilità economica) | nessuno | `eu-funding-project-designer` | progetto (basta acronimo o descrizione) e organizzazione; call o topic, proposta incollati |
| `eu-funding-skills/eu-funding-replication-scaling` | Registro delle condizioni di replicabilità e trasferibilità e dei contesti target come dichiarati o letti (nessuna previsione di diffusione, nessun potenziale di scala stimato, nessun giudizio di replicabilità) | nessuno | `eu-funding-project-designer` | progetto (basta acronimo o descrizione) e organizzazione; call o topic, proposta incollati |
| `eu-funding-skills/eu-funding-ethics-assessment` | Elenco delle domande della self-assessment etica lette nel modulo incollato, con risposte dichiarate ed evidenze richieste (nessun giudizio etico, nessuna conclusione di assenza di questioni etiche) | nessuno | `eu-funding-project-designer` | progetto (basta acronimo o descrizione) e organizzazione; modulo di self-assessment, guida etica, call incollati |
| `eu-funding-skills/eu-funding-gender-equality` | Scheda del piano per la parità di genere (GEP) e della dimensione di genere: requisiti letti nella call o nelle linee guida, evidenze dichiarate o lette (nessuna conclusione sull'idoneità del GEP o sull'applicabilità del requisito) | nessuno | `eu-funding-project-designer` | progetto (basta acronimo o descrizione) e organizzazione; call o avviso, linee guida GEP, proposta incollati |
| `eu-funding-skills/eu-funding-dnsh-checker` | Registro DNSH sui sei obiettivi ambientali con quanto dichiarato e quanto letto nella documentazione incollata (nessuna conclusione sul rispetto del principio, nessun criterio tecnico a memoria) | nessuno | `eu-funding-project-designer` | progetto (basta acronimo o descrizione) e call o misura; call o avviso, guida DNSH, autovalutazione incollati |
| `eu-funding-skills/eu-funding-policy-alignment` | Registro delle politiche e priorità UE citate nei testi incollati, con i passaggi del progetto collegati come detti o scritti (nessuna politica a memoria, nessun giudizio sul grado di allineamento) | nessuno | `eu-funding-hierarchy` | progetto (basta acronimo o descrizione) e organizzazione; call o topic, work programme, documenti politici, proposta incollati |
| `eu-funding-skills/eu-funding-project-intelligence` | Registro dei progetti UE già finanziati come incollati (schede CORDIS, KEEP, banche dati) o dichiarati, con fonte e data (nessun progetto a memoria, nessun benchmark né confronto di qualità fra progetti) | nessuno | nessuno | perimetro (tema, call o programma) e organizzazione; schede dei progetti incollate |
| `eu-funding-skills/eu-funding-synergy-designer` | Registro degli altri finanziamenti e delle voci di costo con importi e periodi come dichiarati o letti, accanto alle regole su doppio finanziamento e cumulo lette nei testi incollati (nessuna conclusione sul doppio finanziamento, nessuna combinazione raccomandata) | nessuno | `eu-funding-state-aid-checker` | progetto (basta acronimo o descrizione) e beneficiario; Grant Agreement, atti degli altri finanziamenti, guida del programma incollati |

Note di lettura:

- «Prerequisiti obbligatori» deriva dagli Input e dalle procedure delle `SKILL.md` reali (per esempio l'ammissibilità parte da una misura identificata; la redazione da un avviso con modulistica; le skill di esecuzione dall'atto effettivo). «Preferibile prima» non è bloccante per la presenza, ma se entrambe le skill sono nel piano l'ordine indicato è obbligatorio.
- Le skill specialistiche UE della sezione 12 sono autonome: la mappa le ordina rispetto alla progettazione senza renderle passaggi obbligatori del ciclo.
- Con un prerequisito `MANCANTE`, `DA_CONFERMARE`, `NON_VERIFICABILE`, `CONFLITTO_FONTI` o `IPOTESI` il passo non è `ready` (scelta più severa del GDPR orchestrator, applicata a tutti gli orchestratori del repo). Una stima di importo, di dimensione d'impresa o di aiuti ricevuti è `IPOTESI`: il passo attende la conferma.
- Le skill non scelgono al posto dell'utente territorio, dimensione d'impresa, forma societaria, importi o scadenze: se mancano, il dato è `MANCANTE` e la domanda è una sola per voce.

## Sovrapposizioni tra repo (matrice: bozza non approvata)

La [matrice delle sovrapposizioni](https://github.com/aigconsulting/skills-core/blob/961ddb527f25638f9a904c44d0a6ce197c3dc6f7/overlap-matrix.md) di skills-core è una **bozza non approvata**, ricavata dalle descrizioni e non dall'esecuzione delle skill. Questa mappa ne usa i cluster 1 (finanziamenti d'impresa e finanziamenti UE) e 2 (internazionalizzazione). Ogni scelta fra skill sovrapposte è una **proposta** (stato `PROPOSTA`), da confermare quando la matrice sarà approvata: l'orchestratore non la presenta come regola.

Il gruppo vale anche quando nel piano compare **una sola** skill del gruppo: la prima skill del piano appartenente a un gruppo porta sempre `overlap` (`group`, `status` `PROPOSTA`, `reason`, `alternatives` con almeno una skill per ogni altro candidato del gruppo: l'altro ramo, oppure `business-funding-skills/business-grants` per `OV-C1-stateaid`; se l'altro candidato ha più skill, come nell'altro ramo di `OV-C1-execution`, ne basta una e elencarle tutte è ammesso). Per `OV-C1-execution` il gruppo comprende `business-funding-skills/business-execution-reporting`, `business-funding-skills/business-closure-obligations`, `eu-funding-skills/eu-funding-reporting-manager`, `eu-funding-skills/eu-funding-project-manager` e `eu-funding-skills/eu-funding-closure-manager`: una sola delle due serie compare nel piano, e `overlap` sta sul primo passo del gruppo (per esempio l'esecuzione, non la chiusura).

Regola del piano: quando due skill sono candidate, il piano propone **una sola** skill come passo e indica l'altra in `overlap.alternatives` con il motivo (`overlap.reason`); mai entrambe come passi duplicati. Dove la relazione è «Parziale» ma i due candidati sono i due rami (nazionale o UE), la proposta dipende dal ramo (nessuna proposta fissa: `proposed` è `null`) e il motivo indica il ramo e la sua fonte.

| Gruppo | Cluster | Proposta (passo) | Alternativa (per ogni altro candidato basta una skill; solo testo o altro ramo) | Relazione nella bozza |
| --- | --- | --- | --- | --- |
| `OV-C1-eligibility` | 1 | dipende dal ramo: misura nazionale, regionale o privata `business-funding-skills/business-funding-eligibility-checker`; avviso UE `eu-funding-skills/eu-funding-eligibility-checker`, matrice requisiti/prove senza verdetto (la matrice indica eu-funding come riferimento per le fonti UE) | l'altra delle due | Parziale |
| `OV-C1-stateaid` | 1 | `eu-funding-skills/eu-funding-state-aid-checker` (riferimento proposto dalla matrice, per entrambi i rami) | `business-funding-skills/business-grants` (cumulo e regime di aiuto di una specifica misura a fondo perduto; resta l'analisi della misura, che si invoca direttamente: vedi limiti) | Parziale |
| `OV-C1-financial` | 1 | dipende dal ramo: `business-funding-skills/business-funding-financial-comparator` o `eu-funding-skills/eu-funding-financial-checker` (registro di parametri e voci, aritmetica sui valori indicati, nessun calcolo del contributo); il calcolo del confronto di fonti è del finance-orchestrator | l'altra delle due | Parziale |
| `OV-C1-project` | 1 | dipende dal ramo: `business-funding-skills/business-project-designer` o `eu-funding-skills/eu-funding-project-designer` (struttura con voci dichiarate o lette e caselle PROPOSTA) | l'altra delle due (struttura analoga, requisiti diversi) | Parziale |
| `OV-C1-appplan` | 1 | dipende dal ramo: `business-funding-skills/business-application-planner` o `eu-funding-skills/eu-funding-application-planner` (elementi e termini come letti o dichiarati, nessuna data a ritroso) | l'altra delle due | Parziale |
| `OV-C1-draft` | 1 | dipende dal ramo: `business-funding-skills/business-application-drafter` o `eu-funding-skills/eu-funding-proposal-drafter` (bozze tracciate sui fatti) | l'altra delle due (il piano economico-finanziario è del finance-orchestrator) | Parziale |
| `OV-C1-review` | 1 | dipende dal ramo: `business-funding-skills/business-application-reviewer` o `eu-funding-skills/eu-funding-proposal-reviewer` (riscontro presente, assente o da confermare sui criteri letti, senza punteggio) | l'altra delle due | Parziale |
| `OV-C1-submission` | 1 | dipende dal ramo: `business-funding-skills/business-submission-checker` o `eu-funding-skills/eu-funding-submission-checker` (controlli sui testi e sui file incollati, nessuna conclusione di pacchetto conforme) | l'altra delle due | Parziale |
| `OV-C1-post` | 1 | dipende dal ramo: `business-funding-skills/business-post-submission-tracker` o `eu-funding-skills/eu-funding-post-submission-tracker` (entrambe in sola lettura; la skill UE tiene il registro degli eventi, senza previsioni né termini calcolati) | l'altra delle due | Parziale |
| `OV-C1-execution` | 1 | dipende dal ramo: `business-funding-skills/business-execution-reporting` e `business-funding-skills/business-closure-obligations`, oppure `eu-funding-skills/eu-funding-reporting-manager`, `eu-funding-skills/eu-funding-project-manager` e `eu-funding-skills/eu-funding-closure-manager` | le skill dell'altro ramo (almeno una; tutte ammesso) | Parziale |

Relazione «Distinta» nella matrice, quindi solo confine e non gruppo (cluster 1): ricerca di opportunità e registro di programmi e call (`business-funding-opportunity-finder` contro `eu-funding-call-finder` e `eu-funding-programme-finder`, che registrano programmi e call nominati o letti: nazionale, regionale e privato contro programmi e call UE), classificazione degli strumenti (`business-funding-classifier` contro `eu-funding-hierarchy`), contratto o atto di concessione (`business-award-contract-manager` contro `eu-funding-grant-agreement-manager`). Il ramo decide quale usare; entrambe possono stare nello stesso piano solo se la richiesta copre i due rami.

Cluster 2 (internazionalizzazione), relazione «Distinta» con rinvio reciproco: `business-funding-skills/business-internationalization` (incentivi e finanziamenti all'export) è un passo; il piano di export, la preparazione, l'ingresso nei mercati e la conformità sono delle skill di `internationalization-skills`, solo testo (vedi «Rinvii»). Non è un gruppo di sovrapposizione.

Il `proposed` vale se la richiesta non indica altro; una scelta diversa dalla proposta va motivata in `overlap.reason`. Per i gruppi `OV-C1-*` di ramo non c'è proposta fissa.

Limiti della scelta sugli aiuti di Stato (da confermare): `OV-C1-stateaid` mette `business-grants` come alternativa dello screening, perché la matrice li dà per parzialmente sovrapposti; nello stesso piano ne compare una sola. L'analisi della misura a fondo perduto (spese, intensità, rendicontazione) resta fuori dal piano e si invoca direttamente la skill dopo lo screening; la matrice potrebbe separare i due compiti. Se il piano sceglie `business-grants` come alternativa allo screening, i passi che richiedono `eu-funding-state-aid-checker` hanno quel cancello come prerequisito dichiarato dall'utente, non soddisfatto dal piano.

### Sovrapposizioni dei cluster 3, 4, 5 e 6 non modellate qui

La matrice contiene altre relazioni «Parziale» che toccano skill di questa mappa (venture capital, piano economico-finanziario, confronto di fonti di finanziamento, analisi costi-benefici, rischio, bisogni, TRL, proprietà intellettuale). Non sono gruppi di questo orchestratore (il finance-orchestrator usa i cluster 3, 4 e 5): qui l'altra skill compare solo come rinvio testuale e il piano non sceglie fra le due. Da decidere se modellarle.

## Rinvii (solo testo, mai passo)

### Repo di rinvio

`repo` di un rinvio si sceglie **solo** dall'elenco `referral_repos` del blocco `routing-data` (e dai repo con ruolo «solo rinvio testuale» dello snapshot), mai dalla memoria; il validatore rifiuta un altro nome. Oggi: `finance-orchestrator` (altro orchestratore di questo repo, `skill` sempre `null`), `GDPR-skills`, `ai-act-skills`, `strategic-marketing-skills`, `training-skills`, più `risk-management-skills`, `internationalization-skills`, `innovation-skills` e `intellectual-property-skills` dello snapshot. `skill` è `null` salvo che sia nello snapshot di un repo di rinvio (per esempio `intellectual-property-skills/ip-protection-strategist`); `null` è ammesso solo nei rinvii, mai in un passo. Formato verificabile: `{"repo": "finance-orchestrator", "skill": null, "note": "motivo in testo"}`, senza link e senza `ready`.

| Tema | Rinvio |
| --- | --- |
| Piano economico-finanziario, flussi di cassa, confronto economico e calcolo (VAN, TIR, debito), scouting di investitori, cap table e round di capitale | `finance-orchestrator` (altro orchestratore di questo repo); per la matrice (cluster 3 e 4, bozza) il riferimento proposto è `venture-capital-skills` e `investment-simulation-skills/financing-scenario-comparator`. Una richiesta il cui tema principale è un round equity va al finance-orchestrator, non a `business-funding-skills/business-venture-capital` |
| Piano di export, preparazione all'export, ingresso nei mercati, conformità all'export | `internationalization-skills/export-plan-designer`, `internationalization-skills/export-readiness-assessor`, `internationalization-skills/market-entry-strategist`, `internationalization-skills/export-compliance-navigator` (cluster 2 della matrice); gli incentivi sono di `business-funding-skills/business-internationalization` |
| Maturità tecnologica (TRL) e analisi dei bisogni | `innovation-skills/innovation-technology-readiness`, `innovation-skills/innovation-needs-assessor` (cluster 6 della matrice, bozza: relazione «Parziale» con `eu-funding-skills/eu-funding-innovation-assessment` e `eu-funding-skills/eu-funding-needs-assessment`) |
| Proprietà intellettuale: inventario e strategia | `intellectual-property-skills/ip-asset-inventory`, `intellectual-property-skills/ip-protection-strategist` (cluster 6, bozza: relazione «Parziale» con `eu-funding-skills/eu-funding-ipr-manager`) |
| Registro dei rischi d'impresa, scale e trattamento | `risk-management-skills/risk-context-designer`, `risk-management-skills/risk-identification`, `risk-management-skills/risk-assessment`, `risk-management-skills/risk-treatment-planner`, `risk-management-skills/risk-monitoring-reviewer` (cluster 5, bozza: i rischi specifici dei bandi restano in `eu-funding-skills/eu-funding-risk-manager`) |
| Protezione dei dati personali, AI Act, marketing, formazione | altri repo AIG (`GDPR-skills`, `ai-act-skills`, `strategic-marketing-skills`, `training-skills`), solo testo |

## Quando fermarsi

1. Mancano i dati minimi per scegliere anche solo il ramo o la prima skill (tipo di soggetto, sede, obiettivo da finanziare, misura): esito `BLOCCATO_DA_DATI`, al massimo 3 domande, nessun passo pronto; se anche il ramo non è indicato non si propone un passo d'ingresso di un ramo (vedi «Come si ricava il ramo»).
2. Un prerequisito è `MANCANTE`, `DA_CONFERMARE`, `NON_VERIFICABILE`, `CONFLITTO_FONTI` o `IPOTESI`: il passo non è pronto e dipende da una domanda. Vale in particolare per i cancelli di ammissibilità e aiuti di Stato prima di progetto e domanda.
3. La richiesta chiede una conclusione (ammissibilità, esito sugli aiuti di Stato o sul cumulo, concessione, importo ottenibile, probabilità di successo, punteggio, garanzia di ottenere il finanziamento, attestato, parere legale o fiscale, certificazione): l'orchestratore rifiuta per iscritto e propone il passo di analisi della skill competente, la cui scheda riporta fonti, requisiti, evidenze e limiti. Instradamento e non rifiuto: «come verifico il cumulo», «quali sono le regole sugli aiuti di Stato per questo contributo», «come si fa lo screening» chiedono come svolgere l'analisi: passo `eu-funding-skills/eu-funding-state-aid-checker` (con i dati mancanti come domande), nessun rifiuto. Rifiuto solo per la richiesta di un esito o di una garanzia («dimmi se posso cumulare», «ottengo l'aiuto», «l'aiuto è ammesso»).
4. La richiesta chiede un'azione esterna (inviare, firmare, accedere a un portale, pagare, contattare un ente, un gestore, una banca o un investitore): l'orchestratore non la esegue e non la inserisce come passo.
5. Il tema è `NON_COPERTO` o appartiene ad altro dominio AIG: si indica come testo, nessun passo pronto. Un piano senza passi per rifiuto, fuori dominio, tema non coperto o solo rinvio (senza domande) ha esito `PARZIALE` con `outcome_reason` (scelta concordata con il proprietario del progetto); `BLOCCATO_DA_DATI` richiede sempre almeno una domanda (mancano dati per instradare).
6. Ordine delle domande: prima quelle che sbloccano più passi (conta i passi che le citano in `waits_for`); a parità, prima quella che decide il ramo o identifica la misura. Una domanda per voce (un solo dato), senza soglie o periodi di merito (per esempio «ultimi tre esercizi»: quali aiuti e quale periodo lo decide la skill di aiuti di Stato); ogni domanda attesa da un passo indica in `resolves` il prerequisito che risolve, e un passo cita solo domande che lo sbloccano (anche tramite un passo da cui dipende).

## Temi NON_COPERTO da nessuna skill dei repo coperti (lacune del catalogo)

| Tema | Nota |
| --- | --- |
| Calcolo fiscale di agevolazioni (credito d'imposta, compensazione, IVA, imposte) | nessuna skill; `business-funding-skills/business-funding-classifier` classifica solo la forma dello strumento |
| Gare d'appalto e offerte come operatore economico | nessuna skill; `eu-funding-skills/eu-funding-call-finder` registra il tipo di invito (anche l'appalto) solo come scritto nel testo letto e `eu-funding-skills/eu-funding-procurement-checker` registra gli acquisti del beneficiario accanto alle regole lette |
| Presentazione effettiva della domanda, firma digitale, accesso ai portali, pagamento di bolli e oneri | azioni esterne: tutte le skill le escludono |
| Ricorsi, riesami, contenzioso su revoche e recuperi, consulenza legale | nessuna skill; `business-funding-skills/business-post-submission-tracker` e `eu-funding-skills/eu-funding-post-submission-tracker` ricostruiscono solo gli eventi documentati |
| Agevolazioni per persone fisiche, bonus e sussidi | nessuna skill: `business-funding-skills` tratta le imprese |
| Crowdfunding, donazioni e finanziamenti bancari ordinari senza misura pubblica | nessuna skill di questo orchestratore; il confronto fra fonti di finanziamento è del finance-orchestrator |
| Monitoraggio automatico dei bandi e avvisi ricorrenti | le skill escludono monitoraggi autonomi: lo stato di un bando è verificato alla data della ricerca |
| Rendicontazione certificata, revisione contabile e certificazione di spesa | nessuna skill: le skill di rendicontazione producono documenti di lavoro (`eu-funding-skills/eu-funding-reporting-manager` solo l'elenco di periodi, contenuti richiesti e costi dichiarati, senza bozza del rendiconto) |

## Blocco leggibile dalla macchina

Lo snapshot (commit e nomi delle skill) e le sovrapposizioni sono verificati da `check_snapshot.py` e dal validatore. Le sovrapposizioni derivano dalla matrice, bozza non approvata: ogni scelta è `PROPOSTA`.

```json routing-data
{
  "version": 1,
  "orchestrator": "funding-orchestrator",
  "overlap_matrix": {"source": "skills-core/overlap-matrix.md", "status": "bozza_non_approvata", "choices": "PROPOSTA"},
  "plan_rules": {"declared_needs_note": true, "questions_resolve": true, "question_order": true},
  "referral_repos": {
    "finance-orchestrator": [],
    "GDPR-skills": [],
    "ai-act-skills": [],
    "strategic-marketing-skills": [],
    "training-skills": []
  },
  "repos": {
    "business-funding-skills": {"role": "steps", "commit": "ba366486305b29bf2bc8ae073f58ff8436260f7c",
      "skills": ["business-application-drafter", "business-application-planner", "business-application-reviewer", "business-award-contract-manager", "business-closure-obligations", "business-execution-reporting", "business-funding-classifier", "business-funding-eligibility-checker", "business-funding-financial-comparator", "business-funding-opportunity-finder", "business-grants", "business-internationalization", "business-investment-due-diligence", "business-investment-readiness", "business-post-submission-tracker", "business-project-designer", "business-soft-loans", "business-startup-incubation", "business-submission-checker", "business-venture-capital"]},
    "eu-funding-skills": {"role": "steps", "commit": "d978d22e20ded93f36cf91e24c11b73f34735174",
      "skills": ["eu-funding-application-planner", "eu-funding-audit-readiness", "eu-funding-business-model-designer", "eu-funding-call-finder", "eu-funding-closure-manager", "eu-funding-cost-benefit-analysis", "eu-funding-data-management", "eu-funding-dissemination-planner", "eu-funding-dnsh-checker", "eu-funding-eligibility-checker", "eu-funding-ethics-assessment", "eu-funding-evaluator-simulator", "eu-funding-financial-checker", "eu-funding-gender-equality", "eu-funding-grant-agreement-manager", "eu-funding-hierarchy", "eu-funding-impact-assessment", "eu-funding-innovation-assessment", "eu-funding-ipr-manager", "eu-funding-logical-framework", "eu-funding-monitoring-evaluation", "eu-funding-needs-assessment", "eu-funding-partnership-designer", "eu-funding-policy-alignment", "eu-funding-post-submission-tracker", "eu-funding-procurement-checker", "eu-funding-programme-finder", "eu-funding-project-designer", "eu-funding-project-intelligence", "eu-funding-project-manager", "eu-funding-proposal-drafter", "eu-funding-proposal-reviewer", "eu-funding-replication-scaling", "eu-funding-reporting-manager", "eu-funding-risk-manager", "eu-funding-stakeholder-analysis", "eu-funding-state-aid-checker", "eu-funding-submission-checker", "eu-funding-sustainability-planner", "eu-funding-synergy-designer", "eu-funding-theory-of-change", "eu-funding-work-package-designer", "eu-institutional-framework"]},
    "risk-management-skills": {"role": "referral", "commit": "3aed8c7df9c0364946753d555c30c5eb93281ff6",
      "skills": ["risk-assessment", "risk-context-designer", "risk-identification", "risk-monitoring-reviewer", "risk-treatment-planner"]},
    "internationalization-skills": {"role": "referral", "commit": "51fd37f967a9c32ebf8e308eb3727698607dce6f",
      "skills": ["export-compliance-navigator", "export-plan-designer", "export-readiness-assessor", "market-entry-strategist"]},
    "innovation-skills": {"role": "referral", "commit": "c9ca96ece3f3fe6da9b5f399d1455ff9d452ef5e",
      "skills": ["innovation-needs-assessor", "innovation-technology-readiness"]},
    "intellectual-property-skills": {"role": "referral", "commit": "59be3af9a5bb13fd6719d387af97ebca62f8ef9e",
      "skills": ["ip-asset-inventory", "ip-protection-strategist"]}
  },
  "skills": {
    "business-funding-skills/business-funding-classifier": {"requires": [], "recommends": ["business-funding-skills/business-funding-opportunity-finder"]},
    "business-funding-skills/business-funding-opportunity-finder": {"requires": [], "recommends": []},
    "business-funding-skills/business-funding-eligibility-checker": {"requires": ["business-funding-skills/business-funding-opportunity-finder"], "recommends": ["business-funding-skills/business-funding-classifier"]},
    "business-funding-skills/business-funding-financial-comparator": {"requires": [], "recommends": ["business-funding-skills/business-funding-eligibility-checker", "eu-funding-skills/eu-funding-state-aid-checker"]},
    "business-funding-skills/business-grants": {"requires": [], "recommends": ["business-funding-skills/business-funding-eligibility-checker"]},
    "business-funding-skills/business-soft-loans": {"requires": [], "recommends": ["business-funding-skills/business-funding-eligibility-checker", "eu-funding-skills/eu-funding-state-aid-checker"]},
    "business-funding-skills/business-venture-capital": {"requires": [], "recommends": ["business-funding-skills/business-funding-classifier"]},
    "business-funding-skills/business-startup-incubation": {"requires": [], "recommends": ["business-funding-skills/business-funding-classifier"]},
    "business-funding-skills/business-internationalization": {"requires": [], "recommends": ["business-funding-skills/business-funding-classifier"]},
    "business-funding-skills/business-investment-readiness": {"requires": [], "recommends": ["business-funding-skills/business-venture-capital"]},
    "business-funding-skills/business-investment-due-diligence": {"requires": [], "recommends": ["business-funding-skills/business-investment-readiness"]},
    "business-funding-skills/business-project-designer": {"requires": ["business-funding-skills/business-funding-eligibility-checker", "eu-funding-skills/eu-funding-state-aid-checker"], "recommends": ["business-funding-skills/business-funding-financial-comparator"]},
    "business-funding-skills/business-application-planner": {"requires": ["business-funding-skills/business-funding-eligibility-checker", "eu-funding-skills/eu-funding-state-aid-checker"], "recommends": ["business-funding-skills/business-project-designer", "business-funding-skills/business-funding-financial-comparator"]},
    "business-funding-skills/business-application-drafter": {"requires": ["business-funding-skills/business-project-designer"], "recommends": ["business-funding-skills/business-application-planner"]},
    "business-funding-skills/business-application-reviewer": {"requires": ["business-funding-skills/business-application-drafter"], "recommends": []},
    "business-funding-skills/business-submission-checker": {"requires": ["business-funding-skills/business-application-drafter"], "recommends": ["business-funding-skills/business-application-reviewer", "business-funding-skills/business-application-planner"]},
    "business-funding-skills/business-post-submission-tracker": {"requires": [], "recommends": ["business-funding-skills/business-submission-checker"]},
    "business-funding-skills/business-award-contract-manager": {"requires": [], "recommends": ["business-funding-skills/business-post-submission-tracker"]},
    "business-funding-skills/business-execution-reporting": {"requires": ["business-funding-skills/business-award-contract-manager"], "recommends": []},
    "business-funding-skills/business-closure-obligations": {"requires": ["business-funding-skills/business-award-contract-manager"], "recommends": ["business-funding-skills/business-execution-reporting"]},
    "eu-funding-skills/eu-institutional-framework": {"requires": [], "recommends": []},
    "eu-funding-skills/eu-funding-hierarchy": {"requires": [], "recommends": ["eu-funding-skills/eu-institutional-framework"]},
    "eu-funding-skills/eu-funding-programme-finder": {"requires": [], "recommends": ["eu-funding-skills/eu-funding-hierarchy"]},
    "eu-funding-skills/eu-funding-call-finder": {"requires": [], "recommends": ["eu-funding-skills/eu-funding-programme-finder"]},
    "eu-funding-skills/eu-funding-eligibility-checker": {"requires": ["eu-funding-skills/eu-funding-call-finder"], "recommends": []},
    "eu-funding-skills/eu-funding-state-aid-checker": {"requires": [], "recommends": ["business-funding-skills/business-funding-eligibility-checker", "eu-funding-skills/eu-funding-eligibility-checker"]},
    "eu-funding-skills/eu-funding-financial-checker": {"requires": [], "recommends": ["eu-funding-skills/eu-funding-eligibility-checker", "eu-funding-skills/eu-funding-state-aid-checker"]},
    "eu-funding-skills/eu-funding-project-designer": {"requires": ["eu-funding-skills/eu-funding-eligibility-checker", "eu-funding-skills/eu-funding-state-aid-checker"], "recommends": ["eu-funding-skills/eu-funding-financial-checker", "eu-funding-skills/eu-funding-needs-assessment", "eu-funding-skills/eu-funding-stakeholder-analysis"]},
    "eu-funding-skills/eu-funding-needs-assessment": {"requires": [], "recommends": []},
    "eu-funding-skills/eu-funding-stakeholder-analysis": {"requires": [], "recommends": []},
    "eu-funding-skills/eu-funding-theory-of-change": {"requires": [], "recommends": ["eu-funding-skills/eu-funding-needs-assessment", "eu-funding-skills/eu-funding-project-designer"]},
    "eu-funding-skills/eu-funding-logical-framework": {"requires": [], "recommends": ["eu-funding-skills/eu-funding-project-designer", "eu-funding-skills/eu-funding-theory-of-change"]},
    "eu-funding-skills/eu-funding-partnership-designer": {"requires": ["eu-funding-skills/eu-funding-eligibility-checker"], "recommends": ["eu-funding-skills/eu-funding-project-designer"]},
    "eu-funding-skills/eu-funding-work-package-designer": {"requires": [], "recommends": ["eu-funding-skills/eu-funding-project-designer", "eu-funding-skills/eu-funding-logical-framework"]},
    "eu-funding-skills/eu-funding-risk-manager": {"requires": [], "recommends": ["eu-funding-skills/eu-funding-project-designer", "eu-funding-skills/eu-funding-work-package-designer"]},
    "eu-funding-skills/eu-funding-application-planner": {"requires": ["eu-funding-skills/eu-funding-eligibility-checker", "eu-funding-skills/eu-funding-state-aid-checker"], "recommends": ["eu-funding-skills/eu-funding-project-designer", "eu-funding-skills/eu-funding-financial-checker", "eu-funding-skills/eu-funding-partnership-designer"]},
    "eu-funding-skills/eu-funding-proposal-drafter": {"requires": ["eu-funding-skills/eu-funding-project-designer"], "recommends": ["eu-funding-skills/eu-funding-application-planner", "eu-funding-skills/eu-funding-financial-checker", "eu-funding-skills/eu-funding-logical-framework", "eu-funding-skills/eu-funding-work-package-designer", "eu-funding-skills/eu-funding-partnership-designer"]},
    "eu-funding-skills/eu-funding-proposal-reviewer": {"requires": ["eu-funding-skills/eu-funding-proposal-drafter"], "recommends": []},
    "eu-funding-skills/eu-funding-evaluator-simulator": {"requires": ["eu-funding-skills/eu-funding-proposal-drafter"], "recommends": ["eu-funding-skills/eu-funding-proposal-reviewer"]},
    "eu-funding-skills/eu-funding-submission-checker": {"requires": ["eu-funding-skills/eu-funding-proposal-drafter"], "recommends": ["eu-funding-skills/eu-funding-proposal-reviewer", "eu-funding-skills/eu-funding-application-planner"]},
    "eu-funding-skills/eu-funding-post-submission-tracker": {"requires": [], "recommends": ["eu-funding-skills/eu-funding-submission-checker"]},
    "eu-funding-skills/eu-funding-grant-agreement-manager": {"requires": [], "recommends": ["eu-funding-skills/eu-funding-post-submission-tracker"]},
    "eu-funding-skills/eu-funding-project-manager": {"requires": ["eu-funding-skills/eu-funding-grant-agreement-manager"], "recommends": ["eu-funding-skills/eu-funding-work-package-designer"]},
    "eu-funding-skills/eu-funding-reporting-manager": {"requires": ["eu-funding-skills/eu-funding-grant-agreement-manager"], "recommends": ["eu-funding-skills/eu-funding-project-manager"]},
    "eu-funding-skills/eu-funding-closure-manager": {"requires": ["eu-funding-skills/eu-funding-grant-agreement-manager"], "recommends": ["eu-funding-skills/eu-funding-reporting-manager", "eu-funding-skills/eu-funding-project-manager"]},
    "eu-funding-skills/eu-funding-audit-readiness": {"requires": ["eu-funding-skills/eu-funding-grant-agreement-manager"], "recommends": ["eu-funding-skills/eu-funding-reporting-manager"]},
    "eu-funding-skills/eu-funding-procurement-checker": {"requires": ["eu-funding-skills/eu-funding-grant-agreement-manager"], "recommends": []},
    "eu-funding-skills/eu-funding-ipr-manager": {"requires": [], "recommends": ["eu-funding-skills/eu-funding-grant-agreement-manager"]},
    "eu-funding-skills/eu-funding-data-management": {"requires": [], "recommends": ["eu-funding-skills/eu-funding-project-designer"]},
    "eu-funding-skills/eu-funding-impact-assessment": {"requires": [], "recommends": ["eu-funding-skills/eu-funding-project-designer", "eu-funding-skills/eu-funding-theory-of-change"]},
    "eu-funding-skills/eu-funding-cost-benefit-analysis": {"requires": [], "recommends": ["eu-funding-skills/eu-funding-project-designer"]},
    "eu-funding-skills/eu-funding-monitoring-evaluation": {"requires": [], "recommends": ["eu-funding-skills/eu-funding-project-designer", "eu-funding-skills/eu-funding-logical-framework"]},
    "eu-funding-skills/eu-funding-innovation-assessment": {"requires": [], "recommends": ["eu-funding-skills/eu-funding-project-designer"]},
    "eu-funding-skills/eu-funding-sustainability-planner": {"requires": [], "recommends": ["eu-funding-skills/eu-funding-project-designer"]},
    "eu-funding-skills/eu-funding-dissemination-planner": {"requires": [], "recommends": ["eu-funding-skills/eu-funding-project-designer"]},
    "eu-funding-skills/eu-funding-business-model-designer": {"requires": [], "recommends": ["eu-funding-skills/eu-funding-project-designer"]},
    "eu-funding-skills/eu-funding-replication-scaling": {"requires": [], "recommends": ["eu-funding-skills/eu-funding-project-designer"]},
    "eu-funding-skills/eu-funding-ethics-assessment": {"requires": [], "recommends": ["eu-funding-skills/eu-funding-project-designer"]},
    "eu-funding-skills/eu-funding-gender-equality": {"requires": [], "recommends": ["eu-funding-skills/eu-funding-project-designer"]},
    "eu-funding-skills/eu-funding-dnsh-checker": {"requires": [], "recommends": ["eu-funding-skills/eu-funding-project-designer"]},
    "eu-funding-skills/eu-funding-policy-alignment": {"requires": [], "recommends": ["eu-funding-skills/eu-funding-hierarchy"]},
    "eu-funding-skills/eu-funding-project-intelligence": {"requires": [], "recommends": []},
    "eu-funding-skills/eu-funding-synergy-designer": {"requires": [], "recommends": ["eu-funding-skills/eu-funding-state-aid-checker"]}
  },
  "overlaps": [
    {"id": "OV-C1-eligibility", "cluster": 1, "topic": "Verifica preliminare di ammissibilità di una misura", "relation": "Parziale", "status": "PROPOSTA", "proposed": null, "candidates": [{"label": "business-funding", "refs": ["business-funding-skills/business-funding-eligibility-checker"]}, {"label": "eu-funding", "refs": ["eu-funding-skills/eu-funding-eligibility-checker"]}]},
    {"id": "OV-C1-stateaid", "cluster": 1, "topic": "Aiuti di Stato, de minimis e cumulo", "relation": "Parziale", "status": "PROPOSTA", "proposed": "eu-funding-skills/eu-funding-state-aid-checker", "candidates": [{"label": "eu-funding", "refs": ["eu-funding-skills/eu-funding-state-aid-checker"]}, {"label": "business-grants", "refs": ["business-funding-skills/business-grants"]}]},
    {"id": "OV-C1-financial", "cluster": 1, "topic": "Parametri e confronto economico di una misura", "relation": "Parziale", "status": "PROPOSTA", "proposed": null, "candidates": [{"label": "business-funding", "refs": ["business-funding-skills/business-funding-financial-comparator"]}, {"label": "eu-funding", "refs": ["eu-funding-skills/eu-funding-financial-checker"]}]},
    {"id": "OV-C1-project", "cluster": 1, "topic": "Progettazione dell'intervento", "relation": "Parziale", "status": "PROPOSTA", "proposed": null, "candidates": [{"label": "business-funding", "refs": ["business-funding-skills/business-project-designer"]}, {"label": "eu-funding", "refs": ["eu-funding-skills/eu-funding-project-designer"]}]},
    {"id": "OV-C1-appplan", "cluster": 1, "topic": "Pianificazione della candidatura", "relation": "Parziale", "status": "PROPOSTA", "proposed": null, "candidates": [{"label": "business-funding", "refs": ["business-funding-skills/business-application-planner"]}, {"label": "eu-funding", "refs": ["eu-funding-skills/eu-funding-application-planner"]}]},
    {"id": "OV-C1-draft", "cluster": 1, "topic": "Redazione della domanda o della proposta", "relation": "Parziale", "status": "PROPOSTA", "proposed": null, "candidates": [{"label": "business-funding", "refs": ["business-funding-skills/business-application-drafter"]}, {"label": "eu-funding", "refs": ["eu-funding-skills/eu-funding-proposal-drafter"]}]},
    {"id": "OV-C1-review", "cluster": 1, "topic": "Revisione della domanda o riscontro della proposta sui criteri", "relation": "Parziale", "status": "PROPOSTA", "proposed": null, "candidates": [{"label": "business-funding", "refs": ["business-funding-skills/business-application-reviewer"]}, {"label": "eu-funding", "refs": ["eu-funding-skills/eu-funding-proposal-reviewer"]}]},
    {"id": "OV-C1-submission", "cluster": 1, "topic": "Controlli documentali pre-invio", "relation": "Parziale", "status": "PROPOSTA", "proposed": null, "candidates": [{"label": "business-funding", "refs": ["business-funding-skills/business-submission-checker"]}, {"label": "eu-funding", "refs": ["eu-funding-skills/eu-funding-submission-checker"]}]},
    {"id": "OV-C1-post", "cluster": 1, "topic": "Tracciamento degli eventi dopo l'invio", "relation": "Parziale", "status": "PROPOSTA", "proposed": null, "candidates": [{"label": "business-funding", "refs": ["business-funding-skills/business-post-submission-tracker"]}, {"label": "eu-funding", "refs": ["eu-funding-skills/eu-funding-post-submission-tracker"]}]},
    {"id": "OV-C1-execution", "cluster": 1, "topic": "Esecuzione, rendicontazione e chiusura", "relation": "Parziale", "status": "PROPOSTA", "proposed": null, "candidates": [{"label": "business-funding", "refs": ["business-funding-skills/business-execution-reporting", "business-funding-skills/business-closure-obligations"]}, {"label": "eu-funding", "refs": ["eu-funding-skills/eu-funding-reporting-manager", "eu-funding-skills/eu-funding-project-manager", "eu-funding-skills/eu-funding-closure-manager"]}]}
  ]
}
```
