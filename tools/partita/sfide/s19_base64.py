"""
S19 — Base64 Intercettato (Fase 4 · Messaggi Segreti, Web).

La pagina mostra un pacchetto intercettato codificato in Base64 e un
"terminale" con il pulsante DECODIFICA (decodificare a mano non è
realistico). Il testo decodificato contiene 4 sessioni, ognuna con utente,
ruolo, token e ora di scadenza. Sul foglio c'è la regola per scegliere:
serve il token di un utente con ruolo ADMIN ancora valido all'ora
dell'attacco. Esche: un admin con token già scaduto, utenti normali validi.
Risposta: il token (6 caratteri, es. TK7Q2M).

Nei dati pubblici c'è solo il Base64: il controllo anti-fuga resta attivo.
"""
from __future__ import annotations

import base64
import random

from ..modello import Variante
from .comune import codice, genera_uniche

UTENTI = ["mrossi", "lbianchi", "gverdi", "sneri", "fcolombo", "aricci", "pgallo", "emarino"]


def hhmm(minuti: int) -> str:
    return f"{minuti // 60:02d}:{minuti % 60:02d}"


class SfidaS19Base64:
    sfida_id = "S19"
    fase = 4
    indice_fase = 3
    titolo = "Base64 Intercettato"
    tipo = "web"
    punti_base = 120
    bonus = (35, 25, 15)
    costi_aiuto = (15, 30, 45)
    aiuti = (
        "Base64 non è una cifratura segreta: è solo un modo di scrivere i dati. Usa il pulsante DECODIFICA del terminale.",
        "Nel testo decodificato ci sono 4 sessioni. La regola del foglio ti dice quale serve a OMBRA: ruolo e scadenza.",
        "Scarta i ruoli USER e i token scaduti prima dell'ora dell'attacco. Ne resta uno: scrivi il token (6 caratteri, inizia con TK).",
    )
    segnaposto = False
    eccezione_anti_fuga = False
    motivo_eccezione = ""

    def genera(self, rng: random.Random, n: int = 25) -> list[Variante]:
        def crea(r: random.Random, numero: int) -> Variante:
            attacco = r.randint(9 * 60, 17 * 60)
            utenti = r.sample(UTENTI, 4)
            sessioni = [
                ("ADMIN", attacco + r.randint(10, 90)),   # giusta
                ("ADMIN", attacco - r.randint(5, 60)),    # scaduta
                ("USER", attacco + r.randint(10, 90)),    # valida ma non admin
                ("USER", attacco + r.randint(10, 90)),
            ]
            token = ["TK" + codice(r, 4) for _ in sessioni]
            righe = [
                f"utente={u};ruolo={ruolo};token={t};scade={hhmm(scad)}"
                for u, (ruolo, scad), t in zip(utenti, sessioni, token)
            ]
            ordine = list(range(4))
            r.shuffle(ordine)
            testo = "\n".join(righe[i] for i in ordine)
            payload = base64.b64encode(testo.encode("utf-8")).decode("ascii")
            return Variante(
                numero=numero,
                risposta=token[0],
                formato=r"^TK[A-Z0-9]{4}$",
                dati_pubblici={
                    "consegna": f"Pacchetto intercettato alle {hhmm(attacco)}, ora dell'attacco. Decodificalo e trova il token che OMBRA ha usato.",
                    "ora_attacco": hhmm(attacco),
                    "payload_base64": payload,
                },
                materiale_carta={
                    "titolo_foglio": "S19 — MESSAGGI SEGRETI: BASE64 INTERCETTATO",
                    "regola": "OMBRA ha usato il token di un utente con ruolo ADMIN, ancora valido (non scaduto) all'ora dell'attacco.",
                },
            )

        return genera_uniche(rng, n, crea)


SFIDA = SfidaS19Base64()
