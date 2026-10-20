#!/usr/bin/env python3
"""Exportador de Prometheus del sistema experimental (tarea 4.1.7).

Copia a orquestador_<corrida>.csv las lecturas que Prometheus tomó de /metrics del orquestador
durante una corrida: las series del punto de medición P2 del anexo H, scattergather_*, y la
serie up, que Prometheus genera en cada lectura y vale 0 cuando la lectura falla.

Qué copia. Las lecturas crudas, tal como Prometheus las guardó, con un vector de rango en
/api/v1/query:

    {__name__=~"scattergather_.*|up"}[<duración>]   evaluado en el instante de fin

que devuelve cada lectura con marca de tiempo en (fin − duración, fin]. Nunca query_range:
evalúa la expresión en una cuadrícula de instantes, y en cada uno toma la última lectura
anterior, de modo que una lectura perdida aparecería rellenada con la anterior. No calcula
nada; lo que se derive de las series se calcula en el análisis.

Uso:
    export_prometheus.py <id_corrida> <fin_us> <duración_s>

    fin_us       instante de fin de la ventana, en microsegundos desde el 1 de enero de 1970
                 (UTC), como t_us. Prometheus guarda las marcas en milisegundos: se descartan
                 los microsegundos sueltos, lo que no cambia qué lecturas quedan dentro.
    duración_s   duración de la ventana, en segundos, con punto decimal y como mucho tres
                 decimales.

Salida, en /runs/<corrida>/, el directorio de la corrida dentro del de corridas montado en el
contenedor, que debe existir (lo crea el registro de ejecución, tarea 4.1.12):
    orquestador_<corrida>.csv   id_corrida, t_us, metrica, etiquetas, valor

Una fila por lectura de una serie (H.5.3), ordenadas por t_us y, dentro de cada lectura, por
metrica y etiquetas. t_us es la marca de la lectura, convertida de milisegundos a
microsegundos; valor se copia tal como lo devuelve Prometheus; etiquetas son las de la serie
sin __name__, job ni instance, como clave=valor ordenadas por clave y unidas por «;», o «-» si
no tiene ninguna.

El archivo se escribe completo o no se escribe. Se escribe primero en un archivo temporal, y
solo cuando está completo se enlaza con su nombre definitivo; si este ya existe, no se
sobrescribe.

Sale con código 0 si exporta; con 1 si Prometheus no responde, si la respuesta no tiene la
forma esperada o si no hay ninguna lectura en la ventana; y con 2 si los argumentos no son
válidos o el archivo no puede escribirse. En los dos últimos casos no deja ningún archivo.

Usa solo la biblioteca estándar de Python.
"""

import argparse
import csv
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from decimal import Decimal, InvalidOperation

# Prometheus, por la red del despliegue: no publica puertos.
PROMETHEUS_URL = "http://prometheus:9090"

# Directorio de corridas montado en el contenedor (deploy/compose.common.yml). Cada corrida
# escribe en su propio subdirectorio, /runs/<corrida>/.
OUT_DIR = "/runs"

SELECTOR = '{__name__=~"scattergather_.*|up"}'

# Plazo de la consulta. Es una sola, y para una corrida de minutos devuelve unas decenas de
# miles de lecturas.
QUERY_TIMEOUT_S = 30

# Etiquetas que no se escriben: el nombre va en metrica, y job e instance son las mismas en
# todas las series, porque hay un único trabajo con un único destino.
DROPPED_LABELS = ("__name__", "job", "instance")
NO_LABELS = "-"

HEADER = ("id_corrida", "t_us", "metrica", "etiquetas", "valor")

# El id de corrida forma parte del nombre de archivo: la misma regla que el lector de cgroups.
RUN_ID_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
INTEGER_PATTERN = re.compile(r"[0-9]+")
DURATION_PATTERN = re.compile(r"[0-9]+(\.[0-9]{1,3})?")

NAME = "export_prometheus"


class UsageError(Exception):
    """Argumentos no válidos o archivo que no puede escribirse. Código 2."""


class ExportError(Exception):
    """Prometheus no responde, o la respuesta no tiene la forma esperada. Código 1."""


def parse_args(argv):
    parser = argparse.ArgumentParser(
        prog="export_prometheus.py",
        description="Copia a orquestador_<corrida>.csv las lecturas crudas de Prometheus "
                    "en una ventana de tiempo.")
    parser.add_argument("run_id", metavar="id_corrida")
    parser.add_argument("end_us", metavar="fin_us")
    parser.add_argument("duration_s", metavar="duración_s")
    args = parser.parse_args(argv)

    if not RUN_ID_PATTERN.fullmatch(args.run_id):
        raise UsageError(f"id de corrida no válido: {args.run_id!r}")
    if not INTEGER_PATTERN.fullmatch(args.end_us):
        raise UsageError(f"fin_us debe ser un entero de microsegundos: {args.end_us!r}")
    if not DURATION_PATTERN.fullmatch(args.duration_s):
        raise UsageError(
            f"duración_s debe ser un número de segundos con como mucho tres decimales: "
            f"{args.duration_s!r}")
    end_ms = int(args.end_us) // 1000
    duration_ms = int(Decimal(args.duration_s) * 1000)
    if duration_ms == 0:
        raise UsageError("la duración debe ser mayor que cero")
    return args.run_id, end_ms, duration_ms


