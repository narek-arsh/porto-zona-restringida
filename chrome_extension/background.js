// Hace de intermediario hacia http://127.0.0.1:8765, para que el fetch
// no dependa de la CSP de la página de online.cm-porto.pt.

const BRIDGE = "http://127.0.0.1:8765";

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  if (msg.type === "getJob") {
    fetch(`${BRIDGE}/job`, { method: "POST" })
      .then(r => (r.ok ? r.json() : null))
      .then(job => sendResponse({ ok: true, job }))
      .catch(err => sendResponse({ ok: false, error: String(err) }));
    return true; // respuesta async
  }

  if (msg.type === "getFile") {
    fetch(`${BRIDGE}/file/${encodeURIComponent(msg.key)}`, { method: "POST" })
      .then(r => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.arrayBuffer();
      })
      .then(buf => {
        // ArrayBuffer -> base64, para poder mandarlo por sendMessage
        const bytes = new Uint8Array(buf);
        let binary = "";
        const CHUNK = 0x8000;
        for (let i = 0; i < bytes.length; i += CHUNK) {
          binary += String.fromCharCode.apply(null, bytes.subarray(i, i + CHUNK));
        }
        sendResponse({ ok: true, base64: btoa(binary) });
      })
      .catch(err => sendResponse({ ok: false, error: String(err) }));
    return true;
  }

  if (msg.type === "jobDone") {
    fetch(`${BRIDGE}/job/done`, { method: "POST" }).catch(() => {});
    sendResponse({ ok: true });
    return true;
  }
});
