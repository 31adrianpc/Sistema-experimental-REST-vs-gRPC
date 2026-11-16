#!/usr/bin/env python3
"""Generador de listas de corridas para measurement/session.py (tarea 5.3.1).

Dados los niveles de cada factor —versión, concurrencia y payload—, el número de réplicas por
bloque, el de bloques, la primera réplica y una semilla, escribe la lista de corridas de una
sesión, con la cabecera del registro de ejecución (run_record.RUN_LIST_HEADER).

Uso:
    python3 measurement/make_run_list.py --versions rest,grpc --concurrencies 1,50 \\
        --payloads pequeno,mediano,grande --replicas-per-block 3 --blocks 1 \\
        --first-replica 1 --seed 20261110 --first-position 1 \\
        --output measurement/listas/r6-block1.csv

Construcción, siempre la misma para los mismos argumentos:

1. Cada bloque b, de 1 a B, contiene k réplicas de todas las combinaciones de los niveles, con
   las réplicas R + (b − 1)·k a R + b·k − 1, donde R es --first-replica: la numeración de las
   réplicas continúa entre bloques. Como --first-position, no tiene valor por defecto: en la lista
   del primer bloque de una serie es 1, y en otra lista de la misma serie, la siguiente a la
   última réplica usada (tarea 6.1.1: una lista por bloque, cada una con su semilla).
2. Dentro de cada bloque, la lista ordenada es la de los niveles en el orden en que se dan en los
   argumentos, anidados versión > concurrencia > payload > réplica.
3. Un único random.Random(semilla) baraja con shuffle la lista ordenada de cada bloque, del primero
   al último. Las corridas quedan en el orden barajado, bloque tras bloque.
4. Las posiciones son correlativas en el orden final, desde --first-position, y continúan entre
   bloques. No tiene valor por defecto, como los demás parámetros: en la primera lista de una
   serie es 1, y en otra lista de la misma serie, la siguiente a la última posición usada.

Duraciones y captura fijas, las de R6: calentamiento de 140 s (D7), medición de 60 s y cierre de
10 s (entradas 10 y 37 de docs/decisiones-pendientes.md), y captura «si». Las listas v531 y
v532 de R5 se generaron con 55 s de calentamiento y sin --first-replica; su reproducibilidad
queda ligada a f51cabd.

La lista empieza con líneas de metadatos «# clave: valor» —la semilla y los argumentos—, que la
sesión ignora al ejecutar y copia a los metadatos de cada corrida. Con ellas, la lista se puede
regenerar y comprobar. El archivo de salida no se sobrescribe si existe.

Sale con 0 si escribe la lista; con 2 si los argumentos no son válidos o la salida ya existe.

Usa solo la biblioteca estándar de Python.
"""

import argparse
import csv
import io
import os
import random
import sys

import run_record
from run_record import PAYLOAD_LEVELS, RUN_LIST_HEADER, VERSIONS

WARMUP_S = 140
MEASUREMENT_S = 60
COOLDOWN_S = 10
CAPTURE = "si"

GENERATOR = "measurement/make_run_list.py"
ORDER = ("ordenada por versión > concurrencia > payload > réplica, en el orden de los argumentos; "
         "random.Random(semilla).shuffle de cada bloque, del primero al último")


def build_runs(versions, concurrencies, payloads, replicas_per_block, blocks, first_replica,
               seed, first_position):
    """Filas de la lista, como diccionarios con las columnas de RUN_LIST_HEADER, en su orden."""
    rng = random.Random(seed)
    ordered_runs = []
    for block in range(blocks):
        start = first_replica + block * replicas_per_block
        replicas = range(start, start + replicas_per_block)
        block_runs = [(version, concurrency, payload, replica)
                      for version in versions
                      for concurrency in concurrencies
                      for payload in payloads
                      for replica in replicas]
        rng.shuffle(block_runs)
        ordered_runs.extend(block_runs)
    return [{"version": version, "concurrencia": str(concurrency), "payload": payload,
             "replica": str(replica), "posicion": str(first_position + index),
             "calentamiento_s": str(WARMUP_S), "medicion_s": str(MEASUREMENT_S),
             "cierre_s": str(COOLDOWN_S), "captura": CAPTURE}
            for index, (version, concurrency, payload, replica) in enumerate(ordered_runs)]


