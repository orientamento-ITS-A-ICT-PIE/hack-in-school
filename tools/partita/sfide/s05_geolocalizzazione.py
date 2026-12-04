"""
S05 — Geolocalizzazione Indizi (Fase 1 · Ricognizione, Carta + QR).

Sul foglio (uguale per tutti) c'è la mappa a griglia di un quartiere:
colonne A–H, righe 1–8, nord in alto, con 12 punti di riferimento.
Il QR mostra i movimenti di OMBRA ricostruiti dai messaggi intercettati:
un punto di partenza e 3–4 spostamenti in isolati. Risposta: la cella
d'arrivo (es. D6).

Ogni variante arriva in una cella diversa; i movimenti restano sempre
dentro la mappa. La soluzione è unica per costruzione.
"""
from __future__ import annotations

import random

from ..modello import Variante
from .comune import genera_uniche

COLONNE = "ABCDEFGH"
RIGHE = 8

# Punti di riferimento stampati sulla mappa: nome → (colonna 0..7, riga 1..8)
PUNTI: dict[str, tuple[int, int]] = {
    "Stazione": (1, 7), "Fontana": (3, 4), "Biblioteca": (6, 2), "Campo da basket": (0, 2),
    "Farmacia": (5, 6), "Edicola": (2, 1), "Ponte": (7, 5), "Pizzeria": (4, 8),
    "Chiesa": (4, 3), "Parcheggio": (1, 5), "Scuola": (6, 7), "Torre dell'acqua": (7, 1),
}

DIREZIONI = {"nord": (0, -1), "sud": (0, 1), "est": (1, 0), "ovest": (-1, 0)}


def cella(col: int, riga: int) -> str:
    return f"{COLONNE[col]}{riga}"


class SfidaS05Geolocalizzazione:
    sfida_id = "S05"
    fase = 1
    indice_fase = 4
    titolo = "Geolocalizzazione Indizi"
    tipo = "carta_qr"
    punti_base = 100
    bonus = (30, 20, 10)
    costi_aiuto = (15, 30, 45)
    aiuti = (
        "Trova sulla mappa il punto di partenza indicato nel messaggio e mettici sopra un dito.",
        "Nord è verso l'alto del foglio, sud verso il basso, est a destra, ovest a sinistra. Un isolato = una casella.",
        "Esegui gli spostamenti uno alla volta, nell'ordine scritto. La risposta è la lettera della colonna seguita dal numero della riga.",
    )
    segnaposto = False
    eccezione_anti_fuga = False
    motivo_eccezione = ""

    def genera(self, rng: random.Random, n: int = 25) -> list[Variante]:
        def crea(r: random.Random, numero: int) -> Variante:
            while True:
                partenza = r.choice(list(PUNTI))
                col, riga = PUNTI[partenza]
                mosse: list[str] = []
                ok = True
                ultima = None
                for _ in range(r.randint(3, 4)):
                    # niente due mosse sullo stesso asse di fila (es. nord poi sud): percorso più leggibile
                    ammesse = [d for d in DIREZIONI if ultima is None or DIREZIONI[d][0] * DIREZIONI[ultima][0] + DIREZIONI[d][1] * DIREZIONI[ultima][1] == 0]
                    nome_dir = r.choice(ammesse)
                    ultima = nome_dir
                    passi = r.randint(1, 3)
                    dc, dr = DIREZIONI[nome_dir]
                    col, riga = col + dc * passi, riga + dr * passi
                    if not (0 <= col < len(COLONNE) and 1 <= riga <= RIGHE):
                        ok = False
                        break
                    mosse.append(f"{passi} isolat{'o' if passi == 1 else 'i'} verso {nome_dir}")
                if ok and (col, riga) != PUNTI[partenza]:
                    break
            return Variante(
                numero=numero,
                risposta=cella(col, riga),
                formato=r"^[A-H][1-8]$",
                dati_pubblici={
                    "consegna": (
                        "Abbiamo ricostruito gli spostamenti di OMBRA dai suoi messaggi. "
                        "Seguili sulla mappa del foglio: in quale casella si è fermato?"
                    ),
                    "partenza": partenza,
                    "spostamenti": mosse,
                },
                materiale_carta={
                    "titolo_foglio": "S05 — RICOGNIZIONE: GEOLOCALIZZAZIONE",
                    "istruzioni": "Mappa a griglia: colonne A–H, righe 1–8. Nord in alto. Un isolato = una casella.",
                    "punti_di_riferimento": {nome: cella(c, rr) for nome, (c, rr) in PUNTI.items()},
                },
            )

        return genera_uniche(rng, n, crea)


SFIDA = SfidaS05Geolocalizzazione()
