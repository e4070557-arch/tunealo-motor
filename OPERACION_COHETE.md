# Operación diaria: «Despega» (serie del cohete, 13:00, solo español, solo TikTok)

Sustituye a Reinicio, que el usuario **canceló el 24-12-2026** tras su episodio 18. Despega se estrena el **25-12-2026** a las 13:00.
Nico le prometió a su abuela Carmen llevar su foto al espacio (100 km) en 30 capítulos con un cohete que
empieza siendo una botella de manualidades; cada capítulo la gente vota la siguiente pieza y de vez en cuando hay
lanzamiento de prueba (caps. 1, 3, 6, 9, 12, 15, 18, 21, 24, 27 y 30) donde se ven los metros que sube.
Biblia: `cohete/bible.json`. Guion y reglas: `cohete/SPEC.md`. **Motor: `motor3d/`, dirigido plano a plano**: lee entero
`DIRECCION_3D.md` (sección «Despega» incluida) y el ejemplo `cohete/episodes/ep01/shots.js`.
Según `YOUTUBE.md`, no va a YouTube: solo TikTok TuDecides.
Si algo falla y no puedes arreglarlo con seguridad, **no publiques nada** y explica qué falló y en qué paso (aquí no hay
plan B con el motor antiguo: `cohete/episode.py` ya no se usa).

## 0. Entorno
1. Repos como en `OPERACION_DIARIA.md` §0.1; dependencias de voz como en §0.2-0.3 y `pip install --break-system-packages -q
   playwright pillow`; `(cd motor3d && npm i --silent)`.
2. `N = cohete/state_es.json.ep_published + 1` (si el archivo no existe, N = 1). Si `history[-1].date` es hoy en Madrid, ya
   salió: termina con una línea. Si `N > 30`, la temporada terminó: no generes nada y avísalo.
3. **Capítulo ya hecho:** si `curl -sIL` del enlace público de §4.1 da 200 y el estado aún no lo cuenta como
   publicado, no lo rehagas: ve directamente a §4 (el capítulo 1 está terminado desde el 23-12).

## 1. Votos (Windsor.ai for Social Media), solo si N > 1
El capítulo que cierra la votación es `history[-1]` (sus `options`). Busca su vídeo por título con `get_data`
(`tiktok_organic`: `video_id, video_caption, account_name`; `date_preset: last_7dT`) y lee sus comentarios como en
`OPERACION_DIARIA.md` §1 → `comments.json` = `[{"text","user","platform"}]` →
`python3 cohete/tools.py votes es N-1 comments.json` → imprime `{"A","B","letter","by"}`.
`python3 cohete/tools.py prepare es N '<ese JSON>'` → crea `cohete/episodes/epNN/spec_es.json` e imprime el `brief`.

## 2. Guion y dirección
Escribe en el spec `phrases` (guion, según `cohete/SPEC.md`), `title: "DESPEGA"` y `scenes` (guion gráfico: una entrada por
plano `{"type":"3d","at","bg","cam","que"}`), y `cohete/episodes/epNN/shots.js`. Lee los `phrases` de los capítulos anteriores
para no contradecirte. 18-24 planos nuevos.

## 3. Voz, revisión y render
```
python3 engine/episode.py cohete/episodes/epNN es voice     # comprueba el arranque; 61,5-68 s
python3 motor3d/render.py cohete/episodes/epNN es stills    # mira las hojas y corrige hasta que esté bien
python3 motor3d/render.py cohete/episodes/epNN es opening   # "opening_ok": true
python3 motor3d/render.py cohete/episodes/epNN es render 540   # repite la orden hasta "ok": true (~35-40 min en total)
```

## 4. Subir y programar
1. Copia `DESPEGA_epNN_es.mp4` a `tunealo-videos/cohete/epNN/`, commit y push; comprueba con `curl -sIL` que
   `https://raw.githubusercontent.com/e4070557-arch/tunealo-videos/main/cohete/epNN/DESPEGA_epNN_es.mp4` da 200.
   **Si la tarea no tiene acceso a `tunealo-videos`** (pasó el 23 y el 24-12): el capítulo 1 no lo necesita, su enlace ya funciona.
   Para los demás, copia el vídeo a `tunealo-motor/cohete/videos/epNN/`, súbelo con `git add -f` y usa el enlace
   `https://raw.githubusercontent.com/e4070557-arch/tunealo-motor/main/cohete/videos/epNN/DESPEGA_epNN_es.mp4`. Dilo en el resumen.
2. Título único: «Despega -- CAP N -- <gancho corto>» (cap. 1: «Despega -- CAP 1 -- Una botella al espacio 🚀»).
3. Buffer (org `6b115f52f9879938bc2f334e`), `create_post`, `mode: customScheduled`, `schedulingType: automatic`,
   `dueAt` = hoy 13:00 con el desfase de Madrid (`get_account.currentTime`; si ya ha pasado, 10 minutos después de ahora),
   vídeo en `assets`, solo en TikTok TuDecides (canal `6b12a7bf8541f09ecb41cb38`): título + «Escribe X o Y 👇» + 3-4 hashtags
   (#cohete #espacio #serie #tudecides; nunca #fyp, #parati ni #viral). `metadata.tiktok = {title, isAiGenerated: true}`.
   Si Buffer devuelve error, no reintentes en bucle: avisa.
4. Si TikTok TuDecides no está conectado en Buffer: en el mensaje final, el enlace del vídeo y el texto listo para pegar.

## 5. Cerrar
`python3 cohete/tools.py commit es N "<título>" <url del vídeo>` y commit + push de `tunealo-motor` (spec, timing, `shots.js`,
`opening_es.npy/.jpg`, `pending_state_es.json`, `cohete/state_es.json` y las mejoras útiles de `motor3d/`; mp4, mp3 y `out3d_*` no).
Mensaje final: votos de ayer y pieza ganadora, la pieza que se vota hoy, el resultado de la prueba si la hubo (metros y
récord), enlace del vídeo y qué quedó programado en Buffer.
