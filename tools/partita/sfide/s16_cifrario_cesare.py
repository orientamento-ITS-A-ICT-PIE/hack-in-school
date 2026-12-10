"""
S16 — Cifrario di Cesare (Fase 4 · Messaggi Segreti, modalità Carta + QR).
Sul foglio cartaceo è stampato l'alfabeto di 26 lettere con i relativi indici.
Il QR mostra il messaggio cifrato e un indizio logico per ricavare lo spostamento.
"""
from __future__ import annotations

import random

from ..modello import Variante
from ..normalizza import normalizza

PAROLE_CYBER = [
    "FIREWALL", "BACKDOOR", "MALWARE", "PHISHING", "BOTNET", "ROOTKIT",
    "EXPLOIT", "PAYLOAD", "KEYLOGGER", "RANSOMWARE", "TROJAN", "SPYWARE",
    "HONEYPOT", "SANDBOX", "PROTOCOL", "GATEWAY", "ETHERNET", "TERMINAL",
    "KERNEL", "LINUX", "UBUNTU", "DEBIAN", "PYTHON", "COMPILER",
    "DATABASE", "ENCRYPT", "DECRYPT", "CIPHER", "HASHING", "CHECKSUM",
    "TOKEN", "SESSION", "COOKIE", "BROWSER", "SERVER", "CLIENT",
    "ROUTER", "SWITCH", "SUBNET", "PACKET", "SOCKET", "DOMAIN",
    "BACKUP", "SNAPSHOT", "CLOUD", "CLUSTER", "DOCKER", "WEBHOOK",
]

# Coppie (spostamento 3..23, indizio non ovvio sullo spostamento)
INDIZI_SHIFT: list[tuple[int, str]] = [
    (3, "Lo spostamento è il numero di colori della bandiera italiana."),
    (4, "Lo spostamento è il numero delle stagioni in un anno."),
    (5, "Lo spostamento è il numero delle fasi di questa gara HACK/IN/SCHOOL."),
    (6, "Lo spostamento è il numero di facce di un cubo standard."),
    (7, "Lo spostamento è il numero dei giorni di una settimana."),
    (8, "Lo spostamento è il numero di bit che formano 1 byte."),
    (9, "Lo spostamento è il numero di lettere della parola GIOVEDI, più 2."),
    (10, "Lo spostamento è il numero totale di sfide giocate da ogni squadra."),
    (11, "Lo spostamento è il numero di giocatori in campo di una squadra di calcio."),
    (12, "Lo spostamento è il numero di mesi in un anno."),
    (13, "Lo spostamento è la metà delle lettere dell'alfabeto internazionale (26)."),
    (14, "Lo spostamento è il numero di giorni in due settimane."),
    (15, "Lo spostamento è il numero di lettere della parola CYBERSICUREZZA, più 1."),
    (16, "Lo spostamento è il numero di anni che si compiono 2 anni prima della maggiore età."),
    (17, "Lo spostamento è il numero primo subito dopo 13."),
    (18, "Lo spostamento è l'età minima per conseguire la patente B in Italia."),
    (19, "Lo spostamento è il numero primo subito dopo 17."),
    (20, "Lo spostamento è il numero di dita di mani e piedi messe insieme."),
    (21, "Lo spostamento è la somma dei punti su un dado a 6 facce (1+2+3+4+5+6)."),
    (22, "Lo spostamento è il doppio del numero di giocatori di una squadra di calcio."),
    (23, "Lo spostamento è il numero di giocatori in campo in una partita di calcio (due squadre), più 1."),
]


def _cifra_cesare(testo: str, shift: int) -> str:
    risultato: list[str] = []
    for ch in testo:
        if "A" <= ch <= "Z":
            nuovo = chr((ord(ch) - ord("A") + shift) % 26 + ord("A"))
            risultato.append(nuovo)
        else:
            risultato.append(ch)
    return "".join(risultato)


class SfidaS16CifrarioCesare:
    sfida_id = "S16"
    fase = 4
    indice_fase = 0
    titolo = "Cifrario di Cesare"
    tipo = "carta_qr"
    punti_base = 120
    bonus = (35, 25, 15)
    costi_aiuto = (15, 30, 45)
    aiuti = (
        "Nel cifrario di Cesare ogni lettera viene spostata in avanti di N posizioni per cifrare: per decifrare devi tornare indietro di N posizioni.",
        "Usa la striscia alfabetica stampata sul foglio cartaceo contando all'indietro a partire dalla Z quando superi la A.",
        "Risolvi prima l'indizio numerico per trovare N (tra 3 e 23), poi applica lo stesso spostamento inverso a tutte le lettere della parola.",
    )
    segnaposto = False
    eccezione_anti_fuga = False
    motivo_eccezione = ""

    def genera(self, rng: random.Random, n: int = 25) -> list[Variante]:
        if len(PAROLE_CYBER) < n:
            raise ValueError("Servono almeno 25 parole distinte per S16.")

        parole_scelte = rng.sample(PAROLE_CYBER, n)
        varianti: list[Variante] = []

        for num, parola in enumerate(parole_scelte, start=1):
            shift, indizio = rng.choice(INDIZI_SHIFT)
            risposta = normalizza(parola)
            cifrata = _cifra_cesare(risposta, shift)

            varianti.append(
                Variante(
                    numero=num,
                    risposta=risposta,
                    formato=r"^[A-Z]{5,12}$",
                    dati_pubblici={
                        "consegna": (
                            "Decifra la parola intercettata applicando il Cifrario di Cesare inverso "
                            "con lo spostamento ricavato dall'indizio."
                        ),
                        "messaggio_cifrato": cifrata,
                        "indizio_spostamento": indizio,
                    },
                    materiale_carta={
                        "titolo_foglio": "S16 — MESSAGGI SEGRETI: CIFRARIO DI CESARE",
                        "alfabeto_riferimento": "A B C D E F G H I J K L M N O P Q R S T U V W X Y Z",
                        "regola_fissa": (
                            "Il messaggio intercettato è stato cifrato spostando ogni lettera in AVANTI "
                            "di N posizioni nell'alfabeto internazionale (26 lettere). Per tornare al testo "
                            "in chiaro sposta ogni lettera all'INDIETRO di N posizioni."
                        ),
                    },
                )
            )

        return varianti


SFIDA = SfidaS16CifrarioCesare()