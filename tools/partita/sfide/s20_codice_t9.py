"""
S20 — Codice T9 / Tastierino (Fase 4 · Messaggi Segreti, Carta + QR).

Sul foglio (uguale per tutti) c'è il tastierino dei vecchi cellulari e la
regola della "pressione multipla": premere 2 una volta = A, due volte = B,
tre volte = C. Il QR mostra la sequenza di tasti premuti da OMBRA, con
uno spazio tra una lettera e l'altra. Risposta: la parola.
"""
from __future__ import annotations

import random

from ..modello import Variante
from .comune import genera_uniche

TASTI = {"2": "ABC", "3": "DEF", "4": "GHI", "5": "JKL", "6": "MNO", "7": "PQRS", "8": "TUV", "9": "WXYZ"}
LETTERA_A_TASTI = {l: k * (i + 1) for k, lettere in TASTI.items() for i, l in enumerate(lettere)}

PAROLE = [
    "PASSWORD", "ACCESSO", "SEGNALE", "TELEFONO", "MEMORIA", "CONTATTO", "NUMERO", "RUBRICA",
    "SQUILLO", "ANTENNA", "RICARICA", "SUONERIA", "TASTIERA", "BATTERIA", "CHIAMATA", "VIBRAZIONE",
    # Niente "CODICE": è già nel titolo della sfida (risposta indovinabile)
    "DISPLAY", "SCHERMO", "SIGNAL", "PROFILO", "AGENDA", "SVEGLIA", "NOTIFICA", "GALLERIA",
    "CAMERA", "VOLUME", "BLOCCO",
]


class SfidaS20CodiceT9:
    sfida_id = "S20"
    fase = 4
    indice_fase = 4
    titolo = "Codice T9 Multi-Tap"
    tipo = "carta_qr"
    punti_base = 100
    bonus = (30, 20, 10)
    costi_aiuto = (15, 30, 45)
    aiuti = (
        "Ogni gruppo di cifre separato da uno spazio è UNA lettera.",
        "La cifra ti dice il tasto, quante volte è ripetuta ti dice quale lettera di quel tasto: 777 = terza lettera del tasto 7 = R.",
        "Attenzione ai tasti 7 e 9: hanno 4 lettere. 7777 = S, 9999 = Z.",
    )
    segnaposto = False
    eccezione_anti_fuga = False
    motivo_eccezione = ""

    def genera(self, rng: random.Random, n: int = 25) -> list[Variante]:
        parole = rng.sample([p for p in PAROLE if len(p) <= 9], n)

        def crea(r: random.Random, numero: int) -> Variante:
            parola = parole[numero - 1]
            return Variante(
                numero=numero,
                risposta=parola,
                formato=r"^[A-Z]{5,10}$",
                dati_pubblici={
                    "consegna": "OMBRA ha digitato un messaggio su un vecchio cellulare. Ecco i tasti premuti: ricostruisci la parola.",
                    "tasti_premuti": " ".join(LETTERA_A_TASTI[c] for c in parola),
                },
                materiale_carta={
                    "titolo_foglio": "S20 — MESSAGGI SEGRETI: CODICE T9",
                    "tastierino": TASTI,
                    "regola": "Pressione multipla: 2 = A, 22 = B, 222 = C. Lo spazio separa le lettere.",
                },
            )

        return genera_uniche(rng, n, crea)


SFIDA = SfidaS20CodiceT9()
