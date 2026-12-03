import csv
import os
import qrcode

# Configura qui l'URL base di GitHub Pages (quando lo avrai pubblicato)
BASE_URL = "https://TUO-ACCOUNT.github.io/hack-in-school"
OUTPUT_DIR = "qr_generati"

os.makedirs(OUTPUT_DIR, exist_ok=True)

def crea_qr(url, filename):
    img = qrcode.make(url)
    path = os.path.join(OUTPUT_DIR, filename)
    img.save(path)
    print(f"Creato: {path} -> {url}")

# 1. QR Squadre: legge squadre.csv con intestazioni: team_id,token
if os.path.exists("squadre.csv"):
    with open("squadre.csv", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            t_id = row["team_id"].strip()
            token = row["token"].strip()
            url = f"{BASE_URL}/notebook.html?t={t_id}&k={token}"
            crea_qr(url, f"squadra-{t_id.zfill(2)}.png")
else:
    print("File squadre.csv non trovato (saltato).")

# 2. QR Sfide: legge sfide.csv con intestazioni: sfida_id,percorso
if os.path.exists("sfide.csv"):
    with open("sfide.csv", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            percorso = row["percorso"].strip().strip("/")
            nome_file = percorso.replace("/", "-")
            url = f"{BASE_URL}/sfide/{percorso}/"
            crea_qr(url, f"sfida-{nome_file}.png")
else:
    print("File sfide.csv non trovato (saltato).")