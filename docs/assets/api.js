async function callApi(payload, retries = 3) {
  for (let tentativo = 0; tentativo <= retries; tentativo++) {
    try {
      const response = await fetch(window.CONFIG.API_URL, {
        method: "POST",
        headers: {
          "Content-Type": "text/plain;charset=utf-8"
        },
        body: JSON.stringify(payload)
      });

      if (!response.ok) {
        throw new Error("Errore HTTP: " + response.status);
      }

      const json = await response.json();
      if (!json.ok && json.error === "SERVER_OCCUPATO" && tentativo < retries) {
        await new Promise(r => setTimeout(r, 800 + Math.random() * 800));
        continue;
      }
      return json;
    } catch (err) {
      if (tentativo === retries) throw err;
      await new Promise(r => setTimeout(r, 800 + Math.random() * 800));
    }
  }
}