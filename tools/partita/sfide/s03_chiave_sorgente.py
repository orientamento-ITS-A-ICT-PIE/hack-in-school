"""
S03 — Chiave nel Sorgente (Fase 1 · Ricognizione, Web).

La pagina mostra il sito di un'azienda e un pannello "codice sorgente"
simulato. Uno sviluppatore distratto ha lasciato una chiave d'accesso
temporanea divisa in due parti: una in un commento HTML, l'altra in un
attributo `data-` di un elemento. Ci sono anche chiavi esca (revocate,
di test). Risposta: parte 1 + parte 2, attaccate (8 caratteri).

La risposta intera non compare mai nei dati pubblici: compaiono solo le
due metà in punti diversi del codice.
"""
from __future__ import annotations

import random

from ..modello import Variante
from .comune import AZIENDE_FINTE, codice, genera_uniche


class SfidaS03ChiaveSorgente:
    sfida_id = "S03"
    fase = 1
    indice_fase = 2
    titolo = "Chiave nel Sorgente"
    tipo = "web"
    punti_base = 100
    bonus = (30, 20, 10)
    costi_aiuto = (15, 30, 45)
    aiuti = (
        "Quello che vedi sulla pagina non è tutto: apri il pannello del codice sorgente e leggi anche i commenti.",
        "I commenti HTML iniziano con <!-- e finiscono con -->. Gli attributi che iniziano con data- contengono dati nascosti.",
        "La chiave valida è divisa in due parti (parte 1 e parte 2). Ignora quelle revocate o di test, poi uniscile in ordine.",
    )
    segnaposto = False
    eccezione_anti_fuga = False
    motivo_eccezione = ""

    def genera(self, rng: random.Random, n: int = 25) -> list[Variante]:
        def crea(r: random.Random, numero: int) -> Variante:
            p1, p2 = codice(r, 4), codice(r, 4)
            revocata, test = codice(r, 8), codice(r, 8)
            azienda = r.choice(AZIENDE_FINTE)
            righe = [
                "<!DOCTYPE html>",
                "<html lang=\"it\">",
                "<head>",
                f"  <title>{azienda} — Area clienti</title>",
                f"  <!-- vecchia chiave REVOCATA il 12/03: {revocata} -->",
                "  <link rel=\"stylesheet\" href=\"stile.css\">",
                "</head>",
                "<body>",
                f"  <h1>Benvenuti in {azienda}</h1>",
                f"  <!-- TODO rimuovere prima del rilascio! chiave temporanea, parte 1: {p1} -->",
                "  <nav><a href=\"/\">Home</a> | <a href=\"/servizi\">Servizi</a> | <a href=\"/contatti\">Contatti</a></nav>",
                f"  <!-- chiave di TEST (non funziona in produzione): {test} -->",
                "  <p>Accedi con le tue credenziali per vedere gli ordini.</p>",
                f"  <form id=\"login\" data-build=\"{r.randint(100, 999)}\" data-chiave-parte2=\"{p2}\">",
                "    <input type=\"text\" name=\"utente\">",
                "    <input type=\"password\" name=\"password\">",
                "  </form>",
                "  <footer>© 2026 — P.IVA " + str(r.randint(10**10, 10**11 - 1)) + "</footer>",
                "</body>",
                "</html>",
            ]
            return Variante(
                numero=numero,
                risposta=p1 + p2,
                formato=r"^[A-Z0-9]{8}$",
                dati_pubblici={
                    "consegna": (
                        "Il sito di questa azienda sembra innocuo. Ma gli sviluppatori hanno lasciato "
                        "qualcosa nel codice. Trova la chiave temporanea valida (8 caratteri)."
                    ),
                    "azienda": azienda,
                    "sorgente": righe,
                },
                materiale_carta={
                    "titolo_foglio": "S03 — RICOGNIZIONE: CHIAVE NEL SORGENTE",
                    "istruzioni": "Inquadra il QR e apri il pannello 'Sorgente' della pagina.",
                },
            )

        return genera_uniche(rng, n, crea)


SFIDA = SfidaS03ChiaveSorgente()
