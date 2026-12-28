# Publicación en YouTube (plan gratuito, desde el 20-12-2026)

> **PARRILLA (desde el 26-12-2026): lee antes `PARRILLA.md` y `state/parrilla.json`. Deciden qué se publica y a qué hora, por encima de
> este documento.** El reparto de abajo cambia con ella; los límites de Buffer y Windsor siguen igual.

Decisión del usuario: seguir gratis. Límites reales comprobados el 20-12:
- **Buffer gratis: 1 Short cada 24 h por canal de YouTube** (ventana de 24 h, no día natural: si el anterior salió a
  las 21:02, uno programado a las 21:00 del día siguiente falla con «daily posting limit reached»).
- **Windsor gratis: 1 subida a YouTube al día para los dos canales juntos** (se renueva a medianoche de Pacific =
  09:00 en Madrid). Acción `youtube_upload_video` del conector Windsor.ai for Social Media.

Reparto (3 vídeos al día en YouTube):
| Vídeo | YouTube | Cómo |
|---|---|---|
| Tunealo (18:00) | TuDecides | **Windsor** `youtube_upload_video`, cuenta `149061` |
| Hueco de las 21:00, ES | TuDecides | Buffer, canal `6b1162e68541f09ecb2f266b` |
| Hueco de las 21:00, EN (**del 25 al 27-12: Liftoff caps. 1-3**, `OPERACION_COHETE.md` §6) | YouDecide | Buffer, canal `6b1163008541f09ecb2f2750` |
| Reinicio (13:00), TikTok corto (15:30), todo lo demás | — | **no va a YouTube** (solo TikTok TuDecides por Buffer) |

Nadie más usa Windsor para subir a YouTube (gastaría la subida de Tunealo) ni programa otros Shorts en Buffer.

> **Desde el 2-1-2027 la subida diaria de Windsor es de Despega, desde el cap. 1** (`OPERACION_COHETE.md` §7), a las 18:00.

## Windsor (Tunealo)
`youtube_upload_video` con `account: "149061"` (TuDecides; `149069` es YouDecide), `video_url` = el mp4 público
(raw de GitHub, < 100 MB), `title` (≤ 100 caracteres, acaba en « #shorts»), `description` (premisa en una frase +
la pregunta del voto con las dos palabras + hashtags), `tags`, `category_id: "24"`, `made_for_kids: false` y:
- si aún no son las 18:00: `privacy_status: "private"` + `publish_at` = hoy 18:00 con el desfase de Madrid
  (`+01:00` en invierno) → YouTube lo publica solo a esa hora;
- si ya pasó: `privacy_status: "public"`.
Si responde que se alcanzó el límite, no reintentes: dilo en el resumen. Guarda el `video_id` en el historial.

## Buffer (hueco de las 21:00)
Antes de crear cada post de YouTube, `list_posts` de ese canal con `status: ["sent"]`, `sort: dueAt desc`, `first: 1`:
`dueAt` = el más tarde entre hoy 21:00 y `sentAt` del último + 24 h + 5 min (redondeado al minuto siguiente). Así nunca
choca con la ventana de 24 h (la hora se irá retrasando unos minutos cada día; es normal).
