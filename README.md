# descarga-letras

Herramienta en Python y skill de Antigravity para buscar letras de canciones en **[LRCLIB](https://lrclib.net)** y **[Lyrics.ovh](https://lyrics.ovh)** y generar automáticamente un documento Word (`.docx`).

## Instalación

```bash
pip install -r requirements.txt
```

## Uso desde terminal

### Buscar letra y generar `.docx` automáticamente

Con formato `"canción" - "nombre de grupo"`:

```bash
python3 buscar_letras.py "Bohemian Rhapsody - Queen"
```

O pasando canción y grupo por separado:

```bash
python3 buscar_letras.py "Bohemian Rhapsody" "Queen"
python3 buscar_letras.py --cancion "Bohemian Rhapsody" --artista "Queen"
```

Opciones adicionales:

- `--fuente auto|lrclib|lyrics.ovh`: elige el servicio (por defecto `auto`: busca primero en `lrclib.net` y, si no encuentra resultado, usa `lyrics.ovh`).
- `-o` / `--salida ruta/archivo.docx`: define un nombre o ruta de salida personalizada.
- `--dir carpeta`: guarda el `.docx` en otra carpeta manteniendo el nombre automático `<cancion>_<artista>.docx`.
- `--solo-texto`: muestra la letra en consola sin crear el archivo `.docx`.

### Generar `.docx` a partir de texto manual

```bash
python3 crear_word.py "Título" "Artista" "Primera estrofa\n\nSegunda estrofa" "salida.docx"
```

## Skill de Antigravity

La skill del agente está versionada en `.agents/skills/generar-word-cancion/SKILL.md`.

Al clonar este repositorio en cualquier ordenador y abrirlo con Antigravity, la skill se detecta automáticamente: basta con pedir una canción con el formato `"canción" - "nombre de grupo"` para que el agente consulte `lrclib.net` y `lyrics.ovh` y genere el `.docx`.

## Pruebas

```bash
python3 -m unittest discover -s tests -v
```

Espero que sea de utilidad
