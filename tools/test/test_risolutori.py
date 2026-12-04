"""
Risolutori indipendenti: per ogni variante ricavano la risposta usando SOLO
ciò che vedono i ragazzi (dati pubblici del QR + tabelle del foglio di carta).
Se un generatore produce un enigma ambiguo o irrisolvibile, questo test fallisce.
Eseguire con: python -m pytest tools/test
"""
import base64
import re
import sys
from collections import Counter
from pathlib import Path

import pytest

TOOLS_DIR = Path(__file__).resolve().parents[1]
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))
from partita.sfide import carica_catalogo
from partita.normalizza import normalizza
from partita.sfide.s02_metadati_foto import LOCALITA
from partita.sfide.s05_geolocalizzazione import PUNTI, COLONNE, DIREZIONI
from partita.sfide.s07_sms_smishing import CHECKLIST
from partita.sfide.s15_recupero_account import SIMBOLI
from partita.sfide.s17_codice_binario import TABELLA_ASCII
from partita.sfide.s18_cifrario_pigpen import CHIAVE_CARTA
from partita.sfide.s20_codice_t9 import TASTI
from partita.sfide.s23_coordinate_pixel import FONT, COLONNE as COL23
from partita.sfide.s10_allegato_trappola import PERICOLOSE

def s01(d,m):
    p=[x for x in d["profilo"]["posts"] if x["testo"].startswith("18 anni oggi")][0]
    g,mm,a=p["data"].split("/"); return f"{g}{mm}{int(a)-18}"
def s02(d,m):
    c=Counter(f["dispositivo"] for f in d["foto"]); f=[x for x in d["foto"] if c[x["dispositivo"]]==1][0]
    la,lo=f["gps"].replace(" N","").replace(" E","").split(", ")
    return [n for n,a,b in LOCALITA if f"{a:.2f}"==la and f"{b:.2f}"==lo][0]
def s03(d,m):
    t="\n".join(d["sorgente"]); return re.search(r"parte 1: (\w+)",t).group(1)+re.search(r'data-chiave-parte2="(\w+)"',t).group(1)
def s04(d,m):
    import datetime as dt
    att=dt.datetime.strptime(d["data_attacco"],"%d/%m/%Y")
    ok=[w for w in d["whois"] if (att-dt.datetime.strptime(w["registrato_il"],"%d/%m/%Y")).days<7 and "REDACTED" in w["intestatario"]]
    assert len(ok)==1; return ok[0]["id_registrazione"]
def s05(d,m):
    c,r=PUNTI[d["partenza"]]
    for mv in d["spostamenti"]:
        n,_,_,dr=mv.split(); dc,drr=DIREZIONI[dr]; c+=dc*int(n); r+=drr*int(n)
    return f"{COLONNE[c]}{r}"
def s06(d,m):
    dom=d["consegna"].split("dominio ufficiale: ")[1].split(")")[0]
    bad=sorted(l["id"] for l in d["link"] if l["indirizzo_reale"].split("/")[2]!=dom); assert len(bad)==2
    return "".join(map(str,bad))
def s07(d,m):
    t=d["sms"]["testo"]; mit=d["sms"]["mittente"]; f=set()
    if "2 ore" in t: f.add("A")
    if "bit.ly" in t: f.add("B")
    if "PIN" in t: f.add("C")
    if mit.startswith("+"): f.add("D")
    if "indirizo" in t: f.add("E")
    if "estratto" in t: f.add("F")
    if "multa" in t: f.add("G")
    if "1,99" in t: f.add("H")
    assert len(f)==3; return "".join(sorted(f))
def s08(d,m):
    from partita.sfide.s08_finto_tecnico import DATI, TECNICHE
    txt=[x["testo"] for x in d["chat"]]
    dati=[k for k,v in DATI.items() if v[1] and v[2] in txt]; tec=[k for k,v in TECNICHE.items() if v[1] in txt]
    assert len(dati)==1 and len(tec)==1; return dati[0]+tec[0]
def s09(d,m):
    bad=sorted(s["codice"] for s in d["schermate"] if not s["indirizzo"].split("/")[2].endswith(".its-ictpiemonte.it")); assert len(bad)==2
    return "".join(bad)
def s10(d,m):
    bad=sorted(a["protocollo"] for a in d["allegati"] if "."+a["nome_file"].rsplit(".",1)[1] in PERICOLOSE); assert len(bad)==2
    return "".join(map(str,bad))
