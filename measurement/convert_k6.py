#!/usr/bin/env python3
"""Conversor de la salida de k6 del sistema experimental (tarea 4.1.9).

Convierte la salida en bruto de una corrida de k6 en solicitudes_<corrida>.csv, el archivo del
punto de medición P1 del anexo H (H.5.3), y extrae del resumen de k6 las solicitudes enviadas.

Entrada, en el directorio de corridas (por defecto runs/, en la raíz del repositorio):
    k6_<corrida>.csv.gz          salida CSV nativa de k6, comprimida, con la marca de cada
                                 muestra en nanosegundos (timeFormat=unix_nano)
    k6_resumen_<corrida>.json    resumen del final (--summary-export)

Salida, en el mismo directorio:
    solicitudes_<corrida>.csv    id_corrida, t_inicio_us, duracion_ms, estado_http

Una fila por cada muestra de http_req_duration, es decir, por solicitud, en el orden en que k6
las escribió. k6 marca cada muestra con el instante de fin de la solicitud, y http_req_duration
suma envío, espera y recepción, de modo que el inicio es fin − duración: el instante en que k6
tiene la conexión y empieza a enviar.

    t_inicio_us   fin − duración, en microsegundos desde el 1 de enero de 1970 (UTC). El fin se
                  toma en nanosegundos de la marca de la muestra, y la duración, de sus seis
                  decimales de milisegundo; se descartan los nanosegundos sueltos del resultado.
    duracion_ms   http_req_duration tal como la escribe k6, con sus seis decimales.
    estado_http   la etiqueta status. Vale 0 cuando la solicitud no tuvo respuesta: plazo
                  vencido o conexión rechazada, por ejemplo. Es la convención de k6, y cuenta
                  como error.

Uso:
    convert_k6.py <id_corrida> [--runs-dir <directorio>]

Escribe en la salida estándar solo el número de solicitudes enviadas según el resumen de k6
(metrics.http_reqs.count), para que el validador lo reciba como argumento; el resto de los
mensajes va a la salida de errores. Que ese número coincida con las filas comprueba la
conversión, no la captura de k6: las dos cifras salen de las mismas muestras.

El archivo se escribe completo o no se escribe. Se escribe primero en un archivo temporal, y
solo cuando está completo se enlaza con su nombre definitivo; si este ya existe, no se
sobrescribe.

Sale con código 0 si convierte; con 1 si la entrada no tiene la forma esperada; y con 2 si los
argumentos no son válidos, falta un archivo de entrada o el de salida no puede escribirse. En
los dos últimos casos no deja ningún archivo.

Usa solo la biblioteca estándar de Python.
"""

import argparse
import csv
import gzip
import json
import os
import re
import sys
import zlib

DEFAULT_RUNS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "runs")

# Cabecera de la salida CSV de k6 con systemTags status y error_code (measurement/k6/script.js).
RAW_HEADER = ["metric_name", "timestamp", "metric_value", "error_code", "status", "extra_tags",
              "metadata"]
DURATION_METRIC = "http_req_duration"

HEADER = ("id_corrida", "t_inicio_us", "duracion_ms", "estado_http")

RUN_ID_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
INTEGER_PATTERN = re.compile(r"[0-9]+")
# k6 escribe los valores con %f: seis decimales, que en milisegundos son nanosegundos.
DURATION_PATTERN = re.compile(r"([0-9]+)\.([0-9]{6})")

NAME = "convert_k6"


class UsageError(Exception):
    """Argumentos no válidos, entrada que falta o salida que no puede escribirse. Código 2."""


class FormatError(Exception):
    """La entrada no tiene la forma esperada. Código 1."""


def parse_args(argv):
    parser = argparse.ArgumentParser(
        prog="convert_k6.py",
        description="Convierte la salida en bruto de k6 en solicitudes_<corrida>.csv.")
    parser.add_argument("run_id", metavar="id_corrida")
    parser.add_argument("--runs-dir", default=DEFAULT_RUNS_DIR, metavar="directorio")
    args = parser.parse_args(argv)
    if not RUN_ID_PATTERN.fullmatch(args.run_id):
        raise UsageError(f"id de corrida no válido: {args.run_id!r}")
    return args.run_id, args.runs_dir


