"""
S21 — Acrostico nel Rapporto (Fase 5 · Tracce Nascoste, Carta + QR).

Il QR mostra un rapporto interno con le righe numerate. Sul foglio
(uguale per tutti) c'è la regola di estrazione usata da OMBRA: "prendi la
PRIMA lettera delle sole righe DISPARI (1, 3, 5…)". Le righe pari sono
riempitivo e servono a non rendere visibile l'acrostico.
Risposta: la parola nascosta (5–8 lettere).
"""
from __future__ import annotations

import random

from ..modello import Variante
from .comune import genera_uniche

FRASI: dict[str, list[str]] = {
    "A": ["Accessi anomali registrati durante la notte.", "Alcuni file risultano modificati senza motivo.", "Aggiornamenti di sicurezza rimandati da settimane."],
    "B": ["Backup dell'ultimo mese non verificati.", "Badge di un dipendente segnalato come smarrito.", "Bloccati tre tentativi di accesso dall'estero."],
    "C": ["Computer del laboratorio lasciati accesi.", "Credenziali condivise via chat tra colleghi.", "Collegamenti sospetti verso un server esterno."],
    "D": ["Documenti riservati trovati in stampante.", "Dispositivi USB non autorizzati collegati alla rete.", "Diversi utenti usano la stessa password."],
    "E": ["Email di phishing ricevute da dieci dipendenti.", "Errori ripetuti nel registro degli accessi.", "Esportazione di dati avviata fuori orario."],
    "F": ["Firewall configurato con regole troppo larghe.", "File di log cancellati alle tre del mattino.", "Furto di un portatile segnalato in portineria."],
    "G": ["Gli antivirus non si aggiornano da giorni.", "Guasto improvviso del sistema di videosorveglianza.", "Gruppo di account creati senza autorizzazione."],
    "I": ["Il router principale si è riavviato due volte.", "In magazzino la porta era rimasta aperta.", "Indirizzi IP sconosciuti nella rete interna."],
    "L": ["La rete Wi-Fi ospiti non ha password.", "Le telecamere del corridoio erano spente.", "Login riusciti da un dispositivo mai visto."],
    "M": ["Molti utenti non hanno attivato il secondo fattore.", "Messaggi strani inviati dall'account della segreteria.", "Modifiche ai permessi senza traccia scritta."],
    "N": ["Nessuno ha controllato i registri del weekend.", "Nuovi programmi installati senza permesso.", "Nel server compare una cartella sconosciuta."],
    "O": ["Orari di accesso incompatibili con i turni.", "Ogni sera il server invia dati all'esterno.", "Operazioni bancarie bloccate dal sistema."],
    "P": ["Password scritte su post-it accanto ai monitor.", "Pagine web aziendali modificate da ignoti.", "Porta di servizio trovata socchiusa."],
    "R": ["Rallentamenti continui su tutta la rete.", "Richieste di reset password mai fatte dagli utenti.", "Registri di sistema incompleti."],
    "S": ["Stampanti di rete raggiungibili da internet.", "Software non aggiornato su metà dei computer.", "Segnalati accessi doppi con lo stesso badge."],
    "T": ["Tentativi di accesso ripetuti al portale.", "Traffico notturno molto più alto del normale.", "Tre account amministratore mai usati."],
    "U": ["Un dipendente ha ricevuto una telefonata sospetta.", "Utenti disconnessi improvvisamente.", "Uscita di emergenza aperta senza allarme."],
    "V": ["Videochiamate interrotte da un ospite sconosciuto.", "Vecchi account di ex dipendenti ancora attivi.", "Verifiche di sicurezza saltate a ottobre."],
}

RIEMPITIVO = [
    "La situazione è sotto osservazione.", "Si consiglia di avvisare il responsabile.", "Nessun danno visibile per ora.",
    "Il problema è stato annotato.", "Seguiranno ulteriori controlli.", "Il reparto IT è stato informato.",
    "Da approfondire nella prossima riunione.", "Situazione simile a quella di marzo.", "In attesa di conferma.",
    "Segnalazione ricevuta in mattinata.", "Verrà preparato un rapporto dettagliato.", "Il caso resta aperto.",
]

PAROLE = [
    "TRACCIA", "SEGRETO", "PORTALE", "TESORO", "VIRUS", "ALLARME", "MOVENTE", "PISTA", "IMPRONTA",
    "PROVA", "FIRMA", "TALPA", "FRODE", "SOSPETTO", "ALIBI", "VERDETTO", "INDAGINE", "MISTERO",
    "SPIONE", "CODICE", "FURTO", "SEGNALE", "TRAPPOLA", "BERSAGLIO", "DELITTO", "RISCATTO", "CRIMINE", "PIRATA", "MINACCIA",
]


class SfidaS21AcrosticoRapporto:
    sfida_id = "S21"
    fase = 5
    indice_fase = 0
    titolo = "Acrostico nel Rapporto"
    tipo = "carta_qr"
    punti_base = 110
    bonus = (30, 20, 10)
    costi_aiuto = (15, 30, 45)
    aiuti = (
        "Il rapporto sembra noioso apposta. Il messaggio non è in quello che dice, ma in come è scritto.",
        "Applica la regola del foglio: considera solo le righe con numero dispari (1, 3, 5…).",
        "Di ogni riga dispari prendi la prima lettera e leggile di fila dall'alto in basso.",
    )
    segnaposto = False
    eccezione_anti_fuga = False
    motivo_eccezione = ""

    def genera(self, rng: random.Random, n: int = 25) -> list[Variante]:
        utilizzabili = [p for p in PAROLE if all(c in FRASI for c in p)
                        and all(p.count(c) <= len(FRASI[c]) for c in set(p))]
        parole = rng.sample(utilizzabili, n)

        def crea(r: random.Random, numero: int) -> Variante:
            parola = parole[numero - 1]
            disponibili = {k: r.sample(v, len(v)) for k, v in FRASI.items()}
            righe: list[str] = []
            for lettera in parola:
                righe.append(disponibili[lettera].pop())
                righe.append(r.choice(RIEMPITIVO))
            righe = righe[:-1]  # finisce con una riga dispari
            return Variante(
                numero=numero,
                risposta=parola,
                formato=r"^[A-Z]{5,9}$",
                dati_pubblici={
                    "consegna": "Questo rapporto interno è stato scritto da un complice di OMBRA. Applica la regola del foglio.",
                    "rapporto": [f"{i:02d}. {testo}" for i, testo in enumerate(righe, start=1)],
                },
                materiale_carta={
                    "titolo_foglio": "S21 — TRACCE NASCOSTE: ACROSTICO",
                    "regola": "Considera solo le righe DISPARI (01, 03, 05…). Leggi la PRIMA lettera di ognuna, dall'alto in basso.",
                },
            )

        return genera_uniche(rng, n, crea)


SFIDA = SfidaS21AcrosticoRapporto()
