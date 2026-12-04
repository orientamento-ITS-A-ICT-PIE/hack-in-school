"""
S22 — Cestino del Server (Fase 5 · Tracce Nascoste, Web).

La pagina simula l'esplora file di un server: cartelle, file nascosti
(che iniziano con un punto) e il cestino. OMBRA ha lasciato due copie di
backup (.bak) con un codice di accesso: una creata PRIMA dell'attacco
(vecchia, non valida) e una DOPO l'attacco. Altri file contengono codici
esca. Risposta: il codice contenuto nel .bak creato dopo l'attacco.

Sfida "trova il dato": eccezione dichiarata al controllo anti-fuga.
"""
from __future__ import annotations

import random

from ..modello import Variante
from .comune import codice, genera_uniche

NOMI_FILE = ["relazione_2026.docx", "foto_evento.jpg", "budget.xlsx", "note_riunione.txt",
             "logo.png", "elenco_fornitori.csv", "manuale_stampante.pdf", "orari.txt", "presentazione.pptx"]


def hhmm(m: int) -> str:
    return f"{m // 60:02d}:{m % 60:02d}"


class SfidaS22CestinoServer:
    sfida_id = "S22"
    fase = 5
    indice_fase = 1
    titolo = "Cestino del Server"
    tipo = "web"
    punti_base = 110
    bonus = (30, 20, 10)
    costi_aiuto = (15, 30, 45)
    aiuti = (
        "Non fermarti ai file visibili: attiva 'mostra file nascosti' e apri anche il cestino.",
        "I file .bak sono copie di backup. Ce ne sono due: confronta la loro ora di modifica con l'ora dell'attacco.",
        "Il codice giusto è dentro il .bak modificato DOPO l'attacco. Ignora quello più vecchio e i codici negli altri file.",
    )
    segnaposto = False
    eccezione_anti_fuga = True
    motivo_eccezione = "Sfida trova-il-dato: il codice corretto è in uno dei file, scelto incrociando posizione e orario."

    def genera(self, rng: random.Random, n: int = 25) -> list[Variante]:
        def crea(r: random.Random, numero: int) -> Variante:
            attacco = r.randint(10 * 60, 16 * 60)
            giusto, vecchio = codice(r, 6), codice(r, 6)
            esca1, esca2 = codice(r, 6), codice(r, 6)
            visibili = [{"nome": f, "cartella": "/documenti", "modificato": hhmm(r.randint(8 * 60, 18 * 60)),
                         "anteprima": "(contenuto non rilevante)"} for f in r.sample(NOMI_FILE, 6)]
            nascosti = [
                {"nome": ".config_wifi", "cartella": "/documenti", "modificato": hhmm(r.randint(8 * 60, 9 * 60)),
                 "anteprima": f"rete=UFFICIO; codice_ospiti={esca1}"},
                {"nome": ".sessione.bak", "cartella": "/documenti", "modificato": hhmm(attacco - r.randint(30, 120)),
                 "anteprima": f"codice_accesso={vecchio}"},
            ]
            cestino = [
                {"nome": ".sessione.bak", "cartella": "/cestino", "modificato": hhmm(attacco + r.randint(3, 40)),
                 "anteprima": f"codice_accesso={giusto}"},
                {"nome": "vecchia_password.txt", "cartella": "/cestino", "modificato": hhmm(r.randint(8 * 60, 9 * 60)),
                 "anteprima": f"password_scaduta={esca2}"},
                {"nome": r.choice(NOMI_FILE), "cartella": "/cestino", "modificato": hhmm(r.randint(8 * 60, 18 * 60)),
                 "anteprima": "(contenuto non rilevante)"},
            ]
            for f in visibili + nascosti + cestino:
                f["nascosto"] = f["nome"].startswith(".")
            return Variante(
                numero=numero,
                risposta=giusto,
                formato=r"^[A-Z0-9]{6}$",
                dati_pubblici={
                    "consegna": f"L'attacco è avvenuto alle {hhmm(attacco)}. OMBRA ha lasciato un codice di accesso in un backup. Trovalo.",
                    "ora_attacco": hhmm(attacco),
                    "file": visibili + nascosti + cestino,
                },
                materiale_carta={
                    "titolo_foglio": "S22 — TRACCE NASCOSTE: CESTINO DEL SERVER",
                    "istruzioni": "Inquadra il QR per aprire l'esplora file. Ricorda: i file che iniziano con un punto sono nascosti.",
                },
            )

        return genera_uniche(rng, n, crea, controlla_fuga=False)


SFIDA = SfidaS22CestinoServer()
