"""
S13 — PIN della Cassaforte (Fase 3 · Accesso, Carta + QR).

Logica stile Mastermind. Il PIN ha 4 cifre tutte diverse. Il QR mostra i
tentativi falliti di un collega di OMBRA, ciascuno con il riscontro del
sistema: quante cifre sono giuste E al posto giusto (●) e quante sono
giuste ma al posto sbagliato (○). Sul foglio ci sono le regole e uno
schema per ragionare.

Ogni variante è verificata da un risolutore: tra tutti i 5.040 PIN
possibili, UNO SOLO è compatibile con i tentativi mostrati.
"""
from __future__ import annotations

import itertools
import random

from ..modello import Variante
from .comune import genera_uniche

TUTTI = ["".join(p) for p in itertools.permutations("0123456789", 4)]
# Per principianti: al massimo 5 tentativi e sempre uno "0 giuste" da cui partire.
MAX_TENTATIVI_MOSTRATI = 5


def riscontro(segreto: str, prova: str) -> tuple[int, int]:
    al_posto = sum(a == b for a, b in zip(segreto, prova))
    in_comune = len(set(segreto) & set(prova))
    return al_posto, in_comune - al_posto


def compatibili(tentativi: list[tuple[str, tuple[int, int]]]) -> list[str]:
    return [c for c in TUTTI if all(riscontro(c, p) == fb for p, fb in tentativi)]


class SfidaS13PinCassaforte:
    sfida_id = "S13"
    fase = 3
    indice_fase = 2
    titolo = "PIN della Cassaforte"
    tipo = "carta_qr"
    punti_base = 140
    bonus = (40, 25, 15)
    costi_aiuto = (15, 30, 45)
    aiuti = (
        "Parti dai tentativi con riscontro 0 ● e 0 ○: nessuna di quelle cifre è nel PIN. Cancellale dallo schema.",
        "Un ● vuol dire 'cifra giusta al posto giusto', un ○ 'cifra giusta ma al posto sbagliato'. Confronta due tentativi che differiscono di poco.",
        "Il PIN ha 4 cifre TUTTE diverse ed esiste una sola soluzione compatibile con tutti i tentativi: verifica la tua contro ognuno.",
    )
    segnaposto = False
    eccezione_anti_fuga = False
    motivo_eccezione = ""

    def genera(self, rng: random.Random, n: int = 25) -> list[Variante]:
        def crea(r: random.Random, numero: int) -> Variante:
            while True:
                segreto = r.choice(TUTTI)
                # Primo tentativo: 4 cifre tutte assenti dal PIN (riscontro 0 ● 0 ○).
                fuori = [d for d in "0123456789" if d not in segreto]
                primo = "".join(r.sample(fuori, 4))
                tentativi: list[tuple[str, tuple[int, int]]] = [(primo, (0, 0))]
                candidati = [c for c in TUTTI if riscontro(c, primo) == (0, 0)]
                while len(candidati) > 1 and len(tentativi) < MAX_TENTATIVI_MOSTRATI:
                    # tentativo "umano": un PIN ancora possibile
                    prova = r.choice(candidati)
                    if prova == segreto:
                        continue
                    fb = riscontro(segreto, prova)
                    nuovi = [c for c in candidati if riscontro(c, prova) == fb]
                    if len(nuovi) == len(candidati):
                        continue  # tentativo inutile: non aggiunge informazione
                    tentativi.append((prova, fb))
                    candidati = nuovi
                if len(candidati) == 1 and len(tentativi) >= 4:
                    r.shuffle(tentativi)  # il tentativo 0/0 non è sempre il primo
                    break
            assert compatibili(tentativi) == [segreto]
            return Variante(
                numero=numero,
                risposta=segreto,
                formato=r"^\d{4}$",
                dati_pubblici={
                    "consegna": "Un complice di OMBRA ha provato ad aprire la cassaforte. Dai suoi tentativi falliti ricava il PIN giusto.",
                    "tentativi": [
                        {"pin_provato": " ".join(p), "giuste_al_posto": fb[0], "giuste_fuori_posto": fb[1]}
                        for p, fb in tentativi
                    ],
                },
                materiale_carta={
                    "titolo_foglio": "S13 — ACCESSO: PIN DELLA CASSAFORTE",
                    "regole": [
                        "Il PIN ha 4 cifre, tutte diverse tra loro (da 0 a 9).",
                        "● = cifra giusta al posto giusto.",
                        "○ = cifra giusta ma al posto sbagliato.",
                        "Esiste una sola soluzione.",
                    ],
                    "schema_di_lavoro": "Tabella 10 cifre × 4 posizioni da barrare.",
                },
            )

        return genera_uniche(rng, n, crea)


SFIDA = SfidaS13PinCassaforte()
