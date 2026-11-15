#!/usr/bin/env python3
"""Lista de las corridas restantes de una sesión detenida (tarea 5.3.1).

Una corrida abortada detiene la sesión (measurement/harness.py). Esta herramienta deriva, de la
lista con la que se lanzó la sesión, la de las corridas que no llegaron a registrarse en la serie,
para seguir en la misma serie con measurement/session.py.

Uso:
    python3 measurement/remaining_runs.py <serie> <lista_de_origen.csv> <salida.csv> \\
        [--runs-dir <directorio>]

Reglas:
- Quedan las corridas de la lista de origen cuyo id no está en el registro de la serie,
  runs/<serie>/corridas.csv, con su posición y en su orden, sin barajar.
- Las que ya están registradas quedan fuera, también la abortada: su id ya existe, y el registro
  no admite repetirlo. Se avisa de cada una; las registradas como no válidas, la abortada entre
  ellas, van a la lista final de repeticiones, que no es esta.
- Si una corrida no registrada tiene ya su carpeta en runs/, la herramienta se detiene sin
  escribir nada: el registro de ejecución se negaría a correrla, y hay que aclarar a mano qué pasó.

La salida empieza con líneas de metadatos «# clave: valor»: la lista de origen, su suma SHA-256,
la serie y el número de corridas excluidas, además de los metadatos de la lista de origen con el
prefijo «origen.». El archivo de salida no se sobrescribe si existe.

Sale con 0 si escribe la lista; con 1 si no queda ninguna corrida o una corrida restante tiene ya
su carpeta; y con 2 si los argumentos o los archivos no son válidos.

Usa solo la biblioteca estándar de Python.
"""

import argparse
import csv
import hashlib
import io
import os
import sys
from pathlib import Path

import run_record
from run_record import RUN_LIST_HEADER

REPO = Path(__file__).resolve().parent.parent
DEFAULT_RUNS_DIR = REPO / "runs"
GENERATOR = "measurement/remaining_runs.py"


def file_sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def registered_rows(registry):
    """Filas del registro de la serie por id, o un diccionario vacío si no existe."""
    if run_record.read_header(registry) is None:
        return {}
    with open(registry, newline="") as f:
        return {row["id_corrida"]: row for row in csv.DictReader(f)}


def remaining(series, origin, runs_dir):
    """(restantes, excluidas, con carpeta): RunParams de la lista de origen, en su orden; las
    excluidas, con su fila del registro."""
    runs = run_record.parse_run_list(origin, series)
    registry = run_record.series_registry(runs_dir, series)
    rows = registered_rows(registry)
    left, excluded, with_dir = [], [], []
    for params in runs:
        if params.run_id in rows:
            excluded.append((params, rows[params.run_id]))
        else:
            left.append(params)
            if (Path(runs_dir) / params.run_id).exists():
                with_dir.append(params)
    return left, excluded, with_dir


def render(meta, runs):
    out = io.StringIO()
    out.write(run_record.format_list_metadata(meta))
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(RUN_LIST_HEADER)
    for params in runs:
        m = params.as_metadata()
        writer.writerow([m["version"], m["concurrencia"], m["payload"], m["replica"],
                         m["posicion"], m["calentamiento_s"], m["medicion_s"], m["cierre_s"],
                         m["captura"]])
    return out.getvalue()


def parse_args(argv):
    parser = argparse.ArgumentParser(prog="remaining_runs.py",
                                     description="Lista de las corridas restantes de una sesión.")
    parser.add_argument("series", metavar="serie")
    parser.add_argument("origin", metavar="lista_de_origen.csv")
    parser.add_argument("output", metavar="salida.csv")
    parser.add_argument("--runs-dir", default=str(DEFAULT_RUNS_DIR))
    return parser.parse_args(argv)


def say(text):
    print(f"remaining_runs: {text}", file=sys.stderr)


def main(argv):
    try:
        args = parse_args(argv)
    except SystemExit as e:
        return 2 if e.code else 0
    try:
        left, excluded, with_dir = remaining(args.series, args.origin, args.runs_dir)
        origin_meta = run_record.list_metadata(args.origin)
    except (OSError, ValueError) as e:
        say(f"no se puede derivar la lista: {e}")
        return 2
    for params, row in excluded:
        if row["valida"] == "true":
            say(f"fuera, ya registrada y válida: {params.run_id}")
        else:
            say(f"fuera, ya registrada y NO válida, para la lista final de repeticiones: "
                f"{params.run_id} ({row['causa_invalidez']})")
    if with_dir:
        say("no se escribe nada: estas corridas no están registradas pero tienen ya carpeta en "
            "runs/: " + ", ".join(p.run_id for p in with_dir))
        return 1
    if not left:
        say("no queda ninguna corrida por ejecutar; no se escribe nada")
        return 1
    meta = {"generador": GENERATOR, "serie": args.series, "origen": args.origin,
            "origen_sha256": file_sha256(args.origin), "excluidas": len(excluded),
            "restantes": len(left)}
    meta.update({f"origen.{key}": value for key, value in origin_meta.items()})
    try:
        with open(args.output, "x", newline="") as f:
            f.write(render(meta, left))
    except FileExistsError:
        say(f"{args.output} ya existe; no se sobrescribe")
        return 2
    except OSError as e:
        say(f"no se pudo escribir {args.output}: {e}")
        return 2
    say(f"{len(left)} corridas restantes en {os.path.relpath(args.output)}; "
        f"{len(excluded)} fuera")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