def query(end_ms, duration_ms):
    """Respuesta de /api/v1/query, ya decodificada.

    Los números del JSON se leen como Decimal, para que la conversión de las marcas de tiempo
    de segundos a milisegundos sea exacta.
    """
    params = urllib.parse.urlencode({
        "query": f"{SELECTOR}[{duration_ms}ms]",
        "time": f"{end_ms // 1000}.{end_ms % 1000:03d}",
    })
    url = f"{PROMETHEUS_URL}/api/v1/query?{params}"
    try:
        with urllib.request.urlopen(url, timeout=QUERY_TIMEOUT_S) as response:
            body = response.read()
    except urllib.error.HTTPError as e:
        # Prometheus responde los errores de la consulta con un código HTTP y un cuerpo JSON
        # que los explica.
        detail = e.read()[:500].decode("utf-8", "replace")
        raise ExportError(f"Prometheus respondió {e.code}: {detail}") from e
    except (urllib.error.URLError, OSError) as e:
        raise ExportError(f"Prometheus no responde en {PROMETHEUS_URL}: {e}") from e
    try:
        return json.loads(body, parse_float=Decimal)
    except ValueError as e:
        raise ExportError(f"la respuesta no es JSON: {e}") from e


def rows_from(response, run_id):
    """Filas del CSV a partir de la respuesta, o ExportError si no tiene la forma esperada.

    La forma esperada es la de un vector de rango: status success, sin advertencias, y en data
    un resultado de tipo matrix con una entrada por serie, cada una con sus etiquetas en
    metric y sus lecturas en values, como pares [marca en segundos, valor en texto].
    """
    if not isinstance(response, dict) or response.get("status") != "success":
        raise ExportError(f"la consulta no tuvo éxito: {str(response)[:500]}")
    for key in ("warnings", "infos"):
        if response.get(key):
            raise ExportError(f"la respuesta trae {key}: {response[key]}")
    data = response.get("data")
    if not isinstance(data, dict) or data.get("resultType") != "matrix":
        raise ExportError(f"se esperaba un resultado de tipo matrix: {str(data)[:500]}")
    result = data.get("result")
    if not isinstance(result, list):
        raise ExportError("data.result no es una lista")
    if not result:
        raise ExportError("no hay ninguna lectura en la ventana")

    rows = []
    seen = set()
    for series in result:
        if not isinstance(series, dict) or set(series) != {"metric", "values"}:
            raise ExportError(f"serie con una forma inesperada: {str(series)[:500]}")
        labels = series["metric"]
        if (not isinstance(labels, dict)
                or not all(isinstance(k, str) and isinstance(v, str) for k, v in labels.items())
                or not labels.get("__name__")):
            raise ExportError(f"etiquetas con una forma inesperada: {labels}")
        name = labels["__name__"]
        kept = sorted((k, v) for k, v in labels.items() if k not in DROPPED_LABELS)
        tags = ";".join(f"{k}={v}" for k, v in kept) or NO_LABELS
        if (name, tags) in seen:
            raise ExportError(f"serie repetida tras quitar job e instance: {name} {tags}")
        seen.add((name, tags))

        values = series["values"]
        if not isinstance(values, list):
            raise ExportError(f"{name} {tags}: values no es una lista")
        for reading in values:
            if (not isinstance(reading, list) or len(reading) != 2
                    or not isinstance(reading[0], (int, Decimal))
                    or not isinstance(reading[1], str) or reading[1] == ""):
                raise ExportError(f"{name} {tags}: lectura con una forma inesperada: {reading}")
            timestamp, value = reading
            try:
                t_ms = Decimal(timestamp) * 1000
            except InvalidOperation as e:
                raise ExportError(f"{name} {tags}: marca no válida: {timestamp}") from e
            if t_ms != t_ms.to_integral_value() or t_ms < 0:
                raise ExportError(
                    f"{name} {tags}: marca que no es un número entero de milisegundos: "
                    f"{timestamp}")
            rows.append((run_id, int(t_ms) * 1000, name, tags, value))

    rows.sort(key=lambda row: (row[1], row[2], row[3]))
    return rows


def output_path(run_id):
    return os.path.join(OUT_DIR, run_id, f"orquestador_{run_id}.csv")


def write(run_id, rows):
    """Escribe el CSV completo o nada, sin sobrescribir uno existente. Devuelve su ruta."""
    path = output_path(run_id)
    temp_path = os.path.join(OUT_DIR, run_id, f".orquestador_{run_id}.csv.tmp")
    try:
        with open(temp_path, "x", newline="") as f:
            try:
                writer = csv.writer(f, lineterminator="\n")
                writer.writerow(HEADER)
                writer.writerows(rows)
                f.flush()
                # El enlace falla si el definitivo ya existe: nunca se sobrescribe una corrida.
                os.link(temp_path, path)
            finally:
                os.unlink(temp_path)
    except FileExistsError as e:
        raise UsageError(f"ya existe: {e.filename}") from e
    except OSError as e:
        raise UsageError(f"no se puede escribir {path}: {e}") from e
    return path


def main(argv):
    try:
        run_id, end_ms, duration_ms = parse_args(argv)
        path = output_path(run_id)
        # Comprobaciones tempranas, para no consultar a Prometheus en vano. La que garantiza que
        # no se sobrescribe es el enlace de write.
        if not os.path.isdir(os.path.dirname(path)):
            raise UsageError(f"no existe el directorio de la corrida: {os.path.dirname(path)}")
        if os.path.exists(path):
            raise UsageError(f"ya existe: {path}")
        rows = rows_from(query(end_ms, duration_ms), run_id)
        path = write(run_id, rows)
    except UsageError as e:
        print(f"{NAME}: {e}", file=sys.stderr)
        return 2
    except ExportError as e:
        print(f"{NAME}: {e}", file=sys.stderr)
        return 1

    readings = sorted({row[1] for row in rows})
    series = len({(row[2], row[3]) for row in rows})
    print(f"{NAME}: corrida {run_id}: {len(rows)} filas, {series} series, {len(readings)} "
          f"lecturas, de {readings[0]} a {readings[-1]} µs: {path}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
