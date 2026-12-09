"""A07 - Normalizzazione identica in Python, Game.gs e notebook.html.

I risultati attesi sono stati verificati il 2026-12-09 eseguendo nel browser
le funzioni normalizzaRisposta di Game.gs, docs/assets/mascotte.js e
docs/notebook.html: tutte e tre danno esattamente questi valori.
Se si cambia la normalizzazione, va cambiata nei 4 posti e qui.
"""
import pytest

from partita.normalizza import normalizza

CASI = [
    ("Perch\u00e9", "PERCHE"),
    ("perche'", "PERCHE"),
    ("L'ACQUA", "LACQUA"),
    ("l\u2019acqua", "LACQUA"),
    ("  doppio   spazio  ", "DOPPIO SPAZIO"),
    ("Stra\u00dfe", "STRASSE"),
    ("STRASSE", "STRASSE"),
    ("\ufb01le", "FILE"),
    ("caf\u00e9 cr\u00e8me", "CAFE CREME"),
    ("\u00c5ngstr\u00f6m", "ANGSTROM"),
    ("\ud83d\udd25flag\ud83d\udd25", "FLAG"),
    ("flag-123_ok", "FLAG-123_OK"),
    ("flag \u2013 123", "FLAG 123"),
    ("flag\u2014123", "FLAG123"),
    ("tab\tqui", "TAB QUI"),
    ("a\nb", "A B"),
    ("\u00c7A VA", "CA VA"),
    ("\u00f1and\u00fa", "NANDU"),
    ("\u0152uvre", "UVRE"),
    ("\u00e6sir", "SIR"),
    ("\u00f8", ""),
    ("\u0142", ""),
    ("\u0130stanbul", "ISTANBUL"),
    ("\u0131i", "II"),
    ("\u2460\u2461\u2462", "123"),
    ("\uff46\uff55\uff4c\uff4c", "FULL"),
    ("x\u00b2", "X2"),
    ("\u00bd", "12"),
    ("\u00a0nbsp\u00a0", "NBSP"),
    ("zero\u200bwidth", "ZEROWIDTH"),
    ("bom\ufeffx", "BOM X"),
    ("A\u001cB", "AB"),
    ("\u216b", "XII"),
    ("\u00b5", ""),
    ("\u01c5emal", "DZEMAL"),
    ("\ufb00", "FF"),
    ("\u01c8", "LJ"),
    ("", ""),
    ("   ", ""),
    ("ABC123", "ABC123"),
    ("abc 123", "ABC 123"),
    ("1.234,56", "123456"),
    ("#Hash!?", "HASH"),
    ("<b>ciao</b>", "BCIAOB"),
    ("\u00d6l\u00e7ek", "OLCEK"),
    ("\u1f08\u03b8\u1fc6\u03bd\u03b1\u03b9", ""),
    ("\u041f\u0440\u0438\u0432\u0435\u0442", ""),
    ("\u65e5\u672c", ""),
    ("\u015f", "S"),
    ("\u0111", ""),
    ("\u0127", ""),
]


@pytest.mark.parametrize("grezza,attesa", CASI)
def test_normalizza_come_javascript(grezza, attesa):
    assert normalizza(grezza) == attesa


def test_none_diventa_vuota():
    assert normalizza(None) == ""
