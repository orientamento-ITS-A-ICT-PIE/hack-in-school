"""
S07 — SMS Smishing (Fase 2 · Inganno, Carta + QR).

Sul foglio (uguale per tutti) c'è la checklist anti-truffa con 8 segnali
d'allarme, ognuno con una lettera A–H. Il QR mostra un SMS truffa che
contiene esattamente 3 di quei segnali. Risposta: le 3 lettere in ordine
alfabetico (es. BDG).

Le combinazioni possibili sono 56: ogni variante ha una terna diversa.
"""
from __future__ import annotations

import itertools
import random

from ..modello import Variante
from .comune import codice, genera_uniche

CHECKLIST = {
    "A": "Ti mette fretta: scadenze strettissime (\"entro 2 ore\", \"subito\").",
    "B": "Contiene un link accorciato o a un sito che non è quello ufficiale.",
    "C": "Ti chiede codici o dati riservati (PIN, codice di verifica, password).",
    "D": "Il mittente è un numero sconosciuto o straniero, non il nome dell'azienda.",
    "E": "Ci sono errori di grammatica o di ortografia.",
    "F": "Ti promette un premio o un regalo che non ti aspettavi.",
    "G": "Ti minaccia: blocco del conto, multa, perdita di qualcosa.",
    "H": "Ti chiede di pagare una piccola cifra (spese, commissioni).",
}


def componi_sms(segnali: set[str], r: random.Random) -> tuple[str, str]:
    # Serie +44 7700 900000-900999: riservata dall'Ofcom a film e finzione (mai un numero vero)
    mittente = f"+44 7700 {r.randint(900000, 900999)}" if "D" in segnali else "CorriereRapido"
    parti: list[str] = []
    if "F" in segnali:
        parti.append("Complimenti, sei stato estratto per un buono da 500 euro!")
    if "E" in segnali:
        parti.append("Il tuo pacco e fermo in deposito a causa di indirizo incompleto.")
    else:
        parti.append("Il tuo pacco è fermo in deposito per un indirizzo incompleto.")
    if "H" in segnali:
        parti.append("Per lo sblocco paga 1,99 euro di spese di gestione.")
    if "C" in segnali:
        parti.append("Rispondi con il codice di verifica che ti è arrivato e il PIN della carta.")
    if "B" in segnali:
        parti.append(f"Conferma qui: bit.ly/{codice(r, 5).lower()}")
    else:
        parti.append("Puoi verificare la spedizione dall'app ufficiale del corriere.")
    if "A" in segnali:
        parti.append("Hai solo 2 ore per farlo.")
    if "G" in segnali:
        parti.append("Altrimenti il pacco verrà distrutto e riceverai una multa.")
    return mittente, " ".join(parti)


class SfidaS07SmsSmishing:
    sfida_id = "S07"
    fase = 2
    indice_fase = 1
    titolo = "SMS Smishing"
    tipo = "carta_qr"
    punti_base = 100
    bonus = (30, 20, 10)
    costi_aiuto = (15, 30, 45)
    aiuti = (
        "Leggi l'SMS frase per frase e, per ogni frase, chiediti quale segnale della checklist accende.",
        "Guarda anche il mittente e scrivi il messaggio su carta per cercare errori di ortografia.",
        "I segnali presenti sono esattamente 3. Scrivi le 3 lettere in ordine alfabetico, attaccate, senza spazi.",
    )
    segnaposto = False
    eccezione_anti_fuga = False
    motivo_eccezione = ""

    def genera(self, rng: random.Random, n: int = 25) -> list[Variante]:
        terne = list(itertools.combinations("ABCDEFGH", 3))
        rng.shuffle(terne)
        coda = iter(terne)

        def crea(r: random.Random, numero: int) -> Variante:
            terna = next(coda)
            mittente, testo = componi_sms(set(terna), r)
            return Variante(
                numero=numero,
                risposta="".join(terna),
                formato=r"^[A-H]{3}$",
                dati_pubblici={
                    "consegna": "OMBRA ha mandato questo SMS a un dipendente. Quali 3 segnali della checklist contiene?",
                    "sms": {"mittente": mittente, "ora": f"{r.randint(8, 21):02d}:{r.randint(0, 59):02d}", "testo": testo},
                },
                materiale_carta={
                    "titolo_foglio": "S07 — INGANNO: SMS SMISHING",
                    "checklist": CHECKLIST,
                    "istruzioni": "Ogni segnale ha una lettera. L'SMS ne contiene esattamente 3.",
                },
            )

        return genera_uniche(rng, n, crea)


SFIDA = SfidaS07SmsSmishing()
