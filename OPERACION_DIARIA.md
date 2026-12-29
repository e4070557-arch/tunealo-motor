# Operación diaria: Tunealo (ES) / Junker (EN)

> **ARRANQUE «ASÍ ERA / ASÍ ESTÁ» (desde el cap. 24, petición del usuario el 25-12). Manda sobre la «apertura en frío» y el «gancho en el primer
> segundo» de §2 y de los avisos de abajo.** Los arranques misteriosos («Algo late debajo de esta lona») no los entiende quien llega nuevo. Ahora:
> 1. **0-1,7 s:** el coche del día 1 (`BASE`), entero en pantalla, con el rótulo «DÍA 1». Frase de 8 palabras como mucho que diga que así era.
> 2. **1,7-3,5 s:** el mismo encuadre con el coche de hoy (`spec.car.after`), rótulo «AHORA», destello e `impact`. El cambio se entiende sin sonido.
> 3. **3,5-8 s:** la regla en una frase («En cada capítulo, vosotros elegís una pieza… y Leo la monta»), con 4-5 piezas cambiando a golpes y su nombre.
> 4. **Antes del segundo 9:** «Hoy…» y lo que se juega hoy. Después, el giro, «Vosotros elegisteis…», la subasta y el dinero, y el resto como siempre.
>    El recuento de día y presupuesto y el resumen antiguo ya no van delante: el día se ve en la chapa y el dinero se dice más tarde, en una frase corta.
>
> Los planos 1 y 2 van sin cabecera (`hud:false`) y con el coche sin cortar por los lados. Ejemplo que funciona: `examples/arranque_antes_ahora/` (míralo).
> **La idea es fija, pero cada día cambian las palabras y la imagen** (`tools/check_opening.py` sigue mandando; pon el lugar y la transición en `bg` y `cam`):
>
> | cap. | primera frase | dónde y cómo cambia |
> |---|---|---|
> | 24 | Este era el coche el primer día. | taller, tres cuartos, corte con destello |
> | 25 | Mirad cómo llegó este coche al taller. | calle de tarde, una farola pasa por delante y ya es otro |
> | 26 | Nadie quería subirse a esta chatarra. | plató, de frente, media pantalla cada uno y la línea lo barre |
> | 27 | Oxidado, abollado y con un faro colgando. | taller a oscuras: se apaga la luz y al encenderse es el de hoy |
> | 28 | De esto… a esto, en veintiocho días. | plató, la peana gira media vuelta y vuelve cambiado |
> | 29 | Hace un mes, este coche daba pena. | calle de noche, de lado, entra en un túnel de luz y sale distinto |
> | 30 | ¿Os acordáis de cómo era este coche? | la subasta, bajo la lona o los focos que haya elegido la audiencia |
>
> Si una frase no encaja con el guion de ese día, cámbiala, pero que diga lo mismo: así era.

> **PARRILLA (desde el 26-12-2026): lee antes `PARRILLA.md` y `state/parrilla.json`. Deciden qué se publica y a qué hora, por encima de
> este documento.** **El día 30 (1-1-2027) SÍ se hace:** es el final, la subasta, dirigido con el motor 3D (`subasta()`, `person` leo/marta/bruno). Sin voto: en lugar de las dos palabras y el cierre fijo, cierra la historia y pregunta qué coche rehacen después. `prepare_day.py` puede no estar pensado para un día sin voto: si falla, arréglalo o escribe el spec a mano con el coche final. El coche se vende por encima de los 10.000 dólares; el precio es ficción y la voz no dice que nadie haya pujado de verdad. Después del 30, nada más.

