"""
S09 — Clone del Sito ITS (Fase 2 · Inganno, Web).

La pagina mostra 6 schermate di login, ognuna con barra dell'indirizzo,
lucchetto e intestatario del certificato. Il dominio ufficiale è indicato
nella consegna. Esattamente 2 schermate sono cloni: hanno il lucchetto
(quindi "sembrano sicure") ma l'indirizzo non appartiene al dominio
ufficiale. Ogni schermata ha un codice di 3 lettere.
Risposta: i codici dei 2 cloni in ordine alfabetico, attaccati (6 lettere).
"""
from __future__ import annotations

import random

from ..modello import Variante
from .comune import LETTERE_SICURE, codice, genera_uniche

# Dominio di gioco inventato (decisione di Gonzo 10/12): mai il dominio vero dell'ITS.
UFFICIALE = "its-academy.test"
ENTE_UFFICIALE = "Fondazione ITS Academy (di gioco)"
SOTTODOMINI_VERI = ["accesso", "studenti", "www", "portale", "segreteria", "moodle", "orientamento"]
CLONI = [
    "its-academy.test.accesso-sicuro.example", "its-academy-login.test", "its-acaderny.test",
    "accesso-its-academy.example", "its-acadeny.test", "its-academy.test-verifica.example",
    "itsacademy.invalid", "studenti.its-academy.web-app.example",
]
ENTI_FALSI = ["Secure Login Demo", "WebVerify Finto", "Free SSL Gioco", "Portal Access Test"]


class SfidaS09CloneSito:
    sfida_id = "S09"
    fase = 2
    indice_fase = 3
    titolo = "Clone del Sito ITS"
    tipo = "web"
    punti_base = 100
    bonus = (30, 20, 10)
    costi_aiuto = (15, 30, 45)
    aiuti = (
        "Il lucchetto vuol dire solo che la connessione è cifrata, non che il sito sia quello giusto: anche i truffatori lo hanno.",
        "Leggi l'indirizzo partendo da destra: il dominio vero è quello che c'è subito prima della prima barra /. Deve finire esattamente con il dominio ufficiale.",
        "I cloni sono esattamente 2. Scrivi i loro codici in ordine alfabetico, attaccati (6 lettere).",
    )
    segnaposto = False
    eccezione_anti_fuga = False
    motivo_eccezione = ""

    def genera(self, rng: random.Random, n: int = 25) -> list[Variante]:
        def crea(r: random.Random, numero: int) -> Variante:
            codici = set()
            while len(codici) < 6:
                codici.add(codice(r, 3, LETTERE_SICURE))
            codici = list(codici)
            schermate = []
            for sd in r.sample(SOTTODOMINI_VERI, 4):
                schermate.append({
                    "indirizzo": f"https://{sd}.{UFFICIALE}/login",
                    "lucchetto": True,
                    "certificato_rilasciato_a": ENTE_UFFICIALE,
                })
            for clone in r.sample(CLONI, 2):
                schermate.append({
                    "indirizzo": f"https://{clone}/login",
                    "lucchetto": True,
                    "certificato_rilasciato_a": r.choice(ENTI_FALSI),
                })
            for s, c in zip(schermate, codici):
                s["codice"] = c
            cloni = sorted(s["codice"] for s in schermate[4:])
            r.shuffle(schermate)
            return Variante(
                numero=numero,
                risposta="".join(cloni),
                formato=r"^[A-Z]{6}$",
                dati_pubblici={
                    "consegna": f"Il dominio ufficiale è {UFFICIALE}. OMBRA ha clonato la pagina di accesso: due di queste schermate sono false.",
                    "schermate": schermate,
                },
                materiale_carta={
                    "titolo_foglio": "S09 — INGANNO: CLONE DEL SITO",
                    "istruzioni": "Inquadra il QR. Per ogni schermata controlla indirizzo e certificato.",
                },
            )

        return genera_uniche(rng, n, crea)


SFIDA = SfidaS09CloneSito()
