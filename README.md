# Zona de restrição do Porto: memória, mapa y solicitud

Herramienta de escritorio para preparar la autorización de circuitos turísticos en autocar
en la Zona de Restrição de Porto. Calcula los itinerarios de modo que el autocar esté fuera
de la zona antes de la franja en la que no se puede circular (18:00 a 20:00, de lunes a
viernes); las reglas completas están más abajo.

## Qué hace

1. **Encaja el itinerario**: a partir del circuito y la hora del crucero, calcula un
   horario que no invade la franja restringida. Si hace falta recorta la visita, y si
   no encaja, dice por qué y propone alternativas.
2. **Genera la memoria descriptiva** en PDF.
3. **Dibuja el mapa** de accesos a partir de un KML/KMZ.
4. **Rellena el trámite** en la web del ayuntamiento con una extensión de Chrome y adjunta
   los documentos. Viene en **modo test**: no envía nada si no se desactiva.

La extensión tiene un **modo test** (activado por defecto): hace todo el trámite con tus datos,
rellena y adjunta, pero se detiene antes de enviar. Al acabar, el popup dice «todo correcto,
puedes proceder con el envío» o enseña un informe con lo que ha fallado (campo que no se
encuentra, documento que no se adjunta, formulario que no avanza) y un botón para copiarlo.

El mapa del trayecto se genera solo a partir del KML y se adjunta al trámite; el botón
«Anexar outro mapa» permite usar otro. El PDF de cada transportista se sube desde la propia
aplicación («Subir alvará») y queda en `ALVARAS/`, ya en la lista.

Es una automatización asistida: la lanza una persona, se ve cada paso y se puede detener.

![Mapa de un itinerario](docs/mapa.png)

*Itinerario de ejemplo (datos ficticios): solo se dibujan los tramos que tocan a esa hora.
Al KML de ejemplo le faltan varios tramos (entradas, salidas e idas y vueltas al parking), y la
aplicación lo avisa.*

## Reglas del ayuntamiento en las que se basa

Resumen propio del folleto informativo del ayuntamiento de Oporto sobre la zona restringida
de vehículos turísticos (www.porto.pt); no es texto oficial, y las normas pueden cambiar.

- **Horario** (lunes a viernes salvo que se indique):

  | Franja | Régimen |
  |---|---|
  | 8:00 – 18:00 | Con **autorización** previa (es el caso para el que sirve esta herramienta) |
  | 18:00 – 20:00 | **No se puede circular**: no se autoriza ningún acceso |
  | 20:00 – 8:00 | Solo **notificación** previa, sin autorización |
  | Sábados y domingos | Solo **notificación** previa, sin autorización |

  Por eso el programa corta el itinerario antes de las 18:00 (con un colchón de 15 minutos).
- **Paradas:** solo en los puntos señalados para recoger y dejar pasajeros, nunca aparcando
  dentro de la zona. Cada operación de subida o bajada no puede pasar de **10 minutos**.
- **Solicitud:** el intervalo de llegada a cada parada es de 30 minutos. Se puede pedir para
  varios días u horarios (hasta 3 meses seguidos), con un máximo de 3 meses de antelación;
  se recomienda presentarla 20 días hábiles antes. No tiene coste.
- **Documentos:** memoria descriptiva (con las matrículas, o avisándolas después con el
  formulario de notificación), permiso del operador (IMT o equivalente, si es extranjero) y
  un mapa con itinerario, paradas y puntos de entrada y salida de la zona, legible para los
  servicios municipales.

## Nombres en el KML

Cada línea se llama `ORIGEN>DESTINO`, con estos lugares: `CAMPO`, `VANDOMA`, `ALFANDEGA`,
`RESTAURANTE`, y `ENTRADA_<código>` / `SALIDA_<código>` según el circuito
(`A`, `B`, `C` en el ejemplo). Ejemplo: `ALFANDEGA>CAMPO`. Varias líneas para el mismo
tramo llevan sufijo: `CAMPO>VANDOMA:reentrada`.

Los tramos que **llegan a Vandoma** tienen dos versiones, porque la visita panorámica
sale de la ciudad y vuelve a entrar: `RESTAURANTE>VANDOMA:directo` (sin visita) y
`RESTAURANTE>VANDOMA:visita` (con salida y reentrada; puede ser una sola línea o dos,
`:panoramica` y `:reentrada`). Una línea sin sufijo vale para las dos versiones.

