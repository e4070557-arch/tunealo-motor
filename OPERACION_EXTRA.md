# Operación extra diaria: vídeo rápido de las 21:00 (Madrid)

> **PARRILLA (desde el 26-12-2026): lee antes `PARRILLA.md` y `state/parrilla.json`. Deciden qué se publica y a qué hora, por encima de
> este documento.** Aquí solo valen `multiball` (días de bola) y el corto de las 15:30 cuando la parrilla lo pide. Divulgación, polls largos y rotación antigua: retirados.

> **YouTube (desde el 20-12-2026): lee `YOUTUBE.md` y haz caso a eso por encima de lo que diga este documento.**
> Plan gratuito: Buffer solo admite 1 Short cada 24 h por canal y Windsor 1 subida al día.
> **25, 26 y 27-12-2026: NADA en inglés en este documento.** Esos tres días el hueco de YouTube YouDecide es de «Liftoff» (Despega en
> inglés, `OPERACION_COHETE.md` §6). El vídeo de las 21:00 se hace solo en español; en `history` pon el inglés vacío. Desde el 28-12
> vuelve el inglés con la rotación normal, salvo que el usuario diga otra cosa. El lunes 28 pon en el resumen las visitas de
> los tres Liftoff (la prueba sigue si 2 de 3 pasan de 800).
> Aquí: el vídeo de las 21:00 va a los dos YouTube por Buffer con la hora calculada en `YOUTUBE.md`; el TikTok corto, solo TikTok.

Instrucciones para Claude en la tarea programada de cada mañana. Además del episodio de Tunealo (18:00,
`OPERACION_DIARIA.md`) y del episodio de Reinicio/Reboot (13:00, `OPERACION_REBOOT.md`, otra tarea), cada día sale
**un** vídeo rápido en ES y EN a las 21:00 (participación).

**Desde el 7 de diciembre el hueco de las 13:00 es de Reinicio/Reboot.**
**Desde el 8 de diciembre (petición del usuario) el hueco de las 21:00 alterna `multiball` (la bola que se
multiplica) con un poll, y los polls alternan entre sí: bola → ¿Verdad o mentira? → bola → ¿Qué prefieres? → …
No generes `race`** (la carrera retenía poco en TikTok; su sección se queda solo como referencia).
**Del 17-12 al 30-12-2026 (prueba pedida por el usuario) `divulgacion` sustituye a `verdadmentira`** en el hueco de
las 21:00: bola → divulgación → bola → ¿Qué prefieres? → … Cómo se hace: `DIVULGACION.md`. Desde el 31-12, si el
usuario no ha dicho otra cosa, vuelve la rotación antigua y en el resumen del lunes compara divulgación con los polls.

| hora | hueco | formatos (se alternan) |
|---|---|---|
| ~~13:00~~ | ~~física~~ | ~~`race` ↔ `multiball`~~ (sustituido por Reinicio/Reboot) |
| 15:30 | solo TikTok TuDecides | «¿Qué prefieres?» corto, 1 pregunta (desde el 16-12) |
| 21:00 | física + participación | `multiball` ↔ poll; los polls alternan `divulgacion` (noticia científica 3D, en lugar de `verdadmentira` del 17 al 30-12) ↔ `queprefieres` (¿Qué prefieres? con % inventados) |


**Desde el 16-12-2026 (estadísticas: los polls y la bola son lo que más rinde en YouTube; Junker/Reboot EN no arrancan):**
- La bola de las 21:00 se simula **dos veces, una por idioma** (semilla y tema distintos). Subir el mismo vídeo a los dos
  canales de YouTube hacía que el de TuDecides se quedara en 3-12 visitas (YouTube lo trata como contenido repetido).
- Nuevo hueco **15:30 solo TikTok TuDecides**: un «¿Qué prefieres?» corto de UNA pregunta (≈15-20 s). El del 3-dic de
  13 s fue el vídeo con más comentarios del canal. Ver «TikTok corto» más abajo. Este documento lo hace en la misma
  tarea que el de las 21:00.
