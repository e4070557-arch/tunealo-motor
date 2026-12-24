# Operación diaria: Reinicio (ES) / Reboot (EN)

> **SERIE CANCELADA por el usuario el 24-12-2026, tras el episodio 18. No generes ni publiques ningún episodio más.**
> El hueco de las 13:00 es de «Despega»: `OPERACION_COHETE.md`.

> **YouTube (desde el 20-12-2026): lee `YOUTUBE.md` y haz caso a eso por encima de lo que diga este documento.**
> Plan gratuito: Buffer solo admite 1 Short cada 24 h por canal y Windsor 1 subida al día.
> Aquí: Reinicio **no va a YouTube**; solo TikTok TuDecides por Buffer.

> **Desde el 16-12-2026 (petición del usuario, según las estadísticas): solo ESPAÑOL.** Reboot (EN) queda en pausa:
> no cuentes votos en inglés, no generes `spec_en`, no renderices ni publiques nada en YouDecide. Ese hueco de
> YouTube YouDecide lo usa ahora `OPERACION_EN.md`. Donde este documento diga «cada idioma» o «ES y EN», haz solo ES.
> **Episodios más cortos:** 150-160 palabras, voz de 61,5-66 s (antes 190-220 palabras y 75-90 s: la gente se iba a los
> 5-7 s). **Gancho en el primer segundo:** la primera frase (≤ 8 palabras) es lo más sorprendente o raro del episodio,
> nunca contexto («Daniel despierta…», el resumen); en pantalla, la primera escena ya enseña esa acción.

Instrucciones para Claude en la tarea programada de cada día (11:47, hora de Madrid). El episodio se publica a las
**13:00 (Europe/Madrid)** en los dos idiomas. Sustituye al hueco de física de las 13:00 (carrera / bola).
Historia y reglas: `reboot/bible.json`. Formato del spec y escenas: `reboot/SPEC.md`. Motor: `reboot/episode.py`.

Si algo falla y no puedes arreglarlo con seguridad: **no publiques nada**. Avisa (mensaje final + notificación) de qué
falló y en qué paso.

## 0. Entorno
1. `add_repo` (access `push`) de `e4070557-arch/tunealo-motor` y `e4070557-arch/tunealo-videos`; clónalos en
   `/home/claude/` (`tunealo-videos` con `--depth 1 --filter=blob:none`).
2. `pip install --break-system-packages -q sherpa-onnx==2.0.4 num2words==0.5.14 soundfile moderngl` (moderngl: escenarios 3D por OpenGL software, sin GPU)
3. Modelo de voz en `tunealo-motor/models/` (se descarga solo; mira `OPERACION_DIARIA.md`, paso 0.3).
4. `N = state/reboot_es.json.ep_published + 1` (igual en EN). Si `history[-1].date` es hoy en Madrid, ya salió:
   termina con una línea. Si `N > 20` (`season_length`), no generes nada: avisa de que la temporada terminó.

## 1. Votos y seguidores (Windsor.ai for Social Media)
Solo si `N > 1`. Para cada idioma, el episodio que cierra la votación es `history[-1]`:
- IDs de vídeo: si `tiktok_id` / `youtube_id` son null, búscalos por título con `get_data`
  (`tiktok_organic`: `video_id, video_caption, account_name`; `youtube`: `video, video_title, channel_title`;
  `date_preset: last_7dT`) y guárdalos en el estado.
- Comentarios de ese vídeo (`date_preset: last_7dT`), igual que en `OPERACION_DIARIA.md` §1 →
  `comments_LANG.json` = `[{"text","user","platform"}]` → `python3 tools/reboot_tools.py votes LANG comments_LANG.json`.
- Seguidores del idioma: TikTok `total_followers_count` + YouTube `subscriber_count`
  (ES = TikTok TuDecides + YouTube TuDecides; EN = YouTube YouDecide + TikTok YouDecide si publica).
- `python3 tools/reboot_tools.py prepare LANG N SEGUIDORES 'VOTOS_JSON'` (con N = 1: `'' ` como votos)
  → crea/actualiza `reboot/episodes/epNN/spec_LANG.json` e imprime el `brief`.

## 2. Guion y montaje
- **Episodios 1-3 ya tienen borrador** (`spec_LANG.json` con `draft`). Úsalo si el ganador coincide con el que da por hecho
  (`draft`); si no, reescribe lo necesario siguiendo la biblia (el `twist_today` ya explica la variante). Si nadie votó o
  hubo empate, cambia «Vosotros elegisteis…» por «Esta vez decidió el bucle…» / «This time, the loop decided…» y el
  `chose` de `texts` por «DECIDIÓ EL BUCLE» / «THE LOOP DECIDED». Borra la clave `draft` al terminar.
