"""Buscador de letras de canciones en lrclib.net y lyrics.ovh con salida a .docx."""

import argparse
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path
import re
import sys
import time
import unicodedata
from urllib.parse import quote

import requests

from crear_word import generar_docx

USER_AGENT = "descarga-letras v1.0.0 (https://github.com/maotisimo/descarga-letras)"
LRCLIB_SEARCH_URL = "https://lrclib.net/api/search"
LYRICS_OVH_URL = "https://api.lyrics.ovh/v1/{artist}/{title}"
DEFAULT_TIMEOUT = 15

_COMILLAS = '"\'«»“”‘’'
_RE_TIMESTAMP_LRC = re.compile(r"\[(?:\d{1,2}:)?\d{1,2}:\d{2}(?:[.,]\d{1,3})?\]\s*")
_RE_PAROLES_HEADER = re.compile(r"^Paroles de la chanson .*? par .*?\n+", re.IGNORECASE)


@dataclass
class ResultadoLetra:
    """Resultado de una búsqueda exitosa de letra."""

    titulo: str
    artista: str
    letra: str
    fuente: str
    album: str | None = None


def _normalizar_texto(texto: str) -> str:
    """Convierte a minúsculas sin tildes ni signos para comparar similitud."""
    sin_tildes = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    solo_alfanum = re.sub(r"[^a-z0-9]+", " ", sin_tildes.lower())
    return solo_alfanum.strip()


def _similitud(a: str, b: str) -> float:
    """Calcula la similitud [0..1] entre dos cadenas normalizadas."""
    na = _normalizar_texto(a)
    nb = _normalizar_texto(b)
    if not na or not nb:
        return 0.0
    if na == nb:
        return 1.0
    ratio = SequenceMatcher(None, na, nb).ratio()
    if na in nb or nb in na:
        ratio = max(ratio, 0.85)
    return ratio


def _limpiar_lrc(synced_lyrics: str) -> str:
    """Elimina las marcas de tiempo [mm:ss.xx] de letras sincronizadas en formato LRC."""
    lineas = [_RE_TIMESTAMP_LRC.sub("", linea).rstrip() for linea in synced_lyrics.splitlines()]
    return "\n".join(lineas).strip()


def _limpiar_letra(texto: str) -> str:
    """Normaliza saltos de línea y limpia cabeceras redundantes de proveedores."""
    limpio = texto.replace("\r\n", "\n").replace("\r", "\n")
    limpio = _RE_PAROLES_HEADER.sub("", limpio)
    limpio = re.sub(r"\n{3,}", "\n\n", limpio)
    return limpio.strip()


def parsear_consulta(consulta: str) -> tuple[str, str]:
    """Separa una entrada con formato '"canción" - "nombre de grupo"' en (titulo, artista)."""
    texto = consulta.strip()
    # Priorizar separadores con espacios alrededor para no romper guiones internos (ej. "Blink-182")
    partes = re.split(r"\s+[-–—]\s+", texto, maxsplit=1)
    if len(partes) != 2:
        # Fallback si no hubo espacios alrededor del guion
        partes = re.split(r"[-–—]", texto, maxsplit=1)
    if len(partes) != 2:
        raise ValueError(
            'Formato no reconocido. Usa: "canción" - "nombre de grupo" '
            'o pasa --cancion y --artista por separado.'
        )

    titulo = partes[0].strip().strip(_COMILLAS).strip()
    artista = partes[1].strip().strip(_COMILLAS).strip()
    if not titulo or not artista:
        raise ValueError("Tanto el nombre de la canción como el del grupo/artista son obligatorios.")
    return titulo, artista


def generar_nombre_archivo(titulo: str, artista: str, directorio: str | Path = ".") -> Path:
    """Genera una ruta de archivo .docx limpia a partir del título y el artista."""
    slug_titulo = re.sub(r"\s+", "_", _normalizar_texto(titulo)) or "cancion"
    slug_artista = re.sub(r"\s+", "_", _normalizar_texto(artista)) or "artista"
    nombre = f"{slug_titulo}_{slug_artista}.docx"
    return Path(directorio) / nombre


