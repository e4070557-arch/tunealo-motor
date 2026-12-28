# Operación comentarios: responder y moderar (13:20, 18:20, 21:20 Madrid)

> **PARRILLA (desde el 26-12-2026): lee antes `PARRILLA.md` y `state/parrilla.json`. Deciden qué se publica y a qué hora, por encima de
> este documento.** Identifica las teorías de actualidad con `state/extra.json` (`format` `tendencia`) y `tendencias/tNN/spec_LANG.json`: responde sin dar por cierta la teoría y sin spoilers nuevos. Desde el 2-1 Despega sale a las 18:00 y Tunealo ha terminado. **En YouTube, Despega empieza el 2-1 por el cap. 1 y va 8 días por detrás de TikTok** (`state/despega_yt.json`):
> allí mira qué capítulo es cada vídeo, no cuentes lo que pasa después y no digas que ese voto decide (la pieza ya se eligió); puedes decir que mañana se ve cuál ganó.

> **Desde el 25-12-2026 la serie de las 13:00 es «Despega»**; Reinicio está cancelada desde el 24-12 (último: episodio 18):
> Nico quiere llevar la foto de su abuela Carmen al espacio (100 km) con un cohete que empieza siendo una botella, y la
> audiencia vota cada pieza. Identifica sus vídeos con `cohete/state_es.json` (`history`: título y `options`) y responde con lo
> que cuentan los `phrases` de `cohete/episodes/epNN/spec_es.json`, sin destripar lo que viene en `cohete/bible.json`. Si preguntan
> cómo se fabrica un motor o combustible, no lo expliques: di que los motores los presta un club de cohetería.
> Si preguntan por Reinicio o votan en sus vídeos, di con naturalidad que la serie se queda en el capítulo 18 y que ahora toca
> Despega, donde también deciden ellos. No digas que tiene final ni prometas que vuelve, y no pidas más votos para ella.
> **Del 25 al 27-12 sale también en inglés en YouTube YouDecide como «Liftoff» (caps. 1-3)**: responde en inglés con los `phrases`
> de `cohete/episodes/epNN/spec_en.json`; los votos en inglés cuentan junto a los españoles. No prometas que habrá más capítulos en inglés.

Objetivo: que cada vídeo tenga conversación en sus primeras horas (lo que más empuja el algoritmo) sin parecer un bot.
Todo con el conector **Windsor.ai for Social Media**. Las respuestas son públicas y salen con el nombre de la cuenta.

## Cuentas (Windsor)
| plataforma | cuenta | account id | idioma |
|---|---|---|---|
| TikTok | TuDecides (@tudecides01011) | `_000EX8RC-JxTDhOAny5XX0zpoE01qUc1Cce` | es |
| TikTok | YouDecide (@plantillasexcel.es) | `_000IfzIcsjxCDxpVgI5xTlgxpfnWHb-YRsX` | en (ya no publica; responde solo si hay comentarios) |
| YouTube | TuDecides | `149061` | es |
| YouTube | YouDecide | `149069` | en |

## 1. Leer
- TikTok: `get_data` connector `tiktok_organic`, fields `username, comment_id, comment_video_id, comment_text,
  comment_username, comment_visibility`, `date_preset: last_3dT`. Para saber qué vídeo es: fields
  `username, video_id, video_caption`.
- YouTube: connector `youtube`, fields `channel_title, comment_id, comment_video_id, comment_text, comment_author,
  comment_published_at, comment_reply_count` (una consulta por `accounts`), y `video, video_title` para los títulos.
- Para saber qué contenido es cada vídeo: `state/extra.json` (`history`: formato, títulos, ganador de la carrera,
  preguntas), `state/state_es.json` / `state_en.json` (Tunealo: día, opciones de voto de cada episodio en
  `episodes/epNN/spec_LANG.json` → `options`) y `state/reboot_es.json` / `reboot_en.json` (Reinicio/Reboot, 13:00:
  episodio, título y `options`; guion en `reboot/episodes/epNN/spec_LANG.json`).
