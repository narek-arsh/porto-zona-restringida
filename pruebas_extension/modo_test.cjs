// Prueba del modo test de la extensión contra un formulario SIMULADO (no el del ayuntamiento):
// recorre Formulario y Anexos con content.js y comprueba el veredicto y el informe.
const { JSDOM } = require("jsdom");
const fs = require("fs");
const path = require("path");
const CODE = fs.readFileSync(path.join(__dirname, "..", "chrome_extension", "content.js"), "utf8");
const espera = (ms) => new Promise((r) => setTimeout(r, ms));
const SEGUINTE = "z$_BackSaveNextButton1$_ButtonNext";

const JOB = {
  id: "job_1",
  fields: {
    select: { DDLQualidade: "Requerente", DDLNaCondicaoDe: "Usufrutuario" },
    text: { campo20: "2027-03-10", campo45: "09:30", campo42: "55" },
    radio: { campo52: "4", campo67: "2" },
    checkbox: ["campo48", "campo49", "campo4"],
  },
  files: { mapa: { filename: "mapa.pdf" }, memoria: { filename: "m.pdf" }, certificado: { filename: "c.pdf" } },
};

function almacen(inicial) {
  const data = { ...inicial };
  const oyentes = [];
  return {
    data,
    local: {
      get(keys, cb) {
        const out = {};
        for (const k of Array.isArray(keys) ? keys : [keys]) if (k in data) out[k] = data[k];
        cb && cb(JSON.parse(JSON.stringify(out)));
      },
      set(obj, cb) {
        const cambios = {};
        for (const [k, v] of Object.entries(obj)) {
          cambios[k] = { newValue: v, oldValue: data[k] };
          data[k] = JSON.parse(JSON.stringify(v));
        }
        oyentes.forEach((f) => f(cambios));
        cb && cb();
      },
    },
    onChanged: { addListener: (f) => oyentes.push(f) },
  };
}

async function cargar(ruta, html, alm, job) {
  const dom = new JSDOM(html, {
    url: "https://online.cm-porto.pt/atendimentoonline/" + ruta,
    runScripts: "outside-only",
    pretendToBeVisual: true,
  });
  const w = dom.window;
  w.__clics = [];
  w.document.querySelectorAll('input[type="file"]').forEach((i) => {
    Object.defineProperty(i, "files", { set(v) { this._f = v; }, get() { return this._f; } });
  });
  w.DataTransfer = function () { this.items = { add() {} }; this.files = ["x"]; };
  w.chrome = {
    storage: alm,
    runtime: {
      sendMessage(msg, cb) {
        if (msg.type === "getJob") cb && cb({ ok: true, job });
        else if (msg.type === "getFile") cb && cb({ ok: true, base64: "JVBERg==" });
        else cb && cb({ ok: true });
      },
    },
  };
  w.document.addEventListener("click", (e) => {
    const t = e.target;
    w.__clics.push(t.name || t.value || t.id);
  });
  w.eval(CODE);
  await espera(650);
  return w;
}

function formulario(omitir = []) {
  const campos = ["campo20", "campo45", "campo42"]
    .filter((c) => !omitir.includes(c))
    .map((c) => `<input name="a$${c}">`)
    .join("");
  return `<body>
  <select name="x$DDLQualidade"><option value=""></option><option>Requerente</option></select>
  <select name="x$DDLNaCondicaoDe"><option value=""></option><option>Usufrutuario</option></select>
  <input type="radio" name="R1" value="campo52__RadioButton__4"><input type="radio" name="R1" value="campo52__RadioButton__6">
  ${campos}
  <input type="radio" name="R2" value="campo67__RadioButton__2">
  <input type="checkbox" name="a$campo48"><input type="checkbox" name="a$campo49"><input type="checkbox" name="a$campo4">
  <input type="submit" name="${SEGUINTE}" value="Seguinte"></body>`;
}

const ETIQ = { mapa: "Mapa do trajeto", memoria: "Memória descritiva", certificado: "Alvará do transportista" };
function anexos(pendientes) {
  const filas = pendientes
    .map((k) => `<table><tr><td>${ETIQ[k]}</td><td><input type="file" id="f_${k}"></td></tr></table>`)
    .join("");
  return `<body>${filas}<input type="submit" value="Anexar"><input type="submit" name="${SEGUINTE}" value="Seguinte"></body>`;
}

const nuevoEstado = (modoTest = true) => ({
  automating: true, intentos: 0, modoTest, informe: [], veredicto: "en curso", anexados: [], pendientes: [],
});

async function recorrido({ omitir = [], sinEtiqueta = null, noAcepta = false, modoTest = true }) {
  const alm = almacen(nuevoEstado(modoTest));
  let w = await cargar("Formulario.aspx", formulario(omitir), alm, JOB);
  for (let i = 0; i < 12 && alm.data.automating && !w.__clics.includes(SEGUINTE); i++) {
    await w.run();
    await espera(100);
  }
  if (!alm.data.automating) return alm.data; // se detuvo en el formulario
  let pendientes = ["mapa", "memoria", "certificado"].filter((k) => k !== sinEtiqueta);
  for (let vuelta = 0; vuelta < 8; vuelta++) {
    w = await cargar("Anexos.aspx", anexos(pendientes), alm, JOB);
    if (!alm.data.automating) break;
    if (w.__clics.includes("Anexar") && !noAcepta) pendientes = pendientes.slice(1);
  }
  return alm.data;
}

function resumen(nombre, d) {
  console.log(`\n== ${nombre}: veredicto = ${d.veredicto}`);
  for (const l of d.informe) console.log(`   ${l.estado.padEnd(5)} ${l.texto}`);
}

(async () => {
  let fallos = 0;
  const comprobar = (nombre, d, veredicto, trozo) => {
    resumen(nombre, d);
    const ok = d.veredicto === veredicto && (!trozo || d.informe.some((l) => l.texto.includes(trozo)));
    console.log(ok ? "   PASA" : "   >>> NO PASA");
    if (!ok) fallos++;
  };
  comprobar("A. todo correcto (modo test)", await recorrido({}), "ok", "Test superado");
  comprobar("B. falta un campo de hora", await recorrido({ omitir: ["campo45"] }), "fallo", "campo45");
  comprobar("C. no hay hueco para el alvará", await recorrido({ sinEtiqueta: "certificado" }), "fallo", "certificado");
  comprobar("D. el formulario no acepta un adjunto", await recorrido({ noAcepta: true }), "fallo", "no aceptó");
  console.log(fallos ? `\n${fallos} escenario(s) fallan` : "\nTodos los escenarios pasan");
  process.exit(fallos ? 1 : 0);
})();
