// content.js — se ejecuta en cada página del trámite online.cm-porto.pt.
// Rellena Formulario.aspx, adjunta los 3 documentos en Anexos.aspx, deja
// pasar Pagamento.aspx (gratis) y confirma en Confirmacao.aspx.

const MAX_INTENTOS = 40;

const store = {
  get: (keys) => new Promise((r) => chrome.storage.local.get(keys, r)),
  set: (obj) => new Promise((r) => chrome.storage.local.set(obj, r)),
};

// Informe que enseña el popup: una línea por hecho relevante y un veredicto final
// ("en curso", "ok" o "fallo").
async function informar(texto, estado = "info") {
  const { informe = [] } = await store.get(["informe"]);
  informe.push({ hora: new Date().toLocaleTimeString("es-ES"), estado, texto });
  await store.set({ informe: informe.slice(-80) });
}

async function terminar(veredicto, texto) {
  await informar(texto, veredicto === "ok" ? "ok" : "fallo");
  await store.set({ veredicto, automating: false });
  setStatus(texto, veredicto !== "ok");
}

function nuevaEjecucion() {
  return { automating: true, intentos: 0, informe: [], veredicto: "en curso", anexados: [], pendientes: [] };
}

function badge() {
  let el = document.getElementById("porto-automator-badge");
  if (el) return el;
  el = document.createElement("div");
  el.id = "porto-automator-badge";
  el.style.cssText = [
    "position:fixed", "top:12px", "right:12px", "z-index:2147483647",
    "background:#2B2723", "color:#FAF8F5", "font:13px/1.4 Arial,sans-serif",
    "padding:10px 14px", "border-radius:10px", "box-shadow:0 4px 16px rgba(0,0,0,.3)",
    "max-width:320px",
  ].join(";");
  const txt = document.createElement("div");
  txt.id = "porto-automator-badge-text";
  el.appendChild(txt);
  const btn = document.createElement("button");
  btn.textContent = "Detener";
  btn.style.cssText = "margin-top:6px;padding:4px 10px;border:none;border-radius:6px;background:#B5502F;color:#fff;cursor:pointer;font-size:12px;";
  btn.onclick = () => {
    chrome.storage.local.set({ automating: false, veredicto: "detenido" });
    setStatus("Detenido por el usuario.");
  };
  el.appendChild(btn);
  document.documentElement.appendChild(el);
  return el;
}

function setStatus(text, isError) {
  const el = badge();
  const txt = document.getElementById("porto-automator-badge-text");
  txt.textContent = text;
  el.style.background = isError ? "#5A2A20" : "#2B2723";
}

function removeBadge() {
  const el = document.getElementById("porto-automator-badge");
  if (el) el.remove();
}

function showStartButton() {
  if (document.getElementById("porto-automator-start")) return;
  const btn = document.createElement("button");
  btn.id = "porto-automator-start";
  btn.textContent = "▶ Rellenar automático";
  btn.style.cssText = [
    "position:fixed", "bottom:20px", "right:20px", "z-index:2147483647",
    "background:#B5502F", "color:#fff", "font:600 14px/1 Arial,sans-serif",
    "padding:14px 20px", "border:none", "border-radius:30px",
    "box-shadow:0 4px 16px rgba(0,0,0,.35)", "cursor:pointer",
  ].join(";");
  btn.onmouseenter = () => (btn.style.opacity = "0.9");
  btn.onmouseleave = () => (btn.style.opacity = "1");
  btn.onclick = () => {
    btn.remove();
    chrome.storage.local.set(nuevaEjecucion());
  };
  document.documentElement.appendChild(btn);
}

function removeStartButton() {
  const el = document.getElementById("porto-automator-start");
  if (el) el.remove();
}

function qs(suffix) {
  return document.querySelector(`[name$="${suffix}"]`);
}

// Los grupos de radio de InfoPath comparten un `name` opaco (p.ej. "ID0EQH")
// que NO tiene relación con el nombre del campo — hay que buscar por el
// atributo `value`, que sí lleva "campoNN__RadioButton__N".
function radioByValue(campo, n) {
  return document.querySelector(`input[type="radio"][value="${campo}__RadioButton__${n}"]`);
}