- Los huecos EN de las 13:00 y 18:00 de YouTube YouDecide (antes Reboot y Junker) los hace otra tarea con
  `OPERACION_EN.md` (poll y bola solo en inglés), con `slot` `"13:00-en"` y `"18:00-en"` en `history`. Para la rotación
  de las 21:00 cuenta **solo** las entradas con `slot` `"21:00"` (o sin `slot`).

Objetivo del canal: crecer en seguidores y visitas. Reglas que no se negocian:
- **Todo vídeo dura más de 61 s** (para que cuente en TikTok Creator Rewards cuando se desbloquee), salvo el TikTok corto de las 15:30.
- **Cada vídeo es distinto de verdad** (política de YouTube contra contenido repetitivo): circuito nuevo,
  variante nueva, preguntas nuevas. Nunca repitas una pregunta, afirmación o semilla de `state/extra.json`.
- Nada se publica sin pasar la comprobación (`"ok": true`) y sin haber mirado tú el `review.jpg`.
- Si algo falla y no puedes arreglarlo con seguridad, no publiques ese hueco y explícalo al final.

## 0. Entorno
1. `add_repo` (access `push`) de `e4070557-arch/tunealo-motor` y `e4070557-arch/tunealo-videos`; clónalos en
   `/home/claude/` (`tunealo-videos` con `--depth 1 --filter=blob:none`).
2. `pip install --break-system-packages -q sherpa-onnx==2.0.4 num2words==0.5.14 soundfile scipy moderngl`
3. Modelo de voz en `tunealo-motor/models/` (se descarga solo; mira `OPERACION_DIARIA.md`, paso 0.3).
4. Fecha de hoy en Madrid = D. Lee `state/extra.json`. Solo el hueco de las 21:00: si ya hay una entrada
   con `date == D` y ese `slot`, ese hueco ya está hecho: sáltalo.
5. Formato del hueco de las 21:00 (mira las entradas de `history` con `slot` 21:00):
   - si la última fue un poll (`queprefieres` o `verdadmentira`), hoy toca `multiball`;
   - si la última fue `multiball`, hoy toca un poll: el contrario del último poll de ese hueco
     (tras `queprefieres` toca `verdadmentira`, y tras `verdadmentira` toca `queprefieres`).
   - **Del 17 al 30-12-2026**: donde tocaría `verdadmentira` toca `divulgacion` (y tras `divulgacion` toca
     `queprefieres`). `divulgacion` cuenta como poll para esta rotación. Sigue `DIVULGACION.md` (carpeta `divul/dNN`,
     `NN` = `counters.divulgacion` + 1). Si no hay una noticia que cumpla sus reglas, haz `verdadmentira`.
6. Número del vídeo `NN` = siguiente número libre de ese formato (`counters` en `state/extra.json`), dos cifras.
   Semilla del día `DS` = int(D sin guiones) % 100000 (+ NN, para no repetir si se rehace).

## 1. Generar (cada formato, ES y EN; los textos en inglés con nombres sin tildes)

### race → carpeta `race/rNN`
```
python3 engine/race.py race/rNN auto DS          # busca circuito + carrera emocionante, voces, audio
python3 engine/race.py race/rNN stills es        # mira out_es/review.jpg
RACE_NAME_ES=CARRERA_COLORES_NN_es.mp4 python3 engine/race.py race/rNN render es
RACE_NAME_EN=COLOR_RACE_NN_en.mp4      python3 engine/race.py race/rNN render en
```
Si `auto` dice «no race found», prueba `DS+1`. El ganador sale en `race.json` (`order[0]`).

