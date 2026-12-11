/**
 * HACK/IN/SCHOOL — Backend Google Apps Script (Web App JSON)
 * ITS Academy ICT Piemonte
 *
 * PROPRIETÀ SCRIPT OBBLIGATORIE (Impostazioni progetto -> Proprietà script):
 * - ADMIN_PIN : PIN regia (almeno 6 cifre, mai nel codice o nel Foglio)
 * - SHEET_ID  : ID del Google Foglio dell'evento
 */

const CACHE_TTL_STATIC = 60; // secondi (dati che non cambiano durante la gara)
const CACHE_TTL_LIVE   = 4;  // secondi
// Cache brevi per rispondere più in fretta ai telefoni (meno letture del Foglio).
// Chi scrive (invio, aiuto, nome, regia) legge sempre il Foglio "fresco", sotto lock.
const CACHE_TTL_CONFIG  = 5;  // secondi: scheda Config letta da stato/live/schermo
const CACHE_TTL_SQUADRE = 10; // secondi: scheda Squadre letta da stato
const CACHE_TTL_STATO   = 8;  // secondi: stato già calcolato di una squadra
const MAX_SQUADRE_CACHE = 70; // per svuotare la cache di tutte le squadre (max 62)
const SESSION_TTL_SEC  = 4 * 3600; // 4 ore
const LOCK_TIMEOUT_MS  = 12000;

// Versione del backend: aprendo l'URL /exec nel browser si legge qui quale versione è pubblicata.
const VERSIONE_BACKEND = "2026-12-11.1";

// Limiti contro richieste "fatte a mano" (test C06)
const MAX_CORPO_RICHIESTA = 4000;  // caratteri dell'intera richiesta
const MAX_LUNGHEZZA_RISPOSTA = 64; // caratteri della risposta grezza
const MAX_LUNGHEZZA_CAMPO = 64;    // token, device_id, pin, sessione
const MAX_PIN_DISPOSITIVO_ERRATI = 10; // PIN dispositivo diversi sbagliati prima del blocco
const BLOCCO_PIN_DISPOSITIVO_SEC = 600; // 10 minuti

const PAROLE_VIETATE = [
  "CAZZO", "MERDA", "STRONZO", "PUTTANA", "TROIA", "VAFFANCULO",
  "COGLIONE", "FIGA", "MINCHIA", "PORCO", "DIO", "MADONNA", "NEGRO", "FROCIO"
];

/* ==========================================================================
   ENTRY POINT HTTP POST (Content-Type: text/plain)
   ========================================================================== */

function doPost(e) {
  try {
    if (!e || !e.postData || !e.postData.contents) {
      return jsonErr("ERRORE_INTERNO");
    }
    if (e.postData.contents.length > MAX_CORPO_RICHIESTA) {
      return jsonErr("FORMATO_NON_VALIDO");
    }
    const req = JSON.parse(e.postData.contents);
    if (!req || typeof req !== "object") return jsonErr("ERRORE_INTERNO");
    const action = String(req.action || "").trim();

    switch (action) {
      case "stato":    return handleStato(req);
      case "set_nome": return handleSetNome(req);
      case "invia":    return handleInvia(req);
      case "aiuto":    return handleAiuto(req);
      case "login":    return handleLogin(req);
      case "live":     return handleLive(req);
      case "admin":    return handleAdmin(req);
      case "finale":   return handleFinale(req);
      case "schermo":  return handleSchermo(req);
      default:         return jsonErr("ERRORE_INTERNO");
    }
  } catch (err) {
    Logger.log("ERRORE doPost: " + (err && err.stack ? err.stack : err));
    return jsonErr("ERRORE_INTERNO");
  }
}

function doGet() {
  return jsonOk({ status: "HACK/IN/SCHOOL API ONLINE", versione: VERSIONE_BACKEND });
}

/* ==========================================================================
   HELPER RISPOSTE & ACCESSO FOGLIO / PROPRIETÀ
   ========================================================================== */

function jsonOk(data) {
  return ContentService
    .createTextOutput(JSON.stringify({ ok: true, data: data }))
    .setMimeType(ContentService.MimeType.JSON);
}

function jsonErr(code) {
  return ContentService
    .createTextOutput(JSON.stringify({ ok: false, error: code }))
    .setMimeType(ContentService.MimeType.JSON);
}

let SS_APERTO = null; // il Foglio si apre una volta sola per richiesta

function getSpreadsheet() {
  if (SS_APERTO) return SS_APERTO;
  const sheetId = PropertiesService.getScriptProperties().getProperty("SHEET_ID");
  if (!sheetId) {
    throw new Error("Proprietà script SHEET_ID non configurata.");
  }
  SS_APERTO = SpreadsheetApp.openById(sheetId);
  return SS_APERTO;
}

function getAdminPin() {
  const pin = PropertiesService.getScriptProperties().getProperty("ADMIN_PIN");
  if (!pin) {
    throw new Error("Proprietà script ADMIN_PIN non configurata.");
  }
  return String(pin).trim();
}

function contieneParolaVietata(nomeNormalizzato) {
  // Confronto a PAROLA INTERA: "RADIO", "STUDIO", "AUDIO" non devono essere bloccati per "DIO".
  const parole = nomeNormalizzato.split(/[\s\-_]+/);
  return parole.some(p => PAROLE_VIETATE.includes(p));
}

function normalizzaRisposta(raw) {
  return String(raw || "")
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "")
    .toUpperCase()                       // PRIMA maiuscolo...
    .replace(/[^A-Z0-9\s\-_]/g, "")       // ...POI filtro: identico a tools/partita/normalizza.py
    .replace(/\s+/g, " ")
    .trim();
}

function oraIso() {
  return new Date().toISOString();
}

function readSheetObjects(ss, sheetName) {
  const sheet = ss.getSheetByName(sheetName);
  if (!sheet) return [];
  const values = sheet.getDataRange().getValues();
  if (values.length < 2) return [];
  const headers = values[0].map(h => String(h).trim());
  const out = [];
  for (let r = 1; r < values.length; r++) {
    if (values[r].every(cell => cell === "" || cell === null)) continue;
    const obj = { _row: r + 1 };
    headers.forEach((h, c) => {
      obj[h] = values[r][c];
    });
    out.push(obj);
  }
  return out;
}

