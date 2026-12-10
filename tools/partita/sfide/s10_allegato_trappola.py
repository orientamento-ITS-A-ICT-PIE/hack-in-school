"""
S10 — Allegato Trappola (Fase 2 · Inganno, Carta + QR).

Sul foglio (uguale per tutti) c'è la tabella delle estensioni dei file:
quali sono documenti e quali possono eseguire programmi. Il QR mostra
8 allegati ricevuti, ciascuno con un numero di protocollo di 3 cifre.
Esattamente 2 sono pericolosi (spesso con doppia estensione, es.
fattura.pdf.exe). Ci sono esche, come file innocui con "exe" nel nome.
Risposta: i 2 protocolli in ordine crescente, attaccati (6 cifre).
"""
from __future__ import annotations

import random

from ..modello import Variante
from .comune import genera_uniche

SICURE = [".pdf", ".jpg", ".png", ".docx", ".xlsx", ".txt", ".mp3", ".pptx"]
PERICOLOSE = [".exe", ".scr", ".bat", ".js", ".vbs", ".lnk", ".hta", ".cmd"]

TABELLA_CARTA = {
    "Documenti e media (si aprono e basta)": SICURE,
    "Eseguibili (lanciano un programma: PERICOLOSI se inattesi)": PERICOLOSE,
    "Regola d'oro": "Conta solo l'ULTIMA estensione, quella dopo l'ultimo punto.",
}

NOMI_FILE = ["fattura_marzo", "foto_gita", "curriculum", "verbale_riunione", "orario_lezioni",
             "bolletta", "contratto", "biglietto_treno", "ricevuta", "presentazione", "listino", "promemoria"]
ESCHE = ["exe_istruzioni", "script_teatro", "batteria_test", "lnk_elenco_link"]


class SfidaS10AllegatoTrappola:
    sfida_id = "S10"
    fase = 2
    indice_fase = 4
    titolo = "Allegato Trappola"
    tipo = "carta_qr"
    punti_base = 100
    bonus = (30, 20, 10)
    costi_aiuto = (15, 30, 45)
    aiuti = (
        "Il tipo di un file lo decide l'estensione, cioè le lettere dopo il punto. Se ci sono più punti, conta solo l'ultimo.",
        "Attenzione alle esche: un file può avere 'exe' o 'script' nel nome ed essere un innocuo PDF. Guarda solo la fine.",
        "I file pericolosi sono esattamente 2. Scrivi i loro protocolli dal più piccolo al più grande, attaccati (6 cifre).",
    )
    segnaposto = False
    eccezione_anti_fuga = False
    motivo_eccezione = ""

    def genera(self, rng: random.Random, n: int = 25) -> list[Variante]:
        def crea(r: random.Random, numero: int) -> Variante:
            protocolli = r.sample(range(100, 1000), 8)
            nomi = r.sample(NOMI_FILE, 6)
            file: list[dict] = []
            # 2 pericolosi con doppia estensione
            for i in range(2):
                file.append({"nome": nomi[i] + r.choice(SICURE) + r.choice(PERICOLOSE), "pericoloso": True})
            # 2 esche: nome che "suona" pericoloso ma estensione sicura
            for esca in r.sample(ESCHE, 2):
                file.append({"nome": esca + r.choice(SICURE), "pericoloso": False})
            # 4 innocui normali
            for nome in nomi[2:6]:
                file.append({"nome": nome + r.choice(SICURE), "pericoloso": False})
            for f, p in zip(file, protocolli):
                f["protocollo"] = p
            risposta = "".join(str(p) for p in sorted(f["protocollo"] for f in file if f["pericoloso"]))
            r.shuffle(file)
            elenco = [
                {"protocollo": f["protocollo"], "nome_file": f["nome"],
                 "dimensione_kb": r.randint(40, 4000), "mittente": r.choice(["amministrazione", "segreteria", "info", "noreply"]) + "@posta-ufficio.test"}
                for f in file
            ]
            return Variante(
                numero=numero,
                risposta=risposta,
                formato=r"^\d{6}$",
                dati_pubblici={
                    "consegna": "Questi allegati sono arrivati in un'unica mattina. Due sono trappole di OMBRA: trovale con la tabella del foglio.",
                    "allegati": elenco,
                },
                materiale_carta={
                    "titolo_foglio": "S10 — INGANNO: ALLEGATO TRAPPOLA",
                    "tabella_estensioni": TABELLA_CARTA,
                },
            )

        return genera_uniche(rng, n, crea)


SFIDA = SfidaS10AllegatoTrappola()
