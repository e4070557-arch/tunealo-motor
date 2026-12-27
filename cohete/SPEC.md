# «Despega»: guion del capítulo (`cohete/episodes/epNN/spec_es.json`)

`prepare` deja calculado (no lo toques): `ep`, `output_name`, `voice`, `rocket.before/after` (parches antes y después de la
pieza votada), `winner` (`word`, `part`, `by` votes/nico/tie, `votes`), `options` (`A`, `B`, `part`, `A_patch`, `B_patch`),
`test` (solo si hay lanzamiento: `alt`, `alt_text`, `mishap`, `record`, `record_after`, `chart`, `world`, `final`,
`launch_time`), `record_before` y `brief`. Tú escribes `phrases`, `title` y `scenes`.

## `phrases` (140-150 palabras con la voz JOVEN, voz de 61,5-68 s; cada elemento es un tramo con pausa detrás)
1. **Arranque que se entiende** (13 s, 4 frases; primer aviso de `OPERACION_COHETE.md`): empezó siendo una botella → ahora es así y tiene que llegar al
   espacio → vosotros elegís cada pieza → dentro irá la foto de la abuela de Nico, se lo prometió. Primera frase ≤ 8 palabras. Palabras e imagen, distintas cada día.
2. **«Hoy…»** y lo que se juega en este capítulo, hacia el segundo 13. Lo especial del día entra aquí, nunca antes. Después, si cabe en una frase corta:
   los cien kilómetros, los capítulos que quedan y el récord.
3. Desde el cap. 2: «Vosotros elegisteis X» (si `winner.by` es `nico`: «Nadie votó, así que eligió Nico: X»; si `tie`: «Hubo
   empate y desempató Nico: X») y qué cambia en el cohete.
4. El giro del día (`brief.twist`), sin contradecir capítulos anteriores.
5. Si hay `test`, el lanzamiento: «Tres… dos… uno… ¡despega!», la altura en palabras y si es récord (o por qué no, si hay
   `mishap`: `tumble` = sale torcido por el viento, `spin` = gira como una peonza). En el cap. 1 va antes del voto, porque el
   fallo de las aletas es lo que se vota; haz lo mismo siempre que el resultado explique la votación.
6. El voto: la pregunta, «Escribe X o Y en los comentarios.» con las palabras exactas en MAYÚSCULAS, y «Aprovecha ahora que hay
   pocos votos: tu voto puede decidir la historia.»
7. Gancho para mañana.
Números en letras. El cap. 30 no tiene votación: es el gran lanzamiento.

**Seguridad** (`bible.json` → `safety_es`): nunca se explica cómo fabricar motores, combustible ni explosivos; los motores se
compran o los presta el club; desde el motor de modelismo grande se lanza solo en el campo del club. Sin heridos ni nada que
imitar en casa.
