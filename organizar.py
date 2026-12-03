#!/usr/bin/env python3
"""Organiza los archivos de una carpeta en subcarpetas según su tipo
(o, con --por-fecha, según el año y mes en que se modificaron).

Por defecto solo SIMULA (muestra qué haría). Usa --aplicar para mover
de verdad y --deshacer para revertir la última organización.
"""
import argparse
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

LOG_NOMBRE = ".organizador-log.json"

CATEGORIAS = {
    "Imágenes": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".bmp", ".heic", ".tiff"},
    "Documentos": {".pdf", ".doc", ".docx", ".odt", ".txt", ".md", ".rtf",
                   ".xls", ".xlsx", ".ods", ".csv", ".ppt", ".pptx", ".odp", ".epub"},
    "Audio": {".mp3", ".wav", ".flac", ".ogg", ".m4a", ".aac", ".opus"},
    "Video": {".mp4", ".mkv", ".avi", ".mov", ".webm", ".wmv"},
    "Comprimidos": {".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz", ".tgz"},
    "Instaladores": {".deb", ".rpm", ".appimage", ".flatpakref", ".exe", ".msi", ".dmg", ".iso"},
}
OTROS = "Otros"

# Descargas a medias: nunca se tocan.
EN_CURSO = {".part", ".crdownload", ".tmp", ".download"}


def categoria_de(archivo: Path) -> str:
    ext = archivo.suffix.lower()
    for nombre, extensiones in CATEGORIAS.items():
        if ext in extensiones:
            return nombre
    return OTROS


def mes_de(archivo: Path) -> str:
    """Año y mes de la última modificación del archivo, p. ej. '2026-12'."""
    return datetime.fromtimestamp(archivo.stat().st_mtime).strftime("%Y-%m")


def destino_libre(destino: Path) -> Path:
    """Devuelve una ruta que no exista: 'foto.jpg' -> 'foto (1).jpg'."""
    if not destino.exists():
        return destino
    n = 1
    while True:
        candidato = destino.with_name(f"{destino.stem} ({n}){destino.suffix}")
        if not candidato.exists():
            return candidato
        n += 1


def archivos_a_organizar(carpeta: Path) -> list[Path]:
    return sorted(
        p for p in carpeta.iterdir()
        if p.is_file()
        and not p.is_symlink()
        and not p.name.startswith(".")
        and p.suffix.lower() not in EN_CURSO
    )


def leer_log(carpeta: Path) -> list:
    log = carpeta / LOG_NOMBRE
    if not log.exists():
        return []
    return json.loads(log.read_text(encoding="utf-8"))


def escribir_log(carpeta: Path, ejecuciones: list) -> None:
    log = carpeta / LOG_NOMBRE
    if ejecuciones:
        log.write_text(json.dumps(ejecuciones, ensure_ascii=False, indent=2), encoding="utf-8")
    elif log.exists():
        log.unlink()


def organizar(carpeta: Path, aplicar: bool = False, por_fecha: bool = False) -> list[tuple[str, str]]:
    """Clasifica los archivos por tipo (o por año-mes si por_fecha).

    Devuelve la lista de (origen, destino) relativos a la carpeta.
    """
    clasificar = mes_de if por_fecha else categoria_de
    movimientos = []
    carpetas_creadas = []
    for archivo in archivos_a_organizar(carpeta):
        subcarpeta = carpeta / clasificar(archivo)
        if aplicar:
            if not subcarpeta.exists():
                subcarpeta.mkdir()
                carpetas_creadas.append(subcarpeta.name)
            destino = destino_libre(subcarpeta / archivo.name)
            shutil.move(str(archivo), str(destino))
        else:
            destino = subcarpeta / archivo.name
        movimientos.append((archivo.name, str(destino.relative_to(carpeta))))

    if aplicar and movimientos:
        ejecuciones = leer_log(carpeta)
        ejecuciones.append({
            "fecha": datetime.now().isoformat(timespec="seconds"),
            "movimientos": [{"origen": o, "destino": d} for o, d in movimientos],
            "carpetas_creadas": carpetas_creadas,
        })
        escribir_log(carpeta, ejecuciones)
    return movimientos


def deshacer(carpeta: Path) -> list[tuple[str, str]]:
    """Revierte la última organización. Devuelve (desde, hacia) de cada archivo restaurado."""
    ejecuciones = leer_log(carpeta)
    if not ejecuciones:
        return []
    ultima = ejecuciones.pop()
    restaurados = []
    for mov in reversed(ultima["movimientos"]):
        actual = carpeta / mov["destino"]
        if not actual.exists():
            print(f"  ⚠ No encontrado, se omite: {mov['destino']}", file=sys.stderr)
            continue
        original = destino_libre(carpeta / mov["origen"])
        shutil.move(str(actual), str(original))
        restaurados.append((mov["destino"], original.name))

    # Borra solo las carpetas que creó el organizador y que han quedado vacías.
    for nombre in ultima.get("carpetas_creadas", []):
        sub = carpeta / nombre
        if sub.is_dir() and not any(sub.iterdir()):
            sub.rmdir()

    escribir_log(carpeta, ejecuciones)
    return restaurados


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("carpeta", type=Path, help="carpeta a organizar")
    grupo = parser.add_mutually_exclusive_group()
    grupo.add_argument("--aplicar", action="store_true", help="mover los archivos de verdad")
    grupo.add_argument("--deshacer", action="store_true", help="revertir la última organización")
    parser.add_argument("--por-fecha", action="store_true",
                        help="agrupar por año-mes de modificación (2026-12/) en vez de por tipo")
    args = parser.parse_args(argv)
    if args.deshacer and args.por_fecha:
        parser.error("--por-fecha no se combina con --deshacer (deshacer siempre revierte la última ejecución)")

    carpeta = args.carpeta.expanduser().resolve()
    if not carpeta.is_dir():
        print(f"Error: '{carpeta}' no es una carpeta.", file=sys.stderr)
        return 1

    if args.deshacer:
        restaurados = deshacer(carpeta)
        if not restaurados:
            print("No hay nada que deshacer.")
        for desde, hacia in restaurados:
            print(f"  ↩ {desde}  →  {hacia}")
        print(f"\n{len(restaurados)} archivo(s) restaurado(s).")
        return 0

    movimientos = organizar(carpeta, aplicar=args.aplicar, por_fecha=args.por_fecha)
    if not movimientos:
        print("No hay archivos que organizar.")
        return 0
    for origen, destino in movimientos:
        print(f"  {origen}  →  {destino}")
    if args.aplicar:
        print(f"\n✓ {len(movimientos)} archivo(s) movido(s). Usa --deshacer para revertir.")
    else:
        print(f"\n(Simulación: no se ha movido nada. Usa --aplicar para hacerlo de verdad.)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
