#!/usr/bin/env python3
"""
Test automatici del backend (blocco B e test C06 del PIANO-TEST.md).

Completa simula_partita.py con i casi limite: PIN regia, sessioni, nomi, secondo
telefono, PIN dispositivo a raffica, pause, fasi chiuse, doppio invio, aiuti,
bonus, dossier, pareggio in classifica, richieste "fatte a mano", RESET.

Funziona in due modi:

  A) con l'EMULATORE locale (nessun Foglio, nessuna rete): prova anche i casi
     che richiedono di aspettare (blocco di 10', sessione di 4 ore, fine gara),
     spostando avanti l'orologio dell'emulatore.
       node emulatore_gas/emulatore.js --dati out/<seme> --pin 999999
       python test_backend.py --dati out/<seme> --pin 999999 --api http://127.0.0.1:8787/ --emulatore

  B) con la Web App DI PROVA collegata al Foglio di prova (CSV della stessa partita):
       python test_backend.py --dati out/<seme> --pin <PIN di prova> --api <URL /exec di prova>
     I casi che richiedono attese lunghe vengono saltati (aggiungi --lunghi per farli:
     B02 blocca il login della regia per 10 minuti).

ATTENZIONE: fa RESET della partita. Solo Foglio di PROVA, mai quello dell'evento.
Serve una partita con almeno 3 squadre (genera_partita.py --squadre 3).
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import statistics
import sys
import threading
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from partita.normalizza import normalizza  # noqa: E402

ESITI: list[tuple[str, bool, str, str]] = []
SALTATI: list[tuple[str, str]] = []


def controlla(codice: str, condizione: bool, descrizione: str, dettaglio: object = "") -> bool:
    ESITI.append((codice, bool(condizione), descrizione, "" if condizione else str(dettaglio)[:300]))
    stato = "OK     " if condizione else "FALLITO"
    print(f"  [{stato}] {codice} {descrizione}" + ("" if condizione else f"\n            -> {str(dettaglio)[:300]}"))
    return bool(condizione)


def salta(codice: str, motivo: str) -> None:
    SALTATI.append((codice, motivo))
    print(f"  [SALTATO] {codice} {motivo}")


def leggi_csv(percorso: Path) -> list[dict]:
    with percorso.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


class Client:
    def __init__(self, url: str, pausa_s: float):
        self.url = url if url.endswith("/") or "/exec" in url else url + "/"
        self.pausa_s = pausa_s

    def grezzo(self, corpo: bytes, percorso: str = "") -> dict:
        url = self.url.rstrip("/") + percorso if percorso else self.url
        req = urllib.request.Request(url, data=corpo, headers={"Content-Type": "text/plain;charset=utf-8"}, method="POST")
        with urllib.request.urlopen(req, timeout=60) as r:
            testo = r.read().decode("utf-8")
        time.sleep(self.pausa_s)
        try:
            return json.loads(testo)
        except json.JSONDecodeError:
            return {"ok": False, "error": "RISPOSTA_NON_JSON", "testo": testo[:200]}

    def __call__(self, **payload) -> dict:
        return self.grezzo(json.dumps(payload).encode("utf-8"))

    def get(self, percorso: str = "") -> dict:
        url = self.url.rstrip("/") + percorso if percorso else self.url
        with urllib.request.urlopen(url, timeout=60) as r:
            return json.loads(r.read().decode("utf-8"))


def err(r: dict) -> str:
    return "" if r.get("ok") else str(r.get("error"))


def esegui(args: argparse.Namespace) -> int:
    dati = Path(args.dati)
    api = Client(args.api, args.pausa)
    emu = args.emulatore

    squadre = {int(r["team_id"]): r for r in leggi_csv(dati / "Squadre.csv")}
    sfide = {r["sfida_id"]: r for r in leggi_csv(dati / "Sfide.csv")}
    varianti = {(r["sfida_id"], int(r["variante"])): r for r in leggi_csv(dati / "Varianti.csv")}
    assegn: dict[int, dict[int, dict]] = {}
    for r in leggi_csv(dati / "Assegnazioni.csv"):
        assegn.setdefault(int(r["team_id"]), {})[int(r["posizione"])] = r
    if len(squadre) < 3:
        raise SystemExit("Serve una partita con almeno 3 squadre.")
    tok = {t: squadre[t]["token"] for t in squadre}

    def giusta(t: int, pos: int) -> str:
        a = assegn[t][pos]
        return varianti[(a["sfida_id"], int(a["variante"]))]["risposta"]

    def sbagliata(t: int, pos: int) -> str:
        """Un'altra risposta valida nel formato ma diversa da quella giusta."""
        a = assegn[t][pos]
        giu = normalizza(giusta(t, pos))
        for (sid, _v), v in varianti.items():
            if sid == a["sfida_id"] and normalizza(v["risposta"]) != giu:
                return v["risposta"]
        raise RuntimeError("nessuna risposta alternativa")

    def adesso_ms() -> float:
        if emu:
            return api.grezzo(json.dumps({"avanza_ms": 0}).encode(), "/__emulatore/orologio")["adesso"]
        return time.time() * 1000

    def avanza(ms: int) -> None:
        api.grezzo(json.dumps({"avanza_ms": ms}).encode(), "/__emulatore/orologio")

    dev = {t: f"DEV-TEST-{t:02d}" for t in squadre}

    def sq(t: int, azione: str, device: str | None = None, pin: str | None = None, **extra) -> dict:
        corpo = {"action": azione, "team": t, "token": tok[t], "device_id": device or dev[t]}
        if pin is not None:
            corpo["pin_dispositivo"] = pin
        corpo.update(extra)
        return api(**corpo)

    # ------------------------------------------------------------ 0. versione
    print("\n== 0. Server")
    r = api.get()
    print(f"  Risposta GET: {r}")
    controlla("V01", r.get("ok") and r["data"].get("versione"), "Il server dice la sua versione (doGet)", r)

    # ------------------------------------------------------------ 1. regia e sessioni
    print("\n== 1. Regia e sicurezza (B01, B03, B04)")
    r = api(action="login", pin=args.pin)
    if not controlla("B01", r.get("ok") and str(r.get("data", {}).get("sessione", "")).startswith("SES-"),
                     "Login col PIN giusto -> sessione", r):
        print("Impossibile proseguire senza sessione regia.")
        return riepilogo()
    ses = r["data"]["sessione"]
    durata_ses_h = (r["data"]["scade"] - adesso_ms()) / 3_600_000
    controlla("B04", 3.9 < durata_ses_h <= 4.01, f"La sessione dura 4 ore (letto: {durata_ses_h:.2f} h)", r)

    def admin(comando: str, parametro=None, sessione: str | None = None) -> dict:
        corpo = {"action": "admin", "sessione": sessione or ses, "comando": comando}
        if parametro is not None:
            corpo["parametro"] = parametro
        return api(**corpo)

    for azione in ("live", "admin", "finale"):
        r = api(action=azione, comando="reset")
        controlla("B03", err(r) == "NON_AUTORIZZATO", f"{azione} senza sessione -> NON_AUTORIZZATO", r)
        r = api(action=azione, sessione="SES-inventata-1234", comando="reset")
        controlla("B03", err(r) == "NON_AUTORIZZATO", f"{azione} con sessione inventata -> NON_AUTORIZZATO", r)

    r = admin("reset")
    controlla("B12", r.get("ok"), "RESET iniziale", r)

    # ------------------------------------------------------------ 2. squadre e nomi
    print("\n== 2. Squadre, nomi e telefoni (B13-B18)")
    r = api(action="stato", team=1, token="SBAGLIATO", device_id="X")
    controlla("B13", err(r) == "TOKEN_NON_VALIDO", "Token sbagliato -> TOKEN_NON_VALIDO", r)
    r = api(action="stato", team=999, token=tok[1], device_id="X")
    controlla("B13", err(r) == "TOKEN_NON_VALIDO", "Squadra inesistente -> TOKEN_NON_VALIDO", r)

    nomi_cattivi = {
        "troppo corto": "ab",
        "troppo lungo (21)": "A" * 21,
        "simbolo !": "Hacker!",
        "codice HTML": "<b>Bold</b>",
        "parolaccia (parola intera)": "Porco Gatto",
        "parolaccia con accento": "Dìo Team",
    }
    for desc, nome in nomi_cattivi.items():
        r = sq(1, "set_nome", nome=nome)
        controlla("B14", err(r) == "NOME_NON_VALIDO", f"Nome {desc} ({nome!r}) -> NOME_NON_VALIDO", r)
    r = sq(1, "set_nome", nome="Radio Studio")
    controlla("B14", r.get("ok"), "'Radio Studio' è accettato (DIO solo a parola intera)", r)

    r = sq(1, "set_nome", nome="Città Alta")
    controlla("B14", r.get("ok"), "Squadra 1 sceglie 'Città Alta'", r)
    pin1 = str(r.get("data", {}).get("pin_dispositivo", ""))
    controlla("B17", len(pin1) == 4 and pin1.isdigit(), "Il primo telefono riceve un PIN dispositivo di 4 cifre", pin1)
    for variante_nome in ("CITTA ALTA", "citta alta", "Citta  Alta"):
        r = sq(2, "set_nome", nome=variante_nome)
        controlla("B14", err(r) == "NOME_GIA_PRESO", f"'{variante_nome}' già preso (maiuscole/accenti/spazi)", r)

    # B15: due squadre chiedono lo stesso nome nello stesso istante
    risultati: dict[int, dict] = {}

    def chiedi(t: int) -> None:
        risultati[t] = sq(t, "set_nome", nome="Gemelli Digitali")

    fili = [threading.Thread(target=chiedi, args=(t,)) for t in (2, 3)]
    [f.start() for f in fili]
    [f.join() for f in fili]
    vinti = [t for t, r in risultati.items() if r.get("ok")]
    persi = [t for t, r in risultati.items() if err(r) == "NOME_GIA_PRESO"]
    controlla("B15", len(vinti) == 1 and len(persi) == 1,
              "Stesso nome nello stesso istante: uno solo lo ottiene", risultati)
    if emu:
        print("            (nell'emulatore le richieste sono in fila: la vera prova di contemporaneità è sul server)")
    for t in (2, 3):
        r = sq(t, "set_nome", nome=f"Squadra Test {t}")
        controlla("B14", r.get("ok"), f"Squadra {t} conferma il suo nome", r)
    pin_disp = {1: pin1}
    for t in (2, 3):
        r = sq(t, "stato")
        pin_disp[t] = str(r.get("data", {}).get("pin_dispositivo", ""))
    for t in range(4, len(squadre) + 1):
        r = sq(t, "set_nome", nome=f"Squadra Test {t}")
        pin_disp[t] = str(r.get("data", {}).get("pin_dispositivo", ""))

    # B17/B18: secondo telefono
    r = sq(1, "stato", device="DEV-ESTRANEO")
    d = r.get("data", {})
    controlla("B17", r.get("ok") and d.get("dispositivo_autorizzato") is False and "sfide" not in d
              and "dossier" not in d and not d.get("pin_dispositivo"),
              "Secondo telefono senza PIN: niente sfide, dossier né PIN", d)
    r = sq(1, "stato", device="DEV-SECONDO", pin=pin1)
    controlla("B18", r.get("ok") and r["data"].get("dispositivo_autorizzato") is True and "sfide" in r["data"],
              "Secondo telefono col PIN giusto entra", r.get("data", r))
    pin_sbagliato = "0000" if pin1 != "0000" else "1111"
    r = sq(1, "stato", device="DEV-TERZO", pin=pin_sbagliato)
    controlla("B18", r.get("ok") and r["data"].get("dispositivo_autorizzato") is False,
              "Telefono col PIN sbagliato resta bloccato", r.get("data", r))
    r = sq(1, "set_nome", device="DEV-TERZO", pin=pin_sbagliato, nome="Nome Rubato")
    controlla("B18", err(r) == "NON_AUTORIZZATO", "Telefono non autorizzato non può cambiare il nome", r)

    # C06b: PIN dispositivo a raffica (squadra 3)
    t = 3
    for i in range(5):  # lo stesso PIN sbagliato ripetuto (aggiornamento automatico) non conta più volte
        sq(t, "stato", device="DEV-ATTACCO", pin="9999" if pin_disp[t] != "9999" else "9998")
    r = sq(t, "stato", device="DEV-AMICO", pin=pin_disp[t])
    controlla("C06", r.get("ok") and r["data"].get("dispositivo_autorizzato") is True,
              "Lo stesso PIN sbagliato ripetuto non blocca la squadra", r.get("data", r))
    tentati = 0
    for n in range(1000, 1100):
        p = f"{n:04d}"
        if p == pin_disp[t]:
            continue
        sq(t, "stato", device="DEV-ATTACCO", pin=p)
        tentati += 1
        if tentati >= 12:
            break
    r = sq(t, "stato", device="DEV-ATTACCO", pin=pin_disp[t])
    controlla("C06", r.get("ok") and r["data"].get("dispositivo_autorizzato") is False
              and r["data"].get("dispositivo_bloccato") is True,
              "Dopo 10 PIN dispositivo diversi sbagliati, nemmeno il PIN giusto apre (blocco 10')", r.get("data", r))
    r = sq(t, "stato")
    controlla("C06", r.get("ok") and r["data"].get("dispositivo_autorizzato") is True,
              "Durante il blocco il primo telefono della squadra funziona", r.get("data", r))

    # ------------------------------------------------------------ 3. comandi regia prima dell'avvio
    print("\n== 3. Avvio e comandi della regia (B07, C06)")
    r = admin("stop")
    controlla("C06", err(r) == "GIOCO_NON_ATTIVO", "STOP prima dell'avvio rifiutato", r)
    r = admin("start", 9)
    controlla("C06", err(r) == "FORMATO_NON_VALIDO", "START con round 9 rifiutato", r)
    r = api(action="live", sessione=ses)
    controlla("C06", r.get("ok") and r["data"]["stato_gioco"] == "attesa",
              "Dopo lo START sbagliato la gara è ancora in attesa", r.get("data", r))
    r = admin("comando_inventato")
    controlla("C06", err(r) == "ERRORE_INTERNO", "Comando regia inventato rifiutato", r)

    prima = adesso_ms()
    r = admin("start", 2)
    controlla("B07", r.get("ok"), "START con fasi 1-2 aperte", r)
    r = api(action="live", sessione=ses)
    fine = r["data"]["fine_gioco"]
    diff_s = abs(fine - (prima + 90 * 60 * 1000)) / 1000
    controlla("B07", diff_s < 2 + (0 if emu else 3), f"fine_gioco = ora + 90' (scarto {diff_s:.1f} s)", r["data"])
    r = admin("start")
    controlla("B07", err(r) == "GIOCO_NON_ATTIVO", "Secondo START a gara avviata rifiutato", r)

    r = sq(1, "set_nome", nome="Nome Tardivo")
    controlla("B16", err(r) == "GIOCO_NON_ATTIVO", "Cambio nome dopo l'avvio rifiutato", r)

    # B11: fase chiusa (round 2)
    pos_f3 = next(p for p, a in assegn[1].items() if int(a["fase"]) == 3)
    r = sq(1, "invia", posizione=pos_f3, risposta=giusta(1, pos_f3))
    controlla("B11", err(r) == "FASE_NON_APERTA", "Invio su una sfida di fase 3 con 2 fasi aperte", r)
    r = sq(1, "aiuto", posizione=pos_f3)
    controlla("B11", err(r) == "FASE_NON_APERTA", "Aiuto su una sfida di fase 3 con 2 fasi aperte", r)
    r = admin("round", 7)
    controlla("B11", err(r) == "FORMATO_NON_VALIDO", "ROUND 7 rifiutato", r)
    r = admin("round", 5)
    controlla("B11", r.get("ok"), "ROUND 5: tutte le fasi aperte", r)

    # ------------------------------------------------------------ 4. invii e aiuti (squadra 3)
    print("\n== 4. Invii, aiuti, bonus, dossier (B19-B27)")
    t = 3
    for liv in (1, 2, 3):
        r = sq(t, "aiuto", posizione=1)
        sid = assegn[t][1]["sfida_id"]
        atteso_testo = sfide[sid][f"testo_aiuto_{liv}"]
        atteso_costo = int(sfide[sid][f"costo_aiuto_{liv}"])
        controlla("B23", r.get("ok") and r["data"]["livello"] == liv and r["data"]["testo"] == atteso_testo
                  and r["data"]["costo"] == atteso_costo and r["data"]["rimasti"] == 3 - liv,
                  f"Aiuto {liv}: testo e costo giusti", r)
    r = sq(t, "aiuto", posizione=1)
    controlla("B23", err(r) == "NESSUN_AIUTO_RIMASTO", "Quarto aiuto -> NESSUN_AIUTO_RIMASTO", r)
    for p in (0, 11, "BONUS", "x"):
        r = sq(t, "aiuto", posizione=p)
        controlla("C06", err(r) == "FORMATO_NON_VALIDO", f"Aiuto su posizione {p!r} rifiutato", r)

    r_giusta = sq(t, "invia", posizione=1, risposta=giusta(t, 1))
    r_sbagliata = sq(t, "invia", posizione=2, risposta=sbagliata(t, 2))
    controlla("B19", r_giusta.get("ok") and r_sbagliata.get("ok")
              and sorted(r_giusta["data"]) == sorted(r_sbagliata["data"])
              and r_giusta["data"]["esito"] == r_sbagliata["data"]["esito"] == "inviata",
              "Risposta giusta e sbagliata: stessa forma e stesso testo", (r_giusta, r_sbagliata))
    controlla("B27", r_giusta.get("data", {}).get("capitolo_sbloccato") == 1
              and r_sbagliata.get("data", {}).get("capitolo_sbloccato") == 2,
              "Il capitolo sbloccato conta gli invii, non le risposte giuste", (r_giusta, r_sbagliata))
    r = sq(t, "invia", posizione=1, risposta=sbagliata(t, 1))
    controlla("B21", err(r) == "GIA_INVIATA", "Secondo invio sullo stesso step -> GIA_INVIATA", r)
    r = sq(t, "aiuto", posizione=1)
    controlla("B24", err(r) == "GIA_INVIATA", "Aiuto su uno step già inviato rifiutato", r)

    # B22 doppio tocco
    doppio: list[dict] = []

    def tocca() -> None:
        doppio.append(sq(t, "invia", posizione=3, risposta=giusta(t, 3)))

    fili = [threading.Thread(target=tocca) for _ in range(2)]
    [f.start() for f in fili]
    [f.join() for f in fili]
    ok_doppio = [x for x in doppio if x.get("ok")]
    controlla("B22", len(ok_doppio) == 1 and any(err(x) == "GIA_INVIATA" for x in doppio),
              "Doppio tocco: un solo invio registrato", doppio)
    r = sq(t, "stato")
    inviate = [s for s in r["data"]["sfide"] if s["inviata"]]
    controlla("B22", len(inviate) == 3, "Il telefono vede esattamente 3 step inviati", len(inviate))
    sbloccati = [c for c in r["data"]["dossier"] if c["sbloccato"]]
    controlla("B27", len(sbloccati) == 3 and all(c["testo"] for c in sbloccati)
              and all(c["testo"] is None for c in r["data"]["dossier"] if not c["sbloccato"]),
              "Dossier: 3 invii = 3 capitoli in chiaro, gli altri senza testo", r["data"]["dossier"])
    testo_stato = json.dumps(r["data"], ensure_ascii=False)
    controlla("B19", '"corretta"' not in testo_stato and '"punti"' not in testo_stato,
              "Lo stato della squadra non contiene correttezza né punti")

    # C06: richieste fatte a mano
    r = sq(t, "invia", posizione=11, risposta="ABC")
    controlla("C06", err(r) == "FORMATO_NON_VALIDO", "Invio su posizione 11 rifiutato", r)
    r = sq(t, "invia", posizione=4, risposta="A" * 5000)
    controlla("C06", err(r) in ("FORMATO_NON_VALIDO",), "Risposta lunghissima rifiutata", r)
    r = sq(t, "invia", posizione=4, risposta="!!!")
    controlla("C06", err(r) == "FORMATO_NON_VALIDO", "Risposta senza caratteri validi rifiutata", r)
    r = api(action="stato", team=t, token=tok[t], device_id="D" * 500)
    controlla("C06", err(r) == "TOKEN_NON_VALIDO", "device_id lunghissimo rifiutato", r)
    r = api.grezzo(b"{non e json")
    controlla("C06", err(r) == "ERRORE_INTERNO", "Richiesta non JSON -> errore pulito", r)
    r = api(action="cancella_tutto")
    controlla("C06", err(r) == "ERRORE_INTERNO", "Azione inventata -> errore pulito", r)
    r = api(action="login", pin="1" * 100000)
    controlla("C06", err(r) in ("FORMATO_NON_VALIDO", "PIN_ERRATO"), "Corpo enorme rifiutato", r)
    r = sq(t, "stato")
    controlla("C06", len([s for s in r["data"]["sfide"] if s["inviata"]]) == 3,
              "Dopo le richieste sbagliate nessun invio in più è stato scritto")

    # B25/B26 bonus
    bonus = leggi_csv(dati / "Bonus.csv") if (dati / "Bonus.csv").exists() else []
    flag_valida = bonus[0]["flag"] if bonus else "ispettore 01"
    punti_flag = int(bonus[0]["punti"]) if bonus else 50
    for i, flag in enumerate((flag_valida, flag_valida.upper(), "flag inventata"), 1):
        r = sq(t, "invia", posizione="BONUS", risposta=flag)
        controlla("B25", r.get("ok") and r["data"]["esito"] == "inviata", f"Bonus {i}/3 inviato", r)
    r = sq(t, "invia", posizione="BONUS", risposta=flag_valida)
    controlla("B25", err(r) == "BONUS_ESAURITI", "Quarto bonus -> BONUS_ESAURITI", r)
    r = sq(t, "stato")
    controlla("B25", r["data"]["bonus_inviati"] == 3 and r["data"]["bonus_rimasti"] == 0,
              "Il telefono vede 3 bonus usati, 0 rimasti", r["data"].get("bonus_inviati"))

    # B29: pareggio costruito. Squadre 1 e 2 rispondono giusto UNA sfida ciascuna,
    # con lo stesso punteggio, entrambe prime su quella sfida: deve vincere chi ha inviato prima.
    gia_giocate = {assegn[3][p]["sfida_id"] for p in (1, 2, 3)}
    coppia = None
    for p1, a1 in assegn[1].items():
        for p2, a2 in assegn[2].items():
            s1, s2 = sfide[a1["sfida_id"]], sfide[a2["sfida_id"]]
            if (a1["sfida_id"] != a2["sfida_id"] and not {a1["sfida_id"], a2["sfida_id"]} & gia_giocate
                    and (s1["punti_base"], s1["bonus_1"]) == (s2["punti_base"], s2["bonus_1"])):
                coppia = (p1, p2)
                break
        if coppia:
            break
    if coppia:
        r = sq(2, "invia", posizione=coppia[1], risposta=giusta(2, coppia[1]))
        controlla("B29", r.get("ok"), "Pareggio: la squadra 2 invia per prima la sua risposta giusta", r)
        if not emu:
            time.sleep(1.2)
        else:
            avanza(1000)
        r = sq(1, "invia", posizione=coppia[0], risposta=giusta(1, coppia[0]))
        controlla("B29", r.get("ok"), "Pareggio: la squadra 1 invia dopo la sua risposta giusta", r)
    else:
        salta("B29", "nessuna coppia di sfide con lo stesso punteggio in questa partita")

    # B20 tempi (indicativo): squadre dalla 4 in poi, alternando giusto/sbagliato
    tempi = {True: [], False: []}
    for tt in range(4, len(squadre) + 1):
        for p in range(1, 11):
            g = (p % 2 == 0)
            t0 = time.perf_counter()
            r = sq(tt, "invia", posizione=p, risposta=giusta(tt, p) if g else sbagliata(tt, p))
            if r.get("ok"):
                tempi[g].append(time.perf_counter() - t0)
    if len(tempi[True]) >= 5 and len(tempi[False]) >= 5:
        mg, ms = statistics.mean(tempi[True]), statistics.mean(tempi[False])
        scarto = abs(mg - ms) / max(mg, ms)
        if emu:
            salta("B20", f"tempi misurati ({mg*1000:.0f} ms vs {ms*1000:.0f} ms) ma l'emulatore non è Google: rifare sul server")
        else:
            controlla("B20", scarto < 0.10, f"Tempi giusto/sbagliato simili ({mg:.2f} s vs {ms:.2f} s)", scarto)
    else:
        salta("B20", "servono più squadre (genera la partita con --squadre 6 o più)")

    # ------------------------------------------------------------ 5. pausa
    print("\n== 5. Pausa e ripresa (B08, B09)")
    r = admin("pause")
    controlla("B08", r.get("ok"), "PAUSA", r)
    residuo_prima = api(action="live", sessione=ses)["data"]["tempo_residuo_ms"]
    r = sq(1, "invia", posizione=1 if coppia is None or coppia[0] != 1 else 2, risposta="ABC")
    controlla("B09", err(r) == "GIOCO_NON_ATTIVO", "Invio in pausa -> GIOCO_NON_ATTIVO", r)
    r = sq(1, "aiuto", posizione=1)
    controlla("B09", err(r) == "GIOCO_NON_ATTIVO", "Aiuto in pausa -> GIOCO_NON_ATTIVO", r)
    r = admin("rivela")
    controlla("B06", err(r) == "GIOCO_NON_ATTIVO", "RIVELA in pausa rifiutato", r)
    # Pausa "lunga" (120 s con l'emulatore o con --lunghi, 30 s sul server vero)
    pausa_ms = 120_000 if (emu or args.lunghi) else 30_000
    if emu:
        avanza(pausa_ms)
    else:
        time.sleep(pausa_ms / 1000)
    r = admin("resume")
    controlla("B08", r.get("ok"), "RIPRENDI", r)
    # Si misura tutto con l'orologio del SERVER: si rimette subito in pausa e si legge il residuo.
    # La differenza deve essere solo il tempo tra RIPRENDI e la nuova PAUSA (pochi secondi),
    # non il tempo passato in pausa.
    t0 = time.perf_counter()
    admin("pause")
    giro_ms = (time.perf_counter() - t0) * 1000
    residuo_dopo = api(action="live", sessione=ses)["data"]["tempo_residuo_ms"]
    consumato = residuo_prima - residuo_dopo
    tolleranza = 2000 if emu else max(8000, 3 * giro_ms)
    controlla("B08", 0 <= consumato < tolleranza and consumato < pausa_ms / 2,
              f"Il tempo in pausa non si consuma (pausa {pausa_ms/1000:.0f} s, consumati {consumato/1000:.1f} s tra RIPRENDI e nuova PAUSA)")
    r = admin("resume")
    controlla("B08", r.get("ok"), "RIPRENDI di nuovo", r)
    live = api(action="live", sessione=ses)["data"]

    # ------------------------------------------------------------ 6. monitor e classifica nascosta
    print("\n== 6. Monitor e classifica nascosta (B05, B06, B30)")
    testo_live = json.dumps(live, ensure_ascii=False)
    controlla("B30", '"corretta"' not in testo_live and '"punti"' not in testo_live and '"giuste"' not in testo_live,
              "live non contiene correttezza né punti")
    r = api(action="finale", sessione=ses)
    controlla("B05", err(r) == "CLASSIFICA_NASCOSTA", "finale prima di RIVELA -> CLASSIFICA_NASCOSTA", r)
    r = admin("rivela")
    controlla("B06", err(r) == "GIOCO_NON_ATTIVO", "RIVELA durante la gara rifiutato", r)
    r = admin("ombra", {"id": "E01"})
    controlla("B30", r.get("ok"), "OMBRA dalla coda", r)
    r = sq(2, "stato")
    controlla("B30", r["data"].get("evento_ombra") and r["data"]["evento_ombra"].get("testo"),
              "Il telefono riceve il messaggio OMBRA (per il banner)", r["data"].get("evento_ombra"))

    # ------------------------------------------------------------ 7. fine automatica
    print("\n== 7. Fine della gara (B10)")
    if emu:
        mancano = live["fine_gioco"] - adesso_ms()
        avanza(max(0, int(mancano)) + 1000)
        r = admin("pause")
        controlla("B10", err(r) == "GIOCO_NON_ATTIVO", "PAUSA a tempo scaduto rifiutata (non regala altri 90')", r)
        r = sq(1, "stato")
        controlla("B10", r["data"]["stato_gioco"] == "finita", "A tempo scaduto lo stato diventa 'finita' da solo", r["data"]["stato_gioco"])
        r = sq(1, "invia", posizione=10, risposta=giusta(1, 10))
        controlla("B10", err(r) == "GIOCO_NON_ATTIVO", "Invio dopo la fine rifiutato", r)
    else:
        salta("B10", "fine automatica: si prova solo con l'emulatore o accorciando durata_ms nel Foglio di prova")
        r = admin("stop")
        controlla("B10", r.get("ok"), "STOP manuale", r)
        r = sq(1, "invia", posizione=10, risposta=giusta(1, 10))
        controlla("B10", err(r) == "GIOCO_NON_ATTIVO", "Invio dopo lo stop rifiutato", r)
    r = admin("stop")
    controlla("C06", err(r) == "GIOCO_NON_ATTIVO", "Secondo STOP a partita finita rifiutato", r)

    # ------------------------------------------------------------ 8. classifica
    print("\n== 8. Classifica (B26, B28, B29)")
    r = admin("rivela")
    controlla("B05", r.get("ok"), "RIVELA a partita finita", r)
    r = api(action="finale", sessione=ses)
    if controlla("B28", r.get("ok"), "finale disponibile", r):
        cl = {c["team_id"]: c for c in r["data"]["classifica"]}
        controlla("B26", cl[3]["bonus"] == 1, "Stessa flag inviata 2 volte: conta una volta sola", cl[3])
        # squadra 3: pos 1 giusta, 2 sbagliata, 3 giusta; 3 aiuti su pos 1; 1 bonus valido
        punti3 = 0
        for p in (1, 3):
            s = sfide[assegn[3][p]["sfida_id"]]
            punti3 += int(s["punti_base"]) + int(s["bonus_1"])  # prima (e unica) su quella sfida
        s1 = sfide[assegn[3][1]["sfida_id"]]
        punti3 -= sum(int(s1[f"costo_aiuto_{i}"]) for i in (1, 2, 3))
        punti3 += punti_flag
        punti3 = max(0, punti3)
        controlla("B28", cl[3]["punti"] == punti3 and cl[3]["giuste"] == 2 and cl[3]["inviate"] == 3,
                  f"Squadra 3: punti calcolati a mano = server ({punti3})", cl[3])
        if coppia:
            controlla("B29", cl[1]["punti"] == cl[2]["punti"] > 0, "Squadre 1 e 2 a pari punti", (cl[1], cl[2]))
            controlla("B29", cl[2]["posizione"] < cl[1]["posizione"],
                      "Pareggio: vince chi ha inviato prima l'ultima giusta (squadra 2)", (cl[1], cl[2]))
        controlla("B28", all(c["punti"] >= 0 for c in cl.values()), "Nessun punteggio sotto zero")

    # ------------------------------------------------------------ 9. reset
    print("\n== 9. RESET (B12)")
    r = admin("reset")
    controlla("B12", r.get("ok"), "RESET", r)
    live = api(action="live", sessione=ses)["data"]
    controlla("B12", live["stato_gioco"] == "attesa" and live["round_aperto"] == 0 and not live["rivela"],
              "Config tornata ad attesa, round 0, classifica nascosta", live)
    controlla("B12", live["squadre_pronte"] == 0 and all(s["inviate"] == 0 for s in live["squadre"]),
              "Nomi e invii azzerati", live["squadre"][:3])
    controlla("B12", all(e["stato"] == "in coda" for e in live["coda_ombra"]), "OMBRA di nuovo tutta in coda", live["coda_ombra"])
    r = sq(1, "stato", device="DEV-NUOVO")
    controlla("B12", r.get("ok") and r["data"]["dispositivo_autorizzato"] is True and not r["data"]["nome_confermato"],
              "Telefoni e PIN dispositivo azzerati (un telefono nuovo entra)", r.get("data", r))
    r = sq(3, "stato", device="DEV-ATTACCO", pin="1234")
    controlla("B12", r.get("ok") and r["data"]["dispositivo_autorizzato"] is True,
              "Dopo il RESET il blocco PIN dispositivo è tolto", r.get("data", r))
    if emu:
        fogli = api.get("/__emulatore/foglio")["schede"]
        vuote = all(len(fogli[n]) == 1 for n in ("Risposte", "Risposte_bonus", "Aiuti"))
        controlla("B12", vuote, "Risposte, bonus e aiuti svuotati nel Foglio", {n: len(fogli[n]) for n in ("Risposte", "Risposte_bonus", "Aiuti")})

    # ------------------------------------------------------------ 9b. fasi automatiche e schermo (11/12)
    print("\n== 9b. Fasi automatiche, schermo senza PIN, cache dello stato (N01-N06)")
    r = api(action="schermo")
    d = r.get("data", {})
    controlla("N01", r.get("ok") and "coda_ombra" not in d and "squadre" in d,
              "Schermo senza PIN: squadre sì, messaggi OMBRA in coda no", r)
    testo = json.dumps(d)
    controlla("N01", not any(tok[t] in testo for t in tok) and "corretta" not in testo,
              "Schermo: nessun token e nessuna correttezza", d)
    if emu:
        FASE = 90 * 60 * 1000 // 5
        r = admin("start")
        live = api(action="live", sessione=ses)["data"]
        controlla("N02", r.get("ok") and live["round_aperto"] == 1 and live["fasi_auto"] is True
                  and abs(live["prossima_fase_ms"] - FASE) < 5000,
                  "START senza fase: si apre solo la fase 1, la 2 tra 18'", live)
        avanza(FASE + 5000)
        live = api(action="live", sessione=ses)["data"]
        controlla("N03", live["round_aperto"] == 2, "Dopo 18' di gioco si apre da sola la fase 2", live)
        st = sq(1, "stato")["data"]
        aperte = {s["fase"]: s["aperta"] for s in st["sfide"]}
        controlla("N03", aperte.get(2) is True and aperte.get(3) is False,
                  "Il telefono vede la fase 2 aperta e la 3 chiusa", aperte)
        pos_f2 = next(p for p, a in assegn[1].items() if int(a["fase"]) == 2)
        r = sq(1, "invia", posizione=pos_f2, risposta=giusta(1, pos_f2))
        st = sq(1, "stato")["data"]
        inviata = next(s["inviata"] for s in st["sfide"] if s["posizione"] == pos_f2)
        controlla("N04", r.get("ok") and inviata is True,
                  "Subito dopo l'invio lo stato (in cache) mostra la sfida inviata", (r, inviata))
        admin("pause")
        avanza(2 * FASE)
        live = api(action="live", sessione=ses)["data"]
        controlla("N05", live["stato_gioco"] == "pausa" and live["round_aperto"] == 2,
                  "In pausa le fasi non avanzano", live)
        admin("resume")
        r = admin("round", 4)
        live = api(action="live", sessione=ses)["data"]
        controlla("N05", r.get("ok") and live["round_aperto"] == 4
                  and abs(live["prossima_fase_ms"] - (4 * FASE - (FASE + 5000))) < 5000,
                  "La regia può aprire prima la fase 4; la 5 arriva comunque a tempo", live)
        admin("stop")
        admin("rivela")
        avanza(5000)
        r = api(action="schermo")
        d = r.get("data", {})
        controlla("N06", r.get("ok") and d.get("rivela") and d.get("finale", {}).get("classifica"),
                  "Dopo RIVELA lo schermo riceve anche la classifica", d)
    else:
        salta("N02", "le fasi a tempo si provano con l'emulatore (orologio spostabile)")

    # ------------------------------------------------------------ 10. blocco login (alla fine: blocca la regia)
    print("\n== 10. Blocco del PIN regia (B02)")
    if emu or args.lunghi:
        risposte = [api(action="login", pin="000000-sbagliato") for _ in range(5)]
        controlla("B02", [err(x) for x in risposte] == ["PIN_ERRATO"] * 4 + ["BLOCCATO"],
                  "5 PIN sbagliati -> al quinto BLOCCATO", [err(x) for x in risposte])
        r = api(action="login", pin=args.pin)
        controlla("B02", err(r) == "BLOCCATO", "Bloccato anche col PIN giusto", r)
        if emu:
            avanza(601_000)
        else:
            print("            attendo 10 minuti...")
            time.sleep(605)
        r = api(action="login", pin=args.pin)
        controlla("B02", r.get("ok"), "Dopo 10 minuti si entra di nuovo", r)
        if emu:
            avanza(4 * 3600 * 1000 + 1000)
            r = api(action="live", sessione=ses)
            controlla("B04", err(r) == "NON_AUTORIZZATO", "Dopo 4 ore la sessione scade", r)
    else:
        salta("B02", "blocca il login della regia per 10 minuti: aggiungi --lunghi")

    return riepilogo()