def _peticion_lrclib(
    params: dict[str, str],
    timeout: int = DEFAULT_TIMEOUT,
    session: requests.Session | None = None,
) -> list[dict]:
    """Ejecuta una consulta GET contra /api/search de lrclib.net respetando User-Agent y Retry-After."""
    cliente = session or requests
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}

    for intento in range(2):
        try:
            resp = cliente.get(LRCLIB_SEARCH_URL, params=params, headers=headers, timeout=timeout)
        except requests.RequestException:
            return []

        if resp.status_code in (429, 503) and intento == 0:
            retry_after = resp.headers.get("Retry-After", "1")
            try:
                espera = min(max(float(retry_after), 0.5), 3.0)
            except ValueError:
                espera = 1.0
            time.sleep(espera)
            continue

        if resp.status_code != 200:
            return []

        try:
            datos = resp.json()
        except ValueError:
            return []
        return datos if isinstance(datos, list) else []

    return []


def _elegir_mejor_lrclib(registros: list[dict], titulo: str, artista: str) -> ResultadoLetra | None:
    """Selecciona el registro de LRCLIB con mejor coincidencia y letra disponible."""
    mejor_puntaje = -1.0
    mejor_resultado: ResultadoLetra | None = None

    for item in registros:
        if not isinstance(item, dict) or item.get("instrumental"):
            continue

        plain = (item.get("plainLyrics") or "").strip()
        synced = (item.get("syncedLyrics") or "").strip()
        if plain:
            letra = _limpiar_letra(plain)
            bonus_plain = 0.05
        elif synced:
            letra = _limpiar_letra(_limpiar_lrc(synced))
            bonus_plain = 0.0
        else:
            continue

        if not letra:
            continue

        track_name = (item.get("trackName") or item.get("name") or "").strip()
        artist_name = (item.get("artistName") or "").strip()

        sim_titulo = _similitud(titulo, track_name)
        sim_artista = _similitud(artista, artist_name)

        # Evitar devolver una canción completamente distinta
        if sim_titulo < 0.45 or sim_artista < 0.45:
            continue

        puntaje = (sim_titulo * 0.55) + (sim_artista * 0.45) + bonus_plain
        if puntaje > mejor_puntaje:
            mejor_puntaje = puntaje
            mejor_resultado = ResultadoLetra(
                titulo=track_name or titulo,
                artista=artist_name or artista,
                letra=letra,
                fuente="lrclib.net",
                album=(item.get("albumName") or "").strip() or None,
            )

    return mejor_resultado


def buscar_en_lrclib(
    titulo: str,
    artista: str,
    timeout: int = DEFAULT_TIMEOUT,
    session: requests.Session | None = None,
) -> ResultadoLetra | None:
    """Busca la letra en https://lrclib.net usando búsqueda estructurada y fallback con q."""
    registros = _peticion_lrclib(
        {"track_name": titulo, "artist_name": artista},
        timeout=timeout,
        session=session,
    )
    resultado = _elegir_mejor_lrclib(registros, titulo, artista)
    if resultado:
        return resultado

    # Fallback: búsqueda libre combinada
    registros_q = _peticion_lrclib(
        {"q": f"{titulo} {artista}"},
        timeout=timeout,
        session=session,
    )
    return _elegir_mejor_lrclib(registros_q, titulo, artista)


def buscar_en_lyrics_ovh(
    titulo: str,
    artista: str,
    timeout: int = DEFAULT_TIMEOUT,
    session: requests.Session | None = None,
) -> ResultadoLetra | None:
    """Busca la letra en https://api.lyrics.ovh/v1/{artist}/{title}."""
    cliente = session or requests
    url = LYRICS_OVH_URL.format(
        artist=quote(artista.strip(), safe=""),
        title=quote(titulo.strip(), safe=""),
    )
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}

    try:
        resp = cliente.get(url, headers=headers, timeout=timeout)
    except requests.RequestException:
        return None

    if resp.status_code != 200:
        return None

    try:
        datos = resp.json()
    except ValueError:
        return None

    if not isinstance(datos, dict):
        return None

    letra_bruta = datos.get("lyrics")
    if not isinstance(letra_bruta, str) or not letra_bruta.strip():
        return None

    letra = _limpiar_letra(letra_bruta)
    if not letra:
        return None

    return ResultadoLetra(
        titulo=titulo.strip(),
        artista=artista.strip(),
        letra=letra,
        fuente="lyrics.ovh",
        album=None,
    )


