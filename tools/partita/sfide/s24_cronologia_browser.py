"""
S24 — Cronologia Browser (Fase 5 · Tracce Nascoste, Web).

La pagina mostra la cronologia del browser di un computer infettato:
circa 20 voci con numero (#), ora, titolo e indirizzo. A un certo punto
viene scaricato un file infetto. La vittima ci è arrivata cercando
qualcosa su un motore di ricerca. Risposta: il numero (#) dell'ultima
RICERCA fatta prima del download infetto. Esche: ricerche dopo il
download, un download innocuo, pagine visitate tra la ricerca e il download.

Sfida "trova il dato": eccezione dichiarata al controllo anti-fuga.
"""
from __future__ import annotations

import random

from ..modello import Variante
from .comune import genera_uniche

RICERCHE = ["meteo novara", "orari treni torino", "ricetta tiramisù", "risultati serie a",
            "programma gratis per convertire pdf", "come velocizzare il computer", "sfondi desktop gratis",
            "traduttore inglese", "film stasera in tv", "codici sconto pizza", "crack gioco gratis",
            "scaricare musica gratis", "come recuperare file cancellati"]
# Domini inventati con estensioni riservate (.test, .example): mai siti veri.
PAGINE = [("Notizie del giorno", "notizie-oggi.test"), ("Posta in arrivo", "mail.azienda.test"),
          ("Calendario riunioni", "calendario.azienda.test"), ("Video divertenti", "video-top.test"),
          ("Enciclopedia - Sicurezza informatica", "enciclopedia.test"), ("Mappa del sito", "azienda.test")]
# (ricerca che porta alla trappola, titolo della pagina trappola, dominio, file infetto):
# la ricerca giusta deve avere senso con la trappola che segue.
TRAPPOLE = [("programma gratis per convertire pdf", "Scarica gratis - Download veloce", "download-free-tools.example", "programma_gratis.exe"),
            ("come velocizzare il computer", "Ottimizza PC 100% gratis", "pc-turbo-free.example", "turbo_setup.exe"),
            ("scaricare musica gratis", "Musica senza limiti", "mp3-gratis.example", "player_installer.scr")]
RICERCHE_TRAPPOLA = {t[0] for t in TRAPPOLE}


class SfidaS24CronologiaBrowser:
    sfida_id = "S24"
    fase = 5
    indice_fase = 3
    titolo = "Cronologia Browser"
    tipo = "web"
    punti_base = 110
    bonus = (30, 20, 10)
    costi_aiuto = (15, 30, 45)
    aiuti = (
        "Trova prima il download infetto: è un file eseguibile scaricato da un sito sconosciuto.",
        "La cronologia ha le voci più recenti in alto: scendi nella lista (cioè torna indietro nel tempo) fino alla ricerca più vicina al download.",
        "Le ricerche fatte DOPO il download non contano. La risposta è il numero # di quella ricerca.",
    )
    segnaposto = False
    eccezione_anti_fuga = True
    motivo_eccezione = "Sfida trova-il-dato: il numero corretto è una delle ~20 voci, scelto ricostruendo la sequenza."

    def genera(self, rng: random.Random, n: int = 25) -> list[Variante]:
        def crea(r: random.Random, numero: int) -> Variante:
            ricerca_t, titolo_t, dom_t, file_t = r.choice(TRAPPOLE)
            altre = r.sample([q for q in RICERCHE if q not in RICERCHE_TRAPPOLA], 4)
            ricerche = [altre[0], ricerca_t, *altre[1:]]
            voci: list[dict] = []

            def cerca(q: str) -> dict:
                return {"titolo": f"{q} - Cerca", "indirizzo": "https://www.cercatutto.test/search?q=" + q.replace(" ", "+")}

            for _ in range(r.randint(3, 5)):
                t, d = r.choice(PAGINE)
                voci.append({"titolo": t, "indirizzo": f"https://{d}"})
            voci.append(cerca(ricerche[0]))
            voci.append({"titolo": "Download completato: manuale_utente.pdf", "indirizzo": "https://azienda.test/manuale_utente.pdf"})
            voci.append(cerca(ricerche[1]))                                   # ricerca giusta
            idx_giusta = len(voci) - 1
            voci.append({"titolo": titolo_t, "indirizzo": f"https://{dom_t}"})
            voci.append({"titolo": f"Download completato: {file_t}", "indirizzo": f"https://{dom_t}/{file_t}"})
            for q in ricerche[2:]:
                t, d = r.choice(PAGINE)
                voci.append({"titolo": t, "indirizzo": f"https://{d}"})
                voci.append(cerca(q))
            numeri = sorted(r.sample(range(100, 1000), len(voci)))
            minuti = sorted(r.sample(range(8 * 60, 18 * 60), len(voci)))
            for v, num, m in zip(voci, numeri, minuti):
                v["numero"] = num
                v["ora"] = f"{m // 60:02d}:{m % 60:02d}"
            return Variante(
                numero=numero,
                risposta=str(voci[idx_giusta]["numero"]),
                formato=r"^\d{3}$",
                dati_pubblici={
                    "consegna": "Un computer è stato infettato scaricando un file. Quale ricerca ha portato la vittima nella trappola di OMBRA? Rispondi con il suo numero #.",
                    "cronologia": list(reversed(voci)),  # come nei browser: più recente in alto
                },
                materiale_carta={
                    "titolo_foglio": "S24 — TRACCE NASCOSTE: CRONOLOGIA BROWSER",
                    "istruzioni": "Inquadra il QR. Attenzione: la cronologia mostra le voci più recenti in alto.",
                },
            )

        return genera_uniche(rng, n, crea, controlla_fuga=False)


SFIDA = SfidaS24CronologiaBrowser()
