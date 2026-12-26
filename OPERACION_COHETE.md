# Operación diaria: «Despega» (serie del cohete, 13:00, español, solo TikTok; caps. 1-3 también en inglés, §6)

> **PARRILLA (desde el 26-12-2026): lee antes `PARRILLA.md` y `state/parrilla.json`. Deciden qué se publica y a qué hora, por encima de
> este documento.** Desde el 2-1-2027 Despega sale a las 18:00 en TikTok y también en YouTube TuDecides por Windsor (`YOUTUBE.md`, «Windsor»). La decisión sobre Liftoff (§6.6) la toma el Director el 30-12.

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
python3 engine/episode.py cohete/episodes/epNN es voice     # voz JOVEN: 140-150 palabras; 61,5-68 s; tarda 8-10 min (PARRILLA.md, «Voz»)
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

## 6. «Liftoff»: prueba en inglés (YouTube YouDecide, capítulos 1-3; aprobada por el usuario el 24-12-2026)
Los capítulos 1, 2 y 3 salen también en inglés, uno al día (25, 26 y 27 de diciembre), en el hueco diario de YouDecide
en lugar de la bola o el poll (`OPERACION_EXTRA.md` no hace inglés esos tres días). El 1 está hecho desde el 24-12 y programado.
**Los capítulos 2 y 3 los hace esta tarea, después de cerrar del todo el español (§5).** Si N no es 2 ni 3, sáltate esta sección.
Un fallo aquí no afecta al español: si no se puede arreglar, no publiques el inglés y dilo.
1. `python3 cohete/tools.py english N` → `spec_en.json`. Escribe en `phrases` la traducción natural, **una por cada frase de
   `phrases_es` y en el mismo orden** (los planos van por número de frase), con las palabras del voto de `options` en MAYÚSCULAS, 160-170 palabras en total. Voz JOVEN (`PARRILLA.md`, «Voz»).
   Nombres: Nico, grandma Carmen, Paco. Arranque de 8 palabras como mucho. Di que «viewers» eligieron, sin citar idiomas.
2. `cohete/episodes/epNN/shots_en.js` con `doblar()` (`motor3d/doblar.js`; ejemplo: `ep01/shots_en.js`): mismos planos, con el mapa de
   palabras y de rótulos. Avisa de lo que falte. Cualquier texto que `shots.js` pinte sin `label()` (carteles, papeles)
   ponlo con `K.tx('español','english')`. Cabecera: `hud:['LIFTOFF',['EPISODE N/30','RECORD 4 M']]`.
3. ```
   python3 engine/episode.py cohete/episodes/epNN en voice       # 61,5-70 s
   python3 tools/align_words.py cohete/episodes/epNN en
   python3 motor3d/render.py cohete/episodes/epNN en stills      # mira las hojas: nada en español, nada cortado
   python3 motor3d/render.py cohete/episodes/epNN en opening
   python3 motor3d/render.py cohete/episodes/epNN en render 540  # repite hasta "ok": true
   ```
4. Sube `LIFTOFF_epNN_en.mp4` como en §4.1 y prográmalo en Buffer **solo** en YouTube YouDecide (`6b1163008541f09ecb2f2750`):
   `dueAt` = el más tarde entre hoy 21:00 y el `sentAt` de su último Short + 24 h + 5 min; si hoy ya hay un Short programado en
   ese canal, no añadas otro y avisa. `metadata.youtube = {type: short, title, categoryId: "24", madeForKids: false,
   privacy: public, isAiGenerated: true}`. Título «Liftoff -- Episode N -- <hook> 🚀»; texto con la premisa, «Comment X or Y 👇» y
   #rocket #space #series #shorts.
5. Commit + push de `spec_en.json`, `timing_en.json`, `shots_en.js` y `opening_en.*`.
6. **Criterio acordado:** si 2 de los 3 pasan de 800 visitas, Despega se queda en YouDecide; si se quedan en decenas, vuelven
   la bola y los polls. Desde el 28-12 vuelve sola la rotación normal hasta que el usuario decida con los datos.
