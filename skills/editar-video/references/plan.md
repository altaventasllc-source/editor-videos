# plan.json
Tiempos en segundos del vídeo cortado. Las tarjetas no se pueden pisar entre sí; las imágenes, tampoco entre sí. Una tarjeta sí puede ir sobre una imagen. En los textos, `*así*` pinta en el color de acento.

```json
{
  "estilo": "Mi marca",
  "sin_subtitulos": [[0, 2.8]],
  "escenas": [
    {"tipo": "titulo", "inicio": 0, "fin": 2.8, "texto": "El error que *todos* cometen", "nota": "y nadie te cuenta"},
    {"tipo": "imagen", "inicio": 5, "fin": 9, "archivo": "foto.jpg", "modo": "dividida", "bajar": 540},
    {"tipo": "lista", "inicio": 12, "fin": 19, "titulo": "Tres señales", "puntos": [{"texto": "Primera", "t": 12.8}, {"texto": "Segunda", "t": 15.1}]},
    {"tipo": "dato", "inicio": 24, "fin": 28, "numero": "3 de 4", "texto": "personas lo hacen mal"},
    {"tipo": "cta", "inicio": 40, "fin": 45, "texto": "Comenta la palabra", "boton": "GUÍA", "t_boton": 41.6},
    {"tipo": "seguir", "inicio": 45.2, "fin": 48, "t_boton": 46}
  ]
}
```

- `t` y `t_boton`: segundo en que se dice (búscalo en `palabras.json`).
- `posicion`: `arriba` (por defecto en vertical), `centro` (por defecto en horizontal) o `abajo`. En horizontal van a la izquierda.
- `panel: true` en cualquier tarjeta: pantalla dividida con el fondo del estilo (vertical: arriba; horizontal: a la derecha). La persona se aparta y los subtítulos van con ella. **Úsalo siempre que la tarjeta le taparía la cara**: lo normal si está centrada en horizontal o en primer plano en vertical. Se ajusta con `bajar` o `mover`, igual que en las imágenes.
- `imagen`: el archivo va en `assets/` del proyecto (jpg, png o mp4). `modo`: `completa`, `dividida` (vertical: imagen arriba y la persona baja `bajar` píxeles; horizontal: imagen a la derecha y la persona se mueve `mover` píxeles a la izquierda) o `recuadro` (si tapa la cara, colócalo con `"caja": [x, y, ancho, alto]`). `encuadre`: por ejemplo `"50% 20%"`.
- `zooms`: `true`/`false` para este vídeo. `foco`: punto del zoom, por ejemplo `"50% 35%"`; ponlo en la cara.
- `sin_subtitulos`: tramos sin subtítulos, útil cuando el titular dice lo mismo.
