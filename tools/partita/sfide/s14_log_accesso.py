"""
S14 — Log di Accesso (Fase 3 · Accesso, Web).

La pagina mostra il registro dei tornelli di una giornata: circa 30 righe
con ora, numero di badge, reparto e porta. L'accesso è consentito dalle
07:00 alle 19:30; la Vigilanza può entrare a qualsiasi ora. Esattamente
un badge NON di vigilanza è entrato fuori orario: è quello clonato da
OMBRA. Ci sono esche (ingressi alle 07:02 o alle 19:28, vigilanza
notturna). Risposta: il numero di badge (es. B4821).

Sfida "trova il dato": eccezione dichiarata al controllo anti-fuga.
"""
from __future__ import annotations

import random

from ..modello import Variante
from .comune import genera_uniche

REPARTI = ["Amministrazione", "Laboratori", "Segreteria", "Didattica", "Magazzino", "Direzione"]
PORTE = ["Ingresso principale", "Ingresso laboratori", "Carico merci", "Uscita di sicurezza"]


def orario(minuti: int) -> str:
    return f"{minuti // 60:02d}:{minuti % 60:02d}"


class SfidaS14LogAccesso:
    sfida_id = "S14"
    fase = 3
    indice_fase = 3
    titolo = "Log di Accesso"
    tipo = "web"
    punti_base = 100
    bonus = (30, 20, 10)
    costi_aiuto = (15, 30, 45)
    aiuti = (
        "Leggi la regola nella consegna: accessi consentiti solo dalle 07:00 alle 19:30, tranne per la Vigilanza.",
        "Scorri la colonna degli orari e segna tutti gli ingressi prima delle 07:00 o dopo le 19:30.",
        "Tra quelli segnati, togli la Vigilanza: ne resta uno solo. La risposta è il suo numero di badge.",
    )
    segnaposto = False
    eccezione_anti_fuga = True
    motivo_eccezione = "Sfida trova-il-dato: il badge corretto è una riga tra ~30, scelto incrociando orario e reparto."

    def genera(self, rng: random.Random, n: int = 25) -> list[Variante]:
        def crea(r: random.Random, numero: int) -> Variante:
            badge = [f"B{x}" for x in r.sample(range(1000, 10000), 30)]
            righe = []
            for b in badge[:24]:  # ingressi normali
                righe.append({"ora": orario(r.randint(7 * 60 + 5, 19 * 60 + 25)), "badge": b,
                              "reparto": r.choice(REPARTI), "porta": r.choice(PORTE[:3])})
            righe.append({"ora": orario(7 * 60 + r.randint(0, 3)), "badge": badge[24], "reparto": r.choice(REPARTI), "porta": PORTE[0]})
            righe.append({"ora": orario(19 * 60 + r.randint(26, 30)), "badge": badge[25], "reparto": r.choice(REPARTI), "porta": PORTE[0]})
            for b in badge[26:29]:  # vigilanza notturna: autorizzata
                ora = r.choice([r.randint(0, 6 * 60 + 50), r.randint(19 * 60 + 40, 23 * 60 + 59)])
                righe.append({"ora": orario(ora), "badge": b, "reparto": "Vigilanza", "porta": r.choice(PORTE)})
            colpevole = badge[29]
            ora_c = r.choice([r.randint(60, 5 * 60 + 30), r.randint(20 * 60 + 30, 23 * 60 + 30)])
            righe.append({"ora": orario(ora_c), "badge": colpevole, "reparto": r.choice(REPARTI), "porta": r.choice(PORTE)})
            righe.sort(key=lambda x: x["ora"])
            return Variante(
                numero=numero,
                risposta=colpevole,
                formato=r"^B\d{4}$",
                dati_pubblici={
                    "consegna": (
                        "Registro dei tornelli. Regola: ingressi consentiti dalle 07:00 alle 19:30; la Vigilanza "
                        "può entrare a qualsiasi ora. Un badge clonato da OMBRA ha violato la regola: qual è?"
                    ),
                    "registro": righe,
                },
                materiale_carta={
                    "titolo_foglio": "S14 — ACCESSO: LOG DEI TORNELLI",
                    "istruzioni": "Inquadra il QR per aprire il registro degli ingressi.",
                },
            )

        return genera_uniche(rng, n, crea, controlla_fuga=False)


SFIDA = SfidaS14LogAccesso()