function getConfigMap(ss, usaCache) {
  let rows = null;
  const cache = CacheService.getScriptCache();
  if (usaCache) {
    const salvato = cache.get("CFG_RIGHE");
    if (salvato) rows = JSON.parse(salvato);
  }
  if (!rows) {
    rows = readSheetObjects(ss || getSpreadsheet(), "Config");
    if (usaCache) cache.put("CFG_RIGHE", JSON.stringify(rows), CACHE_TTL_CONFIG);
  }
  const cfg = {
    stato_gioco: "attesa",
    round_aperto: 5,
    durata_ms: 5400000,
    fine_gioco: 0,
    tempo_residuo_ms: 0,
    rivela_classifica: false,
    max_invii_bonus: 3
  };
  rows.forEach(r => {
    const k = String(r.chiave || "").trim();
    const v = r.valore;
    if (!k) return;
    if (k === "rivela_classifica") {
      cfg[k] = (v === true || String(v).toUpperCase() === "TRUE");
    } else if (["round_aperto", "durata_ms", "fine_gioco", "tempo_residuo_ms", "max_invii_bonus"].includes(k)) {
      cfg[k] = Number(v) || 0;
    } else {
      cfg[k] = String(v || "").trim();
    }
  });
  calcolaFaseAutomatica(cfg, Date.now());
  return cfg;
}

/**
 * Fasi automatiche: la partita (durata_ms, di solito 90') è divisa in 5 fasi uguali.
 * Ogni 18' si apre la fase dopo, contando il tempo di gioco (la pausa ferma anche le fasi).
 * La regia può sempre aprire PRIMA una fase (round_aperto scritto a mano): vale il più alto.
 * Per spegnerle: riga "fasi_automatiche" = NO nella scheda Config.
 */
function calcolaFaseAutomatica(cfg, adesso) {
  cfg.round_manuale = cfg.round_aperto;
  cfg.fasi_auto = ["NO", "FALSE", "0", "OFF"].indexOf(String(cfg.fasi_automatiche || "SI").toUpperCase()) < 0;
  cfg.prossima_fase_ms = 0;
  if (!cfg.fasi_auto || !(cfg.durata_ms > 0)) return;
  if (cfg.stato_gioco !== "in_corso" && cfg.stato_gioco !== "pausa") return;
  const residuo = cfg.stato_gioco === "in_corso"
    ? Math.max(0, cfg.fine_gioco - adesso)
    : Math.max(0, cfg.tempo_residuo_ms);
  const trascorso = Math.max(0, cfg.durata_ms - residuo);
  const durataFase = cfg.durata_ms / 5;
  const faseAuto = Math.min(5, 1 + Math.floor(trascorso / durataFase));
  cfg.round_aperto = Math.max(cfg.round_manuale, faseAuto);
  if (cfg.round_aperto < 5) cfg.prossima_fase_ms = Math.max(0, cfg.round_aperto * durataFase - trascorso);
}

function setConfigValue(ss, chiave, valore) {
  const sheet = ss.getSheetByName("Config");
  const values = sheet.getDataRange().getValues();
  for (let r = 1; r < values.length; r++) {
    if (String(values[r][0]).trim() === chiave) {
      sheet.getRange(r + 1, 2).setValue(valore);
      CacheService.getScriptCache().remove("CFG_RIGHE");
      return;
    }
  }
  sheet.appendRow([chiave, valore]);
  CacheService.getScriptCache().remove("CFG_RIGHE");
}

function checkAutoScadenza(ss, cfg, lockGiaPreso) {
  if (cfg.stato_gioco === "in_corso" && cfg.fine_gioco > 0 && Date.now() >= cfg.fine_gioco) {
    ss = ss || getSpreadsheet();
    if (lockGiaPreso) {
      // Il chiamante tiene già il lock: chiudi direttamente (evita di rilasciare il suo lock)
      setConfigValue(ss, "stato_gioco", "finita");
      logEvento(ss, 0, "AUTO_FINE", "Timer scaduto automaticamente");
      invalidaCacheGlobale();
      cfg.stato_gioco = "finita";
      return cfg;
    }
    const lock = LockService.getScriptLock();
    if (lock.tryLock(5000)) {
      try {
        const freshCfg = getConfigMap(ss);
        if (freshCfg.stato_gioco === "in_corso" && freshCfg.fine_gioco > 0 && Date.now() >= freshCfg.fine_gioco) {
          setConfigValue(ss, "stato_gioco", "finita");
          logEvento(ss, 0, "AUTO_FINE", "Timer scaduto automaticamente");
          invalidaCacheGlobale();
          freshCfg.stato_gioco = "finita";
        }
        return freshCfg;
      } finally {
        lock.releaseLock();
      }
    }
  }
  return cfg;
}

function logEvento(ss, teamId, azione, dettagli) {
  const sheet = ss.getSheetByName("Log");
  if (sheet) {
    sheet.appendRow([oraIso(), teamId, azione, dettagli]);
  }
}

function invalidaCacheGlobale() {
  // Solo i dati che cambiano durante la gara. I dati statici (Sfide, Varianti,
  // Assegnazioni, Dossier, Bonus) restano in cache: si azzerano solo con reset.
  const chiavi = ["LIVE_DATA", "CFG_RIGHE", "FINALE_SCHERMO"];
  for (let t = 1; t <= MAX_SQUADRE_CACHE; t++) chiavi.push("STATO_T_" + t);
  CacheService.getScriptCache().removeAll(chiavi);
}

/** Dopo un cambio nella scheda Squadre (nome, telefono, reset). */
function invalidaCacheSquadre() {
  CacheService.getScriptCache().remove("SQUADRE_RIGHE");
}

const SCHEDE_STATICHE = ["Sfide", "Varianti", "Assegnazioni", "Dossier", "Bonus"];

/**
 * Legge una scheda che NON cambia durante la gara, con cache di CACHE_TTL_STATIC secondi.
 * Riduce drasticamente le letture del Foglio quando 40+ telefoni interrogano `stato`.
 */
function readStatic(ss, sheetName) {
  const cache = CacheService.getScriptCache();
  const chiave = "STATIC_" + sheetName;
  const salvato = cache.get(chiave);
  if (salvato) return JSON.parse(salvato);
  const righe = readSheetObjects(ss, sheetName);
  const json = JSON.stringify(righe);
  if (json.length < 90000) cache.put(chiave, json, CACHE_TTL_STATIC); // limite CacheService: 100 KB per voce
  return righe;
}

function invalidaCacheStatica() {
  CacheService.getScriptCache().removeAll(SCHEDE_STATICHE.map(n => "STATIC_" + n));
}

/* ==========================================================================
   AUTENTICAZIONE SQUADRA & ANTI-SABOTAGGIO DISPOSITIVO
   ========================================================================== */

