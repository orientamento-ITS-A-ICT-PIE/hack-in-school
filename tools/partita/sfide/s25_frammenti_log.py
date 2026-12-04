"""
S25 — Frammenti di Log (Fase 5 · Tracce Nascoste, Carta + QR).

Il QR mostra 5 pacchetti di rete intercettati, in ordine sparso. Ognuno ha
un numero di sequenza, un tipo e un frammento di 2 caratteri. Sul foglio
(uguale per tutti) c'è lo schema di ricostruzione: scarta i pacchetti di
tipo RST (connessione interrotta), ordina gli altri per numero di sequenza
crescente e unisci i frammenti. Risposta: il codice di 8 caratteri.
"""
from __future__ import annotations

import random

from ..modello import Variante
from .comune import codice, genera_uniche


class SfidaS25FrammentiLog:
    sfida_id = "S25"
    fase = 5
    indice_fase = 4
    titolo = "Frammenti di Log"
    tipo = "carta_qr"
    punti_base = 120
    bonus = (35, 25, 15)
    costi_aiuto = (15, 30, 45)
    aiuti = (
        "I dati viaggiano in rete spezzati in pacchetti, che possono arrivare in disordine. Il numero di sequenza dice l'ordine giusto.",
        "Prima di ordinare, togli il pacchetto di tipo RST: è un pezzo di una connessione interrotta, non fa parte del messaggio.",
        "Ordina i 4 pacchetti rimasti dal numero di sequenza più piccolo al più grande e scrivi i frammenti di fila: 8 caratteri.",
    )
    segnaposto = False
    eccezione_anti_fuga = False
    motivo_eccezione = ""

    def genera(self, rng: random.Random, n: int = 25) -> list[Variante]:
        def crea(r: random.Random, numero: int) -> Variante:
            frammenti = [codice(r, 2) for _ in range(4)]
            sequenze = sorted(r.sample(range(1000, 9999), 4))
            pacchetti = [
                {"seq": s, "tipo": "PSH", "frammento": f, "porta": r.choice([443, 8080, 22])}
                for s, f in zip(sequenze, frammenti)
            ]
            # pacchetto esca: numero di sequenza "in mezzo", ma flag RST
            esca_seq = r.randint(sequenze[0] + 1, sequenze[-1] - 1)
            while esca_seq in sequenze:
                esca_seq += 1
            pacchetti.append({"seq": esca_seq, "tipo": "RST", "frammento": codice(r, 2), "porta": r.choice([443, 8080, 22])})
            ordine_mostrato = pacchetti[:]
            while [p["seq"] for p in ordine_mostrato if p["tipo"] != "RST"] == sequenze:
                r.shuffle(ordine_mostrato)
            return Variante(
                numero=numero,
                risposta="".join(frammenti),
                formato=r"^[A-Z0-9]{8}$",
                dati_pubblici={
                    "consegna": "Abbiamo catturato i pacchetti con cui OMBRA ha trasmesso un codice. Ricostruiscilo seguendo lo schema del foglio.",
                    "pacchetti": ordine_mostrato,
                },
                materiale_carta={
                    "titolo_foglio": "S25 — TRACCE NASCOSTE: FRAMMENTI DI LOG",
                    "schema": [
                        "1. Scarta i pacchetti di tipo RST.",
                        "2. Ordina i rimanenti per numero di sequenza (seq) crescente.",
                        "3. Scrivi i frammenti uno dopo l'altro: ottieni il codice.",
                    ],
                },
            )

        return genera_uniche(rng, n, crea)


SFIDA = SfidaS25FrammentiLog()