function fire(el, types) {
  for (const t of types) {
    el.dispatchEvent(new Event(t, { bubbles: true }));
  }
}

function getJob() {
  return new Promise((resolve) => {
    chrome.runtime.sendMessage({ type: "getJob" }, (res) => resolve(res && res.ok ? res.job : null));
  });
}

function getFileBase64(key) {
  return new Promise((resolve, reject) => {
    chrome.runtime.sendMessage({ type: "getFile", key }, (res) => {
      if (res && res.ok) resolve(res.base64);
      else reject(new Error((res && res.error) || "fetch fallido"));
    });
  });
}

function base64ToFile(base64, filename, mime) {
  const binary = atob(base64);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
  return new File([bytes], filename, { type: mime });
}

// ---------------------------------------------------------------- Formulario
async function handleFormulario(job, modoTest) {
  if (!job || !job.fields) {
    await terminar("fallo", "Sin trabajo preparado: abre porto_app.py y pulsa «Preparar para extensão».");
    return;
  }
  const f = job.fields;

  // Qué elementos esperados no están (todavía) en la página; algunos solo aparecen
  // al elegir otros, así que esto solo se usa para el informe, no para decidir.
  const noEncontrados = [];
  if (!qs("$DDLQualidade")) noEncontrados.push("desplegable «Na qualidade de»");
  if (!qs("$DDLNaCondicaoDe")) noEncontrados.push("desplegable «Na condição de»");
  if (!radioByValue("campo52", f.radio.campo52)) noEncontrados.push("local de tomada/largada (campo52)");
  for (const [campo, valor] of Object.entries(f.text)) {
    if (valor && !qs(`$${campo}`)) noEncontrados.push(`campo ${campo}`);
  }
  if (!radioByValue("campo67", f.radio.campo67)) noEncontrados.push("transporte de crianças (campo67)");
  for (const campo of f.checkbox) {
    if (!qs(`$${campo}`)) noEncontrados.push(`declaração ${campo}`);
  }
  if (!qs("$_BackSaveNextButton1$_ButtonNext")) noEncontrados.push("botón «Seguinte»");
  await store.set({ pendientes: noEncontrados });

  // 1. Na qualidade de
  const ddlQ = qs("$DDLQualidade");
  if (ddlQ && ddlQ.value !== f.select.DDLQualidade) {
    setStatus("Rellenando: Na qualidade de…");
    ddlQ.value = f.select.DDLQualidade;
    fire(ddlQ, ["input", "change"]);
    return;
  }

  // 2. Na condição de
  const ddlC = qs("$DDLNaCondicaoDe");
  if (ddlC && ddlC.value !== f.select.DDLNaCondicaoDe) {
    setStatus("Rellenando: Na condição de…");
    ddlC.value = f.select.DDLNaCondicaoDe;
    fire(ddlC, ["input", "change"]);
    return;
  }

  // 3. Local de tomada/largada (radio campo52)
  const radio52 = radioByValue("campo52", f.radio.campo52);
  if (radio52 && !radio52.checked) {
    setStatus("Rellenando: local de tomada/largada…");
    radio52.click();
    return;
  }

  // 4. Campos de fecha/hora + nº veículos/lotação (se rellenan de una vez,
  //    no disparan postback individual)
  let tocoAlgo = false;
  for (const [campo, valor] of Object.entries(f.text)) {
    if (!valor) continue;
    const el = qs(`$${campo}`);
    if (el && el.value !== valor) {
      el.value = valor;
      fire(el, ["input", "change", "blur"]);
      tocoAlgo = true;
    }
  }
  if (tocoAlgo) {
    setStatus("Rellenando: datas e horas…");
    // no hace falta return: estos campos no recargan la página por sí solos
  }

  // 5. Transporte de crianças (radio campo67)
  const radio67 = radioByValue("campo67", f.radio.campo67);
  if (radio67 && !radio67.checked) {
    setStatus("Rellenando: transporte de crianças…");
    radio67.click();
    return;
  }

  // 6. Checkboxes de "tomo conhecimento" — no disparan postback (a
  //    diferencia de los radios), así que se marcan todos de un tirón y
  //    se sigue en la misma pasada; si alguno sí recargase la página, el
  //    propio recarque relanzará el script igualmente.
  for (const campo of f.checkbox) {
    const el = qs(`$${campo}`);
    if (el && !el.checked) {
      setStatus("Marcando declarações…");
      el.click();
    }
  }

  // 7. Si ya está todo, pulsar Seguinte.
  // OJO: si un campo no se encontró (radio52/radio67 === null) NO se
  // considera "válido" — antes ese hueco dejaba avanzar sin haber marcado
  // nada. Ahora exige que el campo exista Y esté en el valor correcto.
  const next = qs("$_BackSaveNextButton1$_ButtonNext");
  const listo = ddlQ && ddlQ.value === f.select.DDLQualidade
    && ddlC && ddlC.value === f.select.DDLNaCondicaoDe
    && radio52 && radio52.checked
    && radio67 && radio67.checked;
  if (next && listo) {
    const sinCampos = noEncontrados.filter((n) => n !== "botón «Seguinte»");
    if (modoTest && sinCampos.length) {
      await terminar("fallo", "Formulario incompleto, no se avanza. No se encontró: " + sinCampos.join(", ") + ".");
      return;
    }
    const mal = Object.entries(f.text).filter(([c, v]) => v && qs(`$${c}`) && qs(`$${c}`).value !== v);
    for (const [c, v] of mal) await informar(`Aviso: el campo ${c} quedó con un valor distinto del enviado (${v}).`, "fallo");
    const total = Object.values(f.text).filter(Boolean).length + 4 + f.checkbox.length;
    await informar(`Formulario: ${total} campos rellenados y comprobados. Avanza a Anexos.`, "ok");
    setStatus("Formulário completo, avançando…");
    next.click();
    return;
  }
  setStatus(`Esperando a que se revelen más campos… `
    + `(qualidade=${!!ddlQ && ddlQ.value === f.select.DDLQualidade}, `
    + `condição=${!!ddlC && ddlC.value === f.select.DDLNaCondicaoDe}, `
    + `local=${!!radio52 && radio52.checked}, `
    + `crianças=${!!radio67 && radio67.checked})`);
}