def riepilogo() -> int:
    ok = sum(1 for e in ESITI if e[1])
    print(f"\n== RISULTATO: {ok}/{len(ESITI)} controlli superati, {len(SALTATI)} saltati")
    falliti = [e for e in ESITI if not e[1]]
    for codice, _, descr, det in falliti:
        print(f"  FALLITO {codice}: {descr}\n      {det}")
    codici_ok = sorted({e[0] for e in ESITI} - {e[0] for e in falliti})
    print("  Codici del piano superati: " + ", ".join(codici_ok))
    return 0 if not falliti else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="Test del backend (SOLO Foglio di prova o emulatore).")
    ap.add_argument("--dati", required=True, help="Cartella out/<seme> della partita importata (almeno 3 squadre)")
    ap.add_argument("--pin", required=True, help="PIN regia del progetto di PROVA (o quello passato all'emulatore)")
    ap.add_argument("--api", required=True, help="URL /exec della Web App di PROVA, o http://127.0.0.1:8787/")
    ap.add_argument("--emulatore", action="store_true", help="Il server è l'emulatore locale (orologio spostabile)")
    ap.add_argument("--lunghi", action="store_true", help="Esegui anche i test con attese reali (B02: 10 minuti)")
    ap.add_argument("--pausa", type=float, default=0.0, help="Pausa tra le chiamate in secondi")
    ap.add_argument("--si", action="store_true", help="Non chiedere conferma (usato con l'emulatore)")
    ap.add_argument("--confermo-foglio-di-prova", action="store_true",
                    help="Obbligatorio se --api è lo stesso URL di docs/assets/config.js (quello dell'evento)")
    args = ap.parse_args()
    config = (Path(__file__).resolve().parent.parent / "docs" / "assets" / "config.js").read_text(encoding="utf-8")
    m = re.search(r'API_URL:\s*"([^"]+)"', config)
    if m and m.group(1).strip() == args.api.strip() and not args.confermo_foglio_di_prova:
        print("STOP: questo è l'indirizzo del server dell'EVENTO (docs/assets/config.js).\n"
              "Se in questo momento è collegato al Foglio di prova, aggiungi --confermo-foglio-di-prova.")
        return 2
    if not args.emulatore and "script.google.com" in args.api:
        print("ATTENZIONE: il test fa RESET della partita sul Foglio collegato a questa Web App.")
        if not args.si and input("È la Web App DI PROVA? Scrivi SI per continuare: ").strip().upper() != "SI":
            return 2
    return esegui(args)


if __name__ == "__main__":
    sys.exit(main())
