#!/usr/bin/env node
/**
 * HACK/IN/SCHOOL — Emulatore locale di Google Apps Script (SOLO PER TEST)
 *
 * Esegue il VERO apps_script/Game.gs dentro Node, con finti SpreadsheetApp,
 * CacheService, LockService, PropertiesService, Utilities, ContentService.
 * Il "Foglio" è in memoria e viene caricato dai CSV di una partita generata.
 *
 * Serve a provare le regole del backend (blocco B del PIANO-TEST) senza toccare
 * il Foglio vero e senza rete. NON sostituisce la prova sul Foglio di prova:
 *   - qui le richieste arrivano una alla volta (niente vera concorrenza),
 *   - i tempi di risposta non sono quelli di Google,
 *   - il Foglio vero può convertire i valori (numeri, date) in modo diverso.
 *
 * Uso (dalla cartella tools/):
 *   node emulatore_gas/emulatore.js --dati out/<seme> --pin 999999 [--porta 8787]
 * Poi:
 *   py test_backend.py --api http://127.0.0.1:8787/ --dati out/<seme> --pin 999999 --emulatore
 *
 * Comandi extra, solo dell'emulatore (mai nel server vero):
 *   POST /__emulatore/orologio   {"avanza_ms": 600000}  -> sposta avanti l'orologio
 *   GET  /__emulatore/foglio                            -> contenuto di tutte le schede
 */
"use strict";

const fs = require("fs");
const path = require("path");
const http = require("http");
const vm = require("vm");
const crypto = require("crypto");

// ------------------------------------------------------------------ argomenti
function arg(nome, def) {
  const i = process.argv.indexOf("--" + nome);
  return i >= 0 && process.argv[i + 1] !== undefined ? process.argv[i + 1] : def;
}
const DATI = arg("dati");
const PIN = arg("pin", "999999");
const PORTA = Number(arg("porta", "8787"));
const GAME_GS = arg("game", path.join(__dirname, "..", "..", "apps_script", "Game.gs"));
if (!DATI) {
  console.error("Uso: node emulatore_gas/emulatore.js --dati <cartella con i CSV> [--pin 999999] [--porta 8787]");
  process.exit(2);
}

// ------------------------------------------------------------------ CSV
function leggiCsv(testo) {
  testo = testo.replace(/^﻿/, "");
  const righe = [];
  let riga = [], campo = "", virgolette = false;
  for (let i = 0; i < testo.length; i++) {
    const c = testo[i];
    if (virgolette) {
      if (c === '"' && testo[i + 1] === '"') { campo += '"'; i++; }
      else if (c === '"') virgolette = false;
      else campo += c;
    } else if (c === '"') virgolette = true;
    else if (c === ",") { riga.push(campo); campo = ""; }
    else if (c === "\n" || c === "\r") {
      if (c === "\r" && testo[i + 1] === "\n") i++;
      riga.push(campo); righe.push(riga); riga = []; campo = "";
    } else campo += c;
  }
  if (campo !== "" || riga.length) { riga.push(campo); righe.push(riga); }
  return righe.filter(r => !(r.length === 1 && r[0] === ""));
}

// Schede che genera_partita.py non produce (stesse di simula_partita.py --prepara)
const SCHEDE_EXTRA = {
  Config: [["chiave", "valore"], ["stato_gioco", "attesa"], ["round_aperto", "0"], ["durata_ms", "5400000"],
    ["fine_gioco", "0"], ["tempo_residuo_ms", "0"], ["rivela_classifica", "FALSE"], ["max_invii_bonus", "3"]],
  Risposte: [["team_id", "posizione", "sfida_id", "risposta", "ora_invio", "corretta"]],
  Risposte_bonus: [["team_id", "risposta", "ora_invio", "bonus_id"]],
  Aiuti: [["ora", "team_id", "posizione", "sfida_id", "livello", "costo"]],
  Log: [["ora", "team_id", "azione", "dettagli"]],
  Dossier: [["capitolo", "titolo", "testo"]].concat(
    Array.from({ length: 10 }, (_, i) => [String(i + 1), "Capitolo di prova " + (i + 1), "Testo finto del capitolo " + (i + 1) + "."])),
  Eventi_OMBRA: [["id", "tipo", "fase", "testo", "durata_s", "stato"],
    ["E01", "provocazione", "", "Vi vedo. Qualcuno è ancora fermo al primo step.", "20", "in coda"],
    ["E02", "indizio", "3", "Le password deboli nascondono spesso una data importante.", "20", "in coda"]],
  Bonus: [["bonus_id", "flag", "punti", "dove"], ["B01", "ispettore 01", "50", "sorgente notebook.html"],
    ["B02", "flag di prova due", "30", "prova"]]
};