function validaSquadra(ss, req, usaCache) {
  const teamId = Number(req.team);
  const token = String(req.token || "").trim();
  if (!teamId || !token) return null;
  if (token.length > MAX_LUNGHEZZA_CAMPO ||
      String(req.device_id || "").length > MAX_LUNGHEZZA_CAMPO ||
      String(req.pin_dispositivo || "").length > MAX_LUNGHEZZA_CAMPO) return null;

  let squadre = null;
  const cache = CacheService.getScriptCache();
  if (usaCache) {
    const salvato = cache.get("SQUADRE_RIGHE");
    if (salvato) squadre = JSON.parse(salvato);
  }
  if (!squadre) {
    squadre = readSheetObjects(ss || getSpreadsheet(), "Squadre");
    if (usaCache) cache.put("SQUADRE_RIGHE", JSON.stringify(squadre), CACHE_TTL_SQUADRE);
  }
  const sq = squadre.find(s => Number(s.team_id) === teamId);
  if (!sq || String(sq.token).trim() !== token) return null;

  const confermato = (sq.nome_confermato === true || String(sq.nome_confermato).toUpperCase() === "TRUE");
  const savedDevice = String(sq.device_id || "").trim();
  const savedPin = String(sq.pin_dispositivo || "").trim();
  const reqDevice = String(req.device_id || "").trim();
  const reqPin = String(req.pin_dispositivo || "").trim();

  let autorizzato = true;
  let bloccato = false;
  if (confermato && savedDevice && reqDevice !== savedDevice) {
    // Telefono diverso dal primo: entra solo col PIN dispositivo giusto, e solo
    // se la squadra non è bloccata per troppi PIN sbagliati (anti-tentativi a raffica).
    const esitoPin = controllaPinDispositivo(teamId, reqPin, savedPin);
    autorizzato = esitoPin.ok;
    bloccato = esitoPin.bloccato;
  }

  return {
    row: sq._row,
    team_id: teamId,
    nome_codice: String(sq.nome_codice || "").trim(),
    nome_confermato: confermato,
    mentore: String(sq.mentore || "").trim(),
    device_id: savedDevice,
    pin_dispositivo: savedPin,
    dispositivo_autorizzato: autorizzato,
    dispositivo_bloccato: bloccato,
    tutti_nomi_occupati: squadre
      .filter(s => Number(s.team_id) !== teamId && String(s.nome_codice || "").trim() !== "")
      .map(s => String(s.nome_codice).trim())
  };
}

/**
 * PIN dispositivo per un telefono diverso dal primo.
 * Conta i PIN DIVERSI sbagliati (il telefono ripete lo stesso PIN a ogni aggiornamento:
 * quello non deve contare più volte). Dopo MAX_PIN_DISPOSITIVO_ERRATI la squadra non
 * accetta nuovi telefoni per BLOCCO_PIN_DISPOSITIVO_SEC; il primo telefono funziona sempre.
 */
function controllaPinDispositivo(teamId, reqPin, savedPin) {
  const cache = CacheService.getScriptCache();
  const chiave = "PIN_DISP_ERR_" + teamId;
  let errati = [];
  try { errati = JSON.parse(cache.get(chiave) || "[]"); } catch (e) { errati = []; }
  const bloccato = errati.length >= MAX_PIN_DISPOSITIVO_ERRATI;
  if (!reqPin) return { ok: false, bloccato: bloccato };
  if (bloccato) return { ok: false, bloccato: true };
  if (savedPin && reqPin === savedPin) return { ok: true, bloccato: false };
  if (errati.indexOf(reqPin) < 0) {
    errati.push(reqPin);
    cache.put(chiave, JSON.stringify(errati), BLOCCO_PIN_DISPOSITIVO_SEC);
  }
  return { ok: false, bloccato: errati.length >= MAX_PIN_DISPOSITIVO_ERRATI };
}

/* ==========================================================================
   1. ACTION: stato (NoteBook)
   ========================================================================== */

function handleStato(req) {
  // Il Foglio si apre solo se serve: con le cache piene la risposta non lo tocca.
  let cfg = getConfigMap(null, true);
  cfg = checkAutoScadenza(null, cfg);

  const sq = validaSquadra(null, req, true);
  if (!sq) return jsonErr("TOKEN_NON_VALIDO");

  // Telefono non autorizzato (anti-sabotaggio): nessuna sfida, risposta o dossier.
  // Vede solo che deve inserire il PIN dispositivo mostrato sul telefono della squadra.
  if (!sq.dispositivo_autorizzato) {
    return jsonOk({
      team_id: sq.team_id,
      squadra: sq.nome_codice || ("Squadra #" + sq.team_id),
      nome_confermato: sq.nome_confermato,
      dispositivo_autorizzato: false,
      dispositivo_bloccato: sq.dispositivo_bloccato,
      pin_dispositivo: null,
      stato_gioco: cfg.stato_gioco
    });
  }

  // Parte uguale per tutti i telefoni della squadra: in cache per pochi secondi,
  // svuotata subito dopo un invio, un aiuto, un nome o un comando della regia.
  const cache = CacheService.getScriptCache();
  const chiaveStato = "STATO_T_" + sq.team_id;
  let corpo = null;
  const salvato = cache.get(chiaveStato);
  if (salvato) {
    try { corpo = JSON.parse(salvato); } catch (e) { corpo = null; }
  }
  if (!corpo) {
    corpo = calcolaStatoSquadra(getSpreadsheet(), cfg, sq.team_id);
    cache.put(chiaveStato, JSON.stringify(corpo), CACHE_TTL_STATO);
  }

  return jsonOk(Object.assign({
    team_id: sq.team_id,
    squadra: sq.nome_codice || ("Squadra #" + sq.team_id),
    nome_confermato: sq.nome_confermato,
    dispositivo_autorizzato: sq.dispositivo_autorizzato,
    pin_dispositivo: sq.dispositivo_autorizzato ? sq.pin_dispositivo : null,
    nomi_occupati: sq.tutti_nomi_occupati,
    evento_ombra: getEventoOmbraAttivo()
  }, corpo));
}