def s11(d,m):
    a=[x for x in d["appunti_bersaglio"] if "di nome" in x][0].split("di nome ")[1].rstrip(".")
    y=re.search(r"anno (\d{4})",[x for x in d["appunti_bersaglio"] if "Ricordo" in x][0]).group(1); return a+y
def s12(d,m):
    from partita.sfide.s12_crittografia_griglia import MASCHERA_CARTA
    g=[r.split() for r in d["griglia"]]; return "".join(g[r][c] for r in range(5) for c in range(5) if MASCHERA_CARTA[r][c]=="■")
def s13(d,m):
    from partita.sfide.s13_pin_cassaforte import compatibili
    c=compatibili([(t["pin_provato"].replace(" ",""),(t["giuste_al_posto"],t["giuste_fuori_posto"])) for t in d["tentativi"]]); assert len(c)==1; return c[0]
def s14(d,m):
    bad=[r["badge"] for r in d["registro"] if r["reparto"]!="Vigilanza" and not ("07:00"<=r["ora"]<="19:30")]; assert len(bad)==1; return bad[0]
def s15(d,m):
    p=[x for x in d["post"] if "dove sono nato" in x["testo"]][0]["testo"]
    c=[k for k,v in SIMBOLI.items() if v in p]; assert len(c)==1; return c[0]
def s16(d,m):
    from partita.sfide.s16_cifrario_cesare import INDIZI_SHIFT
    sh=[k for k,t in INDIZI_SHIFT if t==d["indizio_spostamento"]][0]
    return "".join(chr((ord(c)-65-sh)%26+65) for c in d["messaggio_cifrato"])
def s17(d,m):
    inv={v:k for k,v in TABELLA_ASCII.items()}; return "".join(inv[b] for b in d["byte"])
def s18(d,m):
    inv=[]
    for s in d["simboli"]:
        k=[l for l,v in CHIAVE_CARTA.items() if v==s]; assert len(k)==1; inv.append(k[0])
    return "".join(inv)
def s19(d,m):
    t=base64.b64decode(d["payload_base64"]).decode(); ora=d["ora_attacco"]
    ok=[dict(x.split("=") for x in r.split(";")) for r in t.splitlines()]
    ok=[x for x in ok if x["ruolo"]=="ADMIN" and x["scade"]>ora]; assert len(ok)==1; return ok[0]["token"]
def s20(d,m):
    return "".join(TASTI[g[0]][len(g)-1] for g in d["tasti_premuti"].split())
def s21(d,m):
    return "".join(r.split(". ",1)[1][0] for r in d["rapporto"] if int(r[:2])%2==1)
def s22(d,m):
    ora=d["ora_attacco"]; ok=[f for f in d["file"] if f["nome"].endswith(".bak") and f["modificato"]>ora]; assert len(ok)==1
    return ok[0]["anteprima"].split("=")[1]
def s23(d,m):
    on=set(d["caselle_da_annerire"]); out=""
    for start in [0,4,8,12]:
        pat=["".join("1" if f"{COL23[start+dc]}{2+dr}" in on else "0" for dc in range(3)) for dr in range(5)]
        k=[c for c,f in FONT.items() if f==pat]; assert len(k)==1; out+=k[0]
    return out
def s24(d,m):
    v=list(reversed(d["cronologia"]))
    i=[j for j,x in enumerate(v) if x["titolo"].startswith("Download completato") and x["titolo"].rsplit(".",1)[1] in ("exe","scr")][0]
    r=[x for x in v[:i] if "cercatutto" in x["indirizzo"]][-1]; return str(r["numero"])
def s25(d,m):
    p=sorted([x for x in d["pacchetti"] if x["tipo"]!="RST"], key=lambda x:x["seq"]); return "".join(x["frammento"] for x in p)


RISOLUTORI = {f"S{i:02d}": globals()[f"s{i:02d}"] for i in range(1, 26)}


@pytest.mark.parametrize("seme", [f"seme-verifica-{k:03d}-xxxxxxxxxxxxxxxx" for k in range(3)])
def test_ogni_variante_si_risolve_con_i_soli_dati_visibili(seme: str) -> None:
    sbagliate = []
    for s in carica_catalogo(seme):
        for v in s.varianti:
            ottenuta = normalizza(RISOLUTORI[s.sfida_id](v.dati_pubblici, v.materiale_carta))
            if ottenuta != v.risposta:
                sbagliate.append((s.sfida_id, v.numero, ottenuta, v.risposta))
    assert not sbagliate, sbagliate[:5]
