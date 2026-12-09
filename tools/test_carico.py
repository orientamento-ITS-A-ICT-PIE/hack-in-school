#!/usr/bin/env python3
"""
Test di carico di HACK/IN/SCHOOL (sostituisce il vecchio test-carico.js).

Simula tante squadre che usano il terminale nello stesso momento, con le regole
attuali del backend (stato ogni 6 s, invio unico, regia che aggiorna il monitor).
Non serve installare niente: usa solo Python.

ATTENZIONE: usarlo SOLO con il Foglio DI PROVA (vedi PIANO-TEST.md, P01-P04).
Lo scenario "picco" scrive dati (nomi, avvio, un invio per squadra).

Prima di tutto generare e importare una partita con abbastanza squadre:
  py genera_partita.py --squadre 45 --seed prova-carico-45-squadre-0001 --out ../out/ --modalita prova
  py simula_partita.py --prepara --dati ../out/prova-carico-45-squadre-0001
  (poi importare i CSV nel Foglio di prova)

Scenari (test del piano):
  lettura  (D02)  N squadre chiedono `stato` ogni 6 s per M minuti; con --pin anche la
                  regia chiede `live` ogni 4 s. Non scrive niente.
  picco    (D03)  serve --pin e il gioco in stato "attesa" (fare RESET dal monitor prima).
                  Tutte le squadre scelgono il nome, la regia avvia, poi TUTTE inviano lo
                  step 1 nello stesso istante. Alla fine controlla che ogni invio sia stato
                  registrato (un secondo invio deve rispondere GIA_INVIATA) e termina la gara.
  D04 = gli stessi scenari con --squadre 62 (partita generata con 62 squadre).

Esempi:
  py test_carico.py --dati ../out/prova-carico-45-squadre-0001 --api <URL_WEB_APP_DI_PROVA> --scenario lettura --minuti 10
  py test_carico.py --dati ../out/prova-carico-45-squadre-0001 --api <URL_WEB_APP_DI_PROVA> --scenario picco --pin <PIN_DI_PROVA>
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import re
import statistics
import sys
import threading
import time
import urllib.request
from collections import Counter
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent


# ------------------------------------------------------------------ chiamate

class Misure:
    """Raccoglie tempi ed esiti di tutte le chiamate, da più thread."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.tempi: dict[str, list[float]] = {}
        self.esiti: Counter = Counter()

    def registra(self, azione: str, secondi: float, esito: str) -> None:
        with self._lock:
            self.tempi.setdefault(azione, []).append(secondi)
            self.esiti[(azione, esito)] += 1


def chiama(url: str, misure: Misure | None, **payload) -> dict:
    dati = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url, data=dati, headers={"Content-Type": "text/plain;charset=utf-8"}, method="POST"
    )
    inizio = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            risposta = json.loads(r.read().decode("utf-8"))
    except Exception as exc:  # rete, timeout, risposta non JSON
        risposta = {"ok": False, "error": f"ECCEZIONE_CLIENT {type(exc).__name__}"}
    durata = time.perf_counter() - inizio
    if misure is not None:
        esito = "ok" if risposta.get("ok") else str(risposta.get("error"))
        misure.registra(str(payload.get("action")), durata, esito)
    return risposta


# ------------------------------------------------------------------ dati partita

def leggi_csv(percorso: Path) -> list[dict]:
    with percorso.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def carica_squadre(dati: Path, quante: int) -> list[dict]:
    squadre = leggi_csv(dati / "Squadre.csv")
    assegn = leggi_csv(dati / "Assegnazioni.csv")
    varianti = {(v["sfida_id"], v["variante"]): v["risposta"] for v in leggi_csv(dati / "Varianti.csv")}
    if quante > len(squadre):
        raise SystemExit(f"La partita in {dati} ha solo {len(squadre)} squadre (richieste {quante}).")
    risultato = []
    for sq in squadre[:quante]:
        tid = int(sq["team_id"])
        step1 = next(a for a in assegn if int(a["team_id"]) == tid and int(a["posizione"]) == 1)
        risultato.append({
            "team": tid,
            "token": sq["token"],
            "device_id": f"CARICO-{tid:02d}",
            "risposta_step1": varianti[(step1["sfida_id"], step1["variante"])],
        })
    return risultato