- Ya respondidos: `state/replies.json` (`replied`: lista de `{platform, account, comment_id}`).

## 2. A qué responder
Responde, como máximo **15 por pasada en total y como mucho 4 en YouTube** (cada respuesta gasta cuota de la API
de YouTube; si sale un error de cuota, deja YouTube para la siguiente pasada), priorizando: 1) comentarios en vídeos de las últimas 24 h,
2) preguntas, 3) votos de Tunealo o de Reinicio/Reboot del episodio abierto, 4) resto.
**No respondas** a: comentarios ya en `replies.json`; YouTube con `comment_reply_count > 0`; comentarios de las propias
cuentas; `comment_visibility` distinto de `PUBLIC`; comentarios sin contenido («a», «aa», un emoji suelto) salvo que
sean el único comentario del vídeo; más de un comentario del mismo usuario en el mismo vídeo.

## 3. Cómo responder
- Idioma de la cuenta. Corto (≤ 120 caracteres), cercano, 0-2 emojis, tuteando. **Nunca dos respuestas iguales**
  en la misma pasada ni copiadas de `replies.json` (mira las últimas 30).
- Personaliza con lo que dice el comentario:
  - **Tunealo / Junker** (votos): confirma que el voto cuenta con la palabra que eligió («¡PINTURA anotada! 🎨») y
    recuerda que mañana a las 18:00 se ve si gana. Si el episodio ya se cerró (hay un episodio más nuevo), cuéntale
    lo que salió sin destripar lo que viene. Si votó algo que no es una de las dos opciones, dile cuáles son.
  - **Reinicio / Reboot** (votos, misterio): igual que Tunealo, pero el siguiente episodio sale a las 13:00. Puedes
    jugar con el misterio («¿Y si Lucía es la siguiente? 👀») sin destripar la biblia. Si preguntan por los
    «recuerdos»: cada seguidor es un recuerdo de Marcos.
  - **Carrera**: si acertó el ganador, felicítalo; si no, di cuál ganó y anímale a probar en la próxima.
  - **Bola que se multiplica**: reacciona a su apuesta o a lo que le ha parecido (¿llegó al número final?, ¿qué
    escenario le gusta más?) y pregúntale qué obstáculo quiere ver la próxima vez.
  - **¿Qué prefieres? / ¿Verdad o mentira?**: reacciona a su elección o a su número de aciertos y pregunta algo
    que invite a seguir hablando.
  - **Preguntas**: respóndelas con la verdad. Si preguntan si es IA: sí, los vídeos se hacen con herramientas de IA.
- Como mucho 1 de cada 4 respuestas puede invitar a seguir la cuenta. Nada de promesas de premios, dinero, sorteos,
  enlaces ni datos personales. No hables de política, religión ni temas delicados; si el comentario va por ahí,
  no respondas.
- Si parece un menor contando cosas personales, no entres en ello.

## 4. Moderar
- Insultos, acoso, contenido sexual, spam o enlaces: TikTok `hide_comment`; YouTube `moderate_comment` con
  `status: heldForReview` (reversible). Nunca `rejected` ni `ban_author` sin que lo pida el usuario.
- Críticas normales («qué malo», «esto es IA») no se ocultan: o se responde con buen humor o se deja.

## 5. Ejecutar y registrar
- `execute_action`: TikTok `reply_to_comment` {video_id, comment_id, message}; YouTube `reply_to_comment`
  {comment_id, text}. Si una acción falla, no la reintentes en bucle; sigue con las demás y apúntalo.
- Añade cada respuesta y cada moderación a `state/replies.json` → `replied` (`{date, platform, account, video_id,
  comment_id, text}`) y `moderated`. Commit y push de `tunealo-motor`.
- Mensaje final de 2-3 líneas: cuántas respuestas por cuenta, cuántos ocultos y cualquier comentario que el usuario
  deba ver (preguntas que no supiste contestar, propuestas, quejas repetidas).
