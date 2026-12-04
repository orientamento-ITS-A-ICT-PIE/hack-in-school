"""
Generatore automatico di sfide segnaposto per gli slot S01..S25 non ancora implementati.
"""
from __future__ import annotations

import random

from ..assegnazione import ALFABETO_CODICI
from ..modello import Sfida, Variante
from ..normalizza import normalizza

TITOLI_CATALOGO: dict[str, tuple[int, int, str, str]] = {
    "S01": (1, 0, "Profilo Social Violato", "web"),
    "S02": (1, 1, "Metadati Foto Rubata", "carta_qr"),
    "S03": (1, 2, "Chiave nel Sorgente", "web"),
    "S04": (1, 3, "Dominio Sospetto", "web"),
    "S05": (1, 4, "Geolocalizzazione Indizi", "carta_qr"),
    "S06": (2, 0, "Caccia al Phishing", "web"),
    "S07": (2, 1, "SMS Smishing", "carta_qr"),
    "S08": (2, 2, "Il Finto Tecnico", "web"),
    "S09": (2, 3, "Clone del Sito ITS", "web"),
    "S10": (2, 4, "Allegato Trappola", "carta_qr"),
    "S11": (3, 0, "Password dagli Indizi", "carta_qr"),
    "S12": (3, 1, "Crittografia a Griglia", "carta_qr"),
    "S13": (3, 2, "PIN della Cassaforte", "carta_qr"),
    "S14": (3, 3, "Log di Accesso", "web"),
    "S15": (3, 4, "Recupero Account", "carta_qr"),
    "S16": (4, 0, "Cifrario di Cesare", "carta_qr"),
    "S17": (4, 1, "Codice Binario / ASCII", "carta_qr"),
    "S18": (4, 2, "Cifrario Pigpen", "carta_qr"),
    "S19": (4, 3, "Base64 Intercettato", "web"),
    "S20": (4, 4, "Codice T9 Multi-Tap", "carta_qr"),
    "S21": (5, 0, "Acrostico nel Rapporto", "carta_qr"),
    "S22": (5, 1, "Cestino del Server", "web"),
    "S23": (5, 2, "Coordinate Pixel", "carta_qr"),
    "S24": (5, 3, "Cronologia Browser", "web"),
    "S25": (5, 4, "Frammenti di Log", "carta_qr"),
}


def crea_sfida_segnaposto(sfida_id: str, seed: str | int, n: int = 25) -> Sfida:
    """Costruisce una sfida segnaposto con N risposte `SNN-XXXX` distinte."""
    fase, indice_fase, titolo_base, tipo = TITOLI_CATALOGO[sfida_id]
    rng = random.Random(f"{seed}-segnaposto-{sfida_id}")

    risposte_usate: set[str] = set()
    varianti: list[Variante] = []

    for num in range(1, n + 1):
        while True:
            suffisso = "".join(rng.choice(ALFABETO_CODICI) for _ in range(4))
            risp = normalizza(f"{sfida_id}-{suffisso}")
            if risp not in risposte_usate:
                risposte_usate.add(risp)
                break

        varianti.append(
            Variante(
                numero=num,
                risposta=risp,
                formato=rf"^{sfida_id}-[A-Z0-9]{{4}}$",
                dati_pubblici={
                    "avviso": "Modulo in progettazione — usa il codice di test visualizzato.",
                    "codice_test": f"TEST-{num:02d}",
                },
                materiale_carta={
                    "istruzioni": f"[{sfida_id}] Segnaposto in progettazione (variante {num}).",
                },
            )
        )

    return Sfida(
        sfida_id=sfida_id,
        fase=fase,
        indice_fase=indice_fase,
        titolo=f"Sfida {sfida_id} — in progettazione ({titolo_base})",
        tipo=tipo,
        punti_base=100,
        bonus=(30, 20, 10),
        costi_aiuto=(15, 25, 40),
        aiuti=(
            "Aiuto livello 1: verifica il formato atteso della risposta.",
            "Aiuto livello 2: controlla tutti i campi mostrati nella scheda.",
            "Aiuto livello 3: sfida segnaposto di test.",
        ),
        segnaposto=True,
        varianti=tuple(varianti),
    )