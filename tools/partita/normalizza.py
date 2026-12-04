r"""
Normalizzazione canonica delle risposte per HACK/IN/SCHOOL.

SPECIFICA IDENTICA PER APPS SCRIPT (Game.gs):
L'ORDINE dei passaggi conta: va rispettato identico in Python e in Apps Script.
1. Normalizzazione Unicode NFKD e rimozione dei caratteri diacritici (à -> a).
2. Conversione in MAIUSCOLO.
3. Rimozione di tutto ciò che non è A-Z, 0-9, spazio, trattino o underscore (emoji, simboli, punteggiatura).
4. Collasso di qualsiasi sequenza di spazi/tab/newline in un singolo spazio (" ").
5. Rimozione spazi iniziali e finali (trim).

Esempio equivalente in JavaScript / Google Apps Script:
  function normalizzaRisposta(raw) {
    return String(raw || "")
      .normalize("NFKD")
      .replace(/[\u0300-\u036f]/g, "")
      .toUpperCase()
      .replace(/[^A-Z0-9\s\-_]/g, "")
      .replace(/\s+/g, " ")
      .trim();
  }
"""
from __future__ import annotations

import re
import unicodedata

_RE_NON_ALLOWED = re.compile(r"[^A-Z0-9\s\-_]")
_RE_MULTI_SPACE = re.compile(r"\s+")


def normalizza(valore: str) -> str:
    """Normalizza una risposta eliminando accenti, emoji, maiuscole/minuscole e spazi extra."""
    if valore is None:
        return ""
    # 1. Decomposizione NFKD e rimozione diacritici (es. à -> a, è -> e)
    nfkd = unicodedata.normalize("NFKD", str(valore))
    senza_accenti = "".join(ch for ch in nfkd if unicodedata.category(ch) != "Mn")
    # 2. Maiuscolo
    maiuscolo = senza_accenti.upper()
    # 3. Scarta emoji e simboli non consentiti (mantiene lettere, cifre, spazi, '-' e '_')
    pulito = _RE_NON_ALLOWED.sub("", maiuscolo)
    # 4. Collasso spazi multipli e trim
    return _RE_MULTI_SPACE.sub(" ", pulito).strip()