"""
Esportazione dei file della partita HACK/IN/SCHOOL in out/<seed>/:
- Sfide.csv, Varianti.csv, Assegnazioni.csv, Squadre.csv (UTF-8 con BOM)
- web/<sfida_id>/<codice_variante>.json (dati pubblici senza risposte)
- buste/squadra-XX.json (foglio QR + checklist imbustamento)
- emergenza/busta-emergenza-XX.json (Piano B offline con parametri stampati)
- qr.csv (talloncino mentore NoteBook + QR sfide per squadra)
- report.md (riepilogo, metriche d'uso, segnaposto, eccezioni e controlli)
"""
from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

from .controlli import EsitoControllo
from .modello import Assegnazione, Sfida, Squadra


def _scrivi_csv(percorso: Path, intestazione: list[str], righe: list[list[object]]) -> None:
    percorso.parent.mkdir(parents=True, exist_ok=True)
    with percorso.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f, delimiter=",", quoting=csv.QUOTE_MINIMAL)
        writer.writerow(intestazione)
        writer.writerows(righe)


def esporta_partita(
    out_dir: Path,
    seed: str | int,
    modalita: str,
    base_url: str,
    catalogo: list[Sfida],
    assegnazioni: list[Assegnazione],
    mappa_codici: dict[tuple[str, int], str],
    squadre: list[Squadra],
    esiti_controlli: list[EsitoControllo],
    eccezioni_anti_fuga: list[str],
) -> Path:
    """Scrive tutti gli artefatti nella directory `out_dir / str(seed)`."""
    base_url = base_url.rstrip("/")
    cartella_seed = out_dir / str(seed)
    cartella_seed.mkdir(parents=True, exist_ok=True)

    sfide_ordinate = sorted(catalogo, key=lambda s: s.sfida_id)
    sfide_by_id = {s.sfida_id: s for s in sfide_ordinate}
    varianti_by_key = {
        (s.sfida_id, v.numero): v
        for s in sfide_ordinate
        for v in s.varianti
    }

    # 1. Sfide.csv
    righe_sfide: list[list[object]] = []
    for s in sfide_ordinate:
        righe_sfide.append([
            s.sfida_id,
            s.fase,
            s.indice_fase,
            s.titolo,
            s.tipo,
            s.punti_base,
            s.bonus[0],
            s.bonus[1],
            s.bonus[2],
            s.costi_aiuto[0],
            s.costi_aiuto[1],
            s.costi_aiuto[2],
            s.aiuti[0],
            s.aiuti[1],
            s.aiuti[2],
        ])
    _scrivi_csv(
        cartella_seed / "Sfide.csv",
        [
            "sfida_id", "fase", "indice_fase", "titolo", "tipo", "punti_base",
            "bonus_1", "bonus_2", "bonus_3",
            "costo_aiuto_1", "costo_aiuto_2", "costo_aiuto_3",
            "testo_aiuto_1", "testo_aiuto_2", "testo_aiuto_3",
        ],
        righe_sfide,
    )

    # 2. Varianti.csv (SEGRETO: contiene le risposte)
    righe_varianti: list[list[object]] = []
    for s in sfide_ordinate:
        for v in s.varianti:
            codice = mappa_codici[(s.sfida_id, v.numero)]
            righe_varianti.append([
                s.sfida_id,
                v.numero,
                codice,
                v.risposta,
                v.formato or "",
            ])
    _scrivi_csv(
        cartella_seed / "Varianti.csv",
        ["sfida_id", "variante", "codice_variante", "risposta", "formato"],
        righe_varianti,
    )

    # 3. Assegnazioni.csv
    righe_assegnazioni: list[list[object]] = [
        [a.team_id, a.posizione, a.fase, a.sfida_id, a.variante, a.codice_variante]
        for a in assegnazioni
    ]
    _scrivi_csv(
        cartella_seed / "Assegnazioni.csv",
        ["team_id", "posizione", "fase", "sfida_id", "variante", "codice_variante"],
        righe_assegnazioni,
    )

    # 4. Squadre.csv (SEGRETO: contiene i token + colonne anti-sabotaggio)
    righe_squadre: list[list[object]] = [
        [
            sq.team_id,
            sq.token,
            sq.nome_codice,
            "TRUE" if sq.nome_confermato else "FALSE",
            sq.mentore,
            sq.device_id,
            sq.pin_dispositivo,
        ]
        for sq in squadre
    ]
    _scrivi_csv(
        cartella_seed / "Squadre.csv",
        [
            "team_id", "token", "nome_codice", "nome_confermato",
            "mentore", "device_id", "pin_dispositivo",
        ],
        righe_squadre,
    )

    # 5. JSON pubblici web/<sfida_id>/<codice_variante>.json (MAI risposte)
    for s in sfide_ordinate:
        for v in s.varianti:
            if v.dati_pubblici is not None:
                codice = mappa_codici[(s.sfida_id, v.numero)]
                percorso_json = cartella_seed / "web" / s.sfida_id / f"{codice}.json"
                percorso_json.parent.mkdir(parents=True, exist_ok=True)
                payload = {
                    "sfida_id": s.sfida_id,
                    "titolo": s.titolo,
                    "fase": s.fase,
                    "codice_variante": codice,
                    **v.dati_pubblici,
                }
                percorso_json.write_text(
                    json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )

    # 6. Buste squadra, Buste emergenza (Piano B) e qr.csv
    ass_per_team: dict[int, list[Assegnazione]] = defaultdict(list)
    for a in assegnazioni:
        ass_per_team[a.team_id].append(a)

    righe_qr: list[list[object]] = []
    for sq in squadre:
        t_str = f"{sq.team_id:02d}"
        url_notebook = f"{base_url}/notebook.html?t={sq.team_id}&k={sq.token}"
        # Talloncino separato per il mentore (anti-sabotaggio)
        righe_qr.append([f"talloncino-mentore-{t_str}.png", url_notebook])

        sfide_busta: list[dict[str, object]] = []
        sfide_emergenza: list[dict[str, object]] = []
        checklist_fogli: list[str] = [f"Foglio QR Squadra #{t_str}"]

        for a in ass_per_team[sq.team_id]:
            sfida = sfide_by_id[a.sfida_id]
            variante = varianti_by_key[(a.sfida_id, a.variante)]
            has_web = variante.dati_pubblici is not None
            url_sfida = (
                f"{base_url}/sfide/{a.sfida_id}/?v={a.codice_variante}"
                if has_web
                else None
            )
            if url_sfida:
                righe_qr.append([
                    f"sq-{t_str}-pos-{a.posizione:02d}-{a.sfida_id}-{a.codice_variante}.png",
                    url_sfida,
                ])

            checklist_fogli.append(
                f"Pos.{a.posizione:02d} — Foglio standard [{a.sfida_id}] {sfida.titolo}"
            )

            sfide_busta.append({
                "posizione": a.posizione,
                "fase": a.fase,
                "sfida_id": a.sfida_id,
                "titolo": sfida.titolo,
                "tipo": sfida.tipo,
                "codice_variante": a.codice_variante,
                "url_qr": url_sfida,
                "materiale_carta": variante.materiale_carta,
            })

            # Busta emergenza Piano B: include sia i dati web sia i parametri carta
            sfide_emergenza.append({
                "posizione": a.posizione,
                "fase": a.fase,
                "sfida_id": a.sfida_id,
                "titolo": sfida.titolo,
                "codice_variante": a.codice_variante,
                "formato_atteso": variante.formato,
                "materiale_carta": variante.materiale_carta,
                "dati_variante_offline": variante.dati_pubblici,
            })

        busta_path = cartella_seed / "buste" / f"squadra-{t_str}.json"
        busta_path.parent.mkdir(parents=True, exist_ok=True)
        busta_path.write_text(
            json.dumps(
                {
                    "team_id": sq.team_id,
                    "talloncino_mentore": {
                        "nota": "Consegnare SOLO al mentore; non inserire nel foglio QR condiviso",
                        "url_notebook": url_notebook,
                        "qr_file": f"talloncino-mentore-{t_str}.png",
                    },
                    "checklist_imbustamento": checklist_fogli,
                    "sfide": sfide_busta,
                },
                ensure_ascii=False,
                indent=2,
            ) + "\n",
            encoding="utf-8",
        )

        emergenza_path = cartella_seed / "emergenza" / f"busta-emergenza-{t_str}.json"
        emergenza_path.parent.mkdir(parents=True, exist_ok=True)
        emergenza_path.write_text(
            json.dumps(
                {
                    "team_id": sq.team_id,
                    "piano_b": "Utilizzare SOLO in caso di assenza totale di connettività 4G/5G",
                    "sfide": sfide_emergenza,
                },
                ensure_ascii=False,
                indent=2,
            ) + "\n",
            encoding="utf-8",
        )

    _scrivi_csv(cartella_seed / "qr.csv", ["file_png", "url"], righe_qr)

    # 7. report.md
    uso_sfide = Counter(a.sfida_id for a in assegnazioni)
    segnaposto = [s for s in sfide_ordinate if s.segnaposto]

    righe_report = [
        f"# Report Generazione Partita — HACK/IN/SCHOOL",
        "",
        f"- **Seme (`--seed`)**: `{seed}`",
        f"- **Modalità**: `{modalita}`",
        f"- **Squadre generate**: `{len(squadre)}` (capienza max: 62)",
        f"- **Base URL**: `{base_url}`",
        f"- **Sfide segnaposto presenti**: `{len(segnaposto)} / 25`",
        "",
        "## 1. Esito Controlli di Integrità",
        "",
        "| Controllo | Esito | Descrizione | Dettagli |",
        "| --- | --- | --- | --- |",
    ]
    for c in esiti_controlli:
        badge = "OK" if c.superato else "FALLITO"
        righe_report.append(f"| `{c.codice}` | **{badge}** | {c.descrizione} | {c.dettagli or '—'} |")

    if eccezioni_anti_fuga:
        righe_report.extend([
            "",
            "## 2. Eccezioni Anti-Fuga Dichiarate (Sfide 'Trova il dato nel rumore')",
            "",
            *[f"- {ecc}" for ecc in eccezioni_anti_fuga],
        ])

    if segnaposto:
        righe_report.extend([
            "",
            "## 3. Sfide Segnaposto (da sostituire prima di `--modalita evento`)",
            "",
            *[f"- **{s.sfida_id}** (Fase {s.fase}): {s.titolo}" for s in segnaposto],
        ])

    righe_report.extend([
        "",
        "## 4. Utilizzo Catalogo Sfide e Varianti",
        "",
        "| Sfida | Fase | Titolo | Tipo | Stato | Varianti Usate | Varianti Libere |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ])
    for s in sfide_ordinate:
        usate = uso_sfide[s.sfida_id]
        libere = 25 - usate
        stato_str = "Segnaposto" if s.segnaposto else "Pronta"
        righe_report.append(
            f"| `{s.sfida_id}` | {s.fase} | {s.titolo} | `{s.tipo}` | {stato_str} | {usate} / 25 | {libere} |"
        )

    (cartella_seed / "report.md").write_text("\n".join(righe_report) + "\n", encoding="utf-8")
    return cartella_seed