"""
S11 — Password dagli Indizi (Fase 3 · Accesso, modalità Carta + QR).
Sul foglio cartaceo è descritto lo schema usato dal bersaglio per creare le
proprie password (NOME_ANIMALE + ANNO_IMPORTANTE). Il QR mostra gli indizi
personali della variante specifica.
"""
from __future__ import annotations

import random

from ..modello import Variante
from ..normalizza import normalizza

ANIMALI = [
    ("Birba", "un gatto soriano"),
    ("Rex", "un pastore tedesco"),
    ("Luna", "una gatta nera"),
    ("Milo", "un beagle"),
    ("Kira", "un husky"),
    ("Toby", "un bassotto"),
    ("Nala", "un labrador"),
    ("Leo", "un gatto rosso"),
    ("Zoe", "un jack russell"),
    ("Artù", "un golden retriever"),
    ("Maya", "un border collie"),
    ("Rocky", "un boxer"),
    ("Cleo", "una gatta siamese"),
    ("Thor", "un rottweiler"),
    ("Penny", "un cocker"),
]

EVENTI_ANNO = [
    ("diploma di terza media", list(range(2016, 2023))),
    ("primo concerto dal vivo", list(range(2017, 2025))),
    ("vittoria del torneo regionale", list(range(2015, 2024))),
    ("adozione del cucciolo", list(range(2014, 2024))),
    ("viaggio studio a Dublino", list(range(2018, 2025))),
]

SQUADRE_RUMORE = ["Novara", "Torino", "Juventus", "Milan", "Inter", "Pro Vercelli", "Atalanta"]
COLORI_RUMORE = ["blu elettrico", "verde menta", "nero opaco", "rosso rubino", "giallo ocra"]


class SfidaS11PasswordIndizi:
    sfida_id = "S11"
    fase = 3
    indice_fase = 0
    titolo = "Password dagli Indizi"
    tipo = "carta_qr"
    punti_base = 120
    bonus = (35, 25, 15)
    costi_aiuto = (15, 30, 45)
    aiuti = (
        "Molti utenti costruiscono password prevedibili unendo un affetto personale (come un animale) a un numero significativo.",
        "Leggi con attenzione la regola di composizione sul foglio cartaceo: servono solo due elementi, senza simboli né spazi.",
        "Unisci in maiuscolo il nome dell'animale domestico (senza accenti) seguito direttamente dalle 4 cifre dell'anno del ricordo PIÙ importante (l'altro anno è un'esca).",
    )
    segnaposto = False
    eccezione_anti_fuga = False
    motivo_eccezione = ""

    def genera(self, rng: random.Random, n: int = 25) -> list[Variante]:
        varianti: list[Variante] = []
        password_usate: set[str] = set()

        for num in range(1, n + 1):
            while True:
                nome_animale, razza = rng.choice(ANIMALI)
                (descrizione_evento, anni_possibili), (evento_esca, anni_esca) = rng.sample(EVENTI_ANNO, 2)
                anno = rng.choice(anni_possibili)
                anno_esca = rng.choice([a for a in anni_esca if a != anno])
                risposta = normalizza(f"{nome_animale}{anno}")
                if risposta not in password_usate:
                    password_usate.add(risposta)
                    break

            squadra = rng.choice(SQUADRE_RUMORE)
            colore = rng.choice(COLORI_RUMORE)
            numero_maglia = rng.randint(2, 99)

            indizi = [
                f"Compagno a quattro zampe: {razza} di nome {nome_animale}.",
                f"Ricordo più importante: {descrizione_evento} nell'anno {anno}.",
                # Esca: un secondo anno, ma NON è il ricordo più importante.
                f"Altro bel ricordo, ma meno importante: {evento_esca} nel {anno_esca}.",
                f"Tifa da sempre {squadra} (maglia preferita n. {numero_maglia}).",
                f"Colore preferito per gli accessori: {colore}.",
            ]
            rng.shuffle(indizi)

            varianti.append(
                Variante(
                    numero=num,
                    risposta=risposta,
                    formato=r"^[A-Z]{3,10}\d{4}$",
                    dati_pubblici={
                        "consegna": (
                            "Applica lo schema di generazione password riportato sul foglio cartaceo "
                            "agli appunti personali raccolti da OMBRA su questo bersaglio."
                        ),
                        "appunti_bersaglio": indizi,
                    },
                    materiale_carta={
                        "titolo_foglio": "S11 — ACCESSO: PROFILAZIONE PASSWORD",
                        "regola_fissa": (
                            "Dall'analisi delle precedenti violazioni, il bersaglio imposta sempre le "
                            "password concatenando: [NOME_ANIMALE_DOMESTICO] + [ANNO_RICORDO_PIU_IMPORTANTE] "
                            "(tutto attaccato, senza spazi né caratteri speciali)."
                        ),
                    },
                )
            )

        return varianti


SFIDA = SfidaS11PasswordIndizi()