### multiball → carpeta `satisfying/sNN`
**Desde el 25-12-2026 se hace con el motor nuevo `engine/burbujas.py`** (petición del usuario el 24-12: muy satisfactorio, que las
bolas exploten al dividirse con sonido de pompa, animaciones mucho mejores y bolas menos pesadas). `engine/multiball.py` queda
solo como plan B: úsalo únicamente si el nuevo falla y no sabes arreglarlo, y dilo en el resumen.
La bola se hincha, revienta como una pompa (corona de gotas, anillo y «blop» en stereo) y salen dos que crecen con rebote; al llegar a
la meta el aro se rompe y todas explotan en cadena.
**Sin recarga (petición del usuario, 25-12):** en `poly`, `ring`, `blade`, `pegs` y `pincers` la bola explota donde toca y las dos nuevas
aparecen **enfrente, al otro lado del círculo**, siempre de color. `reloj` (salen por el tubo) y `molino` (salen por el portal) no cambian.

**Cada vídeo cambia de escenario** (`ARENA`); el que más tiempo lleve sin usarse y nunca el mismo dos veces seguidas (mira
`details.params.ARENA` en `history`; sin `ARENA` son `ring`). `reloj` tiene prioridad: altérnalo con los demás.
- `reloj`: agujas que empujan las bolas por un canal; explota la que sale por el tubo. `molino`: aspas y dos portales, entra por el
  azul y sale doble por el naranja (si `auto` no encuentra variante, prueba otra semilla).
- `poly`: polígono que gira con lados de pinchos. `ring`: círculo con pinchos. `blade`: sierras. `pegs`: pivotes en órbita.
  `pincers`: pinzas que se abren y cierran.
```
ARENA=<escenario> THEME=<tema>      python3 engine/burbujas.py satisfying/sNN    auto DS            # 1-3 min; si no encuentra variante, otra semilla
ARENA=<escenario> THEME=<otro tema> python3 engine/burbujas.py satisfying/sNN/en auto $((DS+7919))
export MB_TITLE_ES="…" MB_SUB_ES="…" MB_END1_ES="…" MB_NAME_ES=MULTIPLICA_NN_es.mp4                  # y las _EN
python3 engine/burbujas.py satisfying/sNN    stills es      # mira out_es/review.jpg de verdad
python3 engine/burbujas.py satisfying/sNN    render es      # unos 20 min por idioma
python3 engine/burbujas.py satisfying/sNN/en stills en ; python3 engine/burbujas.py satisfying/sNN/en render en
```
- `render` trabaja por tramos: lánzalo con `timeout` de 600 s y **repite la misma orden, con las mismas variables `MB_*`**, hasta que la
  última línea diga `"ok": true`. Cambiar un texto o el motor obliga a repetir todos los tramos: revisa `stills` antes.
- La meta (300, 400 o 500 bolas grandes) está en `sim.json` → `params.CAP`: el título y la descripción tienen que decir ese número.
- El subtítulo por defecto ya explica la regla («TOCA LA SIERRA, EXPLOTA Y SALEN DOS ENFRENTE»); si lo cambias, que se siga entendiendo.
- No hay voz. El sonido (`audio.wav`) lo crea `auto`.
**Una simulación por idioma**: el inglés en `satisfying/sNN/en`, con otra semilla y otro `THEME` (tampoco entre los 3 últimos),
para que los dos canales de YouTube no reciban el mismo vídeo. Mismo `ARENA`. Guarda en `history` los dos (`params` y `params_en`).

### divulgacion → carpeta `divul/dNN`
Todo el procedimiento (elegir y verificar la noticia, guion, escenas 3D, comandos, publicación e historial) está en
`DIVULGACION.md`. Duración 62-68 s; ES en YouTube TuDecides + TikTok TuDecides, EN en YouTube YouDecide.

