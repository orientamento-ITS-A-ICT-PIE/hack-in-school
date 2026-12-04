"""
S15 — Recupero Account (Fase 3 · Accesso, Carta + QR).

OMBRA vuole entrare in un account usando il "recupero password", che
chiede la risposta alla domanda di sicurezza: "In quale città sei nato/a?".
Il QR mostra i post pubblici della vittima: diverse città sono citate per
nome (vacanze, università, concerti), ma la città di nascita è indicata
solo attraverso un suo simbolo (es. "la Mole"). Sul foglio (uguale per
tutti) c'è la tabella città → simbolo. C'è anche un post-esca con il
simbolo di un'altra città. Risposta: la città di nascita.

Il nome della città-risposta non compare mai nei dati pubblici.
"""
from __future__ import annotations

import random

from ..modello import Variante
from ..normalizza import normalizza
from .comune import NOMI, genera_uniche

SIMBOLI: dict[str, str] = {
    "Torino": "la Mole Antonelliana", "Milano": "la Madonnina sul Duomo", "Roma": "il Colosseo",
    "Pisa": "la Torre pendente", "Venezia": "il Ponte di Rialto", "Firenze": "il Ponte Vecchio",
    "Napoli": "il Vesuvio", "Verona": "l'Arena", "Genova": "la Lanterna", "Bologna": "le Due Torri",
    "Novara": "la Cupola di San Gaudenzio", "Siena": "Piazza del Campo e il Palio", "Catania": "l'Etna",
    "Matera": "i Sassi", "Assisi": "la Basilica di San Francesco", "Aosta": "l'Arco di Augusto",
    "Bergamo": "la Città Alta", "Ivrea": "la Battaglia delle Arance", "Cremona": "il Torrazzo e i suoi violini",
    "Modena": "la Ghirlandina", "Trieste": "Piazza Unità d'Italia sul mare", "Alba": "il tartufo bianco",
    "Pavia": "la Certosa", "Bari": "la Basilica di San Nicola", "Cagliari": "il Bastione di Saint Remy",
    "Lecce": "Piazza Sant'Oronzo",
}
TABELLA_CARTA = {citta: simbolo for citta, simbolo in SIMBOLI.items()}


class SfidaS15RecuperoAccount:
    sfida_id = "S15"
    fase = 3
    indice_fase = 4
    titolo = "Recupero Account"
    tipo = "carta_qr"
    punti_base = 110
    bonus = (30, 20, 10)
    costi_aiuto = (15, 30, 45)
    aiuti = (
        "La domanda di sicurezza chiede la città di NASCITA: cerca il post in cui la persona parla di dove è nata.",
        "Le città scritte per nome nei post sono vacanze, studio o concerti: non sono la risposta.",
        "Il post giusto cita solo un simbolo della città. Cercalo nella tabella del foglio per trovare il nome.",
    )
    segnaposto = False
    eccezione_anti_fuga = False
    motivo_eccezione = ""

    def genera(self, rng: random.Random, n: int = 25) -> list[Variante]:
        nascite = rng.sample(list(SIMBOLI), n)

        def crea(r: random.Random, numero: int) -> Variante:
            nascita = nascite[numero - 1]
            altre = r.sample([c for c in SIMBOLI if c != nascita], 4)
            post = [
                {"testo": f"Oggi torno nella città dove sono nato: non vedo l'ora di rivedere {SIMBOLI[nascita]}! 🏠"},
                {"testo": f"Weekend di vacanza a {altre[0]}, che spettacolo 😍"},
                {"testo": f"Primo giorno di università a {altre[1]}, si parte!"},
                {"testo": f"Concerto pazzesco ieri sera a {altre[2]} 🎸"},
                {"testo": f"Gita di classe: finalmente ho visto {SIMBOLI[altre[3]]} dal vivo 📸"},
            ]
            r.shuffle(post)
            for i, p in enumerate(post):
                p["data"] = f"{r.randint(1, 28):02d}/{(i % 12) + 1:02d}/2026"
            return Variante(
                numero=numero,
                risposta=normalizza(nascita),
                formato=r"^[A-Z ]{3,20}$",
                dati_pubblici={
                    "consegna": (
                        f"OMBRA vuole recuperare la password di {r.choice(NOMI)}. La domanda di sicurezza è: "
                        "'In quale città sei nato/a?'. Trova la risposta nei suoi post pubblici."
                    ),
                    "domanda_sicurezza": "In quale città sei nato/a?",
                    "post": post,
                },
                materiale_carta={
                    "titolo_foglio": "S15 — ACCESSO: RECUPERO ACCOUNT",
                    "tabella_citta_simboli": TABELLA_CARTA,
                },
            )

        return genera_uniche(rng, n, crea)


SFIDA = SfidaS15RecuperoAccount()
