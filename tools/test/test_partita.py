"""
Suite pytest per il generatore della partita HACK/IN/SCHOOL.
Eseguire con: python -m pytest tools/test
"""
from __future__ import annotations

import sys
from collections import Counter, defaultdict
from pathlib import Path

import pytest

# Aggiunge `tools/` al path per consentire l'import diretto di `partita` e `genera_partita`
TOOLS_DIR = Path(__file__).resolve().parents[1]
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from genera_partita import _genera_squadre, esegui_cli  # noqa: E402
from partita.assegnazione import MAX_SQUADRE, assegna_partita  # noqa: E402
from partita.controlli import esegui_controlli  # noqa: E402
from partita.normalizza import normalizza  # noqa: E402
from partita.sfide import carica_catalogo  # noqa: E402


@pytest.mark.parametrize("num_squadre", [1, 5, 6, 30, 45, 62])
def test_proprieta_assegnazione_e_controlli(num_squadre: int) -> None:
    seed = "20261204"
    catalogo = carica_catalogo(seed=seed)
    squadre = _genera_squadre(num_squadre)
    assegnazioni, mappa_codici = assegna_partita(num_squadre, catalogo, seed=seed)

    esiti, _ = esegui_controlli(catalogo, assegnazioni, mappa_codici, squadre, seed=seed)
    falliti = [c for c in esiti if not c.superato]
    assert not falliti, f"Controlli falliti per N={num_squadre}: {falliti}"

    # Verifica bilanciamento nei blocchi completi di 5 squadre: ogni sfida usata 2 volte per blocco
    num_blocchi_completi = num_squadre // 5
    for b in range(num_blocchi_completi):
        team_blocco = set(range(b * 5 + 1, (b + 1) * 5 + 1))
        uso_blocco = Counter(a.sfida_id for a in assegnazioni if a.team_id in team_blocco)
        assert len(uso_blocco) == 25
        assert all(count == 2 for count in uso_blocco.values())


def test_limite_massimo_squadre_63_fallisce() -> None:
    catalogo = carica_catalogo(seed="test63")
    with pytest.raises(ValueError, match=str(MAX_SQUADRE)):
        assegna_partita(63, catalogo, seed="test63")


def test_nessuna_coppia_squadre_con_stesso_set_a_62() -> None:
    seed = "capienza-massima"
    catalogo = carica_catalogo(seed=seed)
    assegnazioni, _ = assegna_partita(62, catalogo, seed=seed)

    set_per_team: dict[int, frozenset[str]] = {}
    by_team: dict[int, list[str]] = defaultdict(list)
    for a in assegnazioni:
        by_team[a.team_id].append(a.sfida_id)

    for tid, lista in by_team.items():
        set_per_team[tid] = frozenset(lista)

    assert len(set(set_per_team.values())) == 62


def test_normalizzazione_casi_limite() -> None:
    assert normalizza("  città   éterna  ") == "CITTA ETERNA"
    assert normalizza("Ombra-4821") == "OMBRA-4821"
    assert normalizza("Birba2009 🎂🎉") == "BIRBA2009"
    assert normalizza("\t\n  a\t\tb\n") == "A B"
    assert normalizza(None) == ""  # type: ignore[arg-type]


def test_determinismo_file_csv(tmp_path: Path) -> None:
    out_1 = tmp_path / "run1"
    out_2 = tmp_path / "run2"

    rc1 = esegui_cli(["--squadre", "45", "--seed", "20261204", "--out", str(out_1), "--modalita", "prova"])
    # I token sono casuali per scelta (non derivano dal seme): per confrontare anche
    # Squadre.csv e qr.csv la seconda esecuzione riusa i token della prima.
    rc2 = esegui_cli([
        "--squadre", "45", "--seed", "20261204", "--out", str(out_2), "--modalita", "prova",
        "--token-da", str(out_1 / "20261204" / "Squadre.csv"),
    ])
    assert rc1 == 0 and rc2 == 0

    for nome_csv in ["Sfide.csv", "Varianti.csv", "Assegnazioni.csv", "Squadre.csv", "qr.csv"]:
        b1 = (out_1 / "20261204" / nome_csv).read_bytes()
        b2 = (out_2 / "20261204" / nome_csv).read_bytes()
        assert b1 == b2, f"Il file {nome_csv} non è deterministico byte-per-byte"


