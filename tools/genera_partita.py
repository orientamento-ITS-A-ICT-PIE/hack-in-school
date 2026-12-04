#!/usr/bin/env python3
"""
CLI per la generazione deterministica della partita HACK/IN/SCHOOL.

Esempio d'uso:
  python tools/genera_partita.py \\
    --squadre 45 \\
    --seed <seme-segreto-di-almeno-24-caratteri> \\
    --base-url https://orientamento-its-a-ict-pie.github.io/hack-in-school \\
    --out out/ \\
    --modalita prova
"""
from __future__ import annotations

import argparse
import csv
import secrets
import sys
from pathlib import Path

from partita.assegnazione import ALFABETO_CODICI, MAX_SQUADRE, assegna_partita
from partita.controlli import esegui_controlli
from partita.export import esporta_partita
from partita.modello import Squadra
from partita.sfide import carica_catalogo

MIN_LUNGHEZZA_SEME = 24


def _carica_token_esistenti(percorso_csv: Path) -> dict[int, str]:
    """Legge la mappa {team_id: token} da un file Squadre.csv precedente."""
    if not percorso_csv.exists():
        raise FileNotFoundError(f"File token non trovato: {percorso_csv}")
    mappa: dict[int, str] = {}
    with percorso_csv.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            tid = int(row["team_id"])
            tok = row["token"].strip()
            if not tok:
                raise ValueError(f"Token vuoto per team_id={tid} in {percorso_csv}")
            mappa[tid] = tok
    return mappa


def _genera_squadre(num_squadre: int, token_preesistenti: dict[int, str] | None = None) -> list[Squadra]:
    """Genera l'elenco delle squadre con token crittograficamente casuali da 8 caratteri."""
    squadre: list[Squadra] = []
    token_usati: set[str] = set()

    for team_id in range(1, num_squadre + 1):
        if token_preesistenti and team_id in token_preesistenti:
            token = token_preesistenti[team_id]
            if token in token_usati:
                raise ValueError(f"Token duplicato nel file importato per team_id={team_id}")
        else:
            while True:
                token = "".join(secrets.choice(ALFABETO_CODICI) for _ in range(8))
                if token not in token_usati:
                    break
        token_usati.add(token)
        squadre.append(Squadra(team_id=team_id, token=token))

    return squadre


def esegui_cli(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generatore deterministico della partita HACK/IN/SCHOOL."
    )
    parser.add_argument(
        "--squadre",
        type=int,
        required=True,
        help=f"Numero di squadre partecipanti (1..{MAX_SQUADRE}).",
    )
    parser.add_argument(
        "--seed",
        type=str,
        default=None,
        help="Seme deterministico. Se omesso ne viene generato uno sicuro (32 caratteri) e stampato: CONSERVALO IN SEGRETO. In modalità evento servono almeno 24 caratteri.",
    )
    parser.add_argument(
        "--base-url",
        type=str,
        default="https://orientamento-its-a-ict-pie.github.io/hack-in-school",
        help="URL base pubblico della GitHub Pages.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("out"),
        help="Directory di destinazione (default: out/).",
    )
    parser.add_argument(
        "--modalita",
        choices=["prova", "evento"],
        default="prova",
        help="Modalità 'prova' (tollera segnaposto) o 'evento' (richiede 25/25 sfide pronte e tutti i controlli OK).",
    )
    parser.add_argument(
        "--token-da",
        type=Path,
        default=None,
        help="Percorso a un Squadre.csv precedente per riutilizzare i token dei mentori.",
    )

    args = parser.parse_args(argv)

    if not (1 <= args.squadre <= MAX_SQUADRE):
        print(
            f"[ERRORE] --squadre deve essere compreso tra 1 e {MAX_SQUADRE} (ricevuto: {args.squadre}).",
            file=sys.stderr,
        )
        return 2

    # Il codice del generatore è pubblico: chi conosce il seme rigenera TUTTE le risposte.
    # Il seme deve quindi essere lungo, casuale e segreto (conservato solo dalla regia).
    if args.seed is None:
        seed = secrets.token_hex(16)  # 32 caratteri esadecimali
    else:
        seed = args.seed
        if len(seed) < MIN_LUNGHEZZA_SEME:
            if args.modalita == "evento":
                print(
                    f"[ERRORE] In modalità evento il seme deve avere almeno {MIN_LUNGHEZZA_SEME} caratteri "
                    "casuali (es. ometti --seed per generarne uno sicuro). Un seme corto o una data si indovinano.",
                    file=sys.stderr,
                )
                return 2
            print(
                f"[ATTENZIONE] Seme corto ({len(seed)} caratteri): accettabile solo per le prove.",
                file=sys.stderr,
            )
    print(f"=== HACK/IN/SCHOOL — Generazione Partita ===")
    print(f"Seme utilizzato : {seed}   (SEGRETO: chi lo conosce può ricostruire le risposte)")
    print(f"Squadre         : {args.squadre}")
    print(f"Modalità        : {args.modalita}")

    token_map = _carica_token_esistenti(args.token_da) if args.token_da else None
    squadre = _genera_squadre(args.squadre, token_preesistenti=token_map)
    catalogo = carica_catalogo(seed=seed, n_varianti=25)
    assegnazioni, mappa_codici = assegna_partita(args.squadre, catalogo, seed=seed)

    esiti_controlli, eccezioni_anti_fuga = esegui_controlli(
        catalogo=catalogo,
        assegnazioni=assegnazioni,
        mappa_codici=mappa_codici,
        squadre=squadre,
        seed=seed,
    )

    segnaposto = [s for s in catalogo if s.segnaposto]
    falliti = [c for c in esiti_controlli if not c.superato]

    for c in esiti_controlli:
        stato = "OK" if c.superato else "FALLITO"
        print(f"  [{stato}] {c.codice}: {c.descrizione}")
        if not c.superato and c.dettagli:
            print(f"         -> {c.dettagli}")

    if args.modalita == "evento":
        if segnaposto:
            print(
                f"\n[BLOCCO EVENTO] Presenti {len(segnaposto)} sfide segnaposto "
                f"({', '.join(s.sfida_id for s in segnaposto)}). Impossibile esportare in modalità evento.",
                file=sys.stderr,
            )
            return 1
        if falliti:
            print(
                f"\n[BLOCCO EVENTO] {len(falliti)} controlli falliti. Export annullato.",
                file=sys.stderr,
            )
            return 1

    cartella_out = esporta_partita(
        out_dir=args.out,
        seed=seed,
        modalita=args.modalita,
        base_url=args.base_url,
        catalogo=catalogo,
        assegnazioni=assegnazioni,
        mappa_codici=mappa_codici,
        squadre=squadre,
        esiti_controlli=esiti_controlli,
        eccezioni_anti_fuga=eccezioni_anti_fuga,
    )

    print(f"\nExport completato in: {cartella_out.resolve()}")
    if segnaposto:
        print(f"Nota: {len(segnaposto)}/25 sfide sono ancora segnaposto (vedi report.md).")
    return 0


if __name__ == "__main__":
    raise SystemExit(esegui_cli())