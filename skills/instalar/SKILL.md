---
name: instalar
description: Prepara el ordenador para editar vídeos con este plugin y guía a la persona hasta su primera hoja de estilo. Úsala la primera vez, cuando digan "instala el editor de vídeos", "prepara mi ordenador" o cuando falte un programa.
---
# Preparar el ordenador

Habla en el idioma de la persona, sin tecnicismos. Suele ser alguien que no programa.

1. Ejecuta `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/ev.py" revisar-equipo` (en Windows, `py` en lugar de `python3`). Si Python no existe, es lo primero que falta.
2. Si falta algo, explica en una frase para qué sirve cada cosa y di que son programas gratuitos y que Whisper descarga además un modelo de 1,5 GB la primera vez. **Pide permiso una vez** para instalarlo todo y usa los comandos que indica la revisión. En Mac, si no hay Homebrew, dale el enlace oficial (https://brew.sh): pide la contraseña del ordenador y ese paso lo hace la persona.
   - HyperFrames lo instala la persona, porque son skills nuevas: dale el comando `npx hyperframes skills update` para que lo ejecute ella. Después hay que abrir una sesión nueva.
3. Repite la revisión hasta que todo salga OK. No digas que está listo si algo falla.
4. Pregunta si quiere imágenes, vídeos o música con IA. Es opcional: necesita su propia cuenta de Magnific (o similar) conectada en los conectores de Claude. Sin eso, el editor funciona igual.
5. Pasa directamente a crear su hoja de estilo con la skill `crear-estilo`.

Probado en Mac. En Windows el programa está preparado, pero aún no se ha probado: avísalo.
