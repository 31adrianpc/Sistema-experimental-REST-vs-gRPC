#!/usr/bin/env python3
"""Consolidación del dataset final de una serie (tarea 6.2.3): el dataset por corrida con la marca
del cribado.

Lee runs/<serie>/analisis/dataset_corridas.csv, que escribe measurement/analyze_series.py, y
runs/<serie>/analisis/cribado.csv, que escribe measurement/screen_outliers.py, y escribe el
dataset final en el archivo que indica --salida. No modifica nada de lo leído.

Uso:
    python3 measurement/consolidate_dataset.py <serie> --sha256-dataset <hex>
        --sha256-cribado <hex> --salida <archivo> [--runs-dir <directorio>]

El dataset final: las columnas de dataset_corridas.csv, copiadas como texto, sin convertirlas, y
al final dos columnas de la marca del cribado (H.6.8):
- cribado_marcada: si, si alguna de las seis variables de respuesta de la corrida está marcada en
  cribado.csv; no, si ninguna lo está.
- cribado_variables: las variables marcadas, en el orden de las columnas del dataset, separadas
  por «;», o «ninguna».
Las corridas no válidas no entran en el cribado: llevan NA en las dos. Los valores y las
distancias no se copian: están en cribado.csv, que se reproduce con screen_outliers.py.

Comprobaciones: el programa termina con código 2, lista todos los casos y no escribe nada si
- la SHA-256 de alguno de los dos archivos no es la indicada;
- la cabecera de dataset_corridas.csv no es la de analyze_series.py, o la de cribado.csv no es la
  de screen_outliers.py;
- una fila tiene otro número de campos que la cabecera;
- un id_corrida se repite en el dataset, o valida no es si ni no;
- los id_corrida de cribado.csv no son exactamente los de las corridas válidas del dataset;
- una corrida válida no tiene exactamente sus seis filas, una por variable;
- la versión, la concurrencia o el payload de una fila de cribado.csv no son los de su corrida en
  el dataset, o marcada no es si ni no;
- el archivo de salida ya existe: el programa no sobrescribe.
Las huellas son obligatorias, sin valor por defecto: el programa no guarda las de ninguna serie.

Las filas van en el orden del dataset, con fin de línea \\n, como los demás archivos del
análisis.

Usa solo la biblioteca estándar de Python.
"""

import argparse
import csv
import hashlib
import io
import sys
from pathlib import Path

import analyze_series
import run_record
import screen_outliers

REPO = Path(__file__).resolve().parent.parent
DEFAULT_RUNS_DIR = REPO / "runs"
ANALYSIS_DIR = "analisis"
DATASET_NAME = "dataset_corridas.csv"
SCREENING_NAME = "cribado.csv"

VARIABLES = screen_outliers.RESPONSE_VARIABLES
SCENARIO = screen_outliers.SCENARIO
NA = analyze_series.DATASET_NA
NONE_MARKED = "ninguna"
SEPARATOR = ";"
MARK_COLUMNS = ["cribado_marcada", "cribado_variables"]


class ConsolidationError(Exception):
    """Entradas que la consolidación no acepta; el mensaje lista todos los casos."""


def sha256_of(data):
    return hashlib.sha256(data).hexdigest()


def read_csv(name, data, expected_header, problems):
    """Filas de un CSV, como listas, sin la cabecera. Anota en problems si la cabecera no es la
    esperada o si una fila tiene otro número de campos."""
    rows = list(csv.reader(io.StringIO(data.decode("utf-8"), newline="")))
    if not rows or rows[0] != expected_header:
        problems.append(f"{name}: la cabecera no es la esperada")
        return []
    body = rows[1:]
    for number, row in enumerate(body, 2):
        if len(row) != len(expected_header):
            problems.append(f"{name}, línea {number}: {len(row)} campos en lugar de "
                            f"{len(expected_header)}")
    return [row for row in body if len(row) == len(expected_header)]


