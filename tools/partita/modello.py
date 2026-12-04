"""
Modello dati immutabile per la generazione e validazione della partita HACK/IN/SCHOOL.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Variante:
    """Singola variante parametrica di una sfida (1..25)."""
    numero: int                      # 1..25
    risposta: str                    # Già normalizzata con normalizza()
    formato: str | None              # Regex JS-compatibile (es. r"^\d{8}$"), None se libero
    dati_pubblici: dict | None       # Payload JSON pubblico per pagina web/QR (MAI la risposta)
    materiale_carta: dict            # Testi/campi per stampa unione / busta emergenza


@dataclass(frozen=True)
class Sfida:
    """Definizione completa di una sfida del catalogo (S01..S25)."""
    sfida_id: str                    # Es. "S01"
    fase: int                        # 1..5
    indice_fase: int                 # 0..4
    titolo: str                      # Titolo mostrato in NoteBook e checklist
    tipo: str                        # "web" | "carta_qr"
    punti_base: int
    bonus: tuple[int, int, int]      # Bonus velocità 1°, 2°, 3° posto
    costi_aiuto: tuple[int, int, int]
    aiuti: tuple[str, str, str]      # Validi per TUTTE le varianti (nessun dato specifico)
    segnaposto: bool = False
    eccezione_anti_fuga: bool = False  # True per sfide "trova il dato nel rumore" (S02,S03,S04,S14,S22,S24)
    motivo_eccezione: str = ""
    varianti: tuple[Variante, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class Assegnazione:
    """Assegnazione di una sfida + variante univoca a una squadra."""
    team_id: int                     # 1..N
    posizione: int                   # 1..10
    fase: int                        # 1..5
    sfida_id: str                    # "S01".."S25"
    variante: int                    # 1..25
    codice_variante: str             # Codice casuale univoco (es. "K7Q2")


@dataclass(frozen=True)
class Squadra:
    """Anagrafica iniziale della squadra per Squadre.csv."""
    team_id: int
    token: str                       # Token segreto NoteBook (8 char, da secrets)
    nome_codice: str = ""            # Vuoto: compilato in fase 'attesa'
    nome_confermato: bool = False
    mentore: str = ""
    device_id: str = ""              # Popolato al primo conferma nome (anti-sabotaggio)
    pin_dispositivo: str = ""        # PIN 4 cifre per autorizzare altri telefoni del team