### queprefieres → carpeta `polls/qpNN`  |  verdadmentira → carpeta `polls/vmNN`
Escribe tú `spec_es.json` y `spec_en.json` copiando la estructura de `polls/qp02/` (queprefieres) o de
`polls/test_tf/spec_es.json` (verdadmentira, `"mode": "tf"`). Claves: `voice` (`M5` en los dos idiomas),
`kokoro_lang` (es / en-us), `output_name` (`QUEPREFIERES_NN_es.mp4`, `WOULDYOURATHER_NN_en.mp4`,
`VERDADOMENTIRA_NN_es.mp4`, `TRUEORFALSE_NN_en.mp4`), `title`, `q_label` («PREGUNTA {n}/7»), `or`,
`fake_note` («*encuesta ficticia» / «*made-up poll» / «*porcentajes ficticios» / «*made-up percentages»),
`intro`, `questions`, `outro`, `end_big`, `end_cta`, `end_follow`.
- **queprefieres**: 6-7 dilemas universales (sin temas de coches; nada sobre política, religión, sexo,
  violencia ni personas reales). Cada pregunta: `q` («Uno. ¿A… o B?» con «…» antes de la B), `A`/`B`
  (`emoji` de un solo carácter, `label` en mayúsculas ≤ 18 caracteres, `sub` opcional), `pa` (porcentaje
  inventado de A; usa varios ajustados 48-55 y algún sorpresa), `r_say` (números en letras) y `r_cap` (con cifras).
- **verdadmentira**: exactamente 5 afirmaciones **comprobadas** (con 7 el vídeo pasa de 90 s y se pierde retención; objetivo 61-80 s) (datos curiosos de ciencia, animales, historia,
  geografía…; si dudas de un dato, no lo uses). Mezcla verdades y mentiras (2-3 de cada). Cada una: `q`
  («Uno. <afirmación> ¿Verdad… o mentira?»), `statement` (la afirmación, ≤ 70 caracteres), `answer` ("A" si
  es verdad, "B" si es mentira), `A` = {"emoji":"👍","label":"VERDAD"/"TRUE"}, `B` = {"emoji":"👎",
  "label":"MENTIRA"/"FALSE"}, `pa` (% inventado que dijo VERDAD; a menudo que la mayoría falle), `r_say`
  («¡Verdad! / ¡Mentira!» + explicación corta y cierta) y `r_cap`.
- Mismo contenido en ES y EN (adaptación natural, no literal).
```
python3 engine/wyr.py polls/XXNN es voice   # mira la duración: si avisa de < 61 s, añade una pregunta
python3 engine/wyr.py polls/XXNN en voice
python3 engine/wyr.py polls/XXNN es stills  # mira out_es/review.jpg y opening_es.jpg; "opening_ok" tiene que ser true
python3 engine/wyr.py polls/XXNN en stills  # idem en inglés
python3 engine/wyr.py polls/XXNN es render
python3 engine/wyr.py polls/XXNN en render
```

### TikTok corto (15:30, solo TikTok TuDecides) → carpeta `polls/qcNN`
Un «¿Qué prefieres?» de **una sola pregunta**, solo en español, para TikTok TuDecides (no va a YouTube: no gasta los
3 huecos diarios). Copia la estructura de un `queprefieres` (`spec_es.json`) con:
- `output_name` `QPCORTO_NN_es.mp4`, `theme` y `intro.layout` según las reglas de variedad de abajo.
- `intro.say` de 4-8 palabras que ya sea el reto («Solo uno. Elige rápido.»), `questions` con **una** pregunta muy
  polarizante y universal (nada que esté en el historial de `queprefieres` ni de `qc`), `pa` ajustado 45-55,
  `outro` corto que pida comentar la letra («Escribe A o B 👇»). Sin `end_follow` largo.
