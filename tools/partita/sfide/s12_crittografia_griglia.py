"""
S12 — Crittografia a Griglia (Fase 3 · Accesso, Carta + QR).

Sul foglio (uguale per tutti) c'è una "griglia di Cardano": una maschera
5×5 con 6 caselle forate. Il QR mostra una griglia 5×5 di lettere.
Sovrapponendo idealmente la maschera e leggendo le lettere sotto i fori
riga per riga, da sinistra a destra, si ottiene una parola di 6 lettere.
"""
from __future__ import annotations

import random

from ..modello import Variante
from .comune import genera_uniche

# Fori della maschera (riga, colonna), già in ordine di lettura.
FORI = [(0, 1), (1, 3), (2, 0), (2, 4), (3, 2), (4, 1)]

PAROLE = [
    "SERVER", "ROUTER", "BACKUP", "CODICE", "CHIAVE", "PIRATA", "TROJAN", "COOKIE",
    "SOCKET", "PACKET", "KERNEL", "DOMAIN", "BOTNET", "SCRIPT", "MODULO", "SCHEDA",
    "HACKER", "CLIENT", "SWITCH", "PLUGIN", "LOGGER", "SPIDER", "CRYPTO", "BINARI",
    "FILTRO", "UTENTE", "SCHEMA", "CAMERA",
]

LETTERE = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

MASCHERA_CARTA = [
    "".join("■" if (r, c) in FORI else "□" for c in range(5)) for r in range(5)
]


class SfidaS12CrittografiaGriglia:
    sfida_id = "S12"
    fase = 3
    indice_fase = 1
    titolo = "Crittografia a Griglia"
    tipo = "carta_qr"
    punti_base = 110
    bonus = (30, 20, 10)
    costi_aiuto = (15, 30, 45)
    aiuti = (
        "La maschera sul foglio ha la stessa forma della griglia sullo schermo: 5 righe e 5 colonne.",
        "Le caselle nere della maschera sono i 'fori': solo le lettere che stanno in quelle posizioni contano.",
        "Leggi le lettere sotto i fori riga per riga, da sinistra a destra, dall'alto in basso: ottieni una parola di 6 lettere.",
    )
    segnaposto = False
    eccezione_anti_fuga = False
    motivo_eccezione = ""

    def genera(self, rng: random.Random, n: int = 25) -> list[Variante]:
        parole = rng.sample(PAROLE, n)

        def crea(r: random.Random, numero: int) -> Variante:
            parola = parole[numero - 1]
            griglia = [[r.choice(LETTERE) for _ in range(5)] for _ in range(5)]
            for (riga, col), lettera in zip(FORI, parola):
                griglia[riga][col] = lettera
            return Variante(
                numero=numero,
                risposta=parola,
                formato=r"^[A-Z]{6}$",
                dati_pubblici={
                    "consegna": "OMBRA ha nascosto una parola in questa griglia. Usa la maschera del foglio per leggerla.",
                    "griglia": [" ".join(riga) for riga in griglia],
                },
                materiale_carta={
                    "titolo_foglio": "S12 — ACCESSO: CRITTOGRAFIA A GRIGLIA",
                    "maschera": MASCHERA_CARTA,
                    "istruzioni": "■ = foro. Leggi le lettere che cadono nei fori, riga per riga, da sinistra a destra.",
                },
            )

        return genera_uniche(rng, n, crea)


SFIDA = SfidaS12CrittografiaGriglia()