El mapa refleja todo lo que recorre el autocar dentro de la zona restringida. Cada vez que el
grupo baja a tiempo libre en la ciudad, el autocar no se queda: llega al punto de bajada
(una parada de pocos minutos), se marcha al aparcamiento y más tarde vuelve a recoger al grupo.
Eso son tramos como `VANDOMA>ALFANDEGA` (ida) y `ALFANDEGA>VANDOMA` (vuelta). Si la bajada
es justo tras el restaurante, ida y llegada van en una sola línea que pasa por la parada:
`RESTAURANTE>CAMPO>ALFANDEGA`. Si el tiempo libre es fuera de la zona (por ejemplo, a la
orilla del río), no hay parada dentro y el tramo es `RESTAURANTE>ALFANDEGA`.

Si falta un tramo, la aplicación dibuja los demás y dice cuál falta. Si el KML no tiene
ningún nombre de este tipo, dibuja todas las líneas.

Esos nombres son claves para el programa. En el mapa final se muestran como texto
(«Restaurante → Calçada de Vandoma (com visita panorâmica)», «Entrada no Porto»...), y
los puntos que ningún tramo usa no se marcan.

**Ordenar el KML.** Después de exportar de My Maps, `python tools/ordenar_kml.py KML/Mapa.kml`
lo deja en capas claras (lugares y zona, tramos comunes, y entradas y salidas de cada
circuito), quita puntos repetidos y añade a cada tramo una descripción en español. No toca
las coordenadas ni los nombres de las líneas.

## Instalación

```
pip install -r requirements.txt
python porto_app.py
```

Extensión: en `chrome://extensions`, activar el modo de desarrollador, "Cargar
descomprimida" y elegir la carpeta `chrome_extension`.

Solo mapa: `python porto_app.py --mapa KML/Mapa_ejemplo.kml`

## Pruebas

```
python -m unittest -v
ruff check . && ruff format --check .
```

Comprueban, sobre todas las horas y circuitos de ejemplo, que ningún itinerario propuesto
invade la franja restringida, que las alternativas sugeridas encajan de verdad, los campos
que se envían al formulario, la lectura del KML y que el puente local rechaza a otras webs.
Las de la extensión (`cd pruebas_extension && npm ci && npm test`) recorren el formulario y
los anexos con un formulario simulado y comprueban el veredicto del modo test, también cuando
falta un campo, un documento o el formulario rechaza un adjunto.
Las pruebas y el análisis de estilo (`ruff`) se ejecutan solos en cada subida a GitHub.

## Estructura

| Archivo | Qué contiene |
|---|---|
| `porto/regras.py` | Horarios, franja restringida, duraciones y paradas |
| `porto/circuitos.py` | Circuitos (de ejemplo) |
| `porto/motor.py` | Cálculo del itinerario y alternativas |
| `porto/memoria_pdf.py` | PDF de la memoria |
| `porto/mapa.py` | Lectura de KML y dibujo del mapa |
| `porto/trajetos.py` | Qué tramos del mapa tocan en cada itinerario |
| `porto/nomes.py` | Nombres legibles de lugares y tramos, para la leyenda y el KML |
| `tools/ordenar_kml.py` | Ordena un KML en capas con nombres claros |
| `porto/acoes.py`, `porto/resultados.py` | Lo que hacen los botones y las tarjetas de resultado |
| `porto/job.py` | Traducción del itinerario a los campos del formulario |
| `porto/bridge_server.py` | Puente local con la extensión |
| `porto/ui.py`, `calendario.py`, `temas.py` | Interfaz |
| `chrome_extension/` | Rellenado del formulario y modo test |
| `pruebas_extension/` | Pruebas de la extensión contra un formulario simulado (Node) |

## Datos propios

Los circuitos, certificados y mapas reales no forman parte del repositorio. Crea
`porto/circuitos_local.py` con tu propio `CIRCUITOS` y deja tus PDF en
`ALVARAS/` y `KML/`. Los archivos incluidos son ficticios.

## Límites conocidos

- Depende del formulario del ayuntamiento: si cambia, hay que ajustar la extensión.
- El mapa no calcula rutas: se dibuja en base a trayectos trazados y descargados desde My Maps.
- La ventana de la aplicación no tiene pruebas automáticas (se prueba a mano). La extensión
  se prueba contra un formulario simulado, no contra el real: para eso está su modo test.
- El mapa de fondo necesita conexión (teselas de OpenStreetMap).

## Cómo está hecho

Las reglas y el flujo son míos; el código está escrito con ayuda de IA (Claude) y
revisado con casos reales.

El historial de desarrollo no se publica: el proyecto nace de una herramienta de uso real y
se ha subido ya sin datos sensibles.