// ---------------------------------------------------------------- Anexos
const DOC_KEYWORDS = [
  { key: "mapa", re: /mapa/i },
  { key: "memoria", re: /mem[oó]ria/i },
  { key: "certificado", re: /alvar[aá]/i },
];

function inputsAnexos() {
  return Array.from(document.querySelectorAll('input[type="file"]'));
}

function textoCercano(input) {
  // La etiqueta InfoPath no está dentro de ningún antepasado del <input> —
  // vive en una celda/fila/tabla HERMANA anterior. En cada nivel se mira
  // primero hacia los hermanos previos (donde suele estar el texto) antes
  // de subir al padre.
  let node = input;
  for (let up = 0; up < 8 && node; up++) {
    let sib = node.previousElementSibling;
    while (sib) {
      const t = (sib.textContent || "").trim();
      if (t.length > 3) return t;
      sib = sib.previousElementSibling;
    }
    node = node.parentElement;
  }
  return "";
}

async function handleAnexos(job, modoTest) {
  if (!job || !job.files) {
    await terminar("fallo", "Sin trabajo preparado: abre porto_app.py y pulsa «Preparar para extensão».");
    return;
  }
  const { anexados = [] } = await store.get(["anexados"]);

  const inputs = inputsAnexos();
  let pendiente = null;
  let pendienteKey = null;
  console.log("[porto-automator] inputs de archivo en Anexos:");
  for (const inp of inputs) {
    const texto = textoCercano(inp);
    const match = DOC_KEYWORDS.find((d) => d.re.test(texto));
    console.log(`  id="${inp.id}"  etiqueta encontrada="${texto.slice(0, 60)}"  match=${match ? match.key : "-"}`);
    if (match && !pendiente) {
      pendiente = inp;
      pendienteKey = match.key;
    }
  }

  if (pendiente) {
    const info = job.files[pendienteKey];
    if (!info) {
      await terminar("fallo", `Falta el archivo «${pendienteKey}» en el trabajo preparado.`);
      return;
    }
    if (anexados.includes(pendienteKey)) {
      await terminar("fallo", `El formulario no aceptó el adjunto «${pendienteKey}»: sigue pidiéndolo tras anexarlo.`);
      return;
    }
    setStatus(`Adjuntando: ${pendienteKey}…`);
    try {
      const base64 = await getFileBase64(pendienteKey);
      const file = base64ToFile(base64, info.filename, "application/pdf");
      const dt = new DataTransfer();
      dt.items.add(file);
      pendiente.files = dt.files;
      fire(pendiente, ["input", "change"]);

      const anexar = document.querySelector('input[type="submit"][value="Anexar"]');
      if (!anexar) {
        await terminar("fallo", "No se encontró el botón «Anexar».");
        return;
      }
      await store.set({ anexados: [...anexados, pendienteKey] });
      await informar(`Adjunto «${pendienteKey}» enviado (${info.filename}).`, "ok");
      anexar.click();
    } catch (err) {
      await terminar("fallo", `No se pudo adjuntar «${pendienteKey}»: ${err.message}`);
    }
    return;
  }

  // Ya no quedan huecos vacíos: comprobar que se adjuntó todo lo esperado.
  const faltan = Object.keys(job.files).filter((k) => !anexados.includes(k));
  if (faltan.length) {
    await terminar("fallo", `No se encontró dónde adjuntar: ${faltan.join(", ")} (¿ha cambiado el texto de la etiqueta?).`);
    return;
  }
  if (modoTest) {
    await terminar("ok", "✔ Test superado: el formulario se rellenó y los "
      + `${Object.keys(job.files).length} documentos se adjuntaron. No se ha enviado nada. `
      + "Desactiva el modo test y vuelve a empezar para enviar de verdad.");
    return;
  }
  setStatus("Los 3 documentos están adjuntados, avanzando…");
  const next = qs("$_BackSaveNextButton1$_ButtonNext");
  if (next) next.click();
}

