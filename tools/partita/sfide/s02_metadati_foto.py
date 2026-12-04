"""
S02 — Metadati Foto Rubata (Fase 1 · Ricognizione, Carta + QR).

Il QR mostra i metadati (EXIF) di 6 foto trovate su un account compromesso:
data, ora, modello del telefono e coordinate GPS. Cinque foto vengono dallo
stesso telefono; una sola è stata scattata con un telefono diverso: è quella
di OMBRA. Le coordinate vanno confrontate con la tabella delle località
stampata sul foglio (uguale per tutti). Risposta: il nome della località.

La risposta NON compare nei dati pubblici (ci sono solo coordinate).
"""
from __future__ import annotations

import random

from ..modello import Variante
from ..normalizza import normalizza
from .comune import genera_uniche

# Tabella stampata sul foglio: località → coordinate (valori di gioco, approssimati).
LOCALITA: list[tuple[str, float, float]] = [
    ("Novara", 45.45, 8.62), ("Vercelli", 45.32, 8.42), ("Biella", 45.57, 8.05),
    ("Verbania", 45.92, 8.55), ("Domodossola", 46.12, 8.29), ("Arona", 45.76, 8.56),
    ("Borgomanero", 45.70, 8.46), ("Oleggio", 45.60, 8.64), ("Trecate", 45.43, 8.74),
    ("Galliate", 45.48, 8.70), ("Romagnano Sesia", 45.63, 8.39), ("Gozzano", 45.75, 8.44),
    ("Omegna", 45.88, 8.41), ("Stresa", 45.88, 8.53), ("Cameri", 45.50, 8.66),
    ("Varallo", 45.82, 8.26), ("Santhia", 45.37, 8.17), ("Trino", 45.19, 8.30),
    ("Casale Monferrato", 45.13, 8.45), ("Chivasso", 45.19, 7.89), ("Ivrea", 45.47, 7.88),
    ("Torino", 45.07, 7.69), ("Asti", 44.90, 8.21), ("Alessandria", 44.91, 8.61),
    ("Cuneo", 44.39, 7.55), ("Mortara", 45.25, 8.74), ("Vigevano", 45.32, 8.86),
]

TELEFONI = [
    "Galaxy S23", "iPhone 14", "Pixel 8", "Redmi Note 12", "Moto G84",
    "iPhone 13 mini", "Galaxy A54", "Xperia 10 V", "OnePlus 11", "Nothing Phone 2",
]

TABELLA_CARTA = [f"{nome}: {lat:.2f} N, {lon:.2f} E" for nome, lat, lon in LOCALITA]


class SfidaS02MetadatiFoto:
    sfida_id = "S02"
    fase = 1
    indice_fase = 1
    titolo = "Metadati Foto Rubata"
    tipo = "carta_qr"
    punti_base = 100
    bonus = (30, 20, 10)
    costi_aiuto = (15, 30, 45)
    aiuti = (
        "Ogni foto porta con sé dati nascosti (EXIF): quando, con quale telefono e dove è stata scattata.",
        "Confronta il modello di telefono delle 6 foto: cinque sono uguali, una no. È quella che ti interessa.",
        "Prendi le coordinate GPS della foto 'diversa' e cercale nella tabella delle località sul foglio.",
    )
    segnaposto = False
    eccezione_anti_fuga = False
    motivo_eccezione = ""

    def genera(self, rng: random.Random, n: int = 25) -> list[Variante]:
        # Ogni variante ha una località-risposta diversa: le scegliamo in anticipo.
        destinazioni = rng.sample(LOCALITA, n)

        def crea(r: random.Random, numero: int) -> Variante:
            nome, lat, lon = destinazioni[numero - 1]
            tel_bersaglio, tel_ombra = r.sample(TELEFONI, 2)
            altre = r.sample([l for l in LOCALITA if l[0] != nome], 5)
            foto = []
            for i, (_, la, lo) in enumerate(altre):
                foto.append({
                    "file": f"IMG_{r.randint(1000, 9999)}.jpg",
                    "data": f"{r.randint(1, 28):02d}/{r.randint(1, 12):02d}/2026",
                    "ora": f"{r.randint(7, 22):02d}:{r.randint(0, 59):02d}",
                    "dispositivo": tel_bersaglio,
                    "gps": f"{la:.2f} N, {lo:.2f} E",
                })
            foto.append({
                "file": f"IMG_{r.randint(1000, 9999)}.jpg",
                "data": f"{r.randint(1, 28):02d}/{r.randint(1, 12):02d}/2026",
                "ora": f"{r.randint(0, 5):02d}:{r.randint(0, 59):02d}",
                "dispositivo": tel_ombra,
                "gps": f"{lat:.2f} N, {lon:.2f} E",
            })
            r.shuffle(foto)
            return Variante(
                numero=numero,
                risposta=normalizza(nome),
                formato=r"^[A-Z ]{3,25}$",
                dati_pubblici={
                    "consegna": (
                        "Queste 6 foto vengono da un account violato. Una non è come le altre: "
                        "è stata scattata da OMBRA. In quale località? Usa la tabella sul foglio."
                    ),
                    "foto": foto,
                },
                materiale_carta={
                    "titolo_foglio": "S02 — RICOGNIZIONE: METADATI FOTO",
                    "istruzioni": "Le coordinate GPS di ogni foto corrispondono a una località della tabella.",
                    "tabella_localita": TABELLA_CARTA,
                },
            )

        return genera_uniche(rng, n, crea)


SFIDA = SfidaS02MetadatiFoto()