> **MOTOR 3D (desde el 23-12-2026, petición del usuario): los episodios se dirigen plano a plano con `motor3d/`.**
> Lee `DIRECCION_3D.md` y `examples/ep20_3d/shots.js`. Cambia lo siguiente de este documento y nada más:
> - **Hora de la tarea: 15:37** (antes 17:03), porque el render tarda ~35 min. Los votos se cuentan al empezar.
> - §2: el guion (`phrases`) se escribe igual. La tabla de `scenes`, los props y las zonas seguras antiguas ya no se usan:
>   `scenes` es el guion gráfico (una entrada por plano) y el montaje va en `episodes/epNN/shots.js`.
> - §3: `voice` igual que siempre; en lugar de `engine/episode.py … stills|render` usa `motor3d/render.py … stills`,
>   `opening` (tiene que dar `"opening_ok": true`) y `render 540` repetido hasta `"ok": true`.
> - **Plan B:** si a las **17:15** el render 3D no ha empezado o falla algo que no sabes arreglar, no dejes el día sin
>   episodio: escribe `scenes` con el formato antiguo (tabla de §2) y usa `engine/episode.py … stills` y `render`
>   (~10 min). Dilo en el resumen, con el error. Si a las 17:55 sigue renderizando en 3D y va bien, termina y programa
>   TikTok y YouTube para 10 minutos después de acabar.
> - §5: sube también `shots.js` (los `out3d_*` no) y cualquier mejora útil de `motor3d/`.

> **YouTube (desde el 20-12-2026): lee `YOUTUBE.md` y haz caso a eso por encima de lo que diga este documento.**
> Plan gratuito: Buffer solo admite 1 Short cada 24 h por canal y Windsor 1 subida al día.
> Aquí: Tunealo va a YouTube TuDecides por **Windsor** (no por Buffer); TikTok sigue por Buffer.

> **Desde el 16-12-2026 (petición del usuario, según las estadísticas): solo ESPAÑOL.** Junker (EN) queda en pausa:
> no cuentes votos en inglés, no generes `spec_en`, no renderices ni publiques nada en YouDecide. Ese hueco de
> YouTube YouDecide lo usa ahora `OPERACION_EN.md`. Donde este documento diga «cada idioma» o «ES y EN», haz solo ES.
> **Episodios más cortos:** 150-160 palabras, voz de 61,5-66 s (antes 190-220 palabras y 75-90 s: la gente se iba a los
> 5-7 s). **Gancho en el primer segundo:** la primera frase (≤ 8 palabras) es lo más sorprendente o raro del episodio,
> nunca contexto («Día…», «Leo…»); en pantalla, la primera escena ya enseña esa acción.

Instrucciones para Claude en la tarea programada de cada día (17:03, hora de Madrid).
Los episodios se publican a las **18:00 (Europe/Madrid)**. La historia está en `bible.json`
(generado por `tools/make_bible.py`) y en el documento «Tunealo / Junker — Biblia de la temporada 1».

Si algo falla y no puedes arreglarlo con seguridad: **no publiques nada**. Avisa al usuario
(mensaje final + notificación) con qué ha fallado y en qué paso.

## 0. Preparar el entorno
1. Añade los dos repos con permiso de escritura (`add_repo`, access `push`):
   `e4070557-arch/tunealo-motor` y `e4070557-arch/tunealo-videos`. Clónalos en `/home/claude/`.
   En `tunealo-videos` usa `git clone --depth 1 --filter=blob:none` (guarda vídeos de días anteriores).
2. `pip install --break-system-packages -q sherpa-onnx==2.0.4 num2words==0.5.14 soundfile moderngl` (moderngl: escenarios 3D por OpenGL software, sin GPU)
3. Voz (desde el 23-12-2026, petición del usuario): **M5 de Supertonic 3** en español y en inglés, en todos los capítulos de Tunealo hasta la subasta
   (los demás formatos siguen `PARRILLA.md`, «Voz»)
   (antes Alex/Adam de Kokoro). La genera `engine/tts.py`, que descarga solo los modelos en `models/` la primera vez.
   - En los specs: `"voice": "M5"`. No uses ya `em_alex` ni `am_adam`.
   - Cada frase se comprueba con un transcriptor y se repite si no se entiende. Si `voice` imprime `REVISAR dicción`,
     mira si es solo un nombre propio o una cifra; si se entiende otra cosa, cambia esas palabras y repite `voice`.
   - M5 habla más despacio que Alex: por eso los guiones llevan menos palabras. No subas `speed` para compensar.