// ------------------------------------------------------------------ finto Foglio
class Foglio {
  constructor(nome, celle) { this.nome = nome; this.celle = celle.map(r => r.slice()); }
  larghezza() { return Math.max(1, ...this.celle.map(r => r.length)); }
  getDataRange() {
    const w = this.larghezza();
    const v = this.celle.map(r => Array.from({ length: w }, (_, c) => (r[c] === undefined ? "" : r[c])));
    return { getValues: () => v.map(r => r.slice()) };
  }
  getLastRow() { return this.celle.length; }
  appendRow(valori) { this.celle.push(valori.slice()); }
  deleteRows(da, quante) { this.celle.splice(da - 1, quante); }
  getRange(r, c, nr = 1, nc = 1) {
    const self = this;
    const ogni = fn => {
      for (let i = 0; i < nr; i++) {
        while (self.celle.length < r + i) self.celle.push([]);
        for (let j = 0; j < nc; j++) fn(self.celle[r - 1 + i], c - 1 + j);
      }
    };
    return {
      getValues() {
        return Array.from({ length: nr }, (_, i) => Array.from({ length: nc }, (_, j) => {
          const riga = self.celle[r - 1 + i] || [];
          return riga[c - 1 + j] === undefined ? "" : riga[c - 1 + j];
        }));
      },
      setValue(v) { ogni((riga, k) => { riga[k] = v; }); return this; },
      clearContent() { ogni((riga, k) => { riga[k] = ""; }); return this; }
    };
  }
}

const schede = {};
for (const f of fs.readdirSync(DATI)) {
  if (f.toLowerCase().endsWith(".csv") && f !== "qr.csv") {
    schede[f.slice(0, -4)] = new Foglio(f.slice(0, -4), leggiCsv(fs.readFileSync(path.join(DATI, f), "utf8")));
  }
}
for (const [nome, righe] of Object.entries(SCHEDE_EXTRA)) {
  if (!schede[nome]) schede[nome] = new Foglio(nome, righe);
}
const ss = { getSheetByName: n => schede[n] || null };

// ------------------------------------------------------------------ orologio, cache, lock
let spostamentoMs = 0;
const adesso = () => Date.now() + spostamentoMs;

const cacheDati = new Map();
const cache = {
  get(k) { const e = cacheDati.get(k); if (!e) return null; if (adesso() > e.scade) { cacheDati.delete(k); return null; } return e.v; },
  put(k, v, ttl = 600) {
    if (String(v).length > 100 * 1024) throw new Error("CacheService: valore oltre 100 KB");
    cacheDati.set(k, { v: String(v), scade: adesso() + Math.min(ttl, 21600) * 1000 });
  },
  remove(k) { cacheDati.delete(k); },
  removeAll(ks) { ks.forEach(k => cacheDati.delete(k)); }
};
const contatori = { letture: 0, scritture: 0 };

// ------------------------------------------------------------------ contesto Apps Script
const contesto = {
  console,
  __adesso: adesso,
  SpreadsheetApp: { openById: () => { contatori.letture++; return ss; } },
  PropertiesService: { getScriptProperties: () => ({ getProperty: k => ({ ADMIN_PIN: PIN, SHEET_ID: "FOGLIO-EMULATO" })[k] || null }) },
  CacheService: { getScriptCache: () => cache },
  LockService: { getScriptLock: () => ({ tryLock: () => true, releaseLock: () => {} }) },
  Utilities: { getUuid: () => crypto.randomUUID() },
  Logger: { log: m => console.error("[Logger] " + m) },
  ContentService: {
    MimeType: { JSON: "application/json" },
    createTextOutput: t => ({ testo: t, setMimeType() { return this; }, getContent() { return t; } })
  }
};
vm.createContext(contesto);
// Date con orologio spostabile (per provare blocchi di 10', sessioni di 4 ore, fine gara)
vm.runInContext(`
  (function () {
    const D = Date;
    class DataEmulata extends D {
      constructor(...a) { if (a.length === 0) super(__adesso()); else super(...a); }
      static now() { return __adesso(); }
    }
    globalThis.Date = DataEmulata;
  })();
`, contesto);
vm.runInContext(fs.readFileSync(GAME_GS, "utf8"), contesto, { filename: "Game.gs" });

// ------------------------------------------------------------------ server HTTP
function rispondi(res, stato, corpo) {
  res.writeHead(stato, { "Content-Type": "application/json; charset=utf-8", "Access-Control-Allow-Origin": "*" });
  res.end(typeof corpo === "string" ? corpo : JSON.stringify(corpo));
}

http.createServer((req, res) => {
  let corpo = "";
  req.on("data", c => { corpo += c; });
  req.on("end", () => {
    try {
      const url = req.url.split("?")[0];
      if (url === "/__emulatore/orologio" && req.method === "POST") {
        const p = JSON.parse(corpo || "{}");
        spostamentoMs += Number(p.avanza_ms) || 0;
        return rispondi(res, 200, { ok: true, spostamento_ms: spostamentoMs, adesso: adesso() });
      }
      if (url === "/__emulatore/foglio") {
        const dump = {};
        for (const [n, f] of Object.entries(schede)) dump[n] = f.getDataRange().getValues();
        return rispondi(res, 200, { ok: true, schede: dump, contatori });
      }
      if (req.method === "OPTIONS") return rispondi(res, 204, "");
      const out = req.method === "POST"
        ? contesto.doPost({ postData: { contents: corpo } })
        : contesto.doGet({});
      return rispondi(res, 200, out.getContent());
    } catch (err) {
      return rispondi(res, 500, { ok: false, error: "EMULATORE: " + err.message });
    }
  });
}).listen(PORTA, "127.0.0.1", () => {
  console.log(`Emulatore Apps Script in ascolto su http://127.0.0.1:${PORTA}/  (dati: ${DATI})`);
});
