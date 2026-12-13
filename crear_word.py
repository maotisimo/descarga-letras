import re
import sys
from pathlib import Path

from docx import Document


def generar_docx(titulo, artista, contenido, nombre_archivo, album=None, fuente=None):
    """Genera un archivo Word (.docx) con el título, artista y contenido indicado."""
    doc = Document()

    # Título principal
    doc.add_heading(f"{titulo} - {artista}", level=1)

    # Metadatos opcionales (álbum y fuente)
    metadatos = []
    if album:
        metadatos.append(f"Álbum: {album}")
    if fuente:
        metadatos.append(f"Fuente: {fuente}")
    if metadatos:
        p_meta = doc.add_paragraph()
        run_meta = p_meta.add_run(" | ".join(metadatos))
        run_meta.italic = True

    # Normalizar saltos de línea y separar por estrofas/párrafos
    texto_normalizado = contenido.replace("\r\n", "\n").replace("\r", "\n").strip()
    for parrafo in re.split(r"\n{2,}", texto_normalizado):
        parrafo_limpio = parrafo.strip()
        if parrafo_limpio:
            doc.add_paragraph(parrafo_limpio)

    ruta_salida = Path(nombre_archivo)
    if ruta_salida.parent and str(ruta_salida.parent) != ".":
        ruta_salida.parent.mkdir(parents=True, exist_ok=True)

    doc.save(str(ruta_salida))
    print(f"Archivo guardado exitosamente como: {ruta_salida}")
    return str(ruta_salida)


if __name__ == "__main__":
    # Uso: python crear_word.py "Título" "Artista" "Texto..." "salida.docx"
    if len(sys.argv) < 5:
        print('Uso: python crear_word.py "Título" "Artista" "Texto..." "salida.docx"')
        sys.exit(1)

    generar_docx(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4])