def buscar_letra(
    titulo: str,
    artista: str,
    fuente: str = "auto",
    timeout: int = DEFAULT_TIMEOUT,
    session: requests.Session | None = None,
) -> ResultadoLetra | None:
    """Busca la letra en lrclib.net y/o lyrics.ovh según la fuente seleccionada."""
    fuente_norm = fuente.lower().strip()
    if fuente_norm == "lrclib":
        proveedores = [buscar_en_lrclib]
    elif fuente_norm in ("lyrics.ovh", "lyrics_ovh", "lyricsovh"):
        proveedores = [buscar_en_lyrics_ovh]
    elif fuente_norm == "auto":
        # LRCLIB primero (búsqueda tolerante + metadatos), lyrics.ovh como respaldo
        proveedores = [buscar_en_lrclib, buscar_en_lyrics_ovh]
    else:
        raise ValueError(f"Fuente no válida: {fuente}. Usa 'auto', 'lrclib' o 'lyrics.ovh'.")

    for proveedor in proveedores:
        resultado = proveedor(titulo, artista, timeout=timeout, session=session)
        if resultado:
            return resultado
    return None


def _construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            'Busca la letra de una canción en lrclib.net y lyrics.ovh '
            'y genera un documento Word (.docx).'
        )
    )
    parser.add_argument(
        "consulta",
        nargs="*",
        help='Formato "Canción - Grupo" o dos argumentos: "Canción" "Grupo".',
    )
    parser.add_argument("--cancion", "-c", help="Nombre de la canción.")
    parser.add_argument("--artista", "-a", help="Nombre del grupo o artista.")
    parser.add_argument(
        "--salida",
        "-o",
        help="Ruta del archivo .docx de salida (por defecto: <cancion>_<artista>.docx).",
    )
    parser.add_argument(
        "--dir",
        dest="directorio",
        default=".",
        help="Carpeta donde guardar el .docx si no se indica --salida (por defecto: carpeta actual).",
    )
    parser.add_argument(
        "--fuente",
        choices=["auto", "lrclib", "lyrics.ovh"],
        default="auto",
        help="Servicio a consultar: auto (lrclib y luego lyrics.ovh), lrclib o lyrics.ovh.",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=DEFAULT_TIMEOUT,
        help=f"Tiempo máximo de espera por petición en segundos (por defecto: {DEFAULT_TIMEOUT}).",
    )
    parser.add_argument(
        "--solo-texto",
        action="store_true",
        help="Muestra la letra por pantalla sin crear el archivo .docx.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _construir_parser()
    args = parser.parse_args(argv)

    if args.cancion and args.artista:
        titulo, artista = args.cancion.strip(), args.artista.strip()
    elif len(args.consulta) == 1:
        try:
            titulo, artista = parsear_consulta(args.consulta[0])
        except ValueError as err:
            print(f"Error: {err}", file=sys.stderr)
            return 1
    elif len(args.consulta) == 2:
        titulo = args.consulta[0].strip().strip(_COMILLAS).strip()
        artista = args.consulta[1].strip().strip(_COMILLAS).strip()
    else:
        parser.print_help(sys.stderr)
        return 1

    print(f'Buscando letra de "{titulo}" - "{artista}" (fuente: {args.fuente})...')
    resultado = buscar_letra(titulo, artista, fuente=args.fuente, timeout=args.timeout)

    if not resultado:
        print(
            f'No se encontró la letra para "{titulo}" - "{artista}" '
            "en lrclib.net ni en lyrics.ovh.",
            file=sys.stderr,
        )
        return 1

    print(f"Letra encontrada en: {resultado.fuente}")
    if args.solo_texto:
        print(f"\n{resultado.titulo} - {resultado.artista}\n")
        print(resultado.letra)
        return 0

    ruta_salida = (
        Path(args.salida)
        if args.salida
        else generar_nombre_archivo(titulo, artista, directorio=args.directorio)
    )
    generar_docx(
        resultado.titulo,
        resultado.artista,
        resultado.letra,
        str(ruta_salida),
        album=resultado.album,
        fuente=resultado.fuente,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
