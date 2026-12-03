// Esegui da terminale con: node tools/test-carico.js
const API_URL = "https://script.google.com/macros/s/AKfycbw1bAjVXi-2t1QbIhwDXx1r7Wzk-auF1ojZQzsGA4o8NqoMjq3vMVRUQ8TaFYVz8gMqAQ/exec";

// Inserisci qui le squadre di prova (team_id e token presenti nella scheda Squadre)
const SQUADRE_TEST = [
  { team: 1, token: "test123" }
  // Aggiungi qui le altre fino a 40 per il test completo
];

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
  console.log(`Avvio test di carico con ${SQUADRE_TEST.length} squadre...`);
  const t0 = Date.now();

  // Lancia tutte le richieste in parallelo
  const risultati = await Promise.all(SQUADRE_TEST.map(inviaPerSquadra));

  console.table(risultati);
  console.log(`Tempo totale: ${((Date.now() - t0) / 1000).toFixed(2)}s`);
}

runStressTest();