/** Stato di gioco di una squadra (sfide, dossier, bonus): uguale per tutti i suoi telefoni. */
function calcolaStatoSquadra(ss, cfg, teamId) {
  const sq = { team_id: teamId };
  const sfideCatalogo = readStatic(ss, "Sfide");
  const varianti = readStatic(ss, "Varianti");
  const assegnazioni = readStatic(ss, "Assegnazioni").filter(a => Number(a.team_id) === sq.team_id);
  const risposte = readSheetObjects(ss, "Risposte").filter(r => Number(r.team_id) === sq.team_id);
  const risposteBonus = readSheetObjects(ss, "Risposte_bonus").filter(r => Number(r.team_id) === sq.team_id);
  const aiutiUsati = readSheetObjects(ss, "Aiuti").filter(a => Number(a.team_id) === sq.team_id);
  const dossierRows = readStatic(ss, "Dossier").slice().sort((a, b) => Number(a.capitolo) - Number(b.capitolo));

  const sfideById = {};
  sfideCatalogo.forEach(s => { sfideById[String(s.sfida_id).trim()] = s; });

  const variantiByKey = {};
  varianti.forEach(v => {
    variantiByKey[String(v.sfida_id).trim() + "#" + Number(v.variante)] = v;
  });

  const risposteByPos = {};
  risposte.forEach(r => { risposteByPos[Number(r.posizione)] = r; });

  const sfideOutput = assegnazioni
    .sort((a, b) => Number(a.posizione) - Number(b.posizione))
    .map(a => {
      const pos = Number(a.posizione);
      const sid = String(a.sfida_id).trim();
      const fase = Number(a.fase);
      const cat = sfideById[sid] || {};
      const varObj = variantiByKey[sid + "#" + Number(a.variante)] || {};
      const rispObj = risposteByPos[pos];

      const aiutiStep = aiutiUsati
        .filter(x => Number(x.posizione) === pos)
        .sort((x, y) => Number(x.livello) - Number(y.livello))
        .map(x => {
          const liv = Number(x.livello);
          return {
            livello: liv,
            costo: Number(x.costo) || 0,
            testo: String(cat["testo_aiuto_" + liv] || "")
          };
        });

      return {
        posizione: pos,
        sfida_id: sid,
        fase: fase,
        aperta: fase <= cfg.round_aperto,
        titolo: String(cat.titolo || sid),
        tipo: String(cat.tipo || "carta_qr"),
        codice_variante: String(a.codice_variante || "").trim(),
        inviata: Boolean(rispObj),
        risposta_inviata: rispObj ? String(rispObj.risposta || "") : null,
        formato: String(varObj.formato || "").trim() || null,
        costi_aiuto: [
          Number(cat.costo_aiuto_1) || 15,
          Number(cat.costo_aiuto_2) || 25,
          Number(cat.costo_aiuto_3) || 40
        ],
        aiuti: aiutiStep
      };
    });

  const numInviate = risposte.length;
  const dossierOutput = dossierRows.map(d => {
    const cap = Number(d.capitolo);
    const sbloccato = cap <= numInviate;
    return {
      capitolo: cap,
      sbloccato: sbloccato,
      titolo: sbloccato ? String(d.titolo || "") : "CAPITOLO " + cap + " — [DATI CIFRATI]",
      testo: sbloccato ? String(d.testo || "") : null
    };
  });

  return {
    stato_gioco: cfg.stato_gioco,
    round_aperto: cfg.round_aperto,
    prossima_fase_ms: cfg.prossima_fase_ms,
    fine_gioco: cfg.fine_gioco,
    tempo_residuo_ms: cfg.tempo_residuo_ms,
    sfide: sfideOutput,
    bonus_inviati: risposteBonus.length,
    bonus_rimasti: Math.max(0, cfg.max_invii_bonus - risposteBonus.length),
    dossier: dossierOutput
  };
}

/* ==========================================================================
   2. ACTION: set_nome (Onboarding in stato 'attesa' + Lock dispositivo)
   ========================================================================== */

function handleSetNome(req) {
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(LOCK_TIMEOUT_MS)) return jsonErr("SERVER_OCCUPATO");

  try {
    const ss = getSpreadsheet();
    const cfg = getConfigMap(ss);
    if (cfg.stato_gioco !== "attesa") return jsonErr("GIOCO_NON_ATTIVO");

    const sq = validaSquadra(ss, req);
    if (!sq) return jsonErr("TOKEN_NON_VALIDO");
    if (sq.nome_confermato && !sq.dispositivo_autorizzato) {
      return jsonErr("NON_AUTORIZZATO");
    }

    const rawNome = String(req.nome || "").replace(/\s+/g, " ").trim();
    if (rawNome.length < 3 || rawNome.length > 20) return jsonErr("NOME_NON_VALIDO");
    if (!/^[a-zA-Z0-9À-ÿ _\-]+$/.test(rawNome)) return jsonErr("NOME_NON_VALIDO");

    const normCheck = normalizzaRisposta(rawNome);
    if (contieneParolaVietata(normCheck)) {
      return jsonErr("NOME_NON_VALIDO");
    }

    // Controllo unicità case-insensitive sotto lock
    const squadre = readSheetObjects(ss, "Squadre");
    const duplicato = squadre.some(s =>
      Number(s.team_id) !== sq.team_id &&
      normalizzaRisposta(s.nome_codice) === normCheck
    );
    if (duplicato) return jsonErr("NOME_GIA_PRESO");

    const deviceId = String(req.device_id || "").trim() || ("DEV-" + Utilities.getUuid().slice(0, 8));
    const pinDispositivo = sq.pin_dispositivo || String(Math.floor(1000 + Math.random() * 9000));

    const sheet = ss.getSheetByName("Squadre");
    // Colonne: team_id(1), token(2), nome_codice(3), nome_confermato(4), mentore(5), device_id(6), pin_dispositivo(7)
    sheet.getRange(sq.row, 3).setValue(rawNome);
    sheet.getRange(sq.row, 4).setValue(true);
    if (!sq.device_id) {
      sheet.getRange(sq.row, 6).setValue(deviceId);
    }
    sheet.getRange(sq.row, 7).setValue(pinDispositivo);

    logEvento(ss, sq.team_id, "SET_NOME", rawNome);
    invalidaCacheSquadre();
    invalidaCacheGlobale();

    return jsonOk({
      nome: rawNome,
      pin_dispositivo: pinDispositivo
    });
  } finally {
    lock.releaseLock();
  }
}

/* ==========================================================================
   3. ACTION: invia (Invio unico irreversibile, zero esito)
   ========================================================================== */

