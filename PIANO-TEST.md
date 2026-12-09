# HACK/IN/SCHOOL — Piano dei test

> Scritto il 9/12/2026. Obiettivo: **provare tutta la piattaforma prima di creare i materiali delle sfide**, così le sfide si costruiscono su una base che sappiamo funzionare.
>
> Ogni test ha un codice (es. `B07`), chi lo fa e quando è superato. Quando un test passa, ☐ diventa ☑ e si scrive la data.

## Come leggere questo piano

- **Stato:** ☐ da fare · ◐ fatto in parte · ☑ superato.
- **Chi:** `Claude` = test che Claude può lanciare da solo dal PC; `Gonzo` = serve una persona, un telefono o il proiettore; `Insieme` = Claude prepara, Gonzo esegue.
- **Blocco B:** ☑ = superato il 9/12 sulla **Web App di prova** (Foglio di prova vero); ◐ = superato solo sull'emulatore.
- **Ordine:** dall'alto in basso. I blocchi A–D non toccano persone; E–H sì.
- **Regola d'oro:** tutti i test che scrivono dati (B, D, H) si fanno sul **Foglio di PROVA**, mai su quello dell'evento. Il simulatore fa anche un RESET.

---

## 0. Preparazione (una volta sola)

| | Cosa | Chi |
| --- | --- | --- |
| ☑ `P01` | Creare un **Foglio di prova** separato (copia vuota di quello vero) | Gonzo |
| ☑ `P02` | Decidere come puntarlo: cambiare `SHEET_ID` nelle Proprietà dello script durante i test, oppure una seconda Web App solo di prova (più sicuro: l'evento non si tocca mai) — **9/12: scelta la seconda Web App** (progetto Apps Script "HACK prova" + Foglio "HACK prova", PIN diverso dall'evento) | Insieme |
| ☑ `P03` | Generare una partita di prova: `python tools/genera_partita.py --squadre 3 --seed prova-simulazione-3-squadre-0001 --out out/` e preparare le schede con `simula_partita.py --prepara` | Claude |
| ☑ `P04` | Importare i CSV nel Foglio di prova ("Converti testo in numeri" **spento**) | Gonzo |
| ☑ `P05` | Riempire nel Foglio di prova `Dossier` (10 capitoli finti), `Eventi_OMBRA` (3–4 messaggi finti), `Bonus` (1–2 flag finte) | Insieme |
| ☐ `P06` | Avere a disposizione: 1 iPhone, 1 Android, 1 telefono vecchio/piccolo, il PC della regia, se possibile il proiettore | Gonzo |

---

## A. Generatore della partita (automatici)

Già esistenti in `tools/test` — **24 test, tutti superati il 9/12**.

| | Cosa si controlla | Chi | Superato se |
| --- | --- | --- | --- |
| ☑ `A01` | Da 1 a 62 squadre: 10 sfide per squadra, 2 per fase, nessuna variante doppia | Claude | `pytest` verde |
| ☑ `A02` | 63 squadre viene rifiutato | Claude | errore chiaro |
| ☑ `A03` | Stesso seme → stessi file, byte per byte | Claude | file identici |
| ☑ `A04` | Ogni variante si risolve con i soli dati visibili, risposta unica | Claude | `test_risolutori` verde |
| ☑ `A05` | Modalità evento rifiuta segnaposto e semi deboli | Claude | errore |
| ☑ `A06` | I 10 controlli C01–C10 (nessuna risposta nei JSON pubblici, aiuti senza risposte, token univoci…) | Claude | tutti `[OK]` |
| ☑ `A07` | **Nuovo:** la normalizzazione delle risposte dà lo stesso risultato in Python, nel backend (`Game.gs`) e nel telefono (`notebook.html`), su una lista di casi difficili (accenti, apostrofi, spazi doppi, `ß`, emoji, trattini) | Claude | stesso risultato nei 3 posti — **9/12: superato dopo 2 correzioni** (il telefono filtrava prima di mettere in maiuscolo: `Straße` → `STRAE`; Python trattava 2 caratteri invisibili diversamente). 51 casi fissati in `tools/test/test_normalizza.py` |
| ☑ `A08` | **Nuovo:** il formato di ogni variante (`formato`) accetta la risposta giusta e scarta i refusi tipici | Claude | 25×25 risposte accettate — **9/12: 625/625 in Python e nel browser**; scritte in minuscolo o con spazi in più passano tutte. Una lettera in più o in meno viene bloccata dal telefono in 19 sfide; nelle 6 con parole a lunghezza libera (S02, S15, S16, S18, S20, S21) no: è normale, lì conta l'invio unico |

