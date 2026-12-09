# Generatore Partita — HACK/IN/SCHOOL

Genera varianti, risposte, token e assegnazioni di una partita (25 sfide × 25 varianti, 10 sfide per squadra, 2 per fase).
Richiede solo Python 3.11+ (per i test anche `pytest`).

## ⚠️ Sicurezza, da leggere prima di tutto

- La repository è **pubblica**, quindi anche il codice del generatore. Chi conosce il **seme** può rigenerare **tutte le risposte**.
  - Per l'evento **non passare `--seed`**: lo script ne genera uno casuale da 32 caratteri.
  - Annota il seme e conservalo **solo** insieme ai file della regia.
  - In modalità `evento` i semi sotto i 24 caratteri vengono rifiutati.
- `out/` contiene `Varianti.csv` (risposte) e `Squadre.csv` (token): è in `.gitignore` e **non va mai committata**.
- Nella repo vanno solo i JSON pubblici in `out/<seme>/web/`, da copiare in `docs/sfide/<sfida_id>/v/`.

## 1. Partita di prova

Accetta sfide segnaposto e semi corti.

```bash
python tools/genera_partita.py \
  --squadre 45 \
  --seed 20261204 \
  --base-url https://orientamento-its-a-ict-pie.github.io/hack-in-school \
  --out out/ \
  --modalita prova
```

## 2. Partita d'evento

Fallisce se esiste anche un solo segnaposto, se un controllo non passa o se il seme è debole.

```bash
python tools/genera_partita.py \
  --squadre 45 \
  --base-url https://orientamento-its-a-ict-pie.github.io/hack-in-school \
  --out out/ \
  --modalita evento
```

Per rigenerare la stessa partita mantenendo i token già stampati:

```bash
python tools/genera_partita.py --squadre 45 --seed <SEME-SEGRETO> --modalita evento \
  --token-da out/<SEME-SEGRETO>/Squadre.csv --out out/rigenerata/
```

## 3. File prodotti (`out/<seme>/`)

| File | Contenuto | Segreto? |
| --- | --- | --- |
| `Sfide.csv`, `Assegnazioni.csv` | Catalogo e assegnazioni da importare nel Foglio | No, ma interni |
| `Varianti.csv` | Tutte le risposte | **Sì** |
| `Squadre.csv` | Token delle squadre | **Sì** |
| `web/<sfida>/<codice>.json` | Dati pubblici delle varianti (senza risposte) | No: vanno in `docs/sfide/` |
| `buste/`, `emergenza/`, `qr.csv` | Dati per buste, piano B e QR | **Sì** (contengono gli URL con i token) |
| `report.md` | Seme, controlli, segnaposto | **Sì** (contiene il seme) |

Importazione nel Foglio: File → Importa → Carica → "Sostituisci il foglio corrente", una scheda per CSV.

## 4. Aggiungere una sfida

1. Copia un esempio (es. `partita/sfide/s16_cifrario_cesare.py`) in `partita/sfide/sNN_nome.py`.
2. Imposta `sfida_id`, `fase`, `indice_fase` (vedi `segnaposto.py`), titolo, punti e i 3 aiuti. Gli aiuti valgono per tutte le varianti: nessun dato specifico.
3. Implementa `genera(rng, n)`: 25 varianti con risposte normalizzate tutte diverse e **mai** contenute in `dati_pubblici`. Usa solo `rng`, mai `random` globale.
4. Esegui i test: `python -m pytest tools/test`.

Il registro trova da solo i moduli `sNN_*.py`; gli slot mancanti restano segnaposto.

## 5. Provare il backend senza Foglio (emulatore)

`emulatore_gas/emulatore.js` esegue il **vero** `apps_script/Game.gs` sul PC, con un finto Google Fogli in memoria caricato dai CSV di una partita. Non tocca né il Foglio dell'evento né quello di prova. Serve **Node.js** (solo per questa prova; il resto degli strumenti usa solo Python).

```bash
cd tools
python genera_partita.py --squadre 6 --seed prova-emulatore-6-squadre-0001 --out out/
node emulatore_gas/emulatore.js --dati out/prova-emulatore-6-squadre-0001 --pin 999999
# in un secondo terminale, sempre da tools/:
python test_backend.py   --dati out/prova-emulatore-6-squadre-0001 --pin 999999 --api http://127.0.0.1:8787/ --emulatore
python simula_partita.py --dati out/prova-emulatore-6-squadre-0001 --pin 999999 --api http://127.0.0.1:8787/ --pausa 0
```

- `test_backend.py` prova i casi del blocco **B** e il test **C06** del `PIANO-TEST.md` (110 controlli). Con l'emulatore sposta avanti l'orologio, quindi prova anche il blocco di 10' del PIN, la sessione di 4 ore e la fine automatica della gara.
- Lo stesso `test_backend.py` funziona anche con la **Web App di prova** (`--api <URL /exec di prova>`, senza `--emulatore`): i test con attese lunghe si saltano, oppure si fanno con `--lunghi`. Si ferma da solo se l'URL è quello dell'evento.
- **Limiti dell'emulatore:** le richieste arrivano una alla volta (la vera contemporaneità, B15 e B22, si prova solo sul server), i tempi non sono quelli di Google (B20 e il blocco D si fanno sul server) e il Foglio vero può convertire i valori in modo diverso. Non sostituisce la prova sul Foglio di prova.
