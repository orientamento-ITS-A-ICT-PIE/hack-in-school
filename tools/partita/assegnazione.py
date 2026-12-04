"""
Motore deterministico di assegnazione delle sfide e delle varianti alle squadre.

Proprietà garantite fino a N = 62 squadre:
- Ogni squadra riceve 10 sfide (2 per ciascuna delle 5 fasi, posizioni 1..10).
- Squadre adiacenti nello stesso blocco di 5 non condividono sfide nella stessa fase.
- Nessuna coppia di squadre condivide lo stesso set di 10 sfide.
- Ogni coppia (sfida_id, variante) è assegnata al massimo a 1 squadra.
- Determinismo byte-per-byte a parità di seme e numero squadre.
"""
from __future__ import annotations

import random
from collections import defaultdict

from .modello import Assegnazione, Sfida

MAX_SQUADRE = 62
ALFABETO_CODICI = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # 31 caratteri senza 0/O, 1/I/L


def calcola_coppia_fase(team_id: int, fase_zero_based: int) -> tuple[int, int]:
    """Restituisce i due indici_fase (0..4) assegnati a `team_id` (1..62) nella fase `f` (0..4)."""
    blocco = (team_id - 1) // 5
    offset = (fase_zero_based * blocco + (blocco // 5) * fase_zero_based * fase_zero_based) % 5
    i = ((team_id - 1) + offset) % 5
    return (i, (i + 2) % 5)


def genera_codici_variante_univoci(seed: str | int, totale: int = 625) -> list[str]:
    """Genera `totale` codici variante a 4 caratteri univoci in modo deterministico."""
    rng = random.Random(f"{seed}-codici-variante")
    codici: list[str] = []
    visti: set[str] = set()
    while len(codici) < totale:
        codice = "".join(rng.choice(ALFABETO_CODICI) for _ in range(4))
        if codice not in visti:
            visti.add(codice)
            codici.append(codice)
    return codici


def assegna_partita(
    num_squadre: int,
    catalogo: list[Sfida],
    seed: str | int,
) -> tuple[list[Assegnazione], dict[tuple[str, int], str]]:
    """
    Calcola le assegnazioni per `num_squadre` (1..62) e mappa ogni (sfida_id, variante)
    al suo `codice_variante` univoco.

    Ritorna:
      - lista ordinata di Assegnazione (team_id crescente, posizione 1..10)
      - dizionario {(sfida_id, numero_variante): codice_variante}
    """
    if not (1 <= num_squadre <= MAX_SQUADRE):
        raise ValueError(
            f"Numero squadre non valido: {num_squadre}. "
            f"Deve essere compreso tra 1 e {MAX_SQUADRE} (25 varianti × 5 sfide / 2 per fase)."
        )

    # Indicizza catalogo per (fase, indice_fase)
    mappa_sfide: dict[tuple[int, int], Sfida] = {}
    for sfida in sorted(catalogo, key=lambda s: s.sfida_id):
        chiave = (sfida.fase, sfida.indice_fase)
        if chiave in mappa_sfide:
            raise ValueError(f"Duplicato nel catalogo per fase={sfida.fase}, indice={sfida.indice_fase}")
        mappa_sfide[chiave] = sfida

    if len(mappa_sfide) != 25:
        raise ValueError(f"Il catalogo deve contenere esattamente 25 sfide (trovate {len(mappa_sfide)}).")

    # Assegna un codice_variante univoco a tutte le 25 × 25 = 625 varianti
    codici_pool = genera_codici_variante_univoci(seed, totale=625)
    mappa_codici: dict[tuple[str, int], str] = {}
    idx_codice = 0
    for sfida in sorted(catalogo, key=lambda s: s.sfida_id):
        for var in sfida.varianti:
            mappa_codici[(sfida.sfida_id, var.numero)] = codici_pool[idx_codice]
            idx_codice += 1

    # Prepara per ogni sfida la coda mescolata dei numeri di variante 1..25 (con sub-RNG isolato)
    code_varianti: dict[str, list[int]] = {}
    for sfida in sorted(catalogo, key=lambda s: s.sfida_id):
        sub_rng = random.Random(f"{seed}-{sfida.sfida_id}")
        numeri = [v.numero for v in sfida.varianti]
        sub_rng.shuffle(numeri)
        code_varianti[sfida.sfida_id] = numeri

    puntatore_variante: dict[str, int] = defaultdict(int)
    assegnazioni: list[Assegnazione] = []

    for team_id in range(1, num_squadre + 1):
        posizione = 1
        for fase_idx in range(5):
            fase_num = fase_idx + 1
            indici = calcola_coppia_fase(team_id, fase_idx)
            for ind_fase in indici:
                sfida = mappa_sfide[(fase_num, ind_fase)]
                ptr = puntatore_variante[sfida.sfida_id]
                coda = code_varianti[sfida.sfida_id]
                if ptr >= len(coda):
                    raise RuntimeError(
                        f"Varianti esaurite per {sfida.sfida_id} al team {team_id}."
                    )
                num_var = coda[ptr]
                puntatore_variante[sfida.sfida_id] = ptr + 1

                assegnazioni.append(
                    Assegnazione(
                        team_id=team_id,
                        posizione=posizione,
                        fase=fase_num,
                        sfida_id=sfida.sfida_id,
                        variante=num_var,
                        codice_variante=mappa_codici[(sfida.sfida_id, num_var)],
                    )
                )
                posizione += 1

    return assegnazioni, mappa_codici