- Duración 13-22 s (ignora el aviso de «under 61 s» de `voice`; solo en este formato).
```
python3 engine/wyr.py polls/qcNN es voice
python3 engine/wyr.py polls/qcNN es stills   # opening_ok tiene que ser true
python3 engine/wyr.py polls/qcNN es render
```
Sube el mp4 a `tunealo-videos/polls/` y prográmalo en Buffer solo en TikTok TuDecides a las **15:30** de hoy, con
pie corto y pregunta («¿A o B? Solo puedes elegir uno 👇 #queprefieres #dilemas #encuesta»). Si TikTok TuDecides no
está conectado en Buffer, dáselo al usuario (enlace + texto). Entrada en `history`: `format` `"qc"`, `slot` `"15:30"`.

### Revisión (todos los formatos)
Mira `review.jpg` antes de renderizar: textos cortados, solapes, nada importante por debajo de y=1500 ni pegado
al borde derecho. Corrige el spec o los textos y vuelve a sacar stills si hace falta.

## Variedad (para no perder alcance en el Para ti)
TikTok rompe a propósito los patrones repetitivos y la gente pasa antes de un vídeo que se parece al anterior. Por eso
cada vídeo cambia **aspecto, gancho y sonido**:
- **Tema visual** (`engine/themes.py`: neon, sunset, ocean, candy, forest, space, retro): cambia fondo, colores de A/B,
  tipografía de títulos, dibujo de fondo y tonalidad de la música/efectos. Elige uno que **no** esté entre los 3 últimos
  `theme` de `history`. Polls: clave `"theme"` en los dos specs. Race y multiball: variable `THEME=<nombre>` en los pasos
  `auto`/`sim` (queda guardado y el render lo usa).
- **Arranque nunca igual, en texto y en imagen** (regla de todos los vídeos del canal; lo vigila
  `tools/check_opening.py`: `voice` no genera la voz y `render` no renderiza si falla):
  - `intro.say` no puede empezar con las mismas tres palabras que el de ningún poll anterior (nada de abrir siempre
    con «¿Verdad o mentira?» / «¿Qué prefieres?»: dilo después o de otra forma), y ni `intro.say` ni la primera
    pregunta pueden repetir literalmente las de otro poll.
  - `intro.layout` (composición de la intro: `cards` tarjetas A/B giradas, `stack` texto arriba + emoji gigante +
    tarjetas abajo, `split` pantalla partida en diagonal con los colores A/B, `spotlight` escenario oscuro con foco
    y texto que se escribe solo, `rings` anillos A/B concéntricos alrededor del emoji, desde el 19-12; `bands` dos franjas horizontales A arriba y B abajo con el texto grande entre ellas, desde el 23-12; `burst` rayos A/B girando con el emoji en un disco y el texto en una tira inclinada, desde el 25-12) + `theme`: la pareja no puede repetir la de ninguno de los 7 polls anteriores. Elige
    el `layout` que más tiempo lleve sin usarse (los polls sin `layout` son `cards`) y ponlo igual en los dos specs.
  - `stills` imprime `opening_ok`: compara los primeros 3 s con los de todos los polls anteriores
    (`opening_LANG.npy`, diferencia mínima 0,10). Si sale `false`, cambia `layout`, `theme`, `intro.emoji` o los
    textos de la intro y repite. Saca `stills` en los dos idiomas y mira también `opening_LANG.jpg`.
    Sube `opening_LANG.npy/.jpg` con el commit de `tunealo-motor`.
- **Gancho de los 2 primeros segundos**: título y subtítulo nuevos cada día, distintos de los de los últimos 7 días
  (`RACE_TITLE_ES/EN`, `RACE_SUB_ES/EN`, `MB_TITLE_*`, `MB_SUB_*`; en polls `title`, `intro.big`, `intro.small` y
  `intro.emoji`). Frases cortas que planteen un reto o una pregunta («¿Tu color sobrevive al embudo?», «Solo el 3 %
  acierta las 5», «¿Llegará a 2.000?»).
- **Duración**: 61-75 s. queprefieres 6 preguntas; verdadmentira 5 afirmaciones; multiball más de 61 s (compruébalo en el `ffprobe`).
- **multiball no pasa por `tools/check_opening.py`** (no tiene voz ni intro de texto): su arranque cambia con un
  `ARENA` distinto del último multiball, un `THEME` que no esté entre los 3 últimos de `history` y un título
  (`MB_TITLE_*`) y subtítulo nuevos, distintos de los de los últimos 7 días. Mira el primer fotograma en `review.jpg`
  y compáralo con el del último multiball antes de renderizar.
- Nunca subas dos veces el mismo archivo a la misma cuenta.
- Guarda en `history` el `theme`, el `layout` de la intro y los títulos usados.

## Textos de publicación (descubrimiento por búsqueda)
- Primera línea con palabras que la gente busca (p. ej. «carrera de canicas», «quiz de cultura general», «test de
  personalidad», «física satisfactoria») + la pregunta para comentar.
- 3-5 hashtags del nicho (#carreradecanicas #quiz #curiosidades #satisfying…). **No uses #fyp, #parati ni #viral**:
  no ayudan y diluyen el tema del vídeo.
- **`isAiGenerated: false` en todos los TikTok** (decisión del usuario, 29-12): las normas de TikTok eximen los estilos artísticos (dibujos) y la voz TTS genérica. Vuelve a `true` solo si un vídeo muestra personas o escenas que parezcan reales o imita la voz de alguien conocido. YouTube no cambia.

## 2. Subir y programar
1. Copia los mp4 a `tunealo-videos/<race|satisfying|polls>/`, commit y push. Comprueba con `curl -sIL` que la URL
   `https://raw.githubusercontent.com/e4070557-arch/tunealo-videos/main/<carpeta>/<archivo>` da 200.
2. Límite de YouTube por Buffer: **3 publicaciones al día por canal**. Con `list_posts` mira cuántas hay ya hoy
   (enviadas o programadas) en cada canal de YouTube; cuenta también la de Reinicio/Reboot de las 13:00 y la de Tunealo
   de las 18:00 aunque aún no estén programadas. Si no cabe, no programes ese YouTube y dilo al final.
3. Buffer (org `6b115f52f9879938bc2f334e`), `create_post`, `mode: customScheduled`, `schedulingType: automatic`,
   `dueAt` = hoy a las 13:00 o 21:00 con el desfase de Madrid (`get_account.currentTime`):
   - TikTok: con `list_channels` mira qué cuentas de TikTok hay en Buffer y programa en las que estén: TikTok TuDecides
     (@tudecides01011, canal `6b12a7bf8541f09ecb41cb38`, conectado el 4-dic) → vídeo ES; TikTok YouDecide (@plantillasexcel.es, antes `6b1162c58541f09ecb2f251c`) → vídeo EN.
     Texto = gancho + petición de comentario + 3-4 hashtags; `metadata.tiktok = {title, isAiGenerated: false}`.
   - YouTube TuDecides (ES) `6b1162e68541f09ecb2f266b`: vídeo ES; `metadata.youtube = {type: short, title,
     categoryId: "24", madeForKids: false, privacy: public, isAiGenerated: true}`.
   - YouTube YouDecide (EN) `6b1163008541f09ecb2f2750`: vídeo EN, igual.
   Títulos distintos cada día (no copies los de `history`). Si Buffer da error, no reintentes en bucle.
4. Solo si TikTok TuDecides **no** está conectado en Buffer, lo sube el usuario a mano: en el mensaje final, enlace del vídeo ES y texto listo para
   pegar de cada hueco, con la hora a la que toca.

## 3. Cerrar
Añade a `state/extra.json` → `history` una entrada por hueco hecho:
`{date, slot, format, folder, nn, titles{es,en}, urls{es,en}, buffer_ids[], details}` donde `details` guarda lo
necesario para no repetir: preguntas/afirmaciones (ES) en polls, `course_seed`/`seed`/ganador en race, `params`
y `seed` en multiball (los `params` ya incluyen `ARENA` y su variante). Sube `counters[format]`. Commit y push de `tunealo-motor` (sin mp4 ni `out_*`).

Mensaje final (y notificación) corto: qué formato salió en cada hueco, enlaces, qué quedó programado en Buffer
(y qué no, y por qué) y los dos textos para el TikTok ES.
Una vez por semana (lunes): guarda en `state/metrics.json` (lista `weekly`) seguidores de cada TikTok, suscriptores de
cada YouTube y visitas de la semana (Windsor: `tiktok_organic` `total_followers_count`; `youtube` `subscriber_count`,
`views`), y añade 3-4 líneas con lo que dice Windsor de la semana anterior: qué formato tuvo más
likes, comentarios y tiempo medio de visualización por vídeo, para ajustar la rotación.
