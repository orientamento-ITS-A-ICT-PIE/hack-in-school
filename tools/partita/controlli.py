"""
Suite di controlli obbligatori sull'integrità, unicità e sicurezza della partita.
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass

from .assegnazione import assegna_partita
from .modello import Assegnazione, Sfida, Squadra
from .normalizza import normalizza

CHIAVI_VIETATE = {"risposta", "flag", "soluzione", "answer"}


@dataclass(frozen=True)
class EsitoControllo:
    codice: str
    descrizione: str
    superato: bool
    dettagli: str = ""


def _trova_chiavi_vietate(nodo, percorso: str = "") -> list[str]:
    trovate: list[str] = []
    if isinstance(nodo, dict):
        for k, v in nodo.items():
            nuovo_percorso = f"{percorso}.{k}" if percorso else str(k)
            if str(k).strip().lower() in CHIAVI_VIETATE:
                trovate.append(nuovo_percorso)
            trovate.extend(_trova_chiavi_vietate(v, nuovo_percorso))
    elif isinstance(nodo, list):
        for idx, item in enumerate(nodo):
            trovate.extend(_trova_chiavi_vietate(item, f"{percorso}[{idx}]"))
    return trovate


def esegui_controlli(
    catalogo: list[Sfida],
    assegnazioni: list[Assegnazione],
    mappa_codici: dict[tuple[str, int], str],
    squadre: list[Squadra],
    seed: str | int,
) -> tuple[list[EsitoControllo], list[str]]:
    """
    Esegue i 10 controlli previsti dalla specifica.
    Ritorna (lista_esiti, lista_eccezioni_anti_fuga_documentate).
    """
    esiti: list[EsitoControllo] = []
    eccezioni_anti_fuga: list[str] = []
    num_squadre = len(squadre)
    sfide_by_id = {s.sfida_id: s for s in catalogo}

    # --- 1. Ogni squadra ha 10 posizioni, 10 sfide diverse, esattamente 2 per fase ---
    err_1: list[str] = []
    ass_per_team: dict[int, list[Assegnazione]] = defaultdict(list)
    for a in assegnazioni:
        ass_per_team[a.team_id].append(a)

    for team_id in range(1, num_squadre + 1):
        lista = ass_per_team[team_id]
        if len(lista) != 10:
            err_1.append(f"Team {team_id}: {len(lista)} assegnazioni invece di 10")
            continue
        if [x.posizione for x in lista] != list(range(1, 11)):
            err_1.append(f"Team {team_id}: posizioni non consecutive 1..10")
        if len({x.sfida_id for x in lista}) != 10:
            err_1.append(f"Team {team_id}: sfide duplicate")
        conteggio_fasi = Counter(x.fase for x in lista)
        if any(conteggio_fasi[f] != 2 for f in range(1, 6)):
            err_1.append(f"Team {team_id}: distribuzione fasi errata {dict(conteggio_fasi)}")

    esiti.append(
        EsitoControllo(
            "C01_STRUTTURA_SQUADRE",
            "10 posizioni, 10 sfide diverse, 2 per fase per ogni squadra",
            len(err_1) == 0,
            "; ".join(err_1[:5]),
        )
    )

    # --- 2. Nessuna coppia (sfida, variante) assegnata a più squadre ---
    coppie = [(a.sfida_id, a.variante) for a in assegnazioni]
    dup_2 = [k for k, v in Counter(coppie).items() if v > 1]
    esiti.append(
        EsitoControllo(
            "C02_UNICITA_VARIANTE_TEAM",
            "Nessuna coppia (sfida, variante) assegnata a più squadre",
            len(dup_2) == 0,
            f"Duplicati: {dup_2[:5]}" if dup_2 else "",
        )
    )

    # --- 3. Per ogni sfida, 25 risposte normalizzate tutte diverse ---
    err_3: list[str] = []
    for s in catalogo:
        if len(s.varianti) != 25:
            err_3.append(f"{s.sfida_id}: {len(s.varianti)} varianti invece di 25")
            continue
        risposte_norm = [normalizza(v.risposta) for v in s.varianti]
        if any(not r for r in risposte_norm):
            err_3.append(f"{s.sfida_id}: risposta vuota dopo normalizzazione")
        if len(set(risposte_norm)) != 25:
            err_3.append(f"{s.sfida_id}: solo {len(set(risposte_norm))}/25 risposte univoche")

    esiti.append(
        EsitoControllo(
            "C03_RISPOSTE_UNIVOCHE",
            "25 varianti con 25 risposte normalizzate distinte per ogni sfida",
            len(err_3) == 0,
            "; ".join(err_3[:5]),
        )
    )

    # --- 4. Ogni risposta rispetta il proprio formato regex (quando definito) ---
    err_4: list[str] = []
    for s in catalogo:
        for v in s.varianti:
            if v.formato:
                try:
                    rx = re.compile(v.formato)
                except re.error as exc:
                    err_4.append(f"{s.sfida_id} v{v.numero}: regex invalida ({exc})")
                    continue
                if not rx.fullmatch(v.risposta):
                    err_4.append(
                        f"{s.sfida_id} v{v.numero}: '{v.risposta}' non rispetta {v.formato}"
                    )

    esiti.append(
        EsitoControllo(
            "C04_FORMATO_RISPOSTE",
            "Tutte le risposte rispettano il regex `formato` dichiarato",
            len(err_4) == 0,
            "; ".join(err_4[:5]),
        )
    )

    # --- 5. Squadre consecutive nello stesso blocco di 5 non condividono sfide nella stessa fase ---
    err_5: list[str] = []
    for t in range(1, num_squadre):
        if (t - 1) // 5 == t // 5:
            for fase in range(1, 6):
                s_t = {a.sfida_id for a in ass_per_team[t] if a.fase == fase}
                s_next = {a.sfida_id for a in ass_per_team[t + 1] if a.fase == fase}
                inter = s_t & s_next
                if inter:
                    err_5.append(f"Team {t} e {t+1} condividono {inter} in fase {fase}")

    esiti.append(
        EsitoControllo(
            "C05_ADIACENZA_BLOCCO",
            "Squadre consecutive nello stesso blocco di 5 non condividono sfide per fase",
            len(err_5) == 0,
            "; ".join(err_5[:5]),
        )
    )

    # --- 6. codice_variante e token tutti univoci ---
    codici = list(mappa_codici.values())
    tokens = [sq.token for sq in squadre]
    err_6: list[str] = []
    if len(set(codici)) != len(codici):
        err_6.append("codice_variante duplicati")
    if len(set(tokens)) != len(tokens):
        err_6.append("token squadra duplicati")

    esiti.append(
        EsitoControllo(
            "C06_CODICI_E_TOKEN_UNIVOCI",
            "Tutti i codice_variante e i token squadra sono univoci",
            len(err_6) == 0,
            "; ".join(err_6),
        )
    )

    # --- 7. Nessuna fuga di risposte nei dati pubblici (salvo eccezioni esplicite documentate) ---
    err_7: list[str] = []
    for s in catalogo:
        if s.eccezione_anti_fuga:
            eccezioni_anti_fuga.append(
                f"{s.sfida_id} ({s.titolo}): {s.motivo_eccezione or 'sfida trova-dato nel rumore'}"
            )
            continue
        for v in s.varianti:
            if v.dati_pubblici is not None:
                # Anche il titolo finisce nel JSON pubblico: la risposta non deve stare nemmeno lì
                serializzato = normalizza(
                    s.titolo + " " + json.dumps(v.dati_pubblici, ensure_ascii=False)
                )
                risp = normalizza(v.risposta)
                if risp and risp in serializzato:
                    err_7.append(f"{s.sfida_id} v{v.numero}: risposta '{risp}' trovata nei dati_pubblici")

    esiti.append(
        EsitoControllo(
            "C07_NO_FUGA_DATI_PUBBLICI",
            "Nessuna risposta contenuta nei JSON pubblici (salvo eccezioni dichiarate)",
            len(err_7) == 0,
            "; ".join(err_7[:5]),
        )
    )

    # --- 8. Nessuna chiave vietata (risposta, flag, soluzione, answer) nei JSON pubblici ---
    err_8: list[str] = []
    for s in catalogo:
        for v in s.varianti:
            if v.dati_pubblici is not None:
                chiavi = _trova_chiavi_vietate(v.dati_pubblici)
                if chiavi:
                    err_8.append(f"{s.sfida_id} v{v.numero}: chiavi vietate {chiavi}")

    esiti.append(
        EsitoControllo(
            "C08_NO_CHIAVI_VIETATE",
            "Nessuna chiave risposta/flag/soluzione/answer nei JSON pubblici",
            len(err_8) == 0,
            "; ".join(err_8[:5]),
        )
    )

    # --- 9. Gli aiuti non contengono dati/risposte di nessuna variante ---
    err_9: list[str] = []
    for s in catalogo:
        aiuti_norm = normalizza(" ".join(s.aiuti))
        for v in s.varianti:
            risp = normalizza(v.risposta)
            # confronto a parola intera: un codice come "ABE" non deve risultare
            # "trovato" dentro una parola qualsiasi come "ALFABETICO"
            if len(risp) >= 3 and re.search(rf"(?<![A-Z0-9]){re.escape(risp)}(?![A-Z0-9])", aiuti_norm):
                err_9.append(f"{s.sfida_id}: aiuto contiene risposta variante {v.numero} ('{risp}')")

    esiti.append(
        EsitoControllo(
            "C09_NO_FUGA_AIUTI",
            "Gli aiuti non contengono risposte di alcuna variante",
            len(err_9) == 0,
            "; ".join(err_9[:5]),
        )
    )

    # --- 10. Determinismo: rigenerando con lo stesso seme si ottengono strutture identiche ---
    ass_check, codici_check = assegna_partita(num_squadre, catalogo, seed)
    deterministico = (ass_check == assegnazioni) and (codici_check == mappa_codici)
    esiti.append(
        EsitoControllo(
            "C10_DETERMINISMO",
            "Rigenerazione in memoria con lo stesso seme produce risultati identici",
            deterministico,
            "" if deterministico else "Discrepanza tra prima e seconda esecuzione",
        )
    )

    return esiti, eccezioni_anti_fuga