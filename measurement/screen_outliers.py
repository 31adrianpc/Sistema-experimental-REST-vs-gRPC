#!/usr/bin/env python3
"""Cribado de corridas atípicas de una serie (tarea 6.2.2): la regla de cribado de H.6.8.

Lee runs/<serie>/analisis/dataset_corridas.csv, que escribe measurement/analyze_series.py, y
escribe runs/<serie>/analisis/cribado.csv. No modifica nada de lo leído.

Uso:
    python3 measurement/screen_outliers.py <serie> [--runs-dir <directorio>]

La regla (H.6.8): se marca toda corrida cuyo valor, en alguna de las seis variables de respuesta
de H.6.3, queda fuera del intervalo formado por la mediana de las réplicas de su escenario más o
menos tres veces su desviación absoluta mediana, escalada por 1,4826. La regla no excluye
corridas: solo selecciona las que se investigan.

Convenciones:
- El escenario es la combinación de versión, concurrencia y payload.
- Solo entran en el cribado las corridas válidas (valida = si). Las no válidas no se usan en la
  mediana ni en la MAD, y no tienen filas en cribado.csv.
- La mediana de un número par de valores es la media de los dos centrales. La MAD es la mediana
  de |x − mediana| de las réplicas del escenario; la MAD escalada, 1,4826 · MAD.
- La distancia de una corrida es (x − mediana) / MAD escalada: positiva por encima de la mediana
  y negativa por debajo.
- El límite no marca: el intervalo es cerrado, y una corrida queda fuera de él, y se marca, solo
  si |x − mediana| > 3 · MAD escalada. Una corrida a exactamente 3 MAD escaladas no se marca.
- La aritmética es exacta, con fracciones a partir del texto decimal del dataset, para que la
  comparación con el límite no dependa del redondeo de coma flotante.
- Si la MAD de algún escenario y variable vale 0, la distancia no está definida: el programa
  termina con código 2, lista esos casos y no escribe nada. No se marca nada por convención.
- También termina con código 2 sin escribir nada si falta una columna, si valida no es si ni no,
  si un id_corrida se repite o si una corrida válida tiene NA o un valor no numérico en alguna de
  las seis variables.

cribado.csv: una fila por corrida válida y variable, en el orden del dataset y, dentro de cada
corrida, en el de sus columnas. El valor, la mediana y la MAD escalada van exactos, sin exponente:
los dos últimos son decimales finitos, porque los valores del dataset lo son. La distancia, una
fracción que en general no tiene expresión decimal finita, va con los dígitos de repr del float
más próximo, sin exponente, como los valores de dataset_corridas.csv. El lado es encima, debajo o
mediana; marcada, si o no.

Usa solo la biblioteca estándar de Python.
"""

import argparse
import csv
import sys
from collections import defaultdict
from decimal import Decimal, Inexact, localcontext
from fractions import Fraction
from pathlib import Path

import run_record

REPO = Path(__file__).resolve().parent.parent
DEFAULT_RUNS_DIR = REPO / "runs"
ANALYSIS_DIR = "analisis"
DATASET_NAME = "dataset_corridas.csv"
OUTPUT_NAME = "cribado.csv"

# Las seis variables de respuesta de H.6.3, en el orden de las columnas de dataset_corridas.csv.
RESPONSE_VARIABLES = ("x_200_por_s", "r_mediana_ms", "r_p99_ms", "d_suma_servicios_ms",
                      "mem_media_suma_servicios_mib", "fanout_media_ms")
SCENARIO = ("version", "concurrencia", "payload")
REQUIRED = ("id_corrida",) + SCENARIO + ("valida",) + RESPONSE_VARIABLES

# Factor de escala de la MAD (H.6.8) y número de MAD escaladas del intervalo.
MAD_SCALE = Fraction("1.4826")
LIMIT = 3

OUTPUT_HEADER = ["id_corrida", "version", "concurrencia", "payload", "variable", "valor",
                 "mediana", "mad_escalada", "distancia_mad", "lado", "marcada"]


class ScreeningError(Exception):
    """Dataset que el cribado no puede tratar; el mensaje lista todos los casos."""


def median(values):
    """Mediana exacta: el valor central o, con un número par de valores, la media de los dos
    centrales."""
    ordered = sorted(values)
    if not ordered:
        raise ValueError("mediana de una lista vacía")
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle]) / 2


def mad(values):
    """Desviación absoluta mediana, sin escalar: la mediana de |x − mediana|."""
    center = median(values)
    return median([abs(v - center) for v in values])


def flagged(value, center, scaled_mad):
    """Si el valor queda fuera del intervalo cerrado mediana ± LIMIT · MAD escalada. El límite no
    marca."""
    return abs(value - center) > LIMIT * scaled_mad


def exact_text(value):
    """Texto decimal exacto, sin exponente, de una fracción con expresión decimal finita.
    ValueError si no la tiene."""
    with localcontext() as ctx:
        ctx.prec = 1000
        ctx.traps[Inexact] = True
        try:
            decimal = Decimal(value.numerator) / Decimal(value.denominator)
        except Inexact:
            raise ValueError(f"sin expresión decimal finita: {value}") from None
    return format(decimal, "f")


def float_text(value):
    """Los dígitos de repr del float más próximo, sin exponente, como en dataset_corridas.csv."""
    return format(Decimal(repr(float(value))), "f")