function handleInvia(req) {
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(LOCK_TIMEOUT_MS)) return jsonErr("SERVER_OCCUPATO");

  try {
    const ss = getSpreadsheet();
    let cfg = getConfigMap(ss);
    cfg = checkAutoScadenza(ss, cfg, true);
    if (cfg.stato_gioco !== "in_corso") return jsonErr("GIOCO_NON_ATTIVO");

    const sq = validaSquadra(ss, req);
    if (!sq) return jsonErr("TOKEN_NON_VALIDO");
    if (!sq.dispositivo_autorizzato) return jsonErr("NON_AUTORIZZATO");

    const posRaw = String(req.posizione || "").trim().toUpperCase();
    if (String(req.risposta || "").length > MAX_LUNGHEZZA_RISPOSTA) return jsonErr("FORMATO_NON_VALIDO");
    const rispNorm = normalizzaRisposta(req.risposta);
    if (!rispNorm) return jsonErr("FORMATO_NON_VALIDO");

    // --- CASO FLAG BONUS ---
    if (posRaw === "BONUS") {
      const sheetBonusRisp = ss.getSheetByName("Risposte_bonus");
      const mieiBonus = readSheetObjects(ss, "Risposte_bonus").filter(r => Number(r.team_id) === sq.team_id);
      if (mieiBonus.length >= cfg.max_invii_bonus) {
        return jsonErr("BONUS_ESAURITI");
      }

      const catalogoBonus = readStatic(ss, "Bonus");
      const match = catalogoBonus.find(b => normalizzaRisposta(b.flag) === rispNorm);
      // Evita di assegnare due volte lo stesso bonus_id alla stessa squadra
      const giaPreso = match && mieiBonus.some(r => String(r.bonus_id).trim() === String(match.bonus_id).trim());
      const bonusIdValido = (match && !giaPreso) ? String(match.bonus_id).trim() : "";

      sheetBonusRisp.appendRow([sq.team_id, rispNorm, oraIso(), bonusIdValido]);
      logEvento(ss, sq.team_id, "INVIA_BONUS", "Invio bonus #" + (mieiBonus.length + 1));
      invalidaCacheGlobale();

      return jsonOk({
        esito: "inviata",
        capitolo_sbloccato: null
      });
    }

    // --- CASO STEP ORDINARIO (1..10) ---
    const posizione = Number(posRaw);
    if (!Number.isInteger(posizione) || posizione < 1 || posizione > 10) {
      return jsonErr("FORMATO_NON_VALIDO");
    }

    const assegnazione = readStatic(ss, "Assegnazioni").find(
      a => Number(a.team_id) === sq.team_id && Number(a.posizione) === posizione
    );
    if (!assegnazione) return jsonErr("ERRORE_INTERNO");

    if (Number(assegnazione.fase) > cfg.round_aperto) {
      return jsonErr("FASE_NON_APERTA");
    }

    const risposteTeam = readSheetObjects(ss, "Risposte").filter(r => Number(r.team_id) === sq.team_id);
    if (risposteTeam.some(r => Number(r.posizione) === posizione)) {
      return jsonErr("GIA_INVIATA");
    }

    const sid = String(assegnazione.sfida_id).trim();
    const numVar = Number(assegnazione.variante);
    const varObj = readStatic(ss, "Varianti").find(
      v => String(v.sfida_id).trim() === sid && Number(v.variante) === numVar
    );
    if (!varObj) return jsonErr("ERRORE_INTERNO");

    const formatoRegex = String(varObj.formato || "").trim();
    if (formatoRegex) {
      const rx = new RegExp(formatoRegex);
      if (!rx.test(rispNorm)) {
        return jsonErr("FORMATO_NON_VALIDO");
      }
    }

    const attesa = normalizzaRisposta(varObj.risposta);
    const corretta = (rispNorm === attesa);

    // Salva nella scheda Risposte (mai sovrascritta; corretta NON viene mai restituita al client)
    ss.getSheetByName("Risposte").appendRow([
      sq.team_id,
      posizione,
      sid,
      rispNorm,
      oraIso(),
      corretta
    ]);

    const nuovoTotaleInviate = risposteTeam.length + 1;
    logEvento(ss, sq.team_id, "INVIA_STEP", "Pos " + posizione + " (" + sid + ")");
    invalidaCacheGlobale();

    return jsonOk({
      esito: "inviata",
      capitolo_sbloccato: nuovoTotaleInviate
    });
  } finally {
    lock.releaseLock();
  }
}

/* ==========================================================================
   4. ACTION: aiuto (Sblocco aiuto 1..3 per una sfida non ancora inviata)
   ========================================================================== */

function handleAiuto(req) {
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(LOCK_TIMEOUT_MS)) return jsonErr("SERVER_OCCUPATO");

  try {
    const ss = getSpreadsheet();
    let cfg = getConfigMap(ss);
    cfg = checkAutoScadenza(ss, cfg, true);
    if (cfg.stato_gioco !== "in_corso") return jsonErr("GIOCO_NON_ATTIVO");

    const sq = validaSquadra(ss, req);
    if (!sq) return jsonErr("TOKEN_NON_VALIDO");
    if (!sq.dispositivo_autorizzato) return jsonErr("NON_AUTORIZZATO");

    const posizione = Number(req.posizione);
    if (!Number.isInteger(posizione) || posizione < 1 || posizione > 10) return jsonErr("FORMATO_NON_VALIDO");
    const assegnazione = readStatic(ss, "Assegnazioni").find(
      a => Number(a.team_id) === sq.team_id && Number(a.posizione) === posizione
    );
    if (!assegnazione) return jsonErr("ERRORE_INTERNO");
    if (Number(assegnazione.fase) > cfg.round_aperto) return jsonErr("FASE_NON_APERTA");

    // Non permette di chiedere aiuti su uno step già inviato
    const giaInviata = readSheetObjects(ss, "Risposte").some(
      r => Number(r.team_id) === sq.team_id && Number(r.posizione) === posizione
    );
    if (giaInviata) return jsonErr("GIA_INVIATA");

    const sid = String(assegnazione.sfida_id).trim();
    const aiutiStep = readSheetObjects(ss, "Aiuti").filter(
      a => Number(a.team_id) === sq.team_id && Number(a.posizione) === posizione
    );
    const prossimoLivello = aiutiStep.length + 1;
    if (prossimoLivello > 3) return jsonErr("NESSUN_AIUTO_RIMASTO");

    const cat = readStatic(ss, "Sfide").find(s => String(s.sfida_id).trim() === sid);
    if (!cat) return jsonErr("ERRORE_INTERNO");

    const costo = Number(cat["costo_aiuto_" + prossimoLivello]) || 0;
    const testo = String(cat["testo_aiuto_" + prossimoLivello] || "");

    ss.getSheetByName("Aiuti").appendRow([
      oraIso(),
      sq.team_id,
      posizione,
      sid,
      prossimoLivello,
      costo
    ]);

    logEvento(ss, sq.team_id, "AIUTO", "Pos " + posizione + " Liv." + prossimoLivello);
    CacheService.getScriptCache().remove("STATO_T_" + sq.team_id);

    return jsonOk({
      livello: prossimoLivello,
      costo: costo,
      testo: testo,
      rimasti: 3 - prossimoLivello
    });
  } finally {
    lock.releaseLock();
  }
}

