"""
S23 — Coordinate Pixel (Fase 5 · Tracce Nascoste, Carta + QR).

Sul foglio (uguale per tutti) c'è una griglia vuota di 15 colonne (A–O)
e 7 righe (1–7), come un'immagine di 105 pixel. Il QR mostra l'elenco,
in ordine sparso, delle caselle da annerire (es. C4). Colorandole appare
un numero di 4 cifre. Risposta: le 4 cifre.
"""
from __future__ import annotations

import random

from ..modello import Variante
from .comune import genera_uniche

COLONNE = "ABCDEFGHIJKLMNO"

# Font 3×5 delle cifre (1 = pixel acceso)
FONT = {
    "0": ["111", "101", "101", "101", "111"],
    "1": ["010", "110", "010", "010", "111"],
    "2": ["111", "001", "111", "100", "111"],
    "3": ["111", "001", "111", "001", "111"],
    "4": ["101", "101", "111", "001", "001"],
    "5": ["111", "100", "111", "001", "111"],
    "6": ["111", "100", "111", "101", "111"],
    "7": ["111", "001", "010", "010", "010"],
    "8": ["111", "101", "111", "101", "111"],
    "9": ["111", "101", "111", "001", "111"],
}
COLONNA_INIZIO = [0, 4, 8, 12]  # 4 cifre larghe 3, con 1 colonna di spazio
RIGA_INIZIO = 2                 # righe 2..6, la 1 e la 7 restano vuote


def pixel_accesi(numero: str) -> list[str]:
    celle = []
    for pos, cifra in enumerate(numero):
        for dr, riga in enumerate(FONT[cifra]):
            for dc, bit in enumerate(riga):
                if bit == "1":
                    celle.append(f"{COLONNE[COLONNA_INIZIO[pos] + dc]}{RIGA_INIZIO + dr}")
    return celle


class SfidaS23CoordinatePixel:
    sfida_id = "S23"
    fase = 5
    indice_fase = 2
    titolo = "Coordinate Pixel"
    tipo = "carta_qr"
    punti_base = 100
    bonus = (30, 20, 10)
    costi_aiuto = (15, 30, 45)
    aiuti = (
        "Ogni coordinata è lettera della colonna + numero della riga, come a battaglia navale.",
        "Annerisci sul foglio tutte le caselle dell'elenco, una per una. Dividetevi l'elenco per fare prima.",
        "Quando hai finito, guarda la griglia da lontano: compaiono 4 cifre una accanto all'altra.",
    )
    segnaposto = False
    eccezione_anti_fuga = False
    motivo_eccezione = ""

    def genera(self, rng: random.Random, n: int = 25) -> list[Variante]:
        def crea(r: random.Random, numero: int) -> Variante:
            cifre = "".join(r.choice("0123456789") for _ in range(4))
            celle = pixel_accesi(cifre)
            r.shuffle(celle)
            return Variante(
                numero=numero,
                risposta=cifre,
                formato=r"^\d{4}$",
                dati_pubblici={
                    "consegna": "OMBRA ha trasformato un'immagine in un elenco di coordinate. Annerisci le caselle sulla griglia del foglio.",
                    "caselle_da_annerire": celle,
                },
                materiale_carta={
                    "titolo_foglio": "S23 — TRACCE NASCOSTE: COORDINATE PIXEL",
                    "griglia": "15 colonne (A–O) × 7 righe (1–7), caselle vuote da annerire.",
                },
            )

        return genera_uniche(rng, n, crea)


SFIDA = SfidaS23CoordinatePixel()