def parse_value(text):
    """Valor del dataset como fracción exacta. ValueError si es NA o no es un decimal finito."""
    try:
        return Fraction(text)
    except (ValueError, ZeroDivisionError):
        raise ValueError(f"valor no numérico: {text!r}") from None


def read_dataset(path):
    """Filas del dataset, como diccionarios. ScreeningError si falta alguna columna."""
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        missing = [c for c in REQUIRED if c not in (reader.fieldnames or [])]
        if missing:
            raise ScreeningError(f"{path}: faltan columnas: {', '.join(missing)}")
        return list(reader)


def valid_runs(rows):
    """Las filas válidas, con sus seis variables como fracciones. ScreeningError, con todos los
    casos, si valida no es si ni no, si un id_corrida se repite o si una corrida válida tiene un
    valor no numérico."""
    problems = []
    seen = set()
    runs = []
    for row in rows:
        run_id = row["id_corrida"]
        if run_id in seen:
            problems.append(f"{run_id}: id_corrida repetido")
        seen.add(run_id)
        if row["valida"] not in ("si", "no"):
            problems.append(f"{run_id}: valida no es si ni no: {row['valida']!r}")
            continue
        if row["valida"] == "no":
            continue
        values = {}
        for variable in RESPONSE_VARIABLES:
            try:
                values[variable] = parse_value(row[variable])
            except ValueError as e:
                problems.append(f"{run_id}, {variable}: {e}")
        runs.append((row, values))
    if problems:
        raise ScreeningError("dataset no válido para el cribado:\n  " + "\n  ".join(problems))
    return runs


def scenario_of(row):
    return tuple(row[c] for c in SCENARIO)


def scenario_statistics(runs):
    """{(escenario, variable): (mediana, MAD escalada)} de las corridas válidas. ScreeningError,
    con todos los casos, si alguna MAD vale 0."""
    groups = defaultdict(list)
    for row, values in runs:
        for variable in RESPONSE_VARIABLES:
            groups[(scenario_of(row), variable)].append(values[variable])
    statistics = {}
    zero = []
    for (scenario, variable), values in groups.items():
        deviation = mad(values)
        if deviation == 0:
            zero.append(f"{'/'.join(scenario)}, {variable} ({len(values)} réplicas)")
        statistics[(scenario, variable)] = (median(values), MAD_SCALE * deviation)
    if zero:
        raise ScreeningError("MAD = 0: la distancia no está definida en:\n  " + "\n  ".join(zero))
    return statistics


def side_of(distance):
    if distance > 0:
        return "encima"
    if distance < 0:
        return "debajo"
    return "mediana"


def screen(rows):
    """Cribado del dataset: una entrada por corrida válida y variable, en el orden del dataset,
    (fila, variable, valor, mediana, MAD escalada, distancia, marcada)."""
    runs = valid_runs(rows)
    statistics = scenario_statistics(runs)
    results = []
    for row, values in runs:
        for variable in RESPONSE_VARIABLES:
            center, scaled = statistics[(scenario_of(row), variable)]
            value = values[variable]
            results.append((row, variable, value, center, scaled, (value - center) / scaled,
                            flagged(value, center, scaled)))
    return results


def output_row(result):
    row, variable, value, center, scaled, distance, mark = result
    return [row["id_corrida"], *scenario_of(row), variable, exact_text(value), exact_text(center),
            exact_text(scaled), float_text(distance), side_of(distance),
            "si" if mark else "no"]


def write_output(path, results):
    with open(path, "w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(OUTPUT_HEADER)
        writer.writerows(output_row(r) for r in results)


def print_summary(series, rows, results, out_path):
    """Resumen sin valores de las variables: por cada marca, la corrida, su escenario, la
    variable, el lado y la distancia en MAD escaladas."""
    valid = {r[0]["id_corrida"] for r in results}
    marks = [r for r in results if r[6]]
    marked_runs = sorted({r[0]["id_corrida"] for r in marks})
    print(f"Serie {series}: {len(rows)} corridas en el dataset, {len(valid)} válidas en el "
          f"cribado; {len(results)} pares corrida-variable")
    print(f"Marcas: {len(marks)}, en {len(marked_runs)} corridas")
    for row, variable, _, _, _, distance, _ in marks:
        print(f"  {row['id_corrida']} ({'/'.join(scenario_of(row))}): {variable}, "
              f"{side_of(distance)}, {float(abs(distance)):.2f} MAD escaladas")
    print(f"Archivo: {out_path}")


def parse_args(argv):
    parser = argparse.ArgumentParser(prog="screen_outliers.py",
                                     description="Aplica la regla de cribado de H.6.8.")
    parser.add_argument("series", metavar="serie")
    parser.add_argument("--runs-dir", default=str(DEFAULT_RUNS_DIR), metavar="directorio")
    return parser.parse_args(argv)


def main(argv):
    args = parse_args(argv)
    if not run_record.LABEL_PATTERN.fullmatch(args.series):
        print(f"screen_outliers: serie no válida: {args.series!r}", file=sys.stderr)
        return 2
    analysis = Path(args.runs_dir) / args.series / ANALYSIS_DIR
    try:
        rows = read_dataset(analysis / DATASET_NAME)
        results = screen(rows)
    except (OSError, ScreeningError) as e:
        print(f"screen_outliers: {e}", file=sys.stderr)
        return 2
    out_path = analysis / OUTPUT_NAME
    write_output(out_path, results)
    print_summary(args.series, rows, results, out_path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
