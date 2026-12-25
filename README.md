# Zona de restrição do Porto

**[Español](#español) · [English](#english) · [Português](#português)**

---

## Español

Herramienta de escritorio para preparar la autorización de circuitos turísticos en autocar
en la Zona de Restrição de Porto. Calcula los itinerarios de modo que el autocar esté fuera
de la zona antes de la franja en la que no se puede circular (18:00 a 20:00, de lunes a
viernes); las reglas completas están más abajo.

### Qué hace

1. **Encaja el itinerario**: a partir del circuito y la hora del crucero, calcula un
   horario que no invade la franja restringida. Si hace falta recorta la visita, y si
   no encaja, dice por qué y propone alternativas.
2. **Genera la memoria descriptiva** en PDF.
3. **Dibuja el mapa** de accesos a partir de un KML/KMZ.
4. **Rellena el trámite** en la web del ayuntamiento con una extensión de Chrome y adjunta
   los documentos.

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

### Reglas del ayuntamiento en las que se basa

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

### Nombres en el KML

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

### Instalación

```
pip install -r requirements.txt
python porto_app.py
```

Probado con Flet 0.24.1 (por eso va fijada). El código tiene también una rama para Flet 0.80 o
posterior, que no se ha probado.

Extensión: en `chrome://extensions`, activar el modo de desarrollador, "Cargar
descomprimida" y elegir la carpeta `chrome_extension`.

Solo mapa: `python porto_app.py --mapa KML/Mapa_ejemplo.kml`

### Pruebas

```
python -m unittest -v
ruff check . && ruff format --check .
```

Comprueban, sobre todas las horas y circuitos de ejemplo, que ningún itinerario propuesto
invade la franja restringida, que las alternativas sugeridas encajan de verdad, los campos
que se envían al formulario, la lectura del KML y que el puente local rechaza a otras webs y extensiones.
Las de la extensión (`cd pruebas_extension && npm ci && npm test`) recorren el formulario y
los anexos con un formulario simulado y comprueban el veredicto del modo test, también cuando
falta un campo, un documento o el formulario rechaza un adjunto.
Las pruebas y el análisis de estilo (`ruff`) se ejecutan solos en cada subida a GitHub.

### Estructura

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

### Datos propios

Los circuitos, certificados y mapas reales no forman parte del repositorio. Crea
`porto/circuitos_local.py` con tu propio `CIRCUITOS` y deja tus PDF en
`ALVARAS/` y `KML/`. Los archivos incluidos son ficticios.

### Límites conocidos

- Depende del formulario del ayuntamiento: si cambia, hay que ajustar la extensión.
- El mapa no calcula rutas: se dibuja en base a trayectos trazados y descargados desde My Maps.
- La ventana de la aplicación no tiene pruebas automáticas (se prueba a mano). La extensión
  se prueba contra un formulario simulado, no contra el real: para eso está su modo test.
- El mapa de fondo necesita conexión (teselas de OpenStreetMap).

### Cómo está hecho

Las reglas y el flujo son míos; el código está escrito con ayuda de IA (Claude) y
revisado con casos reales.

El historial de desarrollo no se publica: el proyecto nace de una herramienta de uso real y
se ha subido ya sin datos sensibles.

---

## English

A desktop tool to prepare permits for tourist coach circuits in Porto's Restricted Zone
(Zona de Restrição). It calculates itineraries so that the coach is out of the zone before
the window when driving is not allowed (18:00 to 20:00, Monday to Friday); the full rules are
further down.

### What it does

1. **Fits the itinerary**: from the circuit and the cruise time, it works out a schedule
   that stays out of the restricted window. If needed it shortens the visit, and if nothing
   fits it explains why and suggests alternatives.
2. **Generates the descriptive report** (memória descritiva) as a PDF.
3. **Draws the access map** from a KML/KMZ file.
4. **Fills in the application** on the city council's website with a Chrome extension and
   attaches the documents.

The extension has a **test mode** (on by default): it goes through the whole application with
your data, fills in and attaches everything, but stops before submitting. When it finishes, the
popup says "all correct, you can go ahead and submit" or shows a report of what failed (a field
that cannot be found, a document that cannot be attached, a form that does not move on) with a
button to copy it. The extension's interface text is in Spanish.

The route map is generated from the KML and attached to the application; the "Anexar outro
mapa" button lets you use a different one. Each carrier's permit PDF is uploaded from the
app itself ("Subir alvará") and saved in `ALVARAS/`, ready in the list.

It is assisted automation: a person starts it, every step is visible and it can be stopped.

![Map of an itinerary](docs/mapa.png)

*Example itinerary (fictitious data): only the legs used at that time are drawn. The example KML
is missing several legs (entrances, exits and trips to and from the car park), and the app
warns about it.*

### City council rules this is based on

My own summary of the city of Porto's information leaflet on the tourist-vehicle restricted
zone (www.porto.pt); it is not an official text, and the rules may change.

- **Hours** (Monday to Friday unless stated otherwise):

  | Time | Regime |
  |---|---|
  | 8:00 – 18:00 | Prior **authorisation** required (the case this tool is for) |
  | 18:00 – 20:00 | **No driving allowed**: no access is authorised |
  | 20:00 – 8:00 | Prior **notification** only, no authorisation |
  | Saturdays and Sundays | Prior **notification** only, no authorisation |

  That is why the program ends the itinerary before 18:00 (with a 15-minute margin).
- **Stops:** only at the points marked for picking up and setting down passengers, never
  parking inside the zone. Each boarding or alighting operation may not exceed **10 minutes**.
- **Application:** the arrival interval at each stop is 30 minutes. You can apply for several
  days or time slots (up to 3 consecutive months), at most 3 months in advance; applying 20
  working days ahead is recommended. It is free of charge.
- **Documents:** descriptive report (with the licence plates, or notified later with the
  notification form), the operator's permit (IMT or equivalent, if foreign) and a map with the
  itinerary, stops and entry and exit points of the zone, legible for the municipal services.

### Names in the KML

Each line is named `ORIGIN>DESTINATION`, using these places: `CAMPO`, `VANDOMA`, `ALFANDEGA`,
`RESTAURANTE`, and `ENTRADA_<code>` / `SALIDA_<code>` depending on the circuit
(`A`, `B`, `C` in the example). Example: `ALFANDEGA>CAMPO`. Several lines for the same leg
carry a suffix: `CAMPO>VANDOMA:reentrada`.

Legs that **arrive at Vandoma** have two versions, because the panoramic tour leaves the city
and comes back in: `RESTAURANTE>VANDOMA:directo` (no tour) and `RESTAURANTE>VANDOMA:visita`
(with exit and re-entry; it can be a single line or two, `:panoramica` and `:reentrada`).
A line without a suffix works for both versions.

The map shows everything the coach does inside the restricted zone. Each time the group gets off
for free time in the city, the coach does not stay: it arrives at the drop-off point (a stop of
a few minutes), leaves for the car park, and later comes back to pick the group up. These are
legs such as `VANDOMA>ALFANDEGA` (going) and `ALFANDEGA>VANDOMA` (returning). If the drop-off is
right after the restaurant, going and arriving are a single line that passes through the stop:
`RESTAURANTE>CAMPO>ALFANDEGA`. If the free time is outside the zone (for example, on the
riverside), there is no stop inside and the leg is `RESTAURANTE>ALFANDEGA`.

If a leg is missing, the app draws the others and says which one is missing. If the KML has no
names of this kind, it draws all the lines.

Those names are keys for the program. On the final map they are shown as text
("Restaurante → Calçada de Vandoma (com visita panorâmica)", "Entrada no Porto"...), and points
that no leg uses are not marked.

**Sorting the KML.** After exporting from My Maps, `python tools/ordenar_kml.py KML/Mapa.kml`
arranges it into clear layers (places and zone, common legs, and entries and exits of each
circuit), removes duplicate points and adds a description in Spanish to each leg. It does not
touch the coordinates or the line names.

### Installation

```
pip install -r requirements.txt
python porto_app.py
```

Tested with Flet 0.24.1 (that is why it is pinned). The code also has a branch for Flet 0.80 or
later, which has not been tested.

Extension: in `chrome://extensions`, turn on developer mode, "Load unpacked" and choose the
`chrome_extension` folder.

Map only: `python porto_app.py --mapa KML/Mapa_ejemplo.kml`

### Tests

```
python -m unittest -v
ruff check . && ruff format --check .
```

Across all the example times and circuits, they check that no proposed itinerary enters the
restricted window, that the suggested alternatives really fit, the fields sent to the form, the
reading of the KML, and that the local bridge rejects other websites. The extension tests
(`cd pruebas_extension && npm ci && npm test`) go through the form and the attachments with a
simulated form and check the test-mode verdict, also when a field or a document is missing or
the form rejects an attachment. The tests and the style check (`ruff`) run automatically on
every push to GitHub.

### Structure

| File | What it contains |
|---|---|
| `porto/regras.py` | Times, restricted window, durations and stops |
| `porto/circuitos.py` | Circuits (examples) |
| `porto/motor.py` | Itinerary calculation and alternatives |
| `porto/memoria_pdf.py` | Report PDF |
| `porto/mapa.py` | KML reading and map drawing |
| `porto/trajetos.py` | Which map legs apply to each itinerary |
| `porto/nomes.py` | Readable names of places and legs, for the legend and the KML |
| `tools/ordenar_kml.py` | Sorts a KML into layers with clear names |
| `porto/acoes.py`, `porto/resultados.py` | What the buttons do and the result cards |
| `porto/job.py` | Translation of the itinerary into the form's fields |
| `porto/bridge_server.py` | Local bridge with the extension |
| `porto/ui.py`, `calendario.py`, `temas.py` | Interface |
| `chrome_extension/` | Form filling and test mode |
| `pruebas_extension/` | Extension tests against a simulated form (Node) |

### Your own data

Real circuits, certificates and maps are not part of the repository. Create
`porto/circuitos_local.py` with your own `CIRCUITOS` and put your PDFs in `ALVARAS/` and
`KML/`. The files included are fictitious.

### Known limits

- It depends on the city council's form: if it changes, the extension has to be adjusted.
- The map does not calculate routes: it is drawn from routes traced and downloaded from My Maps.
- The app window has no automated tests (it is tested by hand). The extension is tested against a
  simulated form, not the real one: that is what its test mode is for.
- The background map needs a connection (OpenStreetMap tiles).

### How it was made

The rules and the flow are mine; the code was written with AI help (Claude) and reviewed with
real cases.

The development history is not published: the project comes from a tool used in real work and
has been uploaded already free of sensitive data.

---

## Português

Ferramenta de secretária para preparar a autorização de circuitos turísticos de autocarro na
Zona de Restrição do Porto. Calcula os itinerários de modo que o autocarro esteja fora da zona
antes da faixa horária em que não se pode circular (18:00 às 20:00, de segunda a sexta-feira);
as regras completas estão mais abaixo.

### O que faz

1. **Ajusta o itinerário**: a partir do circuito e da hora do cruzeiro, calcula um horário que
   não invade a faixa restrita. Se for preciso, encurta a visita e, se não couber, explica porquê
   e propõe alternativas.
2. **Gera a memória descritiva** em PDF.
3. **Desenha o mapa** de acessos a partir de um ficheiro KML/KMZ.
4. **Preenche o pedido** no sítio da câmara municipal com uma extensão do Chrome e anexa os
   documentos.

A extensão tem um **modo de teste** (ativado por defeito): faz todo o pedido com os teus dados,
preenche e anexa, mas pára antes de enviar. No fim, o popup diz «tudo correto, podes avançar com
o envio» ou mostra um relatório do que falhou (campo que não se encontra, documento que não se
anexa, formulário que não avança) e um botão para o copiar. O texto da interface da extensão
está em espanhol.

O mapa do trajeto é gerado a partir do KML e anexado ao pedido; o botão «Anexar outro mapa»
permite usar outro. O PDF de cada transportador é carregado na própria aplicação («Subir
alvará») e fica em `ALVARAS/`, já na lista.

É uma automatização assistida: lança-a uma pessoa, vê-se cada passo e pode ser interrompida.

![Mapa de um itinerário](docs/mapa.png)

*Itinerário de exemplo (dados fictícios): só se desenham os troços usados a essa hora. Ao KML de
exemplo faltam vários troços (entradas, saídas e idas e voltas ao parque), e a aplicação avisa.*

### Regras da câmara municipal em que se baseia

Resumo próprio do folheto informativo da Câmara Municipal do Porto sobre a zona restrita de
veículos turísticos (www.porto.pt); não é um texto oficial e as regras podem mudar.

- **Horário** (segunda a sexta-feira, salvo indicação em contrário):

  | Faixa | Regime |
  |---|---|
  | 8:00 – 18:00 | Com **autorização** prévia (é o caso para que serve esta ferramenta) |
  | 18:00 – 20:00 | **Não se pode circular**: não se autoriza nenhum acesso |
  | 20:00 – 8:00 | Apenas **notificação** prévia, sem autorização |
  | Sábados e domingos | Apenas **notificação** prévia, sem autorização |

  Por isso o programa termina o itinerário antes das 18:00 (com uma margem de 15 minutos).
- **Paragens:** só nos pontos assinalados para recolher e largar passageiros, nunca
  estacionando dentro da zona. Cada operação de subida ou descida não pode passar de
  **10 minutos**.
- **Pedido:** o intervalo de chegada a cada paragem é de 30 minutos. Pode pedir-se para vários
  dias ou horários (até 3 meses seguidos), com um máximo de 3 meses de antecedência;
  recomenda-se apresentá-lo 20 dias úteis antes. Não tem custos.
- **Documentos:** memória descritiva (com as matrículas, ou comunicadas depois com o formulário
  de notificação), alvará do operador (IMT ou equivalente, se for estrangeiro) e um mapa com
  itinerário, paragens e pontos de entrada e saída da zona, legível para os serviços municipais.

### Nomes no KML

Cada linha chama-se `ORIGEM>DESTINO`, com estes lugares: `CAMPO`, `VANDOMA`, `ALFANDEGA`,
`RESTAURANTE`, e `ENTRADA_<código>` / `SALIDA_<código>` consoante o circuito (`A`, `B`, `C` no
exemplo). Exemplo: `ALFANDEGA>CAMPO`. Várias linhas para o mesmo troço levam sufixo:
`CAMPO>VANDOMA:reentrada`.

Os troços que **chegam a Vandoma** têm duas versões, porque a visita panorâmica sai da cidade e
volta a entrar: `RESTAURANTE>VANDOMA:directo` (sem visita) e `RESTAURANTE>VANDOMA:visita` (com
saída e reentrada; pode ser uma só linha ou duas, `:panoramica` e `:reentrada`). Uma linha sem
sufixo serve para as duas versões.

O mapa mostra tudo o que o autocarro percorre dentro da zona restrita. Sempre que o grupo desce
para tempo livre na cidade, o autocarro não fica: chega ao ponto de descida (uma paragem de
poucos minutos), segue para o parque de estacionamento e mais tarde volta a recolher o grupo.
São troços como `VANDOMA>ALFANDEGA` (ida) e `ALFANDEGA>VANDOMA` (volta). Se a descida é logo
depois do restaurante, ida e chegada vão numa só linha que passa pela paragem:
`RESTAURANTE>CAMPO>ALFANDEGA`. Se o tempo livre é fora da zona (por exemplo, à beira-rio), não
há paragem dentro e o troço é `RESTAURANTE>ALFANDEGA`.

Se falta um troço, a aplicação desenha os restantes e diz qual falta. Se o KML não tiver nenhum
nome deste tipo, desenha todas as linhas.

Esses nomes são chaves para o programa. No mapa final aparecem como texto («Restaurante →
Calçada de Vandoma (com visita panorâmica)», «Entrada no Porto»...), e os pontos que nenhum troço
usa não se marcam.

**Ordenar o KML.** Depois de exportar do My Maps, `python tools/ordenar_kml.py KML/Mapa.kml`
deixa-o em camadas claras (lugares e zona, troços comuns, e entradas e saídas de cada circuito),
elimina pontos repetidos e acrescenta a cada troço uma descrição em espanhol. Não toca nas
coordenadas nem nos nomes das linhas.

### Instalação

```
pip install -r requirements.txt
python porto_app.py
```

Testado com o Flet 0.24.1 (por isso está fixado). O código tem também um ramo para o Flet 0.80 ou
posterior, que não foi testado.

Extensão: em `chrome://extensions`, ativar o modo de programador, «Carregar sem pacote» e
escolher a pasta `chrome_extension`.

Só o mapa: `python porto_app.py --mapa KML/Mapa_ejemplo.kml`

### Testes

```
python -m unittest -v
ruff check . && ruff format --check .
```

Verificam, em todas as horas e circuitos de exemplo, que nenhum itinerário proposto invade a
faixa restrita, que as alternativas sugeridas cabem mesmo, os campos enviados ao formulário, a
leitura do KML e que a ponte local rejeita outros sítios. Os da extensão
(`cd pruebas_extension && npm ci && npm test`) percorrem o formulário e os anexos com um
formulário simulado e verificam o veredicto do modo de teste, também quando falta um campo ou
um documento, ou o formulário rejeita um anexo. Os testes e a análise de estilo (`ruff`) correm
sozinhos em cada envio para o GitHub.

### Estrutura

| Ficheiro | O que contém |
|---|---|
| `porto/regras.py` | Horários, faixa restrita, durações e paragens |
| `porto/circuitos.py` | Circuitos (de exemplo) |
| `porto/motor.py` | Cálculo do itinerário e alternativas |
| `porto/memoria_pdf.py` | PDF da memória |
| `porto/mapa.py` | Leitura do KML e desenho do mapa |
| `porto/trajetos.py` | Que troços do mapa se aplicam a cada itinerário |
| `porto/nomes.py` | Nomes legíveis de lugares e troços, para a legenda e o KML |
| `tools/ordenar_kml.py` | Ordena um KML em camadas com nomes claros |
| `porto/acoes.py`, `porto/resultados.py` | O que fazem os botões e os cartões de resultado |
| `porto/job.py` | Tradução do itinerário para os campos do formulário |
| `porto/bridge_server.py` | Ponte local com a extensão |
| `porto/ui.py`, `calendario.py`, `temas.py` | Interface |
| `chrome_extension/` | Preenchimento do formulário e modo de teste |
| `pruebas_extension/` | Testes da extensão contra um formulário simulado (Node) |

### Dados próprios

Os circuitos, certificados e mapas reais não fazem parte do repositório. Cria
`porto/circuitos_local.py` com o teu próprio `CIRCUITOS` e coloca os teus PDF em `ALVARAS/` e
`KML/`. Os ficheiros incluídos são fictícios.

### Limites conhecidos

- Depende do formulário da câmara municipal: se mudar, é preciso ajustar a extensão.
- O mapa não calcula rotas: desenha-se com base em trajetos traçados e descarregados do My Maps.
- A janela da aplicação não tem testes automáticos (testa-se à mão). A extensão testa-se contra um
  formulário simulado, não contra o real: para isso serve o seu modo de teste.
- O mapa de fundo precisa de ligação (mosaicos do OpenStreetMap).

### Como foi feito

As regras e o fluxo são meus; o código foi escrito com ajuda de IA (Claude) e revisto com casos
reais.

O histórico de desenvolvimento não é publicado: o projeto nasce de uma ferramenta de uso real e
foi carregado já sem dados sensíveis.