- **Episodios nuevos (4+)**: escribe `phrases` y `scenes` desde cero, con este formato (igual en los dos idiomas; el
  inglés es una adaptación natural):
  1. **Apertura en frío, distinta cada día** (regla de todos los vídeos del canal, para que TikTok y YouTube no los
     traten como el mismo vídeo): una frase que mete al espectador en plena escena del giro de hoy (un objeto, un
     sonido, una pregunta, algo imposible…). Nunca «Siete y catorce…» ni las mismas tres primeras palabras que otro
     episodio. El motivo del bucle (las siete y catorce, el martes uno de diciembre, la vez N+1) va después, en la 2.ª-3.ª
     frase y dicho cada día de otra forma.
  2. Resumen de 2-3 frases para quien llega nuevo (el bucle, las desapariciones, lo último importante), **reescrito
     cada día**: ninguna frase de las primeras ~35 palabras puede repetir literalmente una del arranque de otro episodio.
  3. «Vosotros elegisteis…» / «You chose…» con la palabra ganadora (o «Esta vez decidió el bucle…», «Hubo empate…»).
  4. Desarrollo con el `twist_today` (sin contradecir lo ya contado en episodios anteriores: lee sus specs).
  5. Si toca (mínimo un episodio de cada dos), una frase de la mecánica de seguidores con la cifra real: «Ya sois
     X recuerdos de Marcos. Si llegamos a META…» + escena `memories`.
  6. La decisión entre las dos palabras de `options_today`.
  7. Cierre EXACTO en dos tramos: ES «Escribe X o Y en los comentarios.» + «Aprovecha ahora que hay pocos votos: tu voto
     puede decidir la historia.» / EN «Comment X or Y below.» + «Get in now while there are few votes: your vote could
     decide the story.»
  8. Gancho para mañana (inspirado en `twist_tomorrow`, sin destriparlo).
  150-160 palabras (desde el 16-12). **Más de 61,5 s de voz y menos de 67 s**: si `voice` avisa de que es más corto, añade una o dos frases al desarrollo.
- Escenas: **la primera es una escena de la acción de hoy** (`beat` u otra del giro), con una combinación (tipo, `bg`)
  que no repita la primera escena de ninguno de los 7 episodios anteriores; después `wake` (`badge` «× N+1»), `loop`
  o `recap`, `voted`, luego 4-6 `beat` con los escenarios y
  personajes del giro, `memories` si toca, `choice` y termina con `sleep` o `threat`. Un cambio de escena cada 4-8 s.
  Los personajes son siempre los mismos (`reboot/chars.py`); no inventes personajes nuevos sin añadirlos a la biblia.

## 3. Voz, revisión y render (por idioma)
```
python3 reboot/episode.py reboot/episodes/epNN LANG voice     # voz M5 (Supertonic)
python3 reboot/episode.py reboot/episodes/epNN LANG stills    # -> reboot/episodes/epNN/out_LANG/review.jpg
python3 reboot/episode.py reboot/episodes/epNN LANG render    # escenas + mp4 + comprobación
```
- `voice` imprime `boundaries without pause`: debe ser `[]`.
- `voice` comprueba antes el arranque (texto y primera escena) con `tools/check_opening.py` y no genera nada si se
  repite. `stills` imprime `opening_ok`: compara los primeros 3 s con los de todos los episodios anteriores
  (`opening_LANG.npy`, sin cabecera ni subtítulos, diferencia mínima 0,10); si es `false`, cambia la primera escena
  (fondo, personajes, props) y repite. `render` se niega si falla. Mira también `opening_LANG.jpg` y sube
  `opening_LANG.npy/.jpg` con el commit.
- Mira `review.jpg`: textos cortados, solapes con la cabecera o los subtítulos, personajes tapados, escena que no
  corresponde a lo que se narra. Corrige y repite `stills`.
- La última línea de `render` debe ser `"ok": true`.

## 4. Subir y programar
1. Copia `REINICIO_epNN_es.mp4` y `REBOOT_epNN_en.mp4` a `tunealo-videos/reboot/epNN/`, commit y push. Comprueba con
   `curl -sIL` que `https://raw.githubusercontent.com/e4070557-arch/tunealo-videos/main/reboot/epNN/<archivo>` da 200.
2. Títulos únicos: ES «Reinicio -- CAP N -- <gancho corto>», EN «Reboot -- Episode N -- <hook>».
3. Límite de YouTube por Buffer: 3 publicaciones al día por canal (13:00 Reboot, 18:00 Tunealo, 21:00 participación).
   Con `list_posts` comprueba que cabe; si no, no programes ese YouTube y dilo.
4. Buffer (org `6b115f52f9879938bc2f334e`), `create_post`, `mode: customScheduled`, `schedulingType: automatic`,
   `dueAt` = hoy 13:00 con el desfase de Madrid (`get_account.currentTime`), vídeo en `assets`:
   - TikTok: con `list_channels` mira qué cuentas de TikTok hay en Buffer: TikTok TuDecides (@tudecides01011, canal
     `6b12a7bf8541f09ecb41cb38`) → vídeo ES, texto = título + «Escribe X o Y 👇» + 3-4 hashtags
     (#misterio #serie #historias #tudecides; nunca #fyp, #parati ni #viral); TikTok YouDecide solo si está conectado →
     vídeo EN («Comment X or Y 👇», #mystery #story #series #youdecide). `metadata.tiktok = {title, isAiGenerated: true}`.
   - YouTube TuDecides (ES) `6b1162e68541f09ecb2f266b` y YouDecide (EN) `6b1163008541f09ecb2f2750`:
     `metadata.youtube = {type: short, title, categoryId: "24", madeForKids: false, privacy: public, isAiGenerated: true}`.
   Si Buffer devuelve error, no reintentes en bucle: avisa.
5. Solo si TikTok TuDecides **no** está conectado en Buffer: en el mensaje final, el enlace del vídeo ES y el texto listo
   para pegar, recordando que es a las 13:00.

## 5. Cerrar
```
python3 tools/reboot_tools.py commit es N "<título ES>" <url ES>
python3 tools/reboot_tools.py commit en N "<título EN>" <url EN>
```
Commit y push de `tunealo-motor` (specs, timing, audio y estado; los mp4 y `out_*` no).
Mensaje final (y notificación): votos de ayer y ganador en cada idioma, seguidores/recuerdos, enlaces, qué quedó
programado en Buffer y, si hace falta, el texto para el TikTok ES.
