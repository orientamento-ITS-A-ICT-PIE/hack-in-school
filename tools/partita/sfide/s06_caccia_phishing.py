"""
S06 — Caccia al Phishing (Fase 2 · Inganno, Web).

La pagina mostra un'email "della banca" con 7 link. Per ogni link si vede
il testo cliccabile e, con l'anteprima, l'indirizzo reale. Esattamente
2 link portano a un dominio falso (lettere scambiate, dominio extra,
estensione diversa). Ogni link ha un ID di 3 cifre.
Risposta: i due ID dei link truffa, in ordine crescente, attaccati (6 cifre).

Le due metà compaiono nei dati, ma mai attaccate: il controllo anti-fuga resta attivo.
"""
from __future__ import annotations

import random

from ..modello import Variante
from .comune import genera_uniche

BANCHE = [
    # Banche inventate, domini con estensioni riservate (.test, .example, .invalid): mai siti veri.
    ("Banca Pietraverde", "bancapietraverde.test"), ("Credito Ticinello", "creditoticinello.test"),
    ("Cassa del Lago Blu", "cassadellagoblu.test"), ("Banca Monte Sette", "bancamontesette.test"),
]
VOCI = ["Accedi all'area clienti", "Verifica il tuo conto", "Scarica l'estratto conto",
        "Contatta l'assistenza", "Leggi l'informativa privacy", "Aggiorna i tuoi dati",
        "Disattiva le notifiche", "Scopri la nuova app"]


def falsifica(dominio: str, r: random.Random) -> str:
    nome, est = dominio.rsplit(".", 1)
    trucchi = [
        lambda: nome.replace("a", "4", 1) + "." + est,
        lambda: nome + "-sicurezza." + est,
        lambda: nome + ".verifica-account.example",
        lambda: nome + "." + r.choice(["example", "invalid"]),
        lambda: nome.replace("i", "l", 1) + "." + est,
        lambda: "login-" + nome + "." + est,
    ]
    while True:
        falso = r.choice(trucchi)()
        if falso != dominio:
            return falso


class SfidaS06CacciaPhishing:
    sfida_id = "S06"
    fase = 2
    indice_fase = 0
    titolo = "Caccia al Phishing"
    tipo = "web"
    punti_base = 100
    bonus = (30, 20, 10)
    costi_aiuto = (15, 30, 45)
    aiuti = (
        "Il testo di un link può dire qualsiasi cosa: conta solo l'indirizzo reale in cui ti porta (anteprima del link).",
        "Confronta ogni indirizzo reale con il dominio ufficiale della banca, lettera per lettera, compresa la parte finale (.test, .example…).",
        "I link truffa sono esattamente 2. Scrivi i loro ID dal più piccolo al più grande, attaccati: 6 cifre.",
    )
    segnaposto = False
    eccezione_anti_fuga = False
    motivo_eccezione = ""

    def genera(self, rng: random.Random, n: int = 25) -> list[Variante]:
        def crea(r: random.Random, numero: int) -> Variante:
            banca, dominio = r.choice(BANCHE)
            ids = r.sample(range(100, 1000), 7)
            truffa = set(r.sample(range(7), 2))
            voci = r.sample(VOCI, 7)
            link = []
            for i in range(7):
                percorso = "/" + voci[i].split()[0].lower().replace("'", "")
                reale = (falsifica(dominio, r) if i in truffa else dominio) + percorso
                link.append({"id": ids[i], "testo": voci[i], "indirizzo_reale": "https://" + reale})
            id_truffa = sorted(ids[i] for i in truffa)
            return Variante(
                numero=numero,
                risposta=f"{id_truffa[0]}{id_truffa[1]}",
                formato=r"^\d{6}$",
                dati_pubblici={
                    "consegna": (
                        f"Questa email sembra arrivare da {banca} (dominio ufficiale: {dominio}). "
                        "Due link portano altrove. Trovali."
                    ),
                    "mittente": f"Servizio Clienti {banca} <noreply@{dominio}>",
                    "oggetto": "URGENTE: attività sospetta sul tuo conto",
                    "link": link,
                },
                materiale_carta={
                    "titolo_foglio": "S06 — INGANNO: CACCIA AL PHISHING",
                    "istruzioni": "Inquadra il QR. Tieni premuto (o tocca 'anteprima') su ogni link per vedere dove porta davvero.",
                },
            )

        return genera_uniche(rng, n, crea)


SFIDA = SfidaS06CacciaPhishing()
