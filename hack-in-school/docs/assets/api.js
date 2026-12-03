async function callApi(payload) {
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

  return await response.json();
}