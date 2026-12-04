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