# ------------------------------------------------------------------ scenari

def scenario_lettura(url: str, squadre: list[dict], minuti: float, intervallo: float,
                     sessione: str | None, misure: Misure) -> None:
    fine = time.time() + minuti * 60
    stop = threading.Event()

    def squadra(sq: dict) -> None:
        time.sleep(random.uniform(0, intervallo))  # i telefoni non partono tutti insieme
        while time.time() < fine and not stop.is_set():
            t0 = time.time()
            chiama(url, misure, action="stato", team=sq["team"], token=sq["token"],
                   device_id=sq["device_id"], pin_dispositivo="")
            time.sleep(max(0.0, intervallo - (time.time() - t0)))

    def regia() -> None:
        while time.time() < fine and not stop.is_set():
            t0 = time.time()
            chiama(url, misure, action="live", sessione=sessione)
            time.sleep(max(0.0, 4.0 - (time.time() - t0)))

    thread = [threading.Thread(target=squadra, args=(sq,), daemon=True) for sq in squadre]
    if sessione:
        thread.append(threading.Thread(target=regia, daemon=True))
    for t in thread:
        t.start()
    try:
        while any(t.is_alive() for t in thread):
            rimasti = max(0, int(fine - time.time()))
            print(f"\r  in corso... {rimasti // 60:02d}:{rimasti % 60:02d} alla fine", end="", flush=True)
            time.sleep(5)
    except KeyboardInterrupt:
        stop.set()
        print("\n  interrotto: aspetto le ultime risposte...")
    for t in thread:
        t.join(timeout=70)
    print()


def scenario_picco(url: str, squadre: list[dict], sessione: str, misure: Misure) -> bool:
    live = chiama(url, None, action="live", sessione=sessione)
    stato = (live.get("data") or {}).get("stato_gioco")
    if stato != "attesa":
        print(f"  Il gioco è in stato '{stato}': fare RESET dal monitor (Foglio di prova!) e riprovare.")
        return False

    print("  1/4 le squadre scelgono il nome...")
    for sq in squadre:
        r = chiama(url, misure, action="set_nome", team=sq["team"], token=sq["token"],
                   device_id=sq["device_id"], nome=f"Carico {sq['team']:02d}")
        if not r.get("ok"):
            print(f"    squadra {sq['team']}: {r.get('error')}")

    print("  2/4 la regia avvia la gara...")
    r = chiama(url, misure, action="admin", sessione=sessione, comando="start")
    if not r.get("ok"):
        print(f"    avvio rifiutato: {r.get('error')}")
        return False

    print(f"  3/4 {len(squadre)} invii nello stesso istante...")
    barriera = threading.Barrier(len(squadre))
    tentativi: Counter = Counter()

    def invia(sq: dict) -> None:
        barriera.wait()
        for n in range(1, 4):  # come uno studente che riprova se legge "server occupato"
            tentativi[sq["team"]] = n
            r = chiama(url, misure, action="invia", team=sq["team"], token=sq["token"],
                       device_id=sq["device_id"], pin_dispositivo="", posizione=1,
                       risposta=sq["risposta_step1"])
            if r.get("error") != "SERVER_OCCUPATO":
                return
            time.sleep(1 + n)

    inizio = time.perf_counter()
    thread = [threading.Thread(target=invia, args=(sq,)) for sq in squadre]
    for t in thread:
        t.start()
    for t in thread:
        t.join()
    print(f"    tutti gli invii conclusi in {time.perf_counter() - inizio:.1f} s; "
          f"squadre che hanno dovuto riprovare: {sum(1 for v in tentativi.values() if v > 1)}")

    print("  4/4 controllo che ogni invio sia stato registrato...")
    non_registrati = []
    for sq in squadre:
        r = chiama(url, None, action="invia", team=sq["team"], token=sq["token"],
                   device_id=sq["device_id"], pin_dispositivo="", posizione=1,
                   risposta=sq["risposta_step1"])
        if r.get("error") != "GIA_INVIATA":
            non_registrati.append((sq["team"], r.get("error") or "accettato solo ora"))
    chiama(url, None, action="admin", sessione=sessione, comando="stop")
    if non_registrati:
        print(f"    NON registrati: {non_registrati}")
    else:
        print(f"    tutti i {len(squadre)} invii risultano registrati una volta sola")
    return not non_registrati