/* ==========================================================================
   5. REGIA: login (PIN -> Sessione), live, admin, finale
   ========================================================================== */

function handleLogin(req) {
  const cache = CacheService.getScriptCache();
  if (cache.get("LOGIN_BLOCKED")) {
    return jsonErr("BLOCCATO");
  }

  const pinInserito = String(req.pin || "").trim().slice(0, MAX_LUNGHEZZA_CAMPO);
  const pinCorretto = getAdminPin();

  if (!pinInserito || pinInserito !== pinCorretto) {
    const fails = (Number(cache.get("LOGIN_FAILS")) || 0) + 1;
    cache.put("LOGIN_FAILS", String(fails), 600);
    if (fails >= 5) {
      cache.put("LOGIN_BLOCKED", "1", 600);
      return jsonErr("BLOCCATO");
    }
    return jsonErr("PIN_ERRATO");
  }

  cache.remove("LOGIN_FAILS");
  const sessionToken = "SES-" + Utilities.getUuid();
  cache.put("ADMIN_SES_" + sessionToken, "1", SESSION_TTL_SEC);

  return jsonOk({
    sessione: sessionToken,
    scade: Date.now() + SESSION_TTL_SEC * 1000
  });
}

function verificaSessioneAdmin(req) {
  const ses = String(req.sessione || "").trim();
  if (!ses || ses.length > MAX_LUNGHEZZA_CAMPO) return false;
  return CacheService.getScriptCache().get("ADMIN_SES_" + ses) === "1";
}

function getEventoOmbraAttivo() {
  const raw = CacheService.getScriptCache().get("EVENTO_OMBRA_ATTIVO");
  if (!raw) return null;
  try {
    const ev = JSON.parse(raw);
    if (Date.now() <= ev.scade_ms) return ev;
  } catch (e) {}
  return null;
}

function handleLive(req) {
  if (!verificaSessioneAdmin(req)) return jsonErr("NON_AUTORIZZATO");
  return jsonOk(datiLive());
}

/**
 * Schermo proiettato (gm.html): stessi dati della regia ma SENZA PIN e senza i testi
 * OMBRA in coda (si vede solo il messaggio lanciato). Dopo RIVELA porta anche la classifica.
 * Non contiene token, risposte né correttezza prima della classifica.
 */
function handleSchermo(req) {
  const live = datiLive();
  const dati = Object.assign({}, live);
  delete dati.coda_ombra;
  if (live.rivela) {
    const cache = CacheService.getScriptCache();
    const salvata = cache.get("FINALE_SCHERMO");
    let fin = salvata ? JSON.parse(salvata) : null;
    if (!fin) {
      fin = calcolaFinale();
      if (fin) {
        const json = JSON.stringify(fin);
        if (json.length < 90000) cache.put("FINALE_SCHERMO", json, 30);
      }
    }
    if (fin) dati.finale = fin;
  }
  return jsonOk(dati);
}

function datiLive() {
  const cache = CacheService.getScriptCache();
  const cached = cache.get("LIVE_DATA");
  if (cached) {
    return JSON.parse(cached);
  }

  const ss = getSpreadsheet();
  let cfg = getConfigMap(ss);
  cfg = checkAutoScadenza(ss, cfg);

  const squadre = readSheetObjects(ss, "Squadre");
  const risposte = readSheetObjects(ss, "Risposte");
  const eventiOmbra = readSheetObjects(ss, "Eventi_OMBRA");

  const inviatePerTeam = {};
  const ultimoInvioPerTeam = {};
  risposte.forEach(r => {
    const tid = Number(r.team_id);
    inviatePerTeam[tid] = (inviatePerTeam[tid] || 0) + 1;
    const ora = String(r.ora_invio || "");
    if (!ultimoInvioPerTeam[tid] || ora > ultimoInvioPerTeam[tid]) {
      ultimoInvioPerTeam[tid] = ora;
    }
  });

  let pronteCount = 0;
  const listaSquadre = squadre
    .sort((a, b) => Number(a.team_id) - Number(b.team_id))
    .map(sq => {
      const tid = Number(sq.team_id);
      const pronta = (sq.nome_confermato === true || String(sq.nome_confermato).toUpperCase() === "TRUE");
      if (pronta) pronteCount++;
      return {
        team: tid,
        nome: String(sq.nome_codice || "").trim() || ("Squadra #" + tid),
        pronta: pronta,
        inviate: inviatePerTeam[tid] || 0,
        ultimo_invio: ultimoInvioPerTeam[tid] || null
      };
    });

  // Ordinamento per step inviati decrescente, poi team_id crescente (nessuna info sulla correttezza)
  listaSquadre.sort((a, b) => (b.inviate - a.inviate) || (a.team - b.team));

  const payload = {
    stato_gioco: cfg.stato_gioco,
    round_aperto: cfg.round_aperto,
    round_manuale: cfg.round_manuale,
    fasi_auto: cfg.fasi_auto,
    prossima_fase_ms: cfg.prossima_fase_ms,
    durata_ms: cfg.durata_ms,
    fine_gioco: cfg.fine_gioco,
    tempo_residuo_ms: cfg.tempo_residuo_ms,
    totale_step: 10,
    rivela: cfg.rivela_classifica,
    squadre_pronte: pronteCount,
    squadre_totali: squadre.length,
    squadre: listaSquadre,
    evento_ombra: getEventoOmbraAttivo(),
    coda_ombra: eventiOmbra.map(e => ({
      id: String(e.id || ""),
      tipo: String(e.tipo || "provocazione"),
      fase: String(e.fase || ""),
      testo: String(e.testo || ""),
      durata_s: Number(e.durata_s) || 20,
      stato: String(e.stato || "in coda")
    }))
  };

  cache.put("LIVE_DATA", JSON.stringify(payload), CACHE_TTL_LIVE);
  return payload;
}

