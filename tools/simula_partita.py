#!/usr/bin/env python3
"""
Simulazione end-to-end di HACK/IN/SCHOOL con 3 squadre automatiche.

Parla con la VERA Web App Apps Script (quella in docs/assets/config.js o --api),
collegata a un Foglio DI PROVA in cui sono stati importati i CSV di una partita
generata con:   python tools/genera_partita.py --squadre 3 --seed <seme> --out out/

Fa la regia (login, reset, avvio, pausa, OMBRA, stop, rivela) e gioca con 3 squadre
dal comportamento diverso, controllando a ogni passo che il backend risponda come
da specifica. Alla fine ricalcola la classifica attesa e la confronta con `finale`.

  Squadra 1 "perfetta":   10 risposte giuste, nessun aiuto
  Squadra 2 "media":       7 giuste, 3 sbagliate, 2 aiuti
  Squadra 3 "in difficoltà": 4 giuste, 2 sbagliate, 4 non inviate, 4 aiuti

ATTENZIONE: esegue un RESET della partita sul Foglio collegato. Usalo SOLO con il
Foglio di prova, mai con quello dell'evento.

Uso:
  1) python tools/genera_partita.py --squadre 3 --seed prova-simulazione-3-squadre-0001 --out out/
  2) python tools/simula_partita.py --prepara --dati out/prova-simulazione-3-squadre-0001
     (crea i CSV delle schede mancanti: Config, Risposte, Aiuti, Log, Dossier, ...)
  3) importa TUTTI i CSV nel Foglio di prova, una scheda per file, con l'opzione
     "Converti testo in numeri, date e formule" DISATTIVATA
  4) python tools/simula_partita.py --dati out/prova-simulazione-3-squadre-0001 --pin <PIN_REGIA>
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from partita.normalizza import normalizza  # noqa: E402

ESITI: list[tuple[bool, str, str]] = []


# ---------------------------------------------------------------- utilità

def controlla(condizione: bool, descrizione: str, dettaglio: object = "") -> bool:
    ESITI.append((bool(condizione), descrizione, "" if condizione else str(dettaglio)[:300]))
    stato = "OK     " if condizione else "FALLITO"
    print(f"  [{stato}] {descrizione}" + ("" if condizione else f"\n            -> {str(dettaglio)[:300]}"))
    return bool(condizione)


def leggi_csv(percorso: Path) -> list[dict]:
    with percorso.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def api_url_da_config(radice: Path) -> str:
    testo = (radice / "docs" / "assets" / "config.js").read_text(encoding="utf-8")
    m = re.search(r'API_URL:\s*"([^"]+)"', testo)
    if not m:
        raise SystemExit("API_URL non trovato in docs/assets/config.js: passa --api")
    return m.group(1)


class Client:
    def __init__(self, url: str, pausa_s: float):
        self.url = url
        self.pausa_s = pausa_s

    def __call__(self, **payload) -> dict:
        dati = json.dumps(payload).encode("utf-8")
        for tentativo in range(4):
            req = urllib.request.Request(
                self.url, data=dati, headers={"Content-Type": "text/plain;charset=utf-8"}, method="POST"
            )
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    risposta = json.loads(r.read().decode("utf-8"))
            except Exception as exc:  # rete o risposta non JSON
                risposta = {"ok": False, "error": f"ECCEZIONE_CLIENT: {exc}"}
            if risposta.get("error") != "SERVER_OCCUPATO":
                break
            time.sleep(1 + tentativo)
        time.sleep(self.pausa_s)  # rispetta le quote di Apps Script
        return risposta


SCHEDE_EXTRA = {
    "Config": (["chiave", "valore"], [
        ["stato_gioco", "attesa"], ["round_aperto", "0"], ["durata_ms", "5400000"], ["fine_gioco", "0"],
        ["tempo_residuo_ms", "0"], ["rivela_classifica", "FALSE"], ["max_invii_bonus", "3"],
    ]),
    "Risposte": (["team_id", "posizione", "sfida_id", "risposta", "ora_invio", "corretta"], []),
    "Risposte_bonus": (["team_id", "risposta", "ora_invio", "bonus_id"], []),
    "Aiuti": (["ora", "team_id", "posizione", "sfida_id", "livello", "costo"], []),
    "Log": (["ora", "team_id", "azione", "dettagli"], []),
    "Dossier": (["capitolo", "titolo", "testo"],
                [[str(i), f"Capitolo {i} (prova)", f"Testo di prova del capitolo {i}."] for i in range(1, 11)]),
    "Eventi_OMBRA": (["id", "tipo", "fase", "testo", "durata_s", "stato"], [
        ["E01", "provocazione", "", "Vi vedo. Qualcuno è ancora fermo al primo step.", "20", "in coda"],
        ["E02", "indizio", "3", "Le password deboli nascondono spesso una data importante.", "20", "in coda"],
    ]),
    "Bonus": (["bonus_id", "flag", "punti", "dove"], [["B01", "ispettore 01", "50", "sorgente notebook.html"]]),
}


def prepara(dati: Path) -> None:
    for nome, (intestazione, righe) in SCHEDE_EXTRA.items():
        with (dati / f"{nome}.csv").open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(intestazione)
            w.writerows(righe)
        print(f"  creato {nome}.csv")
    print("\nOra importa nel Foglio di prova questi file + Sfide, Varianti, Assegnazioni, Squadre:")
    print("una scheda per file, nome scheda = nome file, 'Converti testo in numeri, date e formule' DISATTIVATO.")


# ---------------------------------------------------------------- scenario

def esegui(args: argparse.Namespace) -> int:
    radice = Path(__file__).resolve().parents[1]
    dati = Path(args.dati)
    api = Client(args.api or api_url_da_config(radice), args.pausa)

    squadre = {int(r["team_id"]): r for r in leggi_csv(dati / "Squadre.csv")}
    sfide = {r["sfida_id"]: r for r in leggi_csv(dati / "Sfide.csv")}
    varianti = {(r["sfida_id"], int(r["variante"])): r for r in leggi_csv(dati / "Varianti.csv")}
    assegn: dict[int, list[dict]] = {}
    for r in leggi_csv(dati / "Assegnazioni.csv"):
        assegn.setdefault(int(r["team_id"]), []).append(r)
    for lista in assegn.values():
        lista.sort(key=lambda a: int(a["posizione"]))

    if sorted(squadre) != [1, 2, 3]:
        print("Servono esattamente 3 squadre: genera con --squadre 3.")
        return 2

    def risposta_giusta(team: int, pos: int) -> str:
        a = assegn[team][pos - 1]
        return varianti[(a["sfida_id"], int(a["variante"]))]["risposta"]

    def risposta_sbagliata(team: int, pos: int) -> str:
        """Una risposta sbagliata ma con il FORMATO giusto (così arriva davvero al confronto)."""
        giusta = risposta_giusta(team, pos)
        a = assegn[team][pos - 1]
        fmt = varianti[(a["sfida_id"], int(a["variante"]))]["formato"]
        for i in range(len(giusta) - 1, -1, -1):
            c = giusta[i]
            for alt in ("7", "3", "Q", "K", "A", "B"):
                if alt != c and (alt.isdigit() == c.isdigit()):
                    cand = giusta[:i] + alt + giusta[i + 1:]
                    if not fmt or re.fullmatch(fmt, cand):
                        return cand
        return giusta + "X"

    dev = {t: f"SIM-DEV-{t}" for t in squadre}
    tok = {t: squadre[t]["token"] for t in squadre}

    def sq(team: int, device: str | None = None, pin: str | None = None, **extra) -> dict:
        corpo = {"team": team, "token": tok[team], "device_id": device or dev[team]}
        if pin:
            corpo["pin_dispositivo"] = pin
        corpo.update(extra)
        return api(**corpo)

    print("\n== 0. Regia: login e reset")
    r = api(action="login", pin="000000-sbagliato")
    controlla(r.get("error") == "PIN_ERRATO", "PIN sbagliato rifiutato", r)
    r = api(action="login", pin=args.pin)
    if not controlla(r.get("ok") and r["data"].get("sessione"), "Login regia con PIN corretto", r):
        return 1
    ses = r["data"]["sessione"]

    def admin(comando: str, parametro=None) -> dict:
        corpo = {"action": "admin", "sessione": ses, "comando": comando}
        if parametro is not None:
            corpo["parametro"] = parametro
        return api(**corpo)

    r = api(action="live")
    controlla(r.get("error") == "NON_AUTORIZZATO", "live senza sessione rifiutato", r)
    controlla(admin("reset").get("ok"), "Reset partita")

    print("\n== 1. Attesa: nomi squadra e anti-sabotaggio")
    r = sq(1, action="invia", posizione=1, risposta="X")
    controlla(r.get("error") == "GIOCO_NON_ATTIVO", "Invio rifiutato prima del via", r)
    r = api(action="stato", team=1, token="TOKEN-FALSO", device_id=dev[1])
    controlla(r.get("error") == "TOKEN_NON_VALIDO", "Token falso rifiutato", r)

    nomi = {1: "Volpi Rosse", 2: "Gufi Neri", 3: "Lupi Grigi"}
    pin_disp: dict[int, str] = {}
    for t in (1, 2, 3):
        r = sq(t, action="set_nome", nome=nomi[t])
        if controlla(r.get("ok"), f"Squadra {t}: nome '{nomi[t]}' confermato", r):
            pin_disp[t] = str(r["data"].get("pin_dispositivo", ""))
            controlla(re.fullmatch(r"\d{4}", pin_disp[t]) is not None, f"Squadra {t}: PIN dispositivo a 4 cifre", pin_disp[t])
    r = sq(2, action="set_nome", nome="volpi rosse")
    controlla(r.get("error") == "NOME_GIA_PRESO", "Nome duplicato (maiuscole diverse) rifiutato", r)
    for nome_ok in ("Radio Hackers", "Studio 54"):
        r = sq(3, action="set_nome", nome=nome_ok)
        controlla(r.get("ok"), f"Nome innocuo '{nome_ok}' accettato (niente falsi positivi del filtro)", r)
    sq(3, action="set_nome", nome=nomi[3])

    r = sq(1, device="DISPOSITIVO-ESTRANEO", action="stato")
    controlla(r.get("ok") and r["data"].get("dispositivo_autorizzato") is False,
              "Dispositivo estraneo: non autorizzato", r)
    controlla(r.get("ok") and r["data"].get("pin_dispositivo") in (None, ""),
              "Dispositivo estraneo: il PIN non viene rivelato", r)
    r = sq(1, device="DISPOSITIVO-ESTRANEO", action="set_nome", nome="Sabotati")
    controlla(r.get("error") == "NON_AUTORIZZATO", "Dispositivo estraneo non può cambiare nome", r)
    r = sq(1, device="TELEFONO-COMPAGNO", pin=pin_disp.get(1), action="stato")
    controlla(r.get("ok") and r["data"].get("dispositivo_autorizzato") is True,
              "Secondo telefono autorizzato con il PIN dispositivo", r)

    r = api(action="live", sessione=ses)
    controlla(r.get("ok") and r["data"].get("squadre_pronte") == 3, "Monitor: 3/3 squadre pronte", r.get("data", r))

    print("\n== 2. Avvio con sola fase 1 aperta")
    controlla(admin("start", 1).get("ok"), "Avvio partita (round_aperto = 1)")
    r = sq(1, action="stato")
    ok = r.get("ok")
    controlla(ok and r["data"]["stato_gioco"] == "in_corso", "Stato in_corso", r)
    if ok:
        resto = r["data"]["fine_gioco"] - time.time() * 1000
        controlla(85 * 60_000 < resto <= 90 * 60_000 + 5_000, "Timer ~90 minuti", f"{resto / 60000:.1f} min")
        controlla(len(r["data"]["sfide"]) == 10, "La squadra vede le sue 10 posizioni", len(r["data"]["sfide"]))
        assegn_api = [(s["posizione"], s["sfida_id"], s["codice_variante"]) for s in r["data"]["sfide"]]
        assegn_csv = [(int(a["posizione"]), a["sfida_id"], a["codice_variante"]) for a in assegn[1]]
        controlla(assegn_api == assegn_csv, "Assegnazioni del Foglio = CSV generati", (assegn_api, assegn_csv))
        # Solo i VALORI, non i nomi dei campi: una risposta come "CODICE" non deve
        # risultare "trovata" solo perché esiste il campo `codice_variante`.
        def valori(x):
            if isinstance(x, dict):
                return " ".join(valori(v) for v in x.values())
            if isinstance(x, list):
                return " ".join(valori(v) for v in x)
            return str(x)
        testo = valori(r["data"])
        controlla(not any(risposta_giusta(1, p) in testo.upper() for p in range(1, 11)
                          if len(risposta_giusta(1, p)) >= 4 and not risposta_giusta(1, p).isdigit()),
                  "stato non contiene nessuna risposta", "risposta trovata nella risposta di stato")
    r = sq(1, action="invia", posizione=3, risposta=risposta_giusta(1, 3))
    controlla(r.get("error") == "FASE_NON_APERTA", "Fase 2 chiusa: invio rifiutato", r)
    controlla(admin("round", 5).get("ok"), "Apertura di tutte le fasi (round_aperto = 5)")

    print("\n== 3. Partita")
    piani = {
        1: {"giuste": list(range(1, 11)), "sbagliate": [], "aiuti": {}},
        2: {"giuste": [1, 2, 3, 5, 6, 8, 9], "sbagliate": [4, 7, 10], "aiuti": {4: 1, 6: 1}},
        3: {"giuste": [1, 3, 5, 7], "sbagliate": [2, 9], "aiuti": {1: 2, 9: 1}},
    }
    ordine_giuste: list[tuple[str, int]] = []   # (sfida_id, team) in ordine cronologico
    costi_aiuti = {1: 0, 2: 0, 3: 0}
    forme: set[tuple] = set()

    for giro in range(10):
        for t in (1, 2, 3):
            piano = piani[t]
            sequenza = sorted(piano["giuste"] + piano["sbagliate"])
            if giro >= len(sequenza):
                continue
            pos = sequenza[giro]
            for _ in range(piano["aiuti"].get(pos, 0)):
                r = sq(t, action="aiuto", posizione=pos)
                if controlla(r.get("ok") and r["data"].get("testo"), f"Squadra {t} pos {pos}: aiuto sbloccato", r):
                    costi_aiuti[t] += int(r["data"]["costo"])
            giusta = pos in piano["giuste"]
            valore = risposta_giusta(t, pos) if giusta else risposta_sbagliata(t, pos)
            r = sq(t, action="invia", posizione=pos, risposta=valore.lower())  # minuscolo: deve normalizzare
            ok = controlla(r.get("ok") and r["data"].get("esito") == "inviata",
                           f"Squadra {t} pos {pos}: invio {'giusto' if giusta else 'sbagliato'} accettato", r)
            if ok:
                forme.add(tuple(sorted(r["data"].keys())))
                if "corretta" in json.dumps(r).lower() or "giusta" in json.dumps(r).lower():
                    controlla(False, "La risposta di invia non deve rivelare la correttezza", r)
                if giusta:
                    ordine_giuste.append((assegn[t][pos - 1]["sfida_id"], t))

    controlla(len(forme) == 1, "Risposta di invia identica per giusto e sbagliato (stessi campi)", forme)
    r = sq(1, action="invia", posizione=1, risposta=risposta_giusta(1, 1))
    controlla(r.get("error") == "GIA_INVIATA", "Secondo invio sulla stessa posizione rifiutato", r)
    r = sq(1, action="aiuto", posizione=2)
    controlla(r.get("error") == "GIA_INVIATA", "Aiuto su sfida già inviata rifiutato", r)
    r = sq(3, action="aiuto", posizione=4)
    if r.get("ok"):
        costi_aiuti[3] += int(r["data"]["costo"])
    r = sq(3, device="DISPOSITIVO-ESTRANEO", action="invia", posizione=4, risposta="SABOTAGGIO")
    controlla(r.get("error") == "NON_AUTORIZZATO", "Sabotaggio: invio da dispositivo estraneo rifiutato", r)

    r = sq(3, action="stato")
    if r.get("ok"):
        cap = [d for d in r["data"].get("dossier", []) if d.get("sbloccato")]
        controlla(len(cap) == min(6, len(r["data"].get("dossier", []))),
                  "Dossier: capitoli sbloccati = invii fatti (6), se il Dossier è compilato", len(cap))

    print("\n== 4. Pausa, OMBRA, fine")
    r = api(action="live", sessione=ses)
    if r.get("ok"):
        inviate = {s["team"]: s["inviate"] for s in r["data"]["squadre"]}
        controlla(inviate == {1: 10, 2: 10, 3: 6}, "Monitor: step inviati 10 / 10 / 6", inviate)
        controlla("punti" not in json.dumps(r["data"]), "Monitor live senza punteggi", "campo punti presente")
    controlla(admin("pause").get("ok"), "Pausa")
    r = sq(3, action="invia", posizione=4, risposta="QUALCOSA")
    controlla(r.get("error") == "GIOCO_NON_ATTIVO", "In pausa gli invii sono bloccati", r)
    r = api(action="live", sessione=ses)
    residuo_pausa = r["data"]["tempo_residuo_ms"] if r.get("ok") else 0
    time.sleep(3)
    controlla(admin("resume").get("ok"), "Ripresa")
    r = api(action="live", sessione=ses)
    if r.get("ok") and residuo_pausa:
        dopo = r["data"]["fine_gioco"] - time.time() * 1000
        controlla(abs(dopo - residuo_pausa) < 20_000, "Il tempo residuo non è cambiato con la pausa",
                  f"prima {residuo_pausa / 1000:.0f}s, dopo {dopo / 1000:.0f}s")
    controlla(admin("ombra", {"testo": "Vi vedo. [simulazione]", "tipo": "provocazione", "durata_s": 10}).get("ok"),
              "Messaggio OMBRA lanciato")
    time.sleep(5)  # la cache di live dura qualche secondo
    r = api(action="live", sessione=ses)
    controlla(r.get("ok") and r["data"].get("evento_ombra"), "OMBRA visibile nel monitor", r.get("data", r))

    r = api(action="finale", sessione=ses)
    controlla(r.get("error") == "CLASSIFICA_NASCOSTA", "Classifica nascosta prima di RIVELA", r)
    r = admin("rivela")
    controlla(r.get("error") is not None, "RIVELA rifiutato a partita ancora in corso", r)
    controlla(admin("stop").get("ok"), "Stop partita")
    r = sq(3, action="invia", posizione=4, risposta="TARDI")
    controlla(r.get("error") == "GIOCO_NON_ATTIVO", "Dopo lo stop gli invii sono bloccati", r)
    controlla(admin("rivela").get("ok"), "RIVELA a partita finita")

    print("\n== 5. Classifica finale")
    r = api(action="finale", sessione=ses)
    if not controlla(r.get("ok"), "finale disponibile dopo RIVELA", r):
        return riepilogo()
    reale = {c["team_id"]: c for c in r["data"]["classifica"]}

    attesi: dict[int, dict] = {}
    podi: dict[str, list[int]] = {}
    for sid, t in ordine_giuste:
        podi.setdefault(sid, []).append(t)
    for t in (1, 2, 3):
        punti = 0
        for pos in piani[t]["giuste"]:
            sid = assegn[t][pos - 1]["sfida_id"]
            s = sfide[sid]
            punti += int(s["punti_base"])
            posto = podi[sid].index(t)
            if posto < 3:
                punti += int(s[f"bonus_{posto + 1}"])
        punti -= costi_aiuti[t]
        attesi[t] = {"giuste": len(piani[t]["giuste"]),
                     "inviate": len(piani[t]["giuste"]) + len(piani[t]["sbagliate"]),
                     "punti": max(0, punti)}

    for t in (1, 2, 3):
        rr = reale.get(t, {})
        controlla(rr.get("giuste") == attesi[t]["giuste"],
                  f"Squadra {t}: risposte giuste {attesi[t]['giuste']}", rr.get("giuste"))
        controlla(rr.get("inviate") == attesi[t]["inviate"],
                  f"Squadra {t}: risposte inviate {attesi[t]['inviate']}", rr.get("inviate"))
        controlla(rr.get("punti") == attesi[t]["punti"],
                  f"Squadra {t}: punti {attesi[t]['punti']}", rr.get("punti"))
    ordine = [c["team_id"] for c in sorted(r["data"]["classifica"], key=lambda c: c["posizione"])]
    controlla(ordine[0] == 1, "La squadra perfetta è prima", ordine)
    return riepilogo()


def riepilogo() -> int:
    falliti = [e for e in ESITI if not e[0]]
    print(f"\n== RISULTATO: {len(ESITI) - len(falliti)}/{len(ESITI)} controlli superati")
    for _, descr, dett in falliti:
        print(f"   ✗ {descr}\n       {dett}")
    return 0 if not falliti else 1


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Simulazione automatica con 3 squadre (SOLO Foglio di prova).")
    p.add_argument("--dati", required=True, help="Cartella out/<seme> generata con --squadre 3")
    p.add_argument("--prepara", action="store_true", help="Crea i CSV delle schede mancanti nella cartella --dati ed esce")
    p.add_argument("--pin", default=None, help="PIN regia (ADMIN_PIN del progetto Apps Script di prova)")
    p.add_argument("--api", default=None, help="URL /exec della Web App (default: quello in docs/assets/config.js)")
    p.add_argument("--pausa", type=float, default=0.3, help="Pausa in secondi tra le chiamate (default 0.3)")
    a = p.parse_args()
    if a.prepara:
        prepara(Path(a.dati))
        sys.exit(0)
    if not a.pin:
        sys.exit("Serve --pin (PIN regia del progetto Apps Script di prova).")
    print("ATTENZIONE: la simulazione fa RESET della partita sul Foglio collegato alla Web App.")
    if input("Stai usando il Foglio DI PROVA? Scrivi SI per continuare: ").strip().upper() != "SI":
        sys.exit("Annullato.")
    sys.exit(esegui(a))