def metadata(versions, concurrencies, payloads, replicas_per_block, blocks, first_replica,
             seed, first_position):
    return {
        "generador": GENERATOR,
        "semilla": seed,
        "versiones": ",".join(versions),
        "concurrencias": ",".join(str(n) for n in concurrencies),
        "payloads": ",".join(payloads),
        "replicas_por_bloque": replicas_per_block,
        "bloques": blocks,
        "primera_replica": first_replica,
        "primera_posicion": first_position,
        "orden": ORDER,
    }


def render(meta, runs):
    """Texto de la lista: metadatos, cabecera y filas."""
    out = io.StringIO()
    out.write(run_record.format_list_metadata(meta))
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(RUN_LIST_HEADER)
    for row in runs:
        writer.writerow([row[name] for name in RUN_LIST_HEADER])
    return out.getvalue()


def levels(text, allowed=None, kind=str):
    values = [value.strip() for value in text.split(",")]
    if not values or any(not value for value in values):
        raise argparse.ArgumentTypeError(f"lista vacía o con un nivel vacío: {text!r}")
    try:
        values = [kind(value) for value in values]
    except ValueError:
        raise argparse.ArgumentTypeError(f"niveles no válidos: {text!r}") from None
    if len(set(values)) != len(values):
        raise argparse.ArgumentTypeError(f"niveles repetidos: {text!r}")
    if allowed is not None and any(value not in allowed for value in values):
        raise argparse.ArgumentTypeError(f"niveles fuera de {', '.join(allowed)}: {text!r}")
    return values


def positive(text):
    if not run_record.POSITIVE.fullmatch(text):
        raise argparse.ArgumentTypeError(f"debe ser un entero positivo: {text!r}")
    return int(text)


def non_negative(text):
    if not run_record.NON_NEGATIVE.fullmatch(text):
        raise argparse.ArgumentTypeError(f"debe ser un entero no negativo: {text!r}")
    return int(text)


def parse_args(argv):
    parser = argparse.ArgumentParser(prog="make_run_list.py",
                                     description="Genera la lista de corridas de una sesión.")
    parser.add_argument("--versions", required=True, type=lambda t: levels(t, VERSIONS))
    parser.add_argument("--concurrencies", required=True,
                        type=lambda t: levels(t, kind=positive))
    parser.add_argument("--payloads", required=True, type=lambda t: levels(t, PAYLOAD_LEVELS))
    parser.add_argument("--replicas-per-block", required=True, type=positive)
    parser.add_argument("--blocks", required=True, type=positive)
    parser.add_argument("--first-replica", required=True, type=positive)
    parser.add_argument("--seed", required=True, type=non_negative)
    parser.add_argument("--first-position", required=True, type=positive)
    parser.add_argument("--output", required=True)
    return parser.parse_args(argv)


def main(argv):
    try:
        args = parse_args(argv)
    except SystemExit as e:
        return 2 if e.code else 0
    runs = build_runs(args.versions, args.concurrencies, args.payloads,
                      args.replicas_per_block, args.blocks, args.first_replica, args.seed,
                      args.first_position)
    meta = metadata(args.versions, args.concurrencies, args.payloads, args.replicas_per_block,
                    args.blocks, args.first_replica, args.seed, args.first_position)
    try:
        with open(args.output, "x", newline="") as f:
            f.write(render(meta, runs))
    except FileExistsError:
        print(f"make_run_list: {args.output} ya existe; no se sobrescribe", file=sys.stderr)
        return 2
    except OSError as e:
        print(f"make_run_list: no se pudo escribir {args.output}: {e}", file=sys.stderr)
        return 2
    print(f"make_run_list: {len(runs)} corridas en {os.path.relpath(args.output)}, semilla "
          f"{args.seed}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