function handleAdmin(req) {
  if (!verificaSessioneAdmin(req)) return jsonErr("NON_AUTORIZZATO");

  const lock = LockService.getScriptLock();
  if (!lock.tryLock(LOCK_TIMEOUT_MS)) return jsonErr("SERVER_OCCUPATO");

  try {
    const ss = getSpreadsheet();
    // Se il tempo è scaduto ma nessuno l'ha ancora notato, chiude prima la gara:
    // così una "pausa" a tempo scaduto non regala altri 90 minuti.
    const cfg = checkAutoScadenza(ss, getConfigMap(ss), true);
    const comando = String(req.comando || "").trim().toLowerCase();
    const parametro = req.parametro;

    switch (comando) {
      case "start": {
        if (cfg.stato_gioco !== "attesa") return jsonErr("GIOCO_NON_ATTIVO"); // evita ripartenze accidentali a metà gara
        // Prima si controlla il round, POI si scrive: un round sbagliato non lascia la gara avviata a metà
        let roundIniziale = null;
        if (parametro !== undefined && parametro !== null && parametro !== "") {
          const r0 = Number(parametro);
          if (!Number.isInteger(r0) || r0 < 1 || r0 > 5) return jsonErr("FORMATO_NON_VALIDO");
          roundIniziale = r0;
        } else if (cfg.round_aperto === 0) {
          // Fasi automatiche: si parte dalla fase 1 e le altre si aprono a tempo.
          roundIniziale = cfg.fasi_auto ? 1 : 5;
        }
        const durata = cfg.durata_ms || 5400000; // 90 minuti
        const fine = Date.now() + durata;
        if (roundIniziale !== null) setConfigValue(ss, "round_aperto", roundIniziale);
        setConfigValue(ss, "fine_gioco", fine);
        setConfigValue(ss, "tempo_residuo_ms", 0);
        setConfigValue(ss, "stato_gioco", "in_corso");
        logEvento(ss, 0, "ADMIN_START", "Avvio gara 90 min, fine=" + fine);
        break;
      }

      case "pause": {
        if (cfg.stato_gioco !== "in_corso") return jsonErr("GIOCO_NON_ATTIVO");
        const residuo = Math.max(0, cfg.fine_gioco - Date.now());
        setConfigValue(ss, "stato_gioco", "pausa");
        setConfigValue(ss, "tempo_residuo_ms", residuo);
        logEvento(ss, 0, "ADMIN_PAUSE", "Pausa con residuo_ms=" + residuo);
        break;
      }

      case "resume": {
        if (cfg.stato_gioco !== "pausa") return jsonErr("GIOCO_NON_ATTIVO");
        const residuo = cfg.tempo_residuo_ms;
        if (!(residuo > 0)) {
          // Pausa senza tempo residuo: la gara è finita, non riparte da 90 minuti
          setConfigValue(ss, "stato_gioco", "finita");
          logEvento(ss, 0, "ADMIN_RESUME", "Nessun tempo residuo: partita chiusa");
          break;
        }
        const nuovaFine = Date.now() + residuo;
        setConfigValue(ss, "stato_gioco", "in_corso");
        setConfigValue(ss, "fine_gioco", nuovaFine);
        setConfigValue(ss, "tempo_residuo_ms", 0);
        logEvento(ss, 0, "ADMIN_RESUME", "Ripresa gara, nuova fine=" + nuovaFine);
        break;
      }

      case "stop": {
        if (cfg.stato_gioco !== "in_corso" && cfg.stato_gioco !== "pausa") return jsonErr("GIOCO_NON_ATTIVO");
        setConfigValue(ss, "stato_gioco", "finita");
        setConfigValue(ss, "tempo_residuo_ms", 0);
        logEvento(ss, 0, "ADMIN_STOP", "Chiusura manuale partita");
        break;
      }

      case "round": {
        const nuovoRound = Number(parametro);
        if (!Number.isInteger(nuovoRound) || nuovoRound < 0 || nuovoRound > 5) return jsonErr("FORMATO_NON_VALIDO");
        setConfigValue(ss, "round_aperto", nuovoRound);
        logEvento(ss, 0, "ADMIN_ROUND", "round_aperto=" + nuovoRound);
        break;
      }

      case "ombra": {
        // parametro può essere { id } dalla scheda Eventi_OMBRA oppure { testo, tipo, durata_s } custom
        const p = (typeof parametro === "object" && parametro !== null) ? parametro : { id: String(parametro || "") };
        let testo = String(p.testo || "").trim();
        let tipo = String(p.tipo || "provocazione").trim();
        let durataS = Number(p.durata_s) || 20;

        if (p.id) {
          const sheetEv = ss.getSheetByName("Eventi_OMBRA");
          const eventi = readSheetObjects(ss, "Eventi_OMBRA");
          const trovato = eventi.find(e => String(e.id).trim() === String(p.id).trim());
          if (trovato) {
            testo = String(trovato.testo || "").trim();
            tipo = String(trovato.tipo || "provocazione").trim();
            durataS = Number(trovato.durata_s) || 20;
            // Colonna stato = 6 (id, tipo, fase, testo, durata_s, stato)
            sheetEv.getRange(trovato._row, 6).setValue("mostrato");
          }
        }

        if (!testo) return jsonErr("FORMATO_NON_VALIDO");

        const eventoAttivo = {
          id: p.id || ("CUSTOM-" + Date.now()),
          tipo: tipo,
          testo: testo,
          durata_s: durataS,
          scade_ms: Date.now() + durataS * 1000
        };
        CacheService.getScriptCache().put("EVENTO_OMBRA_ATTIVO", JSON.stringify(eventoAttivo), durataS + 5);
        logEvento(ss, 0, "ADMIN_OMBRA", "[" + tipo + "] " + testo);
        break;
      }

      case "rivela": {
        // Mai a partita in corso o in pausa: i punteggi si svelano solo a gara chiusa
        if (cfg.stato_gioco !== "finita") return jsonErr("GIOCO_NON_ATTIVO");
        setConfigValue(ss, "rivela_classifica", true);
        logEvento(ss, 0, "ADMIN_RIVELA", "Classifica finale sbloccata");
        break;
      }

      case "reset": {
        // Azzera registri Risposte, Risposte_bonus, Aiuti e nomi/device in Squadre
        ["Risposte", "Risposte_bonus", "Aiuti"].forEach(nome => {
          const sh = ss.getSheetByName(nome);
          if (sh && sh.getLastRow() > 1) {
            sh.deleteRows(2, sh.getLastRow() - 1);
          }
        });
        const shSq = ss.getSheetByName("Squadre");
        if (shSq && shSq.getLastRow() > 1) {
          const nRows = shSq.getLastRow() - 1;
          shSq.getRange(2, 3, nRows, 1).clearContent(); // nome_codice
          shSq.getRange(2, 4, nRows, 1).setValue(false); // nome_confermato
          shSq.getRange(2, 6, nRows, 2).clearContent(); // device_id, pin_dispositivo
        }
        const shEv = ss.getSheetByName("Eventi_OMBRA");
        if (shEv && shEv.getLastRow() > 1) {
          shEv.getRange(2, 6, shEv.getLastRow() - 1, 1).setValue("in coda"); // colonna stato
        }
        setConfigValue(ss, "stato_gioco", "attesa");
        setConfigValue(ss, "round_aperto", 0);
        setConfigValue(ss, "fine_gioco", 0);
        setConfigValue(ss, "tempo_residuo_ms", 0);
        setConfigValue(ss, "rivela_classifica", false);
        CacheService.getScriptCache().remove("EVENTO_OMBRA_ATTIVO");
        if (shSq && shSq.getLastRow() > 1) {
          const ids = shSq.getRange(2, 1, shSq.getLastRow() - 1, 1).getValues().map(r => "PIN_DISP_ERR_" + Number(r[0]));
          CacheService.getScriptCache().removeAll(ids);
        }
        invalidaCacheStatica();
        invalidaCacheSquadre();
        logEvento(ss, 0, "ADMIN_RESET", "Reset completo partita");
        break;
      }

      default:
        return jsonErr("ERRORE_INTERNO");
    }

    invalidaCacheGlobale();
    return jsonOk({ comando: comando, eseguito: true });
  } finally {
    lock.releaseLock();
  }
}

