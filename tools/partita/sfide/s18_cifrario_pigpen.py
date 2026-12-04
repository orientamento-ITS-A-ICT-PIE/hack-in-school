"""
S18 — Cifrario Pigpen (Fase 4 · Messaggi Segreti, Carta + QR).

Sul foglio (uguale per tutti) c'è la chiave del cifrario Pigpen ("dei
massoni"): due griglie tipo tris (A–I senza punto, J–R con punto) e due
croci a X (S–V senza punto, W–Z con punto). Il QR mostra una sequenza di
simboli, disegnati dalla pagina a partire da una descrizione geometrica.
Risposta: la parola (5–6 lettere).

Descrizione di un simbolo nei dati pubblici:
  griglia: {"tipo": "griglia", "lati": [...lati disegnati...], "punto": bool}
  croce:   {"tipo": "croce", "apertura": "alto|destra|basso|sinistra", "punto": bool}
I lati usano codici brevi (N, E, S, O) per non creare parole leggibili nel JSON.
"""
from __future__ import annotations

import random

from ..modello import Variante
from .comune import genera_uniche

PAROLE = [
    "SEGRETO", "CODICE", "SPIA", "RIFUGIO", "CAMPANA", "CIFRATO", "NASCOSTO",
    "ENIGMA", "TESORO", "MAPPA", "ARCHIVIO", "SIGILLO", "LUCCHETTO", "CRIPTA", "ORACOLO",
    "LABIRINTO", "SCRIGNO", "GUARDIA", "PORTALE", "TORRE", "FORZIERE", "SENTINELLA", "VELO",
    "PERGAMENA", "INCHIOSTRO", "MASCHERA", "ALLARME",
]


def simbolo(lettera: str) -> dict:
    i = ord(lettera) - ord("A")
    if i < 18:  # A..R: griglie
        punto = i >= 9
        pos = i % 9
        r, c = divmod(pos, 3)
        lati = []
        if r > 0:
            lati.append("N")
        if c < 2:
            lati.append("E")
        if r < 2:
            lati.append("S")
        if c > 0:
            lati.append("O")
        return {"tipo": "griglia", "lati": lati, "punto": punto}
    j = i - 18  # S..Z: croci
    punto = j >= 4
    apertura = ["N", "O", "E", "S"][j % 4]
    return {"tipo": "croce", "apertura": apertura, "punto": punto}


CHIAVE_CARTA = {chr(ord("A") + k): simbolo(chr(ord("A") + k)) for k in range(26)}


class SfidaS18CifrarioPigpen:
    sfida_id = "S18"
    fase = 4
    indice_fase = 2
    titolo = "Cifrario Pigpen"
    tipo = "carta_qr"
    punti_base = 100
    bonus = (30, 20, 10)
    costi_aiuto = (15, 30, 45)
    aiuti = (
        "Ogni simbolo è un pezzo di una delle 4 figure del foglio: due griglie da tris e due croci a X.",
        "Guarda la forma (quali lati ha) e se c'è il puntino: il puntino ti dice se usare la seconda griglia o la seconda croce.",
        "Trova la casella con la stessa forma nella chiave e scrivi la lettera che contiene. Una lettera per simbolo.",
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
                formato=r"^[A-Z]{4,10}$",
                dati_pubblici={
                    "consegna": "OMBRA ha lasciato questo messaggio in simboli antichi. Decifralo con la chiave del foglio.",
                    "simboli": [simbolo(c) for c in parola],
                },
                materiale_carta={
                    "titolo_foglio": "S18 — MESSAGGI SEGRETI: CIFRARIO PIGPEN",
                    "chiave": "Due griglie da tris (A–I, J–R con punto) e due croci a X (S–V, W–Z con punto).",
                    "chiave_tecnica": CHIAVE_CARTA,
                },
            )

        return genera_uniche(rng, n, crea)


SFIDA = SfidaS18CifrarioPigpen()
