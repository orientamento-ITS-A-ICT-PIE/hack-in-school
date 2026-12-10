"""
S04 — Dominio Sospetto (Fase 1 · Ricognizione, Web).

La pagina mostra 6 schede WHOIS di domini simili a quello ufficiale.
Il dominio di OMBRA è l'unico che soddisfa DUE condizioni insieme:
registrato meno di 7 giorni prima dell'attacco E con intestatario nascosto
(privacy). Le esche soddisfano una sola condizione. Risposta: l'ID di
registrazione di quel dominio.

Sfida "trova il dato": la risposta è una delle 6 etichette visibili, quindi
è un'eccezione dichiarata al controllo anti-fuga.
"""
from __future__ import annotations

import datetime as dt
import random

from ..modello import Variante
from .comune import codice, genera_uniche

# Sosia del dominio di gioco "its-academy.test" (inventato): solo estensioni riservate
# (.test, .example, .invalid), mai domini veri.
DOMINI_BASE = [
    "itsacademy.test", "its-academy.example", "its-acaderny.test", "its-academy-login.test",
    "academy-its.test", "its-academy.invalid", "its-acadeny.test", "accesso-itsacademy.test",
    "its-academy-portale.test", "itsacademy-online.test", "its-acad3my.test", "its-academy-studenti.test",
]
REGISTRAR = ["DominiFacili", "RegistraOra", "NuvolaHost", "WebPorto", "SitoLampo", "ReteCasa"]  # registrar inventati
INTESTATARI = ["Fondazione ITS Academy (di gioco)", "Studio Grafico Orione", "Paolo Verdini", "Web Agency Lago Blu"]


class SfidaS04DominioSospetto:
    sfida_id = "S04"
    fase = 1
    indice_fase = 3
    titolo = "Dominio Sospetto"
    tipo = "web"
    punti_base = 100
    bonus = (30, 20, 10)
    costi_aiuto = (15, 30, 45)
    aiuti = (
        "Chi prepara un attacco registra un dominio poco prima di usarlo e di solito nasconde chi è.",
        "Controlla per ogni dominio due cose: la data di registrazione rispetto alla data dell'attacco, e il campo intestatario.",
        "Il dominio giusto è registrato meno di 7 giorni prima dell'attacco E ha l'intestatario oscurato. Le altre schede rispettano al massimo una delle due condizioni.",
    )
    segnaposto = False
    eccezione_anti_fuga = True
    motivo_eccezione = "Sfida trova-il-dato: l'ID corretto è una delle 6 schede, scelto con due condizioni incrociate."

    def genera(self, rng: random.Random, n: int = 25) -> list[Variante]:
        def crea(r: random.Random, numero: int) -> Variante:
            attacco = dt.date(2026, r.randint(1, 11), r.randint(1, 28))
            domini = r.sample(DOMINI_BASE, 6)

            def scheda(dominio: str, giorni_prima: int, privacy: bool) -> dict:
                data_reg = attacco - dt.timedelta(days=giorni_prima)
                return {
                    "dominio": dominio,
                    "id_registrazione": "R" + codice(r, 6),
                    "registrato_il": data_reg.strftime("%d/%m/%Y"),
                    "registrar": r.choice(REGISTRAR),
                    "intestatario": "*** REDACTED FOR PRIVACY ***" if privacy else r.choice(INTESTATARI),
                }

            giusta = scheda(domini[0], r.randint(1, 6), True)
            esche = [
                scheda(domini[1], r.randint(1, 6), False),       # recente ma intestatario visibile
                scheda(domini[2], r.randint(30, 900), True),     # privacy ma vecchio
                scheda(domini[3], r.randint(8, 20), True),       # privacy, "quasi" recente
                scheda(domini[4], r.randint(200, 3000), False),
                scheda(domini[5], r.randint(1, 6), False),
            ]
            schede = [giusta, *esche]
            r.shuffle(schede)
            return Variante(
                numero=numero,
                risposta=giusta["id_registrazione"],
                formato=r"^R[A-Z0-9]{6}$",
                dati_pubblici={
                    "consegna": (
                        f"L'attacco è avvenuto il {attacco.strftime('%d/%m/%Y')}. OMBRA ha usato uno di "
                        "questi domini falsi. Trova il suo ID di registrazione."
                    ),
                    "data_attacco": attacco.strftime("%d/%m/%Y"),
                    "whois": schede,
                },
                materiale_carta={
                    "titolo_foglio": "S04 — RICOGNIZIONE: DOMINIO SOSPETTO",
                    "istruzioni": "Inquadra il QR: troverai le schede WHOIS (chi ha registrato un dominio e quando).",
                },
            )

        return genera_uniche(rng, n, crea, controlla_fuga=False)


SFIDA = SfidaS04DominioSospetto()