def consolidate(dataset_data, screening_data):
    """Filas del dataset final, cabecera incluida, a partir del contenido de los dos archivos.
    ConsolidationError, con todos los casos, si las entradas no concuerdan."""
    problems = []
    header = analyze_series.dataset_header()
    dataset = read_csv(DATASET_NAME, dataset_data, header, problems)
    screening = read_csv(SCREENING_NAME, screening_data, screen_outliers.OUTPUT_HEADER, problems)
    if problems:
        raise ConsolidationError("\n  ".join(["entradas no válidas:"] + problems))

    column = {name: i for i, name in enumerate(header)}
    runs = {}
    for row in dataset:
        run_id = row[column["id_corrida"]]
        if run_id in runs:
            problems.append(f"{DATASET_NAME}: {run_id}: id_corrida repetido")
        if row[column["valida"]] not in ("si", "no"):
            problems.append(f"{DATASET_NAME}: {run_id}: valida no es si ni no: "
                            f"{row[column['valida']]!r}")
        runs[run_id] = row
    valid = {run_id for run_id, row in runs.items() if row[column["valida"]] == "si"}

    screen_column = {name: i for i, name in enumerate(screen_outliers.OUTPUT_HEADER)}
    marks = {}
    for row in screening:
        run_id, variable = row[screen_column["id_corrida"]], row[screen_column["variable"]]
        if run_id not in valid:
            problems.append(f"{SCREENING_NAME}: {run_id}: "
                            + ("no es una corrida válida del dataset" if run_id in runs
                               else "no está en el dataset"))
            continue
        if variable not in VARIABLES:
            problems.append(f"{SCREENING_NAME}: {run_id}: variable desconocida: {variable!r}")
            continue
        if variable in marks.setdefault(run_id, {}):
            problems.append(f"{SCREENING_NAME}: {run_id}, {variable}: fila repetida")
        for field in SCENARIO:
            if row[screen_column[field]] != runs[run_id][column[field]]:
                problems.append(f"{SCREENING_NAME}: {run_id}, {variable}: {field} "
                                f"{row[screen_column[field]]!r} distinto del dataset "
                                f"{runs[run_id][column[field]]!r}")
        mark = row[screen_column["marcada"]]
        if mark not in ("si", "no"):
            problems.append(f"{SCREENING_NAME}: {run_id}, {variable}: marcada no es si ni no: "
                            f"{mark!r}")
        marks[run_id][variable] = mark == "si"

    for run_id in sorted(valid):
        missing = [v for v in VARIABLES if v not in marks.get(run_id, {})]
        if missing:
            problems.append(f"{SCREENING_NAME}: {run_id}: faltan filas de "
                            f"{', '.join(missing)}")
    if problems:
        raise ConsolidationError("\n  ".join(["entradas no válidas:"] + problems))

    output = [header + MARK_COLUMNS]
    for row in dataset:
        run_id = row[column["id_corrida"]]
        if run_id not in valid:
            output.append(row + [NA, NA])
            continue
        marked = [v for v in VARIABLES if marks[run_id][v]]
        output.append(row + ["si" if marked else "no",
                             SEPARATOR.join(marked) if marked else NONE_MARKED])
    return output


def check_sha256(name, data, expected, problems):
    actual = sha256_of(data)
    if actual != expected.lower():
        problems.append(f"{name}: SHA-256 {actual}, no la indicada {expected}")


def parse_args(argv):
    parser = argparse.ArgumentParser(prog="consolidate_dataset.py",
                                     description="Une el dataset por corrida y la marca del "
                                                 "cribado en el dataset final.")
    parser.add_argument("series", metavar="serie")
    parser.add_argument("--sha256-dataset", required=True, metavar="hex")
    parser.add_argument("--sha256-cribado", required=True, metavar="hex")
    parser.add_argument("--salida", required=True, metavar="archivo")
    parser.add_argument("--runs-dir", default=str(DEFAULT_RUNS_DIR), metavar="directorio")
    return parser.parse_args(argv)


def main(argv):
    args = parse_args(argv)
    if not run_record.LABEL_PATTERN.fullmatch(args.series):
        print(f"consolidate_dataset: serie no válida: {args.series!r}", file=sys.stderr)
        return 2
    analysis = Path(args.runs_dir) / args.series / ANALYSIS_DIR
    out_path = Path(args.salida)
    try:
        if out_path.exists():
            raise ConsolidationError(f"{out_path} ya existe: no se sobrescribe")
        dataset_data = (analysis / DATASET_NAME).read_bytes()
        screening_data = (analysis / SCREENING_NAME).read_bytes()
        problems = []
        check_sha256(DATASET_NAME, dataset_data, args.sha256_dataset, problems)
        check_sha256(SCREENING_NAME, screening_data, args.sha256_cribado, problems)
        if problems:
            raise ConsolidationError("\n  ".join(["entradas no válidas:"] + problems))
        output = consolidate(dataset_data, screening_data)
        text = io.StringIO()
        csv.writer(text, lineterminator="\n").writerows(output)
        with open(out_path, "x", newline="", encoding="utf-8") as f:
            f.write(text.getvalue())
    except (OSError, ConsolidationError) as e:
        print(f"consolidate_dataset: {e}", file=sys.stderr)
        return 2
    marked = sum(row[-2] == "si" for row in output[1:])
    unscreened = sum(row[-2] == NA for row in output[1:])
    print(f"Serie {args.series}: {len(output) - 1} corridas; {marked} marcadas, "
          f"{len(output) - 1 - marked - unscreened} sin marcas y {unscreened} no válidas (NA)")
    print(f"Archivo: {out_path}, {len(output[0])} columnas, SHA-256 "
          f"{sha256_of(out_path.read_bytes())}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