def test_modalita_evento_blocca_se_ci_sono_segnaposto(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Se anche una sola sfida è segnaposto, la modalità evento deve bloccare l'export."""
    import genera_partita
    from partita.sfide.segnaposto import crea_sfida_segnaposto

    originale = genera_partita.carica_catalogo

    def catalogo_con_segnaposto(seed, n_varianti=25):
        cat = originale(seed=seed, n_varianti=n_varianti)
        cat[0] = crea_sfida_segnaposto("S01", seed=seed, n=n_varianti)
        return cat

    monkeypatch.setattr(genera_partita, "carica_catalogo", catalogo_con_segnaposto)
    rc = esegui_cli(["--squadre", "10", "--seed", "a" * 32, "--out", str(tmp_path), "--modalita", "evento"])
    assert rc == 1


def test_catalogo_completo_nessun_segnaposto() -> None:
    catalogo = carica_catalogo(seed="b" * 32)
    assert [s.sfida_id for s in catalogo] == [f"S{i:02d}" for i in range(1, 26)]
    assert not [s.sfida_id for s in catalogo if s.segnaposto]
    # coerenza fase / indice_fase con lo schema S01–S05 = fase 1, ecc.
    for i, s in enumerate(catalogo):
        assert (s.fase, s.indice_fase) == (i // 5 + 1, i % 5), s.sfida_id


def test_modalita_evento_completa_con_seme_forte(tmp_path: Path) -> None:
    rc = esegui_cli(["--squadre", "45", "--seed", "c" * 32, "--out", str(tmp_path), "--modalita", "evento"])
    assert rc == 0


@pytest.mark.parametrize("seme", ["d" * 32, "e" * 32, "f" * 32])
def test_catalogo_stabile_su_semi_diversi(seme: str) -> None:
    """I generatori devono riuscire con semi qualsiasi (nessun ciclo infinito, controlli verdi)."""
    catalogo = carica_catalogo(seed=seme)
    squadre = _genera_squadre(62)
    assegnazioni, mappa = assegna_partita(62, catalogo, seed=seme)
    esiti, _ = esegui_controlli(catalogo, assegnazioni, mappa, squadre, seed=seme)
    assert all(e.superato for e in esiti), [e for e in esiti if not e.superato]


def test_mastermind_soluzione_unica() -> None:
    from partita.sfide.s13_pin_cassaforte import compatibili
    catalogo = carica_catalogo(seed="g" * 32)
    s13 = next(s for s in catalogo if s.sfida_id == "S13")
    for v in s13.varianti:
        tentativi = [
            (t["pin_provato"].replace(" ", ""), (t["giuste_al_posto"], t["giuste_fuori_posto"]))
            for t in v.dati_pubblici["tentativi"]
        ]
        assert compatibili(tentativi) == [v.risposta]


def test_token_casuali_senza_token_da(tmp_path: Path) -> None:
    """Senza --token-da, due generazioni con lo stesso seme hanno token diversi."""
    rc1 = esegui_cli(["--squadre", "5", "--seed", "20261204", "--out", str(tmp_path / "a")])
    rc2 = esegui_cli(["--squadre", "5", "--seed", "20261204", "--out", str(tmp_path / "b")])
    assert rc1 == 0 and rc2 == 0
    a = (tmp_path / "a" / "20261204" / "Squadre.csv").read_bytes()
    b = (tmp_path / "b" / "20261204" / "Squadre.csv").read_bytes()
    assert a != b


def test_modalita_evento_rifiuta_seme_debole(tmp_path: Path) -> None:
    rc = esegui_cli(["--squadre", "10", "--seed", "20261204", "--out", str(tmp_path), "--modalita", "evento"])
    assert rc == 2
    assert not (tmp_path / "20261204").exists()


def test_seme_omesso_e_lungo(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    rc = esegui_cli(["--squadre", "3", "--out", str(tmp_path)])
    assert rc == 0
    cartelle = [p.name for p in tmp_path.iterdir()]
    assert len(cartelle) == 1 and len(cartelle[0]) >= 24


def test_normalizzazione_ordine_maiuscolo_prima_del_filtro() -> None:
    # Allineata allo snippet JS di normalizza.py (verificato anche con Node).
    assert normalizza("Straße") == "STRASSE"
    assert normalizza("18/04/2008") == "18042008"
    assert normalizza("Ñandú_x") == "NANDU_X"
