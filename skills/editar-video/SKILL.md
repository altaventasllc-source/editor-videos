---
name: editar-video
description: Edita de principio a fin un reel, anuncio, vídeo de ventas (VSL) o vídeo hablando a cámara con la hoja de estilo de la persona - quita silencios y respiraciones, subtitula, añade titulares, listas, datos, imágenes, llamada a la acción y música suave, lo enseña en el editor para corregirlo y exporta en mp4. Úsala cuando digan "edita este vídeo", "edítame el reel", "ponle subtítulos con mi estilo" o pidan correcciones de una edición hecha así.
---
# Editar un vídeo

`EV` = `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/ev.py"` (en Windows, `py`). Si algo falla por un programa que falta, usa la skill `instalar`.
Lee [referencias de calidad](references/calidad.md) antes de empezar y [plan.json](references/plan.md) antes de montar.

## 1. Estilo
`EV estilos`. Si la persona nombra uno, úsalo. Si solo hay uno confirmado, úsalo y dilo. Si hay varios, pregunta cuál. Si no hay ninguno, pasa por `crear-estilo`. Lee `estilo.json` y **`correcciones.md`** enteros: mandan sobre las reglas generales.

## 2. Entender el encargo
Mira el vídeo (fotogramas) y las notas o guion que haya en la carpeta. Pregunta solo lo que no puedas deducir. Si dicen que el vídeo ya viene cortado, no lo recortes (`--sin-cortes`). **Nunca modifiques el original.**

## 3. Cortar
1. `EV transcribir "video" "proyecto"`. Usa una carpeta de proyecto en `~/Editor de vídeos/proyectos/`.
2. Lee la transcripción entera y corrige en `transcripcion.json` lo que se haya entendido mal (nombres, términos del oficio, palabras sin sentido), sin tocar los tiempos. No cambies lo que la persona dijo de verdad.
3. Busca tomas repetidas, falsos comienzos y ratos muertos. `EV cortar "video" "proyecto" --quitar 0-3.2 45-52.8`
4. Lee `texto.txt`: tiene que sonar seguido y completo. Si sale `REVISAR`, comprueba ese tramo. Si se come un final de palabra, sube `--hueco` a 0.4.

Los tiempos de `texto.txt` y `palabras.json` son los del vídeo ya cortado: son los que usa el plan.

## 4. Diseñar y montar
Escribe `plan.json` a partir de lo que dice, no de una plantilla: gancho en los primeros 3 segundos, una idea visual cada 5–10 s, llamada a la acción al final. `EV montar "proyecto"`.
¿Algo que el plan no cubre (dibujos, mapas, animaciones a medida)? Con la skill `hyperframes`, añádelo después de montar; cuenta como cambio a mano, así que otro `montar` no lo borrará sin `--rehacer`.

## 5. Mirarlo tú primero
`EV capturas "proyecto"` y **abre todas las imágenes**: cara y cabeza sin tapar, nada cortado, texto legible, subtítulos que no se pisan con tarjetas. Corrige y repite.

## 6. Vista previa: la persona corrige aquí
**No exportes todavía.** Exportar es lo lento; los cambios en el editor se ven al momento.
1. `EV vista "proyecto"` abre el editor en el navegador normal de la persona (mejor Chrome). No lo abras en el navegador integrado de la app de Claude: ahí el vídeo sale en negro. Si no se abre solo, usa `--sin-abrir` y dale la dirección que sale; caduca a los pocos minutos y se saca otra repitiendo el comando.
2. Dile en pocas líneas que lo reproduzca, que puede cambiar textos, posiciones y tiempos ahí mismo o pedírtelo con sus palabras, y que te avise cuando esté bien. Avísale de dos cosas: la música de fondo se añade al exportar, así que ahí no se oye, y es mejor que te pida a ti la exportación en vez de usar el botón Export, que la dejaría sin música.
3. **Para y espera su respuesta.** Junta todas las correcciones que te dé y hazlas de una vez.
4. Antes de cada corrección, `EV cambios "proyecto"`. Si no ha tocado nada a mano, cambia `plan.json` y vuelve a `montar`. Si ha tocado algo, haz el cambio directamente en `index.html` o `compositions/`, respetando lo suyo: `montar` se niega a borrarlo. Usa `--rehacer` solo si acepta perder sus cambios.
5. El editor se actualiza solo. Mira tú las capturas de lo que cambies y repite hasta que diga que está bien.

Sáltate esta parada solo si pide el archivo directamente o que lo hagas todo sin preguntar.

## 7. Exportar una sola vez
Con su visto bueno: `EV exportar "proyecto" "carpeta del original/Nombre - editado.mp4" --musica pista.mp3` (la música es opcional). Lee el resultado: 0 tramos en negro, sonido cerca de −15 LUFS y, si hay música, al menos 26 por debajo. Con `--solo-audio --sobrescribir` cambias la música sin volver a exportar la imagen. Al acabar, `EV vista "proyecto" --cerrar`.

## 8. Entregar y aprender
Entrega el archivo, di en pocas líneas qué has hecho y qué no has podido comprobar (por ejemplo, no puedes escuchar la mezcla). Si pide un cambio en la imagen, vuelve a la vista previa (paso 6), no exportes por cada corrección. Si vale para el futuro, **añádelo a `correcciones.md`** con la fecha.

## Límites
- Antes de gastar créditos de imágenes, vídeo o música con IA, di cuánto cuesta y espera el sí.
- Antes de descargar material de internet, di qué es, de dónde y su licencia, y espera el sí.
- Personas y hechos históricos reales: material real, no inventado con IA. No inventes datos, testimonios ni cifras.
