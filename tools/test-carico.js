// OBSOLETO (9/12/2026): NON USARE. Usa le regole vecchie e punta al server dell'EVENTO.
// Il test di carico aggiornato è tools/test_carico.py (vedi PIANO-TEST.md, blocco D).
// Esegui da terminale con: node tools/test-carico.js
const API_URL = "https://script.google.com/macros/s/AKfycbw1bAjVXi-2t1QbIhwDXx1r7Wzk-auF1ojZQzsGA4o8NqoMjq3vMVRUQ8TaFYVz8gMqAQ/exec";

const SQUADRE_TEST = Array.from({ length: 40 }, (_, idx) => {
  const i = idx + 1;
  return {
    team: i,
    token: i === 1 ? "test123" : "tok" + String(i).padStart(2, "0") + "xyz"
  };
});

const SFIDA_ID = "S1";
const FLAG_CORRETTA = "ombra 42";

async function inviaPerSquadra(sq) {
  const start = Date.now();
  try {
    const res = await fetch(API_URL, {
      method: "POST",
      headers: { "Content-Type": "text/plain;charset=utf-8" },
      body: JSON.stringify({
        action: "invia",
        team: sq.team,
        token: sq.token,
        sfida: SFIDA_ID,
        flag: FLAG_CORRETTA
      })
    });
    const json = await res.json();
    const ms = Date.now() - start;
    return { team: sq.team, ok: json.ok, esito: json.data?.esito || json.error, ms };
  } catch (err) {
    return { team: sq.team, ok: false, esito: "ERRORE_RETE: " + err.message, ms: Date.now() - start };
  }
}

async function runStressTest() {
  console.log(`Avvio test di carico con ${SQUADRE_TEST.length} squadre simultanee...`);
  const t0 = Date.now();

  const risultati = await Promise.all(SQUADRE_TEST.map(inviaPerSquadra));

  console.table(risultati);
  const successi = risultati.filter(r => r.esito === "giusta").length;
  console.log(`Completati: ${successi}/40 | Tempo totale: ${((Date.now() - t0) / 1000).toFixed(2)}s`);
}

runStressTest();