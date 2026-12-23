# Operación diaria: «Despega» (serie del cohete, 13:00, solo español)

> **YouTube (desde el 20-12-2026): lee `YOUTUBE.md` y haz caso a eso por encima de lo que diga este documento.**
> Plan gratuito: Buffer solo admite 1 Short cada 24 h por canal y Windsor 1 subida al día.
> Aquí: si Despega sustituye a Reinicio, tampoco va a YouTube (solo TikTok), salvo que el usuario cambie el reparto.

Sustituye a Reinicio desde el 17-12-2026 (petición del usuario: serie progresiva y visual, como Tunealo). Nico le
prometió a su abuela Carmen llevar su foto al espacio (100 km) en 30 capítulos con un cohete que empieza siendo una
botella de manualidades; cada capítulo la gente vota la siguiente pieza y de vez en cuando hay lanzamiento de prueba
(caps. 1, 3, 6, 9, 12, 15, 18, 21, 24, 27 y el final, 30) donde se ven los metros que sube y la gráfica de todas las
pruebas. Biblia: `cohete/bible.json`. Formato del spec y reglas del guion: `cohete/SPEC.md`. Motor: `cohete/episode.py`.
Publicación: **13:00 (Europe/Madrid)**, YouTube TuDecides + TikTok TuDecides. Si algo falla y no puedes arreglarlo con
seguridad: **no publiques nada** y explica qué falló y en qué paso.

## 0. Entorno
1. `add_repo` (access `push`) de `e4070557-arch/tunealo-motor` y `e4070557-arch/tunealo-videos`; clónalos en
   `/home/claude/` (`tunealo-videos` con `--depth 1 --filter=blob:none`).
2. `pip install --break-system-packages -q sherpa-onnx==2.0.4 num2words==0.5.14 soundfile moderngl` y el modelo de voz en `tunealo-motor/models/`
   (mismos comandos que `OPERACION_DIARIA.md`, paso 0.3).
3. `N = cohete/state_es.json.ep_published + 1`. Si `history[-1].date` es hoy en Madrid, ya salió: termina con una
   línea. Si `N > 30`, la temporada terminó: no generes nada y avísalo.

## 1. Votos (Windsor.ai for Social Media), solo si N > 1
El capítulo que cierra la votación es `history[-1]` (sus `options`). Busca sus vídeos por título con `get_data`
(`tiktok_organic`: `video_id, video_caption, account_name`; `youtube`: `video, video_title, channel_title`;
`date_preset: last_7dT`) y lee sus comentarios igual que en `OPERACION_DIARIA.md` §1 →
`comments.json` = `[{"text","user","platform"}]` →
`python3 cohete/tools.py votes es N-1 comments.json` → imprime `{"A","B","letter","by"}`.
`python3 cohete/tools.py prepare es N '<ese JSON>'` (cap. 1: `'{}'`) → crea `cohete/episodes/epNN/spec_es.json`
e imprime el `brief` (giro del día, personajes, palabras de hoy, prueba de lanzamiento y su resultado).

## 2. Guion y escenas
Escribe `scenes` en el spec siguiendo `cohete/SPEC.md` al pie de la letra: gancho de ≤ 8 palabras con una primera
escena distinta cada día, contexto SIEMPRE reescrito para quien llega nuevo, la pieza votada, el giro del día
(`brief.twist`), el voto de hoy con las dos palabras y la frase de cierre exacta y, si hay `test`, el lanzamiento al final.
Lee los specs de los capítulos anteriores para no contradecirte. Nada de explicar cómo se fabrican motores o combustible.

## 3. Voz, revisión y render
```
python3 cohete/episode.py cohete/episodes/epNN es voice    # valida el spec y el arranque; voz M5; 61,5-68 s
python3 cohete/episode.py cohete/episodes/epNN es stills   # out_es/review.jpg + opening_es.jpg ("opening_ok": true)
python3 cohete/episode.py cohete/episodes/epNN es render   # ~8-10 min; última línea "ok": true
```
Mira `review.jpg` de verdad: que cada escena enseñe lo que dice la voz, que el cohete y los personajes se vean (ni
tapados ni cortados), sin textos solapados. Si algo falla, cambia `world`, `cam`, `chars` o textos y repite `stills`.

## 4. Subir y programar
1. Copia `DESPEGA_epNN_es.mp4` a `tunealo-videos/cohete/epNN/`, commit y push; comprueba con `curl -sIL` que
   `https://raw.githubusercontent.com/e4070557-arch/tunealo-videos/main/cohete/epNN/DESPEGA_epNN_es.mp4` da 200.
2. Título único: «Despega -- CAP N -- <gancho corto>» (ej. «Despega -- CAP 1 -- Una botella al espacio 🚀»).
3. Buffer (org `6b115f52f9879938bc2f334e`), `create_post`, `mode: customScheduled`, `schedulingType: automatic`,
   `dueAt` = hoy 13:00 con el desfase de Madrid (`get_account.currentTime`), vídeo en `assets`:
   - TikTok TuDecides (canal `6b12a7bf8541f09ecb41cb38`): título + «Escribe X o Y 👇» + 3-4 hashtags
     (#cohete #espacio #serie #tudecides; nunca #fyp, #parati ni #viral). `metadata.tiktok = {title, isAiGenerated: true}`.
   - YouTube TuDecides (`6b1162e68541f09ecb2f266b`): `metadata.youtube = {type: short, title, categoryId: "24",
     madeForKids: false, privacy: public, isAiGenerated: true}`. Antes, con `list_posts`, comprueba el límite diario
     de publicaciones de ese canal en Buffer; si no cabe, no lo programes y dilo.
   Si Buffer devuelve error, no reintentes en bucle: avisa.
4. Solo si TikTok TuDecides no está conectado en Buffer: en el mensaje final, el enlace del vídeo y el texto listo para pegar.

## 5. Cerrar
`python3 cohete/tools.py commit es N "<título>" <url del vídeo>` y commit + push de `tunealo-motor` (spec, timing,
`opening_es.npy/.jpg`, `pending_state_es.json`, `cohete/state_es.json`; los mp4, mp3 y `out_*` no).
Mensaje final: votos de ayer y pieza ganadora, la pieza que se vota hoy, el resultado de la prueba si la hubo (metros
y récord), enlace del vídeo y qué quedó programado en Buffer.