4. Día de hoy: `N = state_es.json.day_published + 1` (debe coincidir con EN).
   Si `history[-1].date` es la fecha de hoy en Madrid, el episodio de hoy ya salió: no hagas nada y
   termina con una línea («Hoy ya hay episodio publicado»).
   Si `N >= 30`: no hagas nada automático; avisa al usuario de que toca la subasta (necesita plantilla especial).

## 1. Votos y presupuesto (Windsor.ai, conector «Windsor.ai for Social Media»)
Para cada idioma (`es`, `en`), el episodio que cierra la votación es la última entrada de `state_LANG.history`.
- IDs de vídeo: si `tiktok_id` / `youtube_id` son null, búscalos con `get_data` por título
  (`tiktok_organic`: `video_id, video_caption, account_name`; `youtube`: `video, video_title, channel_title`;
  `date_preset: last_7dT`). El título está en `history[-1].title`. Guárdalos en el estado.
- Comentarios (`date_preset: last_7dT`):
  - TikTok: `account_name, comment_video_id, comment_text, comment_username`, filtro `comment_video_id eq <id>`.
  - YouTube: `channel_title, comment_video_id, comment_text, comment_author`, filtro `comment_video_id eq <id>`.
  Escribe `comments_LANG.json` = `[{"text","user","platform"}]` y ejecuta
  `python3 tools/count_votes.py LANG N-1 comments_LANG.json` → JSON de votos.
  Sin votos o empate → decide Leo (lo hace el script).
- Presupuesto: TikTok `total_followers_count` + YouTube `subscriber_count` de ese idioma.
  ES = TikTok TuDecides (@tudecides01011) + YouTube TuDecides. EN = TikTok YouDecide (@plantillasexcel.es) + YouTube YouDecide.
- `python3 tools/prepare_day.py LANG N BUDGET 'VOTOS_JSON'` → crea `episodes/epNN/spec_LANG.json`
  e imprime el `brief` (giro del día, ganador, opciones de hoy, presupuesto).

## 2. Escribir el guion (`phrases`) y el montaje (`scenes`) en cada spec
Formato obligatorio (el mismo en los dos idiomas; el inglés es una adaptación natural, no literal):
- Narrador único en tercera persona, sin diálogos. Frases cortas; cada elemento de `phrases` es un tramo
  de voz (se genera por separado y entre tramos hay pausa). Usa «…» para suspense.
- 150-160 palabras (61,5-66 s; desde el 16-12). **El vídeo tiene que pasar de 61 s** (TikTok Creator Rewards no paga vídeos de menos de
  1 minuto): tras generar la voz mira `duration` en `timing_LANG.json`; si es menor de 61,5 s, alarga el desarrollo con
  una o dos frases y vuelve a generarla. Números escritos con letras («dieciséis dólares», «sixteen dollars»).
- **El arranque no se repite nunca, ni en texto ni en imagen** (para que TikTok y YouTube no lo traten como el mismo
  vídeo). Es una regla de todos los vídeos del canal (también Reinicio/Reboot y los de las 21:00). Lo vigila `tools/check_opening.py`: `voice` no genera la voz y `render` no genera el vídeo si el arranque se
  parece al de cualquier episodio anterior. Si salta, cambia el arranque; no lo esquives.
- Orden: 1) **apertura en frío** (`phrases[0]`): una frase distinta cada día que mete al espectador en plena acción
  del día (el giro, un sonido, una pregunta, una imagen rara, un número…), escrita para ese episodio. Nunca
  «Día N de treinta…», nunca la misma estructura que los días anteriores (no puede empezar con las mismas tres
  palabras que ningún `phrases[0]` anterior). 2) en la 2.ª-3.ª frase, el día, los días que quedan y el presupuesto
  («uno por cada seguidor» / «one for every follower»), con palabras distintas cada día. 3) resumen de 1-2 frases
  para quien llega nuevo (el abuelo, la chatarra, los diez mil dólares de la subasta), **reescrito cada día**: las
  frases del arranque (las primeras ~35 palabras) no pueden repetir literalmente ninguna del arranque de un episodio
  anterior.
  4) «Vosotros elegisteis…» / «You chose…»
  (si `winner.by` es `leo`: «Ayer nadie votó… así que Leo eligió…»; si `tie`: «Hubo empate… así que decidió
  Leo…») y cómo queda la pieza. 5) desarrollo con el giro del día (`brief.twist`). 6) la decisión entre las
  dos palabras de `options`. 7) cierre EXACTO, en dos tramos:
  ES «Escribe X o Y en los comentarios.» + «Aprovecha ahora que hay pocos votos: tu voto puede decidir la historia.»
  EN «Comment X or Y below.» + «Get in now while there are few votes: your vote could decide the story.»
  8) una frase gancho para mañana (usa el giro del día N+1 de la biblia, sin destriparlo).
