"""
S17 — Codice Binario / ASCII (Fase 4 · Messaggi Segreti, Carta + QR).

Sul foglio (uguale per tutti) c'è la tabella ASCII delle lettere
maiuscole A–Z con il loro codice binario a 8 bit. Il QR mostra 5 byte
intercettati. Risposta: la parola di 5 lettere.
"""
from __future__ import annotations

import random

from ..modello import Variante
from .comune import genera_uniche

PAROLE = [
    "VIRUS", "CLOUD", "PROXY", "TOKEN", "ADMIN", "LOGIN", "EMAIL", "MOUSE", "BADGE", "FIBRA",
    "PIXEL", "LASER", "RADAR", "ROBOT", "DRONE", "MODEM", "CACHE", "PORTA", "QUERY", "DEBUG",
    "STACK", "ARRAY", "LINUX", "SHELL", "PATCH", "SCUDO", "TASTO", "CODEC",
]

TABELLA_ASCII = {chr(c): format(c, "08b") for c in range(ord("A"), ord("Z") + 1)}


class SfidaS17CodiceBinario:
    sfida_id = "S17"
    fase = 4
    indice_fase = 1
    titolo = "Codice Binario / ASCII"
    tipo = "carta_qr"
    punti_base = 100
    bonus = (30, 20, 10)
    costi_aiuto = (15, 30, 45)
    aiuti = (
        "I computer scrivono ogni lettera come una sequenza di 8 zeri e uno (un byte).",
        "Ogni gruppo di 8 cifre del messaggio corrisponde a UNA lettera: cerca il gruppo identico nella tabella del foglio.",
        "Tutte le maiuscole iniziano con 010: guarda soprattutto le ultime 5 cifre per trovarle più in fretta.",
    )
    segnaposto = False
    eccezione_anti_fuga = False
    motivo_eccezione = ""

    def genera(self, rng: random.Random, n: int = 25) -> list[Variante]:
        parole = rng.sample(PAROLE, n)

        def crea(r: random.Random, numero: int) -> Variante:
            parola = parole[numero - 1]
            return Variante(
                numero=numero,
                risposta=parola,
                formato=r"^[A-Z]{5}$",
                dati_pubblici={
                    "consegna": "Abbiamo intercettato 5 byte trasmessi da OMBRA. Traducili in lettere con la tabella del foglio.",
                    "byte": [TABELLA_ASCII[c] for c in parola],
                },
                materiale_carta={
                    "titolo_foglio": "S17 — MESSAGGI SEGRETI: CODICE BINARIO",
                    "tabella_ascii": TABELLA_ASCII,
                },
            )

        return genera_uniche(rng, n, crea)


SFIDA = SfidaS17CodiceBinario()