/* ==========================================================================
   6. ACTION: finale (Classifica & Debrief — SOLO dopo rivela_classifica = TRUE)
   ========================================================================== */

function handleFinale(req) {
  if (!verificaSessioneAdmin(req)) return jsonErr("NON_AUTORIZZATO");
  const fin = calcolaFinale();
  if (!fin) return jsonErr("CLASSIFICA_NASCOSTA");
  return jsonOk(fin);
}

/** Classifica e riepilogo: null finché la regia non ha premuto RIVELA. */
function calcolaFinale() {
  const ss = getSpreadsheet();
  const cfg = getConfigMap(ss);
  if (!cfg.rivela_classifica) return null;

  const squadre = readSheetObjects(ss, "Squadre");
  const sfide = readStatic(ss, "Sfide");
  const assegnazioni = readStatic(ss, "Assegnazioni");
  const risposte = readSheetObjects(ss, "Risposte");
  const risposteBonus = readSheetObjects(ss, "Risposte_bonus");
  const catalogBonus = readStatic(ss, "Bonus");
  const aiuti = readSheetObjects(ss, "Aiuti");

  const sfideById = {};
  sfide.forEach(s => { sfideById[String(s.sfida_id).trim()] = s; });

  const bonusPuntiById = {};
  catalogBonus.forEach(b => { bonusPuntiById[String(b.bonus_id).trim()] = Number(b.punti) || 0; });

  // Calcola podi velocità per singola sfida (prime 3 risposte giuste in ordine cronologico)
  const giustePerSfida = {};
  risposte
    .filter(r => r.corretta === true || String(r.corretta).toUpperCase() === "TRUE")
    .sort((a, b) => String(a.ora_invio).localeCompare(String(b.ora_invio)))
    .forEach(r => {
      const sid = String(r.sfida_id).trim();
      if (!giustePerSfida[sid]) giustePerSfida[sid] = [];
      giustePerSfida[sid].push(Number(r.team_id));
    });

  const classifica = squadre.map(sq => {
    const tid = Number(sq.team_id);
    const mieRisp = risposte.filter(r => Number(r.team_id) === tid);
    const mieGiuste = mieRisp.filter(r => r.corretta === true || String(r.corretta).toUpperCase() === "TRUE");
    const mieiAiuti = aiuti.filter(a => Number(a.team_id) === tid);
    const mieiBonus = risposteBonus.filter(b => Number(b.team_id) === tid && String(b.bonus_id || "").trim() !== "");

    let punti = 0;
    let ultimaGiustaIso = "";

    mieGiuste.forEach(r => {
      const sid = String(r.sfida_id).trim();
      const cat = sfideById[sid] || {};
      punti += Number(cat.punti_base) || 0;

      const ordine = (giustePerSfida[sid] || []).indexOf(tid);
      if (ordine === 0) punti += Number(cat.bonus_1) || 0;
      else if (ordine === 1) punti += Number(cat.bonus_2) || 0;
      else if (ordine === 2) punti += Number(cat.bonus_3) || 0;

      const ora = String(r.ora_invio || "");
      if (ora > ultimaGiustaIso) ultimaGiustaIso = ora;
    });

    mieiBonus.forEach(b => {
      punti += bonusPuntiById[String(b.bonus_id).trim()] || 0;
    });

    mieiAiuti.forEach(a => {
      punti -= Number(a.costo) || 0;
    });

    punti = Math.max(0, punti);

    return {
      team_id: tid,
      nome: String(sq.nome_codice || "").trim() || ("Squadra #" + tid),
      giuste: mieGiuste.length,
      inviate: mieRisp.length,
      bonus: mieiBonus.length,
      punti: punti,
      ultima_giusta: ultimaGiustaIso
    };
  });

  // Ordinamento: punti decrescenti, poi chi ha inviato prima l'ultima risposta corretta
  classifica.sort((a, b) => {
    if (b.punti !== a.punti) return b.punti - a.punti;
    if (a.ultima_giusta && b.ultima_giusta) return a.ultima_giusta.localeCompare(b.ultima_giusta);
    if (a.ultima_giusta) return -1;
    if (b.ultima_giusta) return 1;
    return a.team_id - b.team_id;
  });

  classifica.forEach((row, idx) => { row.posizione = idx + 1; });

  // Statistiche per sfida per il debrief finale
  const riepilogoSfide = sfide
    .slice()
    .sort((a, b) => String(a.sfida_id).localeCompare(String(b.sfida_id)))
    .map(s => {
      const sid = String(s.sfida_id).trim();
      const assegnate = assegnazioni.filter(a => String(a.sfida_id).trim() === sid).length;
      const giuste = (giustePerSfida[sid] || []).length;
      return {
        sfida_id: sid,
        fase: Number(s.fase),
        titolo: String(s.titolo || ""),
        assegnate: assegnate,
        giuste: giuste
      };
    });

  return {
    classifica: classifica,
    riepilogo_sfide: riepilogoSfide
  };
}