- **Arranque visual distinto cada día**: `scenes[0]` nunca es `intro`; es una escena de la acción del día (`beat`
  o `interior`) con su fondo, cámara, coche, personajes y props, y su combinación (tipo, `bg`, `cam`) no puede
  repetir la primera escena de ninguno de los 7 días anteriores. Varía también lo demás (zoom con `cam_from`/`cam_to`,
  props, `dark`, personaje y pose). La `intro` (chapas de día y dinero) va después, en el tramo del día/presupuesto
  (`at` 1 o 2), y también se varía: `bg`, `cam_from`/`cam`, `car` (before/after), `x`, `pose`, `expr`, `day_at`,
  `day_xy`, `money_xy`.
- Las dos palabras de voto, tal cual y en mayúsculas en el tramo del cierre.

`scenes`: lista en orden; cada escena empieza en el tramo `at` (índice en `phrases`). Tipos:
| type | qué hace | parámetros útiles |
|---|---|---|
| `intro` | chapas de día y dinero sobre Leo y el coche (nunca la primera escena) | `bg`, `cam_from`, `cam`, `car`, `x`, `pose`, `expr`, `day_at`/`day_word`, `day_xy`, `money_at`/`money_word` (palabra o índice), `money_xy` |
| `recap` | antes (día 1) / hoy | — (sáltala el día 2) |
| `chosen` | sello del ganador y el coche cambia de antes a después | `swap_at`, `swap_word`, `swap_delay`, `cam` |
| `beat` | escena libre de historia | `bg` (workshop, street, night, auction), `cam` (wide, left, right, push, front, rear, wheel, door, roof, glass, underside, side), `cam_from`, `cam_to`+`cam_to_at`, `car` (after/before/none), `car_patch`, `chars` [{who: leo/bruno/marta/abuelo, x, s, pose, expr, look, enter_at, from, pose_at, pose2, expr2}], `props`, `dark` |
| `interior` | dentro del coche, guantera | `open_at`, `props` |
| `options` | paneles A/B con el coche de cada opción | `a_at`/`a_word`, `b_at`/`b_word` |
| `vote` | tarjetas A/B y «¡VOTA EN COMENTARIOS!» | — |
| `end` | foco sobre el coche, mini tarjetas A/B | `props` (por defecto un «?») |

Props (`props` en `beat`, `interior`, `end`; `at`/`word` = cuándo aparecen; `x`,`y` en píxeles de pantalla):
`badge` (text, color), `stamp` (text, small, color), `banner` (text), `note`/`letter` (text, sig; se escribe sola),
`polaroid` (year), `key` (llave del 7), `locker` (taquilla metálica con número: num, s; `shelf: true` = una estantería se desliza y la descubre, `shelf_dir` -1 izquierda / 1 derecha), `phone` (text, sub), `money` (text), `plate` (text), `question`, `exclaim`,
`rain`, `flash`, `smokecloud`.
Poses: stand, hips, point, shrug, think, hold, head (manos a la cabeza), cheer, phone, wave, coffee.
Expresiones: neutral, happy, sad, worried, surprised, thinking, confused, grimace, tired, sleepy.
Zonas seguras: nada importante por encima de y=400 (cabecera) ni por debajo de y=1290 (subtítulos en y≈1360),
ni pegado al borde derecho (x>960). El cartel del taller ocupa x 100-500, y 490-610 en plano `wide`.
Ejemplo completo: `examples/ep02_ensayo/spec_es.json` (su arranque es el antiguo, fijo: no copies sus primeras frases ni `scenes[0]`).

## 3. Voz, revisión y render (por idioma)
```
python3 engine/episode.py episodes/epNN LANG voice     # voz M5 (Supertonic)
python3 engine/episode.py episodes/epNN LANG stills    # -> episodes/epNN/out_LANG/review.jpg
```
- `voice` comprueba antes el arranque de texto y la primera escena; si falla, imprime los problemas y no genera nada.
- `voice` imprime `boundaries without pause`: debe ser `[]`.
- `stills` imprime también `opening_ok`: renderiza los primeros 3 s, los guarda en `opening_LANG.npy/.jpg` y los
  compara con los de todos los episodios anteriores (sin cabecera ni subtítulos; diferencia mínima 0,10). Si sale
  `false`, cambia la primera escena (fondo, cámara, props, personajes) y repite `stills`. `render` hace la misma
  comprobación y se niega a renderizar si falla. Sube `opening_LANG.npy` y `opening_LANG.jpg` con el commit del día.
- Abre `review.jpg` y revísalo: textos cortados, solapes con la cabecera o los subtítulos, props tapando caras,
  coche equivocado. Corrige el spec y repite `stills` hasta que esté bien.
```
python3 engine/episode.py episodes/epNN LANG render    # escenas + mp4 final + comprobación ffprobe
```
- La última línea debe ser `"ok": true` (H.264 yuv420p 1080x1920 30 fps, AAC, <50 MB, duración = audio).

## 4. Subir y programar
1. Copia `CHATARRA_epNN_es.mp4` y `JUNKER_epNN_en.mp4` a `tunealo-videos/epNN/`, commit y push.
   URL pública: `https://raw.githubusercontent.com/e4070557-arch/tunealo-videos/main/epNN/<archivo>`.
   Comprueba con `curl -sIL` que da 200 antes de usarla.
2. Títulos (únicos, con el número): ES «Tunealo -- CAP N -- <gancho corto>», EN «Junker -- Episode N -- <hook>».
3. Buffer (organización «My organization», id `6b115f52f9879938bc2f334e`), `create_post` con
   `mode: customScheduled`, `dueAt` = hoy 18:00 con el desfase de Madrid (mira `get_account.currentTime`),
   `schedulingType: automatic`, el vídeo en `assets`:
   - TikTok: con `list_channels` mira qué cuentas de TikTok hay conectadas en Buffer y programa en las que estén:
     TikTok TuDecides (@tudecides01011, canal `6b12a7bf8541f09ecb41cb38`) → vídeo ES, texto = título + «Escribe X o Y 👇» + 3-4 hashtags del nicho
     (#tuning #coches #serie #tudecides; nunca #fyp, #parati ni #viral);
     TikTok YouDecide (@plantillasexcel.es, antes canal `6b1162c58541f09ecb2f251c`) → vídeo EN, texto = título +
     «Comment X or Y 👇» + 3-4 hashtags. En ambos `metadata.tiktok = {title, isAiGenerated: false}`.
   - YouTube TuDecides (ES), canal `6b1162e68541f09ecb2f266b`: vídeo ES;
     `metadata.youtube = {type: short, title, categoryId: "24", madeForKids: false, privacy: public, isAiGenerated: true}`.
   - YouTube YouDecide (EN), canal `6b1163008541f09ecb2f2750`: vídeo EN, igual que el anterior.
   Si Buffer devuelve error, no reintentes en bucle: avisa al usuario.
4. Solo si TikTok TuDecides **no** está conectado en Buffer, lo publica el usuario a mano: dale en el mensaje final el enlace del vídeo ES y el texto
   listo para pegar (título + «Escribe X o Y 👇» + hashtags), y recuérdale que es a las 18:00.

## 5. Cerrar el día
```
python3 tools/commit_day.py es N "<título ES>" <url ES>
python3 tools/commit_day.py en N "<título EN>" <url EN>
```
Commit y push de `tunealo-motor` (specs, timing, audio y estado; los mp4 y `out_*` no).
Mensaje final (y notificación): votos de ayer y ganador en cada idioma, presupuesto, enlaces, qué queda
programado en Buffer y el texto para el TikTok ES.
