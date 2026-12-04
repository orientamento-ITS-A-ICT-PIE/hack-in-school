"""
Utilità condivise dai generatori delle sfide (non è una sfida: il registro
carica solo i moduli `sNN_*.py`).
"""
from __future__ import annotations

import json
import random
from typing import Callable

from ..modello import Variante
from ..normalizza import normalizza

# Alfabeto senza caratteri ambigui (0/O, 1/I/L), uguale a quello dei codici variante.
ALFABETO_SICURO = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
LETTERE_SICURE = "ABCDEFGHJKMNPQRSTUVWXYZ"
CIFRE_SICURE = "23456789"

NOMI = [
    "Luca", "Sofia", "Matteo", "Giulia", "Lorenzo", "Chiara", "Davide", "Alice",
    "Marco", "Elena", "Andrea", "Sara", "Simone", "Martina", "Federico", "Giorgia",
    "Alessandro", "Beatrice", "Gabriele", "Noemi", "Riccardo", "Aurora", "Tommaso",
    "Greta", "Edoardo", "Camilla", "Filippo", "Emma", "Pietro", "Ginevra",
]

COGNOMI = [
    "Rinaldi", "Moretti", "Conti", "De Luca", "Mancini", "Barbieri", "Fontana",
    "Santoro", "Mariani", "Ruggiero", "Lombardi", "Caruso", "Ferrara", "Galli",
    "Martini", "Leone", "Longo", "Gentile", "Martinelli", "Vitale", "Serra",
    "Coppola", "De Santis", "Marchetti", "Parisi", "Villa", "Conte", "Ferraro",
]

AZIENDE_FINTE = [
    "Nordvento Logistica", "Ponte Blu Servizi", "Collina Verde Energia", "Alfa Ricambi",
    "Studio Orione", "Tessiture Sesia", "Meccanica Ticino", "Lagomaggiore Viaggi",
]


def codice(rng: random.Random, lunghezza: int, alfabeto: str = ALFABETO_SICURO) -> str:
    return "".join(rng.choice(alfabeto) for _ in range(lunghezza))


def nome_completo(rng: random.Random) -> str:
    return f"{rng.choice(NOMI)} {rng.choice(COGNOMI)}"


def json_normalizzato(dati: dict | None) -> str:
    """Rappresentazione normalizzata dei dati pubblici, identica a quella del controllo C07."""
    if dati is None:
        return ""
    return normalizza(json.dumps(dati, ensure_ascii=False))


def genera_uniche(
    rng: random.Random,
    n: int,
    crea: Callable[[random.Random, int], Variante],
    *,
    controlla_fuga: bool = True,
    max_tentativi: int = 5000,
) -> list[Variante]:
    """
    Chiama `crea(rng, numero)` finché non ottiene `n` varianti con risposte
    normalizzate distinte. Se `controlla_fuga` è vero scarta le varianti in cui
    la risposta compare nei dati pubblici (stesso criterio del controllo C07).
    """
    varianti: list[Variante] = []
    viste: set[str] = set()
    tentativi = 0
    while len(varianti) < n:
        tentativi += 1
        if tentativi > max_tentativi:
            raise RuntimeError(f"Impossibile generare {n} varianti uniche dopo {max_tentativi} tentativi.")
        v = crea(rng, len(varianti) + 1)
        risp = normalizza(v.risposta)
        if not risp or risp in viste:
            continue
        if controlla_fuga and v.dati_pubblici is not None and risp in json_normalizzato(v.dati_pubblici):
            continue
        viste.add(risp)
        varianti.append(v)
    return varianti
