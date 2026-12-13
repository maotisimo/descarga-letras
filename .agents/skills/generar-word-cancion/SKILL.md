---
name: generar-word-cancion
description: >-
  Busca la letra de una canción en lrclib.net y lyrics.ovh y genera un documento Word (.docx).
  Usar cuando el usuario pida la letra, ficha o análisis de una canción en Word, o envíe una
  petición con el formato "canción" - "nombre de grupo".
---

# Generar documento Word con letra de canción

Cuando el usuario te pida una canción con el formato `"canción" - "nombre de grupo"` o solicite la letra, ficha o análisis de una canción en formato Word (`.docx`):

1. **Identifica la canción y el artista/grupo** a partir del mensaje del usuario (por ejemplo, `"Bohemian Rhapsody" - "Queen"` -> título `Bohemian Rhapsody`, artista `Queen`).
2. **Busca la letra y genera el `.docx` automáticamente** ejecutando desde la raíz del proyecto:
   ```bash
   python3 buscar_letras.py "<canción>" "<artista>"
   ```
   - `buscar_letras.py` consulta primero `https://lrclib.net` y, si no encuentra resultado, usa `https://api.lyrics.ovh` como respaldo.
   - Si el usuario especifica un servicio concreto, añade `--fuente lrclib` o `--fuente lyrics.ovh`.
   - El script genera automáticamente un archivo limpio `<cancion>_<artista>.docx` mediante `crear_word.py`.
3. **Caso alternativo (texto personalizado, ficha o análisis):** si el usuario proporciona su propio texto o pide una ficha/análisis en lugar de descargar la letra de los servicios, ejecuta directamente:
   ```bash
   python3 crear_word.py "<Título>" "<Artista>" "<Texto formateado>" "<cancion_artista.docx>"
   ```
4. **Si no se encuentra en ninguno de los dos servicios:** informa claramente de que se consultaron `lrclib.net` y `lyrics.ovh` sin resultado, comprueba posibles erratas en el título/artista y ofrece generar el `.docx` si el usuario facilita el texto.
5. **Entrega al usuario:**
   - Confirma que el archivo `.docx` está listo, indicando su nombre/ruta y la fuente utilizada (`lrclib.net` o `lyrics.ovh`).
   - Proporciona un enlace clicable al archivo generado y, si estás en un entorno remoto con `attach_project_resource` disponible, adjunta el `.docx` (`type: "user/file"`) para que el usuario pueda descargarlo directamente.
