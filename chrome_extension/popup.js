const statusEl = document.getElementById("status");
const modoTestEl = document.getElementById("modoTest");
const veredictoEl = document.getElementById("veredicto");
const informeEl = document.getElementById("informe");
const copiarEl = document.getElementById("copiar");

const TITULOS = {
  ok: "✔ Todo correcto: puedes proceder con el envío",
  fallo: "✖ Ha fallado algo: mira el informe",
  "en curso": "… En curso",
  detenido: "Detenido",
};
const MARCAS = { ok: "✔", fallo: "✖", info: "·" };

function refreshJobStatus() {
  chrome.runtime.sendMessage({ type: "getJob" }, (res) => {
    if (res && res.ok && res.job && res.job.id) {
      statusEl.textContent = `Trabajo listo: ${res.job.id}`;
    } else {
      statusEl.textContent = "Sin trabajo preparado. Abre porto_app.py y pulsa 'Preparar para extensão'.";
    }
  });
}

function pinta({ veredicto, informe = [] }) {
  veredictoEl.className = veredicto === "en curso" ? "curso" : veredicto || "";
  veredictoEl.textContent = TITULOS[veredicto] || "";
  informeEl.textContent = "";
  for (const l of informe) {
    const li = document.createElement("li");
    li.className = l.estado;
    li.textContent = `${l.hora} ${MARCAS[l.estado] || "·"} ${l.texto}`;
    informeEl.appendChild(li);
  }
  copiarEl.hidden = informe.length === 0;
}

function actualiza() {
  chrome.storage.local.get(["veredicto", "informe"], pinta);
}

chrome.storage.local.get(["modoTest"], (st) => {
  // por defecto, modo test activado (no confirma el trámite)
  modoTestEl.checked = st.modoTest !== false;
});

modoTestEl.onchange = () => {
  chrome.storage.local.set({ modoTest: modoTestEl.checked });
};

document.getElementById("start").onclick = () => {
  chrome.storage.local.set(
    {
      automating: true,
      intentos: 0,
      modoTest: modoTestEl.checked,
      informe: [],
      veredicto: "en curso",
      anexados: [],
      pendientes: [],
    },
    () => {
      statusEl.textContent = "Iniciado. Ve a la pestaña del trámite.";
    }
  );
};

document.getElementById("stop").onclick = () => {
  chrome.storage.local.set({ automating: false, veredicto: "detenido" }, () => {
    statusEl.textContent = "Detenido.";
  });
};

copiarEl.onclick = () => {
  chrome.storage.local.get(["veredicto", "informe"], ({ veredicto, informe = [] }) => {
    const texto = [TITULOS[veredicto] || "", ...informe.map((l) => `${l.hora} ${MARCAS[l.estado] || "·"} ${l.texto}`)];
    navigator.clipboard.writeText(texto.join("\n"));
    copiarEl.textContent = "Copiado";
    setTimeout(() => (copiarEl.textContent = "Copiar informe"), 1500);
  });
};

chrome.storage.onChanged.addListener(actualiza);
refreshJobStatus();
actualiza();
