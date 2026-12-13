import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock

from docx import Document

import buscar_letras
from crear_word import generar_docx


def _mock_response(status_code: int, json_data=None, headers=None):
    resp = MagicMock()
    resp.status_code = status_code
    resp.headers = headers or {}
    if isinstance(json_data, Exception):
        resp.json.side_effect = json_data
    else:
        resp.json.return_value = json_data
    return resp


class TestUtilidades(unittest.TestCase):
    def test_parsear_consulta_con_comillas_y_guion(self):
        titulo, artista = buscar_letras.parsear_consulta('"Bohemian Rhapsody" - "Queen"')
        self.assertEqual(titulo, "Bohemian Rhapsody")
        self.assertEqual(artista, "Queen")

    def test_parsear_consulta_con_guion_en_artista(self):
        titulo, artista = buscar_letras.parsear_consulta("All the Small Things - Blink-182")
        self.assertEqual(titulo, "All the Small Things")
        self.assertEqual(artista, "Blink-182")

    def test_parsear_consulta_invalida(self):
        with self.assertRaises(ValueError):
            buscar_letras.parsear_consulta("Solo un titulo sin separador")

    def test_generar_nombre_archivo_limpio(self):
        ruta = buscar_letras.generar_nombre_archivo("Entre Dos Tierras", "Héroes del Silencio")
        self.assertEqual(ruta.name, "entre_dos_tierras_heroes_del_silencio.docx")

    def test_limpiar_lrc(self):
        lrc = "[00:12.34] Primera línea\n[00:15.00] Segunda línea\n"
        self.assertEqual(buscar_letras._limpiar_lrc(lrc), "Primera línea\nSegunda línea")


class TestProveedores(unittest.TestCase):
    def test_buscar_en_lrclib_prefiere_plain_lyrics(self):
        session = MagicMock()
        session.get.return_value = _mock_response(
            200,
            [
                {
                    "trackName": "Yellow",
                    "artistName": "Coldplay",
                    "albumName": "Parachutes",
                    "instrumental": False,
                    "plainLyrics": "Look at the stars\n\nLook how they shine for you",
                    "syncedLyrics": "[00:01.00] Look at the stars",
                }
            ],
        )

        resultado = buscar_letras.buscar_en_lrclib("Yellow", "Coldplay", session=session)
        self.assertIsNotNone(resultado)
        self.assertEqual(resultado.fuente, "lrclib.net")
        self.assertEqual(resultado.album, "Parachutes")
        self.assertIn("Look at the stars", resultado.letra)

    def test_buscar_en_lrclib_usa_synced_si_no_hay_plain(self):
        session = MagicMock()
        session.get.return_value = _mock_response(
            200,
            [
                {
                    "trackName": "Yellow",
                    "artistName": "Coldplay",
                    "instrumental": False,
                    "plainLyrics": None,
                    "syncedLyrics": "[00:10.50] Look at the stars\n[00:15.20] Look how they shine",
                }
            ],
        )

        resultado = buscar_letras.buscar_en_lrclib("Yellow", "Coldplay", session=session)
        self.assertIsNotNone(resultado)
        self.assertEqual(resultado.letra, "Look at the stars\nLook how they shine")

    def test_buscar_en_lyrics_ovh_limpia_cabecera(self):
        session = MagicMock()
        session.get.return_value = _mock_response(
            200,
            {"lyrics": "Paroles de la chanson Yellow par Coldplay\r\nLook at the stars\r\n\r\nShine"},
        )

        resultado = buscar_letras.buscar_en_lyrics_ovh("Yellow", "Coldplay", session=session)
        self.assertIsNotNone(resultado)
        self.assertEqual(resultado.fuente, "lyrics.ovh")
        self.assertEqual(resultado.letra, "Look at the stars\n\nShine")

    def test_buscar_letra_auto_hace_fallback_a_lyrics_ovh(self):
        session = MagicMock()
        session.get.side_effect = [
            _mock_response(200, []),  # lrclib búsqueda estructurada vacía
            _mock_response(200, []),  # lrclib búsqueda libre vacía
            _mock_response(200, {"lyrics": "Primera estrofa\n\nSegunda estrofa"}),  # lyrics.ovh
        ]

        resultado = buscar_letras.buscar_letra("Canción Test", "Grupo Test", fuente="auto", session=session)
        self.assertIsNotNone(resultado)
        self.assertEqual(resultado.fuente, "lyrics.ovh")
        self.assertEqual(resultado.letra, "Primera estrofa\n\nSegunda estrofa")


class TestGeneracionDocx(unittest.TestCase):
    def test_generar_docx_crea_documento_valido(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            ruta = Path(tmpdir) / "yellow_coldplay.docx"
            generar_docx(
                "Yellow",
                "Coldplay",
                "Estrofa 1 línea 1\nEstrofa 1 línea 2\n\nEstrofa 2",
                str(ruta),
                album="Parachutes",
                fuente="lrclib.net",
            )
            self.assertTrue(ruta.exists())

            doc = Document(str(ruta))
            textos = [p.text for p in doc.paragraphs]
            self.assertEqual(textos[0], "Yellow - Coldplay")
            self.assertEqual(textos[1], "Álbum: Parachutes | Fuente: lrclib.net")
            self.assertEqual(textos[2], "Estrofa 1 línea 1\nEstrofa 1 línea 2")
            self.assertEqual(textos[3], "Estrofa 2")


if __name__ == "__main__":
    unittest.main()