---

## B. Backend: regole di gioco via API (Foglio di prova)

> **9/12 — prova sull'emulatore (Claude).** `tools/emulatore_gas/emulatore.js` esegue il vero `Game.gs` con un Foglio finto in memoria; `tools/test_backend.py` prova tutto il blocco B e C06: **110/110 controlli superati** col `Game.gs` corretto, e `simula_partita.py` **88/88**. Il `Game.gs` di prima falliva su 3 bug veri, ora corretti: `stop` prima dell'avvio chiudeva la partita; `start` con un round sbagliato lasciava la gara avviata; una **pausa a tempo scaduto** (prima che qualcuno se ne accorgesse) faceva ripartire la gara da **90 minuti pieni**.
> **9/12 ore 17:30 — Web App di prova (Gonzo):** `test_backend.py` **105/105** (3 saltati: B02, B10, B20) e `simula_partita.py` **88/88** dopo una correzione al test (il controllo "stato non contiene risposte" guardava anche i nomi dei campi: la risposta `CODICE` di S18 "compariva" in `codice_variante`; falso allarme). B15 e B22 (contemporaneità) superati anche sul server vero. B08 ora si misura con l'orologio del server.
> **Ancora da fare:** B02 con `--lunghi` (blocca la regia 10'), B10 accorciando `durata_ms` nel Foglio di prova, B20 con una partita da almeno 6 squadre.
> **Comando:** `python test_backend.py --dati out/<seme> --pin <PIN prova> --api <URL /exec prova>` (con `--lunghi` anche B02). Sull'emulatore le richieste sono in fila: **B15 e B22 (contemporaneità) e B20 (tempi) contano solo sul server vero.**

Si fanno con `tools/simula_partita.py` (regia + 3 squadre automatiche), da completare con i casi che mancano.

### B1. Regia e sicurezza

| | Cosa | Chi | Superato se |
| --- | --- | --- | --- |
| ☑ `B01` | Login col PIN giusto → sessione | Claude | `sessione` ricevuta |
| ◐ `B02` | 5 PIN sbagliati → blocco 10 minuti, anche col PIN giusto | Claude | `BLOCCATO`, poi si sblocca dopo 10' |
| ☑ `B03` | `live`, `admin`, `finale` senza sessione o con sessione inventata | Claude | `NON_AUTORIZZATO` |
| ☑ `B04` | La sessione scade dopo 4 ore (o si verifica il valore nel codice) | Claude | il monitor torna al PIN |
| ☑ `B05` | `finale` prima di RIVELA | Claude | `CLASSIFICA_NASCOSTA` |
| ☑ `B06` | RIVELA durante la gara o in pausa | Claude | rifiutato |

### B2. Stati e tempo

| | Cosa | Chi | Superato se |
| --- | --- | --- | --- |
| ☑ `B07` | Avvio: `fine_gioco` = ora + 90' | Claude | differenza < 2 s |
| ☑ `B08` | Pausa di 2 minuti, poi Riprendi | Claude | tempo residuo uguale a prima della pausa (± 2 s) |
| ☑ `B09` | Invii e aiuti durante la pausa | Claude | `GIOCO_NON_ATTIVO` |
| ◐ `B10` | Fine automatica: durata accorciata a 2' nel Foglio di prova, si aspetta | Claude | stato `finita` da solo, invii rifiutati |
| ☑ `B11` | Round: con 2 fasi aperte, invio su una sfida di fase 3 | Claude | `FASE_NON_APERTA` |
| ☑ `B12` | RESET: risposte, aiuti, nomi, telefoni e PIN dispositivo azzerati; OMBRA di nuovo "in coda" | Claude | Foglio pulito |

### B3. Squadre

| | Cosa | Chi | Superato se |
| --- | --- | --- | --- |
| ☑ `B13` | Token sbagliato o squadra inesistente | Claude | `TOKEN_NON_VALIDO` |
| ☑ `B14` | Nome: troppo corto, troppo lungo, simboli, parolaccia, già preso (anche con maiuscole diverse o accenti) | Claude | `NOME_NON_VALIDO` / `NOME_GIA_PRESO` |
| ☑ `B15` | Due squadre chiedono lo **stesso nome nello stesso istante** | Claude | uno solo lo ottiene |
| ☑ `B16` | Cambio nome dopo l'avvio | Claude | rifiutato |
| ☑ `B17` | Secondo telefono senza PIN dispositivo: niente sfide, niente dossier | Claude | `dispositivo_autorizzato: false` |
| ☑ `B18` | Secondo telefono con PIN giusto / sbagliato | Claude | entra / resta bloccato |

### B4. Invii, aiuti, bonus, punteggio

| | Cosa | Chi | Superato se |
| --- | --- | --- | --- |
| ☑ `B19` | **Anti-spoiler:** risposta giusta e sbagliata danno una risposta del server **identica** (stessi campi, stesso testo) | Claude | nessuna differenza |
| ☐ `B20` | **Anti-spoiler sui tempi:** 20 invii giusti e 20 sbagliati, confronto dei tempi medi | Claude | differenza non visibile (< 10%) |
| ☑ `B21` | Secondo invio sullo stesso step | Claude | `GIA_INVIATA` |
| ☑ `B22` | **Doppio tocco:** due invii dello stesso step nello stesso istante | Claude | una sola riga in `Risposte` |
| ☑ `B23` | Aiuti: 1 → 2 → 3 → quarto | Claude | testi giusti, poi `NESSUN_AIUTO_RIMASTO` |
| ☑ `B24` | Aiuto su uno step già inviato | Claude | rifiutato |
| ☑ `B25` | Bonus: 3 invii ok, il quarto | Claude | `BONUS_ESAURITI` |
| ☑ `B26` | Stesso bonus valido inviato 2 volte dalla stessa squadra | Claude | conta una volta sola |
| ☑ `B27` | Dossier: dopo N invii sono sbloccati esattamente N capitoli | Claude | conteggio giusto |
| ☑ `B28` | Punteggio: classifica calcolata a mano dal simulatore = classifica del server (punti base, bonus velocità prime 3, aiuti, minimo 0) | Claude | identiche |
| ☑ `B29` | Spareggio: due squadre a pari punti | Claude | vince chi ha inviato prima l'ultima giusta |
| ☑ `B30` | `live` e monitor non mostrano mai giuste/punti prima di RIVELA | Claude | nessun campo `corretta` o `punti` |

---

## C. Sicurezza e "niente risposte in giro"

| | Cosa | Chi | Superato se |
| --- | --- | --- | --- |
| ☑ `C01` | Cercare in tutta la repo (anche la storia dei commit) PIN, ID del Foglio, token, semi | Claude | niente trovato — **9/12: superato** su 11 commit. C'è solo l'indirizzo della Web App, che è pubblico per forza; i semi presenti sono solo di prova |
| ☑ `C02` | Pagine pubblicate: sorgente di `gm.html`, `notebook.html` e pagine sfida senza risposte né PIN | Claude | niente trovato — **9/12: superato** sul sito online. `out/` non esiste online (404). L'unica "flag" nel sorgente è il bonus voluto "ispettore 01" |
| ◐ `C03` | JSON pubblici delle varianti in `docs/sfide/` senza risposte (controllo C07–C08 sui file veri) | Claude | OK — **9/12: fatto su una partita di prova da 45 squadre** (i JSON veri non sono ancora pubblicati). Le risposte compaiono solo nelle 4 sfide "trova il dato" dichiarate (S04, S14, S22, S24). Trovato e corretto: in S20 una risposta era "CODICE", parola già nel titolo; ora il controllo guarda anche il titolo. **Da ripetere sui file veri prima dell'evento** |
| ☐ `C04` | Il Foglio non è pubblicato sul web e non è condiviso con link aperto | Gonzo | solo account Fondazione |
| ☐ `C05` | Uno studente prova a usare il token di un'altra squadra (link copiato) | Insieme | blocco PIN dispositivo |
| ☑ `C06` | Uno studente manda richieste "a mano" al server (es. `admin` con sessione inventata, `invia` con posizione 11 o testo lunghissimo) | Claude | errori puliti, nessun dato scritto — **9/12 (sera): corretto in `Game.gs` e superato sull'emulatore**: limiti di lunghezza (richiesta 4000, risposta 64, token/device/PIN 64 caratteri); dopo **10 PIN dispositivo diversi sbagliati** la squadra non accetta nuovi telefoni per 10' (il primo telefono funziona sempre; il RESET toglie il blocco); `start` con round sbagliato non scrive niente; `stop` solo a gara in corso o in pausa. **9/12: superato anche sulla Web App di prova** |
| ☑ `C07` | Nomi squadra con codice HTML (`<b>`, `<script>`): sul monitor appaiono come testo | Claude | nessun effetto grafico — **9/12: superato**, con doppia protezione: il server rifiuta `<` e `>` nei nomi e il monitor mostra comunque tutto come testo |

---

## D. Carico (quanto regge con tante squadre)

`tools/test-carico.js` è **vecchio** (usa le regole di prima e punta all'evento): non usarlo. Quello nuovo è `tools/test_carico.py`.

| | Cosa | Chi | Superato se |
| --- | --- | --- | --- |
| ☑ `D01` | Riscrivere il test di carico per le regole nuove (in Python, così non serve installare niente) | Claude | script pronto — **9/12: `tools/test_carico.py`**, provato contro un finto server locale. Scenari `lettura` (D02) e `picco` (D03); si ferma da solo se l'indirizzo è quello dell'evento. Il telefono **non** riprova da solo se legge `SERVER_OCCUPATO`: **9/12 sera: sistemato** (`notebook.html` riprova fino a 3 volte, senza rischio di doppi invii perché con `SERVER_OCCUPATO` il server non scrive niente) |
| ☐ `D02` | 45 squadre che aggiornano lo stato ogni 6 s per 10 minuti + la regia ogni 4 s | Claude | risposte < 3 s, nessun errore |
| ☐ `D03` | Picco: 45 invii nello stesso secondo | Claude | tutti registrati, al massimo qualche `SERVER_OCCUPATO` riprovato da solo |
| ☐ `D04` | Scenario peggiore: 62 squadre | Claude | il sistema rallenta ma non perde dati |
| ☐ `D05` | Controllare i limiti di Google Apps Script (esecuzioni contemporanee, tempo giornaliero) e quanto ne consuma una partita intera | Claude | margine almeno doppio |

> Se D02–D04 non passano: si allunga l'intervallo di aggiornamento dei telefoni (es. 10 s) o si alleggerisce `stato` con una cache.

---

## E. Monitor della regia (`gm.html`)

| | Cosa | Chi | Superato se |
| --- | --- | --- | --- |
| ☐ `E01` | Sul **proiettore vero** (o TV 1080p): con 45 e 62 squadre si vedono tutte senza scorrere? | Gonzo | tutte visibili o scorrimento accettabile |
| ☐ `E02` | Leggibilità dal fondo della sala: timer, nomi, stato | Gonzo | leggibili a 15 m |
| ☐ `E03` | Ricaricare la pagina a gara in corso | Gonzo | resta collegato senza ridare il PIN |
| ☐ `E04` | Staccare il Wi-Fi del PC per 1 minuto e riattaccarlo | Gonzo | riprende da solo |
| ☐ `E05` | Overlay OMBRA: dura il tempo giusto, si chiude con un clic | Gonzo | OK |
| ☐ `E06` | Tutti i pulsanti nei vari stati (attesa, in corso, pausa, finita): niente pulsanti "sbagliati" attivi | Gonzo | OK |
| ☐ `E07` | Nomi lunghi (20 caratteri) e con accenti | Gonzo | non escono dalla tessera |
| ☐ `E08` | Podio e classifica con 45 squadre | Gonzo | leggibili |
| ☐ `E09` | Il monitor proiettato non mostra mai dati segreti (PIN, token) | Gonzo | OK |

---

## F. Terminale delle squadre sui telefoni (`notebook.html`)

| | Cosa | Chi | Superato se |
| --- | --- | --- | --- |
| ☐ `F01` | **iPhone (Safari)** e **Android (Chrome)**: tutto il percorso nome → PIN → invio → aiuto → bonus → dossier | Gonzo | OK su entrambi |
| ☐ `F02` | **QR aperto dalla fotocamera o da un'app di scansione:** spesso si apre in un "browser interno". Se poi lo stesso telefono apre il link in Chrome, viene visto come un telefono nuovo e chiede il PIN | Gonzo | capire cosa succede e scriverlo nelle istruzioni per i mentori |
| ☐ `F03` | Telefono piccolo/vecchio | Gonzo | tutto cliccabile, nessun testo tagliato |
| ☐ `F04` | Mentre si scrive una risposta, la pagina si aggiorna da sola | Gonzo | testo e tastiera restano |
| ☐ `F05` | Rete lenta (4G scarso) e rete che cade **durante** l'invio | Gonzo | nessun doppio invio; messaggio chiaro; dopo il ritorno della rete lo step risulta inviato o no in modo certo — **9/12 sera:** se la rete cade durante un invio il telefono ora rilegge lo stato e dice se la risposta è arrivata o no (provato nel browser con la rete bloccata); da provare su un telefono vero |
| ☐ `F06` | Chiudere il browser e riaprire il QR | Gonzo | stessa squadra, nessun PIN richiesto |
| ☐ `F07` | Doppia conferma: si capisce che l'invio è definitivo? | Gonzo | 3 studenti su 3 la capiscono — **9/12 sera:** il telefono aveva **una sola** conferma; ora ce ne sono due, la seconda con i pulsanti scambiati e la frase decisa ("Bro. Ne sei CERTO?…"), anche per i bonus |
| ◐ `F08` | Messaggi di errore leggibili (oggi a volte compare il codice tecnico, es. `GIOCO_NON_ATTIVO`) | Insieme | frasi in italiano — **9/12 sera: frasi scritte** in `notebook.html` (e nei comandi regia di `gm.html`); da rileggere da Gonzo sul telefono |
| ☐ `F09` | Pausa e fine gara: il telefono si blocca e lo dice | Gonzo | OK |
| ☐ `F10` | Telefono in orizzontale e con testo ingrandito dalle impostazioni | Gonzo | usabile |

---

## G. QR, link e materiali di prova

| | Cosa | Chi | Superato se |
| --- | --- | --- | --- |
| ☐ `G01` | Aggiornare `genera-qr.py` con l'indirizzo definitivo di GitHub Pages | Claude | QR giusti |
| ☐ `G02` | Stampare 3 QR di prova e inquadrarli da 3 telefoni diversi, anche con luce scarsa | Gonzo | si aprono tutti |
| ☐ `G03` | Link rotto o senza token | Gonzo | messaggio chiaro, non una pagina demo che confonde |
| ☐ `G04` | Una pagina sfida web di prova che legge una variante dal QR (`?v=`) | Claude | dati giusti, nessuna risposta nel sorgente |
| ☐ `G05` | Una busta di prova stampata: contiene solo il materiale di quella squadra | Gonzo | controllo a vista |

---

## H. Prova generale con persone

| | Cosa | Chi | Superato se |
| --- | --- | --- | --- |
| ☑ `H01` | Simulazione automatica completa (`simula_partita.py`) senza errori | Claude | tutti i controlli OK — **9/12: 88/88 sulla Web App di prova** |
| ☐ `H02` | Partita vera ridotta: 5–10 telefoni (colleghi o studenti), 3–4 sfide finte, 20 minuti, monitor sul proiettore | Gonzo | nessun blocco; tempi annotati |
| ☐ `H03` | Durante H02 la regia usa tutti i comandi: avvio, round, OMBRA, pausa, riprendi, termina, rivela, RESET | Gonzo | nessuno ha dovuto aprire il Foglio |
| ☐ `H04` | Domande ai partecipanti: cosa non era chiaro? | Gonzo | appunti raccolti |

---

## I. Piano B

| | Cosa | Chi | Superato se |
| --- | --- | --- | --- |
| ☐ `I01` | Il server non risponde per 5 minuti: cosa vedono telefoni e monitor? | Insieme | messaggio chiaro, nessun dato perso |
| ☐ `I02` | Il kit di emergenza su carta (`out/.../emergenza/`) è stampabile e utilizzabile | Gonzo | OK |
| ☐ `I03` | Hotspot di riserva per il PC della regia | Gonzo | testato in sala |
| ☐ `I04` | Sopralluogo: segnale 4G/5G in aula magna con 3 operatori diversi | Gonzo | segnale buono |

---

## Ordine consigliato

1. **Preparazione** `P01`–`P06`
2. **Claude da solo:** `A07`–`A08`, `C01`–`C03`, `C06`–`C07`, `D01`
3. **Simulazione sul Foglio di prova:** `H01`, poi tutto il blocco **B**
4. **Carico:** `D02`–`D05`
5. **Gonzo con i telefoni:** blocchi **F** e **G**
6. **Gonzo con il proiettore:** blocco **E**
7. **Prova generale ridotta:** `H02`–`H04`
8. Correggere quello che non va, ripetere i test falliti
9. **Solo allora:** si parte con i materiali delle sfide

Il blocco **I** (piano B) si chiude prima dell'evento, ma `I04` (segnale in aula magna) conviene farlo presto, al primo sopralluogo.
