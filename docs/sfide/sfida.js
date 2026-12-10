/* ==========================================================================
   HACK/IN/SCHOOL — Motore comune delle pagine sfida.
   La pagina docs/sfide/<ID>/index.html imposta window.SFIDA_ID e carica questo file.
   Il QR porta a  .../sfide/<ID>/?v=<CODICE>  e la pagina legge  v/<CODICE>.json
   (dati pubblici della variante: MAI la risposta).
   Tutto il testo dei dati viene inserito con textContent (niente HTML dai dati).
   ========================================================================== */
(function () {
  "use strict";

  const FASI = { 1: "Ricognizione", 2: "Inganno", 3: "Accesso", 4: "Messaggi segreti", 5: "Tracce nascoste" };

  // el("div", {class: "x"}, "testo", altroNodo)
  function el(tag, attrs, ...figli) {
    const n = document.createElement(tag);
    Object.entries(attrs || {}).forEach(([k, v]) => {
      if (v === null || v === undefined || v === false) return;
      if (k === "class") n.className = v;
      else if (k.startsWith("on")) n.addEventListener(k.slice(2), v);
      else n.setAttribute(k, v === true ? "" : v);
    });
    figli.flat(Infinity).forEach(f => {
      if (f === null || f === undefined || f === false) return;
      n.appendChild(typeof f === "string" || typeof f === "number" ? document.createTextNode(String(f)) : f);
    });
    return n;
  }

  function blocco(titolo, ...figli) {
    return el("section", { class: "blocco" }, titolo ? el("h2", {}, titolo) : null, ...figli);
  }

  function tabella(colonne, righe) {
    return el("div", { class: "tab-wrap" },
      el("table", { class: "dati" },
        el("thead", {}, el("tr", {}, colonne.map(c => el("th", { scope: "col" }, c[1])))),
        el("tbody", {}, righe.map(r => el("tr", {}, colonne.map(c => el("td", {}, String(r[c[0]] ?? ""))))))));
  }

  function decodificaBase64(b64) {
    const bin = atob(b64.replace(/\s+/g, ""));
    const bytes = Uint8Array.from(bin, c => c.charCodeAt(0));
    return new TextDecoder("utf-8").decode(bytes);
  }

  /* ---------------------------------------------------------------------
     Un disegnatore per ogni sfida: riceve i dati della variante e restituisce i nodi.
     --------------------------------------------------------------------- */
  const DISEGNA = {

    // S01 — Profilo social
    S01(d) {
      const p = d.profilo;
      const iniziali = p.nome_completo.split(" ").map(x => x[0]).join("").slice(0, 2);
      return blocco("Profilo intercettato",
        el("div", { class: "profilo-testa" },
          el("div", { class: "avatar", "aria-hidden": "true" }, iniziali),
          el("div", {},
            el("div", { style: "font-weight:800;font-size:17px" }, p.nome_completo),
            el("div", { class: "etichetta" }, p.handle),
            el("div", { class: "etichetta" }, p.bio))),
        p.posts.map(post => el("article", { class: "post" },
          el("div", { class: "meta" }, el("span", {}, post.data), el("span", {}, "♥ " + post.likes)),
          el("p", {}, post.testo))));
    },

    // S03 — Sito + codice sorgente
    S03(d) {
      const sorgente = blocco("Codice sorgente della pagina",
        el("div", { class: "mono-box codice" }, d.sorgente.map(r => el("div", {}, r))));
      sorgente.hidden = true;
      const btn = el("button", { class: "btn", type: "button", "aria-pressed": "false", onclick() {
        sorgente.hidden = !sorgente.hidden;
        btn.setAttribute("aria-pressed", String(!sorgente.hidden));
        btn.textContent = sorgente.hidden ? "</> Mostra il sorgente" : "Nascondi il sorgente";
      } }, "</> Mostra il sorgente");
      return [
        blocco("Il sito come lo vede un cliente",
          el("div", { class: "sito-finto" },
            el("h3", {}, "Benvenuti in " + d.azienda),
            el("nav", {}, "Home | Servizi | Contatti"),
            el("p", {}, "Accedi con le tue credenziali per vedere gli ordini."),
            el("input", { type: "text", placeholder: "utente", disabled: true, "aria-label": "utente" }),
            el("input", { type: "password", placeholder: "password", disabled: true, "aria-label": "password" }))),
        el("div", { class: "btn-riga" }, btn),
        sorgente,
      ];
    },

    // S05 — Spostamenti sulla mappa del foglio
    S05(d) {
      return blocco("Messaggi intercettati",
        el("p", { style: "font-size:16px;margin-bottom:8px" }, "Partenza: ", el("b", {}, d.partenza)),
        el("ol", { class: "ordinata" }, d.spostamenti.map(s => el("li", {}, s))));
    },

    // S06 — Email con link: toccando un link si vede l'indirizzo reale
    S06(d) {
      return blocco("Email ricevuta",
        el("div", { class: "etichetta" }, "Da: " + d.mittente),
        el("div", { style: "font-weight:800;margin:4px 0 10px" }, "Oggetto: " + d.oggetto),
        el("p", { style: "font-size:15px" }, "Gentile cliente, abbiamo rilevato attività insolite. Usa i collegamenti qui sotto:"),
        d.link.map(l => {
          const ant = el("span", { class: "anteprima", hidden: true }, "Indirizzo reale: " + l.indirizzo_reale);
          const b = el("button", { class: "link-finto", type: "button", "aria-expanded": "false", onclick() {
            ant.hidden = !ant.hidden; b.setAttribute("aria-expanded", String(!ant.hidden));
          } }, el("span", { class: "link-id" }, "[" + l.id + "]"), l.testo, ant);
          return b;
        }),
        el("p", { class: "etichetta", style: "margin-top:8px" }, "Tocca un collegamento per vedere l'anteprima (non si apre nessun sito)."));
    },

    // S07 — SMS
    S07(d) {
      return blocco("SMS ricevuto",
        el("div", { class: "bolla sx" }, el("span", { class: "chi" }, d.sms.mittente + " · " + d.sms.ora), d.sms.testo));
    },

    // S08 — Chat con il finto tecnico
    S08(d) {
      return blocco("Chat intercettata",
        d.chat.map(m => el("div", { class: "bolla " + (m.chi === "Tecnico IT" ? "sx" : "dx") },
          el("span", { class: "chi" }, m.chi), m.testo)));
    },

    // S11 — Appunti sul bersaglio
    S11(d) {
      return blocco("Appunti raccolti da OMBRA", el("ul", { class: "lista" }, d.appunti_bersaglio.map(a => el("li", {}, a))));
    },

    // S13 — Tentativi sul PIN
    S13(d) {
      return blocco("Tentativi falliti",
        el("p", { class: "etichetta", style: "margin-bottom:6px" }, "● = cifra giusta al posto giusto · ○ = cifra giusta al posto sbagliato"),
        el("ul", { class: "lista" }, d.tentativi.map((t, i) => el("li", {},
          el("span", { class: "etichetta" }, "Tentativo " + (i + 1) + "  "),
          el("span", { class: "pin" }, t.pin_provato), "  ",
          el("span", { class: "pallini", "aria-hidden": "true" }, "●".repeat(t.giuste_al_posto) + "○".repeat(t.giuste_fuori_posto) || "—"),
          el("div", { class: "etichetta" }, t.giuste_al_posto + " al posto giusto, " + t.giuste_fuori_posto + " al posto sbagliato")))));
    },

    // S14 — Registro dei tornelli
    S14(d) {
      return blocco("Registro dei tornelli",
        tabella([["ora", "Ora"], ["badge", "Badge"], ["reparto", "Reparto"], ["porta", "Porta"]], d.registro));
    },

    // S16 — Cesare
    S16(d) {
      return [
        blocco("Parola cifrata", el("div", { class: "grande" }, d.messaggio_cifrato)),
        blocco("Indizio sullo spostamento", el("p", { style: "font-size:16px" }, d.indizio_spostamento)),
      ];
    },

    // S19 — Base64 con terminale di decodifica
    S19(d) {
      const out = el("div", { class: "mono-box", hidden: true, "aria-live": "polite" });
      return [
        blocco("Pacchetto intercettato (Base64)", el("div", { class: "mono-box" }, d.payload_base64)),
        el("div", { class: "btn-riga" }, el("button", { class: "btn", type: "button", onclick() {
          out.textContent = "$ decodifica --base64\n\n" + decodificaBase64(d.payload_base64);
          out.hidden = false;
        } }, "▶ DECODIFICA")),
        blocco("Terminale", out),
      ];
    },

    // S20 — T9 multi-tap
    S20(d) {
      return blocco("Tasti premuti", el("div", { class: "grande", style: "letter-spacing:.08em;word-spacing:.6em;line-height:1.7" }, d.tasti_premuti));
    },

    // S22 — Esplora file con file nascosti e cestino
    S22(d) {
      let nascosti = false;
      let cartella = "/documenti";
      const lista = el("div", {});
      const anteprima = el("div", { class: "mono-box", "aria-live": "polite" }, "Tocca un file per vedere l'anteprima.");
      const btnNasc = el("button", { class: "btn", type: "button", "aria-pressed": "false", onclick() {
        nascosti = !nascosti; btnNasc.setAttribute("aria-pressed", String(nascosti)); disegna();
      } }, "Mostra file nascosti");
      const tab = {};
      ["/documenti", "/cestino"].forEach(c => {
        tab[c] = el("button", { class: "btn", type: "button", onclick() { cartella = c; disegna(); } }, c === "/cestino" ? "🗑 Cestino" : "📁 Documenti");
      });
      function disegna() {
        Object.entries(tab).forEach(([c, b]) => b.classList.toggle("attivo", c === cartella));
        lista.replaceChildren(...d.file
          .filter(f => f.cartella === cartella && (nascosti || !f.nascosto))
          .map(f => el("button", { class: "file-riga" + (f.nascosto ? " file-nascosto" : ""), type: "button", onclick() {
            anteprima.textContent = f.cartella + "/" + f.nome + "  (modificato alle " + f.modificato + ")\n\n" + f.anteprima;
          } }, el("span", {}, f.nome), el("span", { class: "ora" }, f.modificato))));
      }
      disegna();
      return [
        el("div", { class: "btn-riga" }, tab["/documenti"], tab["/cestino"], btnNasc),
        blocco("File", lista),
        blocco("Anteprima", anteprima),
      ];
    },

    // S23 — Coordinate da annerire
    S23(d) {
      return blocco("Caselle da annerire (" + d.caselle_da_annerire.length + ")",
        el("div", {}, d.caselle_da_annerire.map(c => el("span", { class: "chip" }, c))));
    },

    // S24 — Cronologia del browser (più recente in alto)
    S24(d) {
      return blocco("Cronologia (più recente in alto)",
        el("ul", { class: "lista" }, d.cronologia.map(v => el("li", {},
          el("div", { class: "etichetta" }, "#" + v.numero + " · " + v.ora),
          el("div", { style: "font-weight:700" }, v.titolo),
          el("div", { class: "etichetta", style: "word-break:break-all" }, v.indirizzo)))));
    },
  };

  /* --------------------------------------------------------------------- */

  function pagina(contenuto, dati) {
    const root = document.getElementById("sfida");
    const fase = dati ? dati.fase : null;
    root.replaceChildren(...[
      el("header", { class: "sfida-top" },
        el("img", { src: "../../assets/logo-orizzontale.svg", alt: "HACK/IN/SCHOOL" }),
        el("div", { class: "sfida-fase" }, fase ? "Fase " + String(fase).padStart(2, "0") + " · " + FASI[fase] : "")),
      dati ? el("div", { class: "sfida-id" }, "[" + dati.sfida_id + "] · variante " + dati.codice_variante) : null,
      dati ? el("h1", { class: "sfida-titolo" }, dati.titolo) : null,
      contenuto,
      el("footer", { class: "sfida-piede" },
        "La risposta si invia dal terminale della squadra, una volta sola. Materiale di gioco: tutti i dati sono inventati."),
    ].flat(Infinity).filter(Boolean));
  }

  function errore(msg) {
    pagina(el("section", { class: "blocco errore" }, el("h2", {}, "Pagina non disponibile"), el("p", {}, msg)), null);
  }

  async function avvia() {
    const id = window.SFIDA_ID;
    const codice = (new URLSearchParams(location.search).get("v") || "").trim().toUpperCase();
    if (!/^[A-Z0-9]{3,12}$/.test(codice)) {
      errore("Manca il codice della variante. Inquadra di nuovo il QR stampato sul foglio della sfida.");
      return;
    }
    let dati;
    try {
      const r = await fetch("v/" + encodeURIComponent(codice) + ".json", { cache: "no-store" });
      if (!r.ok) throw new Error("HTTP " + r.status);
      dati = await r.json();
    } catch (e) {
      errore("Variante \"" + codice + "\" non trovata. Controlla la connessione e inquadra di nuovo il QR; se non va, chiama la regia.");
      return;
    }
    if (dati.sfida_id !== id || !DISEGNA[id]) {
      errore("Questo QR non corrisponde a questa sfida. Chiama la regia.");
      return;
    }
    document.title = "[" + id + "] " + dati.titolo + " · HACK/IN/SCHOOL";
    pagina([
      el("div", { class: "sfida-missione" }, el("b", {}, "MISSIONE · "), dati.consegna),
      DISEGNA[id](dati),
    ], dati);
  }

  avvia();
})();
