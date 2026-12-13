---
name: generar-word-cancion
description: Genera un documento Word con información o letras solicitadas por el usuario
---

Cuando el usuario te pida la letra, ficha o análisis de una canción y quiera un Word:
1. Obtén el texto correspondiente (usando búsqueda web, una API configurada vía MCP o el texto proporcionado). Respeta los límites de derechos de autor si se trata de letras comerciales completas.
2. Ejecuta el script `crear_word.py` mediante la terminal pasando el título, el artista, el texto formateado y un nombre de archivo limpio (ej. `cancion_artista.docx`).
3. Confirma al usuario que el archivo `.docx` ya está listo en la carpeta del proyecto.
