import sys
from docx import Document

def generar_docx(titulo, artista, contenido, nombre_archivo):
    doc = Document()
    
    # Título principal
    doc.add_heading(f"{titulo} - {artista}", level=1)
    
    # Cuerpo del documento
    for parrafo in contenido.split("\n\n"):
        doc.add_paragraph(parrafo)
        
    doc.save(nombre_archivo)
    print(f"Archivo guardado exitosamente como: {nombre_archivo}")

if __name__ == "__main__":
    # Uso: python crear_word.py "Título" "Artista" "Texto..." "salida.docx"
    if len(sys.argv) < 5:
        print("Faltan argumentos")
        sys.exit(1)
        
    generar_docx(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4])
