# «En este pueblo…»: historias absurdas con una regla rara (hueco de las 13:00)

Petición del usuario (31-12-2026): los huecos que queden libres se llenan con vídeos de este tipo. **Son vídeos sueltos**: cada uno tiene su regla,
se entiende solo y no hay capítulos ni «parte 2». Muñecos y pueblo de bloques de diseño propio (nada de la marca Roblox ni de otros).
Sale en español en TikTok TuDecides a las 13:00.  Cada tarde se hace el del próximo hueco sin hacer (mira `state/pueblo.json`), saltando los días que la parrilla da a otra cosa. La versión inglesa la sube el usuario a mano al TikTok inglés.

## 1. La regla
- Una frase que se entienda en 3 segundos: «En este pueblo, <regla>». Absurda, visual y con consecuencias.
- **La marca de la casa: reglas que afectan al propio vídeo** (los subtítulos, la barra, la cámara, el botón de silencio, el zoom, los cortes, la voz del narrador). Prioridad a estas; alterna con reglas del pueblo muy visuales.
- Tiene que dar para 5-7 gags distintos, un problema, un plan que sale mal y un final que vuelva a la primera frase (que enganche al repetirse).
- **Original.** Búscala antes: 1 llamada a `vidiq_instagram_tiktok_outlier_search` (5 créditos; antes `vidiq_daily_credits_claim`) y 2 `WebSearch` con «in this town» + la regla. Si sale una igual o casi, cambia de idea. Sin créditos, solo WebSearch y dilo.
- Ya vistas en otros, no usar: música/phonk/velocidad de la música, mentiras, secretos que son ratones, interruptor en la cabeza, 1 palabra = dinero, nadie corre, nadie cava, móvil que envejece, superpoderes, rangos, máscaras, todo lo que escribes por mensaje ocurre, todos a lápiz.
- Las nuestras están en `state/pueblo.json` (`history` e `ideas`). No repitas regla ni gag.
- Fuera: violencia, armas, sexo, drogas, política, religión, personas reales, marcas, insultos, retos peligrosos que se puedan copiar.

## 2. Guion (`pueblo/pNN/guion_es.json` y `guion_en.json`)
Lista de `[clip, frase, pausa_después, palabra_que_cambia?]`. La cuarta casilla sustituye la última palabra del subtítulo, en grande y amarillo.
- Primera persona, seco y rápido, como quien cuenta algo normal. **17-20 clips, 125-145 palabras**, frases de 4 a 10. Total **61,5-68 s** con pausas (0,3 entre frases; 0,5-1,1 tras un gag).
- Orden: regla (0-3 s) → cómo funciona → 4-5 vecinos con su gag → el día que salió mal → mi plan → funciona… y se tuerce → cuenta atrás → remate que devuelve al principio.
- El inglés se adapta, no se traduce: si un chiste depende de la palabra, busca otro que funcione. Mismos clips, mismo orden.
- Los números de los gags tienen que ser verdad en pantalla (si dices «quedan diez segundos», que queden).

## 3. Hacerlo
```
cd motor3d && npm install --no-audit --no-fund ; cd ../pueblo       # three y la fuente Lilita
python3 voz.py pNN es ; python3 voz.py pNN en                       # voz JOVEN + instante real de cada palabra. Tarda 5-8 min por idioma: lánzalo en segundo plano y mira hasta «FIN»
python3 plan.py pNN es                                               # tiempos → plan_es.json
python3 render.py pNN es s 0.2 3 9 …                                 # hoja de fotogramas en pNN/hoja_es.jpg (MÍRALA)
python3 pNN/efectos.py pNN es ; python3 oye.py pNN es                # sonido, y qué se entiende con todo encima
python3 render.py pNN es r 540                                       # repite la orden hasta «fin» (~10-15 min por idioma; no borres seg_*)
python3 render.py pNN es une                                         # → pNN/PUEBLO_NN_es.mp4
```
- `base.js`: el pueblo, los personajes y las ayudas. Cada vídeo aporta solo `pNN/planos.js` (`export default B => ({planos:[[inicio,(t,u,k)=>{…}],…], encima, debajo})`) y `pNN/efectos.py`. **Lee enteros `p02/planos.js` y `p02/efectos.py` antes de escribir: son el ejemplo.** `p01/` es el de los subtítulos (formato antiguo, solo de consulta).
- En `planos.js`: `pon(muñeco,x,z,giro,t,y)` coloca y resetea la pose (llámalo antes de mover brazos); `.o.c('cara')` (son, hab, uy, mal, pena, serio, feliz, atch, cinta, gafas, ruego, grito); `.o.br` brazos, `.o.piernas`, `.o.cb` cabeza; `.o.anda/.habla/.arriba`; `cam_([posición],[a dónde mira],lente)`; `w(clip,i)` = segundo en que se dice la palabra i; `E.sh` temblor; `E.cap` altura del subtítulo; `E.dy` desplaza la imagen. Todo objeto nuevo va a `TODO` (si no, se queda visible en todos los planos).
- **Un corte cada 1,5-3,5 s** y un gag por plano. El golpe cae justo en la palabra (`w`). A 9:16 solo se ve ±1,6 unidades de ancho a 8 de distancia: nada importante más allá de x = ±1,2 en primer término.
- Cambia de un vídeo a otro: al menos la mitad de los decorados y los planos son nuevos. Construye lo que pida la historia; si un objeto sirve para más, pásalo a `base.js` sin romper `p02`.

## 4. Antes de publicar (todo tiene que cumplirse)
- Has mirado **al menos 25 fotogramas**, uno por plano como mínimo, y las dos versiones: nadie cortado, objetos atravesados, subtítulos sobre la boca o los ojos, carteles cortados ni planos que no cuenten su frase. Entendible sin sonido.
- `oye.py` entiende las palabras clave de los chistes. Si un efecto tapa una palabra, retrásalo.
- `une` da 1080x1920, los fotogramas de `DUR*30` y más de 61 s.
- Si a las 23:00 no está bien, no se publica: el hueco se queda vacío y se dice.

## 5. Publicar y cerrar
1. Copia los dos mp4 a `tunealo-videos/pueblo/`, commit y push; comprueba que `https://raw.githubusercontent.com/e4070557-arch/tunealo-videos/main/pueblo/PUEBLO_NN_es.mp4` da 200.
2. Buffer (org `6b115f52f9879938bc2f334e`): solo TikTok TuDecides (`6b12a7bf8541f09ecb41cb38`), `customScheduled` a las **13:00** del día que toca, `metadata.tiktok = {title, isAiGenerated: false}`. Texto: «En este pueblo, <regla> 💀» + una pregunta fácil de contestar + 3-4 hashtags (#enestepueblo #animacion #humor + uno del tema; nunca #fyp, #parati ni #viral).
3. `state/pueblo.json` → `history` y quita la idea usada de `ideas` (deja siempre 3 o más ya comprobadas). `state/extra.json` → `history` con `slot` `"13:00"`, `format` `"pueblo"`. Commit y push (sin mp4 ni wav).

## 6. Cuándo parar o cambiar
El Director mira a las 48 h segundos vistos, likes, comentarios y visitas. Con 5 publicados (hacia el 8-1): si la media de segundos vistos baja de 8 y ninguno pasa de 1.000 visitas, baja a días alternos y prueba otro tipo de regla. Si una regla destaca, se hace otra **del mismo tipo**, no una continuación.