// ---------------------------------------------------------------- Confirmação
async function handleConfirmacao() {
  await terminar("ok", "Trámite confirmado ✔");
  chrome.runtime.sendMessage({ type: "jobDone" });
}

function esperar(ms) {
  return new Promise((r) => setTimeout(r, ms));
}

// ---------------------------------------------------------------- runner
async function run() {
  const st = await new Promise((r) =>
    chrome.storage.local.get(["automating", "intentos", "modoTest"], r)
  );
  if (!st.automating) {
    removeBadge();
    showStartButton();
    return;
  }
  removeStartButton();
  const modoTest = st.modoTest !== false; // por defecto, test activado: no envía
  const intentos = (st.intentos || 0) + 1;
  if (intentos > MAX_INTENTOS) {
    const { pendientes = [] } = await store.get(["pendientes"]);
    const donde = location.pathname.split("/").pop();
    await terminar(
      "fallo",
      `Sin avanzar en ${donde} tras ${MAX_INTENTOS} intentos` +
        (pendientes.length ? `. No se encontró: ${pendientes.join(", ")}.` : ".")
    );
    return;
  }
  chrome.storage.local.set({ intentos });

  // margen extra: aunque run_at es "document_idle", el propio script.js
  // de la página (showProgress/__doPostBack) puede tardar un pelín más en
  // quedar listo — sin esto, el primer clic automático podía no disparar
  // el postback y parecer que "no se selecciona" nada.
  setStatus("Preparando…");
  await esperar(400);

  try {
    const path = location.pathname;
    if (path.endsWith("/Formulario.aspx")) {
      const job = await getJob();
      await handleFormulario(job, modoTest);
    } else if (path.endsWith("/Anexos.aspx")) {
      const job = await getJob();
      await handleAnexos(job, modoTest);
    } else if (path.endsWith("/Confirmacao.aspx")) {
      await handleConfirmacao();
    } else {
      setStatus("Esperando siguiente paso…");
    }
  } catch (err) {
    console.error("[porto-automator]", err);
    await terminar("fallo", `Error inesperado: ${err.message} (mira la consola F12)`);
  }
}

chrome.storage.onChanged.addListener((changes) => {
  if (changes.automating && changes.automating.newValue) {
    chrome.storage.local.set({ intentos: 0 }, run);
  }
  // Al poner automating a false NO se borra el badge: así se queda visible
  // el último mensaje (p.ej. el aviso de modo prueba) hasta la próxima
  // navegación o hasta que el usuario pulse "Detener".
});

run();