# ------------------------------------------------------------------ riepilogo

def percentile(valori: list[float], p: float) -> float:
    ordinati = sorted(valori)
    return ordinati[min(len(ordinati) - 1, int(round(p / 100 * (len(ordinati) - 1))))]


def stampa_riepilogo(misure: Misure, limite_s: float) -> bool:
    print("\n  Tempi di risposta (secondi)")
    print("  azione       chiamate   mediana   95%      massimo")
    tutto_ok = True
    for azione, tempi in sorted(misure.tempi.items()):
        p95 = percentile(tempi, 95)
        print(f"  {azione:<12} {len(tempi):>8}   {statistics.median(tempi):>7.2f}   {p95:>6.2f}   {max(tempi):>7.2f}")
        if azione in ("stato", "live") and p95 > limite_s:
            tutto_ok = False
    print("\n  Esiti")
    for (azione, esito), n in sorted(misure.esiti.items()):
        print(f"  {azione:<12} {esito:<28} {n}")
        if esito.startswith(("ECCEZIONE_CLIENT", "ERRORE_INTERNO")):
            tutto_ok = False
    totale_s = sum(sum(t) for t in misure.tempi.values())
    print(f"\n  Tempo di server consumato (circa): {totale_s / 60:.1f} minuti "
          f"in {sum(len(t) for t in misure.tempi.values())} chiamate  (serve per D05)")
    return tutto_ok


# ------------------------------------------------------------------ main

def main() -> int:
    p = argparse.ArgumentParser(description="Test di carico HACK/IN/SCHOOL (SOLO Foglio di prova).")
    p.add_argument("--dati", required=True, help="Cartella out/<seme> della partita importata nel Foglio di prova")
    p.add_argument("--api", required=True, help="URL /exec della Web App collegata al Foglio di PROVA")
    p.add_argument("--scenario", choices=["lettura", "picco"], required=True)
    p.add_argument("--squadre", type=int, default=45, help="Quante squadre simulare (default 45)")
    p.add_argument("--minuti", type=float, default=10, help="Durata dello scenario lettura (default 10)")
    p.add_argument("--intervallo", type=float, default=6, help="Secondi tra due `stato` della stessa squadra (default 6, come il telefono)")
    p.add_argument("--pin", default=None, help="PIN regia del progetto di prova (serve per picco e per la regia in lettura)")
    p.add_argument("--limite", type=float, default=3, help="Tempo massimo accettabile al 95%% per stato/live (default 3 s)")
    p.add_argument("--confermo-foglio-di-prova", action="store_true",
                   help="Obbligatorio se --api è lo stesso URL di docs/assets/config.js (quello dell'evento)")
    args = p.parse_args()

    config = (RADICE / "docs" / "assets" / "config.js").read_text(encoding="utf-8")
    m = re.search(r'API_URL:\s*"([^"]+)"', config)
    if m and m.group(1).strip() == args.api.strip() and not args.confermo_foglio_di_prova:
        print("STOP: questo è l'indirizzo del server dell'EVENTO (docs/assets/config.js).\n"
              "Se in questo momento è collegato al Foglio di prova, aggiungi --confermo-foglio-di-prova.")
        return 2
    if args.scenario == "picco" and not args.pin:
        print("Lo scenario picco ha bisogno di --pin (regia del progetto di prova).")
        return 2

    squadre = carica_squadre(Path(args.dati), args.squadre)
    misure = Misure()

    sessione = None
    if args.pin:
        r = chiama(args.api, None, action="login", pin=args.pin)
        if not r.get("ok"):
            print(f"Login regia rifiutato: {r.get('error')}")
            return 2
        sessione = r["data"]["sessione"]

    print(f"Scenario {args.scenario} con {len(squadre)} squadre")
    if args.scenario == "lettura":
        scenario_lettura(args.api, squadre, args.minuti, args.intervallo, sessione, misure)
        esito_scenario = True
    else:
        esito_scenario = scenario_picco(args.api, squadre, sessione, misure)

    esito_tempi = stampa_riepilogo(misure, args.limite)
    superato = esito_scenario and esito_tempi
    print("\nRISULTATO:", "SUPERATO" if superato else "NON SUPERATO")
    return 0 if superato else 1


if __name__ == "__main__":
    sys.exit(main())