def sent_requests(summary_path):
    """Solicitudes enviadas según el resumen de k6."""
    try:
        with open(summary_path) as f:
            summary = json.load(f)
    except FileNotFoundError as e:
        raise UsageError(f"no existe: {summary_path}") from e
    except OSError as e:
        raise UsageError(f"no se puede leer {summary_path}: {e}") from e
    except ValueError as e:
        raise FormatError(f"{summary_path} no es JSON: {e}") from e
    try:
        count = summary["metrics"]["http_reqs"]["count"]
    except (KeyError, TypeError) as e:
        raise FormatError(f"{summary_path} no tiene metrics.http_reqs.count") from e
    if not isinstance(count, int) or isinstance(count, bool) or count < 0:
        raise FormatError(f"metrics.http_reqs.count no es un entero no negativo: {count!r}")
    return count


def open_raw(raw_path):
    """Abre la salida en bruto y comprueba su cabecera. Devuelve el archivo y su lector."""
    try:
        f = gzip.open(raw_path, "rt", newline="")
    except FileNotFoundError as e:
        raise UsageError(f"no existe: {raw_path}") from e
    except OSError as e:
        raise UsageError(f"no se puede leer {raw_path}: {e}") from e
    reader = csv.reader(f)
    try:
        header = next(reader, None)
    except (OSError, EOFError, zlib.error) as e:
        f.close()
        raise FormatError(f"no se puede descomprimir {raw_path}: {e}") from e
    if header != RAW_HEADER:
        f.close()
        raise FormatError(f"cabecera inesperada en {raw_path}: {header}")
    return f, reader


def rows_from(reader, raw_path, run_id):
    """Filas del CSV, una por muestra de http_req_duration, en el orden en que k6 las escribió.

    Generador: la salida en bruto se recorre una sola vez y nunca está entera en memoria. Los
    errores de la entrada salen como FormatError, que no es un OSError, para que write no los
    confunda con un fallo de escritura.
    """
    try:
        for row in reader:
            if len(row) != len(RAW_HEADER):
                raise FormatError(f"línea {reader.line_num}: {len(row)} columnas")
            if row[0] != DURATION_METRIC:
                continue
            _, end_ns, duration, _, status, _, _ = row
            match = DURATION_PATTERN.fullmatch(duration)
            if (not INTEGER_PATTERN.fullmatch(end_ns) or not match
                    or not INTEGER_PATTERN.fullmatch(status)):
                raise FormatError(f"línea {reader.line_num}: muestra mal formada: {row}")
            duration_ns = int(match.group(1)) * 1_000_000 + int(match.group(2))
            start_ns = int(end_ns) - duration_ns
            yield run_id, start_ns // 1000, duration, int(status)
    except (OSError, EOFError, zlib.error) as e:
        # Un gzip truncado, por ejemplo si k6 no terminó de escribirlo.
        raise FormatError(f"no se puede descomprimir {raw_path}: {e}") from e


def write(path, rows):
    """Escribe el CSV completo o nada, sin sobrescribir uno existente. Devuelve las filas."""
    temp_path = os.path.join(os.path.dirname(path), f".{os.path.basename(path)}.tmp")
    try:
        with open(temp_path, "x", newline="") as f:
            try:
                writer = csv.writer(f, lineterminator="\n")
                writer.writerow(HEADER)
                count = 0
                for row in rows:
                    writer.writerow(row)
                    count += 1
                f.flush()
                # El enlace falla si el definitivo ya existe: nunca se sobrescribe una corrida.
                os.link(temp_path, path)
            finally:
                os.unlink(temp_path)
    except FileExistsError as e:
        raise UsageError(f"ya existe: {e.filename}") from e
    except OSError as e:
        raise UsageError(f"no se puede escribir {path}: {e}") from e
    return count


def main(argv):
    try:
        run_id, runs_dir = parse_args(argv)
        raw_path = os.path.join(runs_dir, f"k6_{run_id}.csv.gz")
        summary_path = os.path.join(runs_dir, f"k6_resumen_{run_id}.json")
        path = os.path.join(runs_dir, f"solicitudes_{run_id}.csv")
        # Comprobación temprana, para no convertir en vano. La que garantiza que no se
        # sobrescribe es el enlace de write.
        if os.path.exists(path):
            raise UsageError(f"ya existe: {path}")
        sent = sent_requests(summary_path)
        f, reader = open_raw(raw_path)
        with f:
            rows = write(path, rows_from(reader, raw_path, run_id))
    except UsageError as e:
        print(f"{NAME}: {e}", file=sys.stderr)
        return 2
    except FormatError as e:
        print(f"{NAME}: {e}", file=sys.stderr)
        return 1

    print(f"{NAME}: corrida {run_id}: {rows} filas; solicitudes enviadas según k6: "
          f"{sent}: {path}", file=sys.stderr)
    print(sent)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
