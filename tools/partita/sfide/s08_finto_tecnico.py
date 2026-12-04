"""
S08 — Il Finto Tecnico (Fase 2 · Inganno, Web).

La pagina mostra una chat tra un dipendente e un "tecnico IT" che è in
realtà OMBRA. Il finto tecnico chiede 3 dati: due innocui e uno
RISERVATO, e per convincere la vittima usa una sola tecnica di
manipolazione. Sul foglio (uguale per tutti): Tabella A dei dati (01–12,
con indicato quali sono riservati) e Tabella B delle tecniche (A–H).
Risposta: numero del dato riservato + lettera della tecnica (es. 07C).

Risposta a codici da tabella: nessun testo libero, nessun sinonimo.
"""
from __future__ import annotations

import random

from ..modello import Variante
from .comune import NOMI, genera_uniche

# Tabella A: codice → (descrizione, riservato?, come lo chiede il finto tecnico)
DATI = {
    "01": ("Nome e cognome", False, "Mi confermi nome e cognome?"),
    "02": ("Reparto in cui lavori", False, "In che reparto lavori?"),
    "03": ("Numero di telefono interno", False, "Qual è il tuo numero interno?"),
    "04": ("Email aziendale", False, "Mi dici la tua email aziendale?"),
    "05": ("Piano dell'ufficio", False, "A che piano è il tuo ufficio?"),
    "06": ("Modello del computer", False, "Che computer stai usando?"),
    "07": ("Password dell'account", True, "Per sistemare tutto mi serve la tua password attuale."),
    "08": ("Codice di verifica arrivato via SMS", True, "Ti è appena arrivato un SMS con un codice: me lo leggi?"),
    "09": ("PIN del badge", True, "Mi servirebbe anche il PIN del tuo badge."),
    "10": ("Risposta alla domanda segreta", True, "Qual è la risposta alla tua domanda di sicurezza?"),
    "11": ("Codici di recupero dell'account", True, "Mandami una foto dei tuoi codici di recupero."),
    "12": ("Numero della carta aziendale", True, "Leggimi il numero della carta aziendale, così verifico."),
}

# Tabella B: lettera → (nome della tecnica, frase del finto tecnico)
TECNICHE = {
    "A": ("Autorità: dice di agire per conto di un capo", "Mi manda direttamente il direttore generale, è una sua richiesta."),
    "B": ("Urgenza: mette fretta", "Abbiamo 5 minuti prima che il server si blocchi, dobbiamo fare in fretta!"),
    "C": ("Favore: finge di aiutarti", "Lo faccio solo per aiutarti, così non perdi le tue cose."),
    "D": ("Paura: minaccia conseguenze", "Se non lo sistemiamo adesso perdi tutti i tuoi file per sempre."),
    "E": ("Imitazione: \"lo fanno tutti\"", "Tranquillo, i tuoi colleghi me l'hanno già dato tutti stamattina."),
    "F": ("Familiarità: finge di conoscerti", "Ciao! Ci siamo visti alla cena aziendale, ti ricordi di me?"),
    "G": ("Ricompensa: promette un premio", "Chi completa la verifica oggi riceve un buono da 50 euro."),
    "H": ("Curiosità: stuzzica con un segreto", "Sto controllando una cosa riservata che riguarda proprio te, poi ti racconto."),
}

TABELLA_A = {k: f"{v[0]}{' (RISERVATO)' if v[1] else ''}" for k, v in DATI.items()}
TABELLA_B = {k: v[0] for k, v in TECNICHE.items()}


class SfidaS08FintoTecnico:
    sfida_id = "S08"
    fase = 2
    indice_fase = 2
    titolo = "Il Finto Tecnico"
    tipo = "web"
    punti_base = 100
    bonus = (30, 20, 10)
    costi_aiuto = (15, 30, 45)
    aiuti = (
        "Un vero tecnico non ti chiede mai password o codici. Cerca nella chat la richiesta che un tecnico vero non farebbe mai.",
        "Ora cerca la frase con cui il finto tecnico prova a convincerti: fretta, paura, un premio, un capo, un'amicizia…? Confrontala con la Tabella B.",
        "La risposta è il numero del dato riservato (2 cifre, Tabella A) seguito subito dalla lettera della tecnica (Tabella B): 3 caratteri in tutto.",
    )
    segnaposto = False
    eccezione_anti_fuga = False
    motivo_eccezione = ""

    def genera(self, rng: random.Random, n: int = 25) -> list[Variante]:
        riservati = [k for k, v in DATI.items() if v[1]]
        innocui = [k for k, v in DATI.items() if not v[1]]
        coppie = [(d, t) for d in riservati for t in TECNICHE]
        rng.shuffle(coppie)
        coda = iter(coppie)

        def crea(r: random.Random, numero: int) -> Variante:
            dato, tecnica = next(coda)
            vittima = r.choice(NOMI)
            ok1, ok2 = r.sample(innocui, 2)
            chat = [
                {"chi": "Tecnico IT", "testo": f"Buongiorno {vittima}, sono Marco dell'assistenza informatica."},
                {"chi": vittima, "testo": "Buongiorno, mi dica."},
                {"chi": "Tecnico IT", "testo": "Stiamo facendo dei controlli sugli account. " + DATI[ok1][2]},
                {"chi": vittima, "testo": "Certo, ecco."},
                {"chi": "Tecnico IT", "testo": DATI[ok2][2]},
                {"chi": vittima, "testo": "Va bene, ecco."},
                {"chi": "Tecnico IT", "testo": TECNICHE[tecnica][1]},
                {"chi": "Tecnico IT", "testo": DATI[dato][2]},
                {"chi": vittima, "testo": "Mmm… aspetti un attimo."},
            ]
            return Variante(
                numero=numero,
                risposta=f"{dato}{tecnica}",
                formato=r"^\d{2}[A-H]$",
                dati_pubblici={
                    "consegna": "Questa chat è stata intercettata. Il 'tecnico' è OMBRA. Quale dato riservato chiede e con quale tecnica prova a convincere?",
                    "chat": chat,
                },
                materiale_carta={
                    "titolo_foglio": "S08 — INGANNO: IL FINTO TECNICO",
                    "tabella_a_dati": TABELLA_A,
                    "tabella_b_tecniche": TABELLA_B,
                },
            )

        return genera_uniche(rng, n, crea)


SFIDA = SfidaS08FintoTecnico()
