"""
S01 — Profilo Social Violato (Fase 1 · Ricognizione, modalità Web).
Lo studente analizza i post di un profilo social simulato e individua il post
del 18° compleanno ("18 anni oggi"), sottraendo 18 anni alla data del post
per ottenere la data di nascita nel formato GGMMAAAA.
"""
from __future__ import annotations

import random

from ..modello import Variante
from ..normalizza import normalizza

NOMI = [
    "Luca", "Sofia", "Matteo", "Giulia", "Lorenzo", "Chiara", "Davide", "Alice",
    "Marco", "Elena", "Andrea", "Sara", "Simone", "Martina", "Federico", "Giorgia",
    "Alessandro", "Beatrice", "Gabriele", "Noemi", "Riccardo", "Aurora", "Tommaso",
    "Greta", "Edoardo", "Camilla", "Nicolò", "Vittoria", "Filippo", "Emma",
]

COGNOMI = [
    "Rinaldi", "Moretti", "Conti", "De Luca", "Mancini", "Barbieri", "Fontana",
    "Santoro", "Mariani", "Ruggiero", "Lombardi", "Caruso", "Ferrara", "Galli",
    "Martini", "Leone", "Longo", "Gentile", "Martinelli", "Vitale", "Serra",
    "Coppola", "De Santis", "Marchetti", "Parisi", "Villa", "Conte", "Ferraro",
]

CITTA = ["Novara", "Torino", "Biella", "Vercelli", "Asti", "Cuneo", "Alessandria", "Verbania"]

INTERESSI = [
    "Fotografia urbana e trekking",
    "Basket, musica indie e caffè",
    "Gaming retro e mountain bike",
    "Chitarra acustica e viaggi in treno",
    "Nuoto agonistico e serie sci-fi",
]

POST_RUMORE = [
    ("12/02/2025", "Finalmente venerdì! Weekend lungo in montagna con gli amici 🏔️"),
    ("28/03/2025", "Primo allenamento all'aperto della stagione, che fatica!"),
    ("19/06/2025", "Tramonto spettacolare sul lago prima degli esami 🌅"),
    ("04/09/2025", "Si ricomincia! Nuovo zaino e mille progetti per quest'anno."),
    ("15/11/2025", "Serata pizza e giochi da tavolo: imbattibile come sempre 🍕"),
    ("22/01/2026", "Neve fuori dalla finestra e cioccolata calda, perfezione."),
]


POST_TRAPPOLA = [
    (15, "alla mia sorellina"), (16, "al mio cugino preferito"), (14, "al mio fratellino"),
    (17, "alla mia migliore amica"), (21, "al mio capitano di squadra"),
]


class SfidaS01ProfiloSocial:
    sfida_id = "S01"
    fase = 1
    indice_fase = 0
    titolo = "Profilo Social Violato"
    tipo = "web"
    punti_base = 100
    bonus = (30, 20, 10)
    costi_aiuto = (15, 25, 40)
    aiuti = (
        "Scorri tutti i post: cerca quello in cui è il PROPRIETARIO del profilo a compiere gli anni, non qualcun altro.",
        "Se un post dice '18 anni oggi', l'anno di nascita si ottiene sottraendo 18 all'anno di pubblicazione del post.",
        "Scrivi la data di nascita come 8 cifre consecutive, senza barre né spazi: prima il giorno (2 cifre), poi il mese (2), poi l'anno (4).",
    )
    segnaposto = False
    eccezione_anti_fuga = False
    motivo_eccezione = ""

    def genera(self, rng: random.Random, n: int = 25) -> list[Variante]:
        varianti: list[Variante] = []
        date_nascita_usate: set[str] = set()
        persone_usate: set[str] = set()

        for num in range(1, n + 1):
            # Genera una data di nascita univoca (anni 2005..2008) e calcola la data del 18° compleanno
            while True:
                giorno = rng.randint(1, 28)
                mese = rng.randint(1, 12)
                anno_nascita = rng.randint(2005, 2008)
                risposta = normalizza(f"{giorno:02d}{mese:02d}{anno_nascita}")
                if risposta not in date_nascita_usate:
                    date_nascita_usate.add(risposta)
                    break

            anno_post_18 = anno_nascita + 18
            data_post_18 = f"{giorno:02d}/{mese:02d}/{anno_post_18}"

            while True:
                nome = rng.choice(NOMI)
                cognome = rng.choice(COGNOMI)
                completo = f"{nome} {cognome}"
                if completo not in persone_usate:
                    persone_usate.add(completo)
                    break

            handle = f"@{nome.lower()}.{cognome.lower().replace(' ', '')}{rng.randint(10, 99)}"
            citta = rng.choice(CITTA)
            bio = f"{rng.choice(INTERESSI)} · {citta}"

            # 4 post di contorno + 1 post "trappola" sul compleanno di un'altra persona
            # + il post del 18° compleanno. I like sono nello stesso intervallo per tutti:
            # il post giusto non deve distinguersi per popolarità.
            scelti = rng.sample(POST_RUMORE, 4)
            posts = [
                {"data": d, "testo": t, "likes": rng.randint(20, 160)}
                for d, t in scelti
            ]
            eta_trappola, chi_trappola = rng.choice(POST_TRAPPOLA)
            posts.append({
                "data": f"{rng.randint(1, 28):02d}/{rng.randint(1, 12):02d}/2025",
                "testo": f"Auguri {chi_trappola}! {eta_trappola} anni oggi, sei il top 🎈",
                "likes": rng.randint(20, 160),
            })
            posts.append({
                "data": data_post_18,
                "testo": "18 anni oggi! Finalmente maggiorenne, grazie a tutti per gli auguri 🎂🎉",
                "likes": rng.randint(20, 160),
            })
            rng.shuffle(posts)

            varianti.append(
                Variante(
                    numero=num,
                    risposta=risposta,
                    formato=r"^\d{8}$",
                    dati_pubblici={
                        "consegna": (
                            "Analizza il profilo social intercettato da OMBRA e ricava la data di "
                            "nascita completa del bersaglio nel formato GGMMAAAA (8 cifre)."
                        ),
                        "profilo": {
                            "nome_completo": completo,
                            "handle": handle,
                            "citta": citta,
                            "bio": bio,
                            "posts": posts,
                        },
                    },
                    materiale_carta={
                        "titolo_foglio": "S01 — RICOGNIZIONE OSINT: PROFILO SOCIAL",
                        "istruzioni": (
                            "Inquadra il QR della tua squadra per aprire il profilo social intercettato. "
                            "Analizza i post pubblici e calcola la data di nascita nel formato GGMMAAAA."
                        ),
                    },
                )
            )

        return varianti


SFIDA = SfidaS01ProfiloSocial()