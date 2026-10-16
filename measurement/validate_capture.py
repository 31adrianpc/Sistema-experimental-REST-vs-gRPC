#!/usr/bin/env python3
"""Validador de captura del lector de cgroups (tarea 4.1.11).

Recibe un contenedores_<corrida>.csv del lector de cgroups y comprueba:

  a) que cada par de contenedor y campo aparezca en todas las pasadas del archivo, es decir,
     en cada valor distinto de t_us, sin tolerancia. Que no falten pasadas lo comprueba c).
     La regla de registros esperados (anexo H, H.5.4) admite una lectura de tolerancia en los
     bordes de la corrida, frente a la ventana que registra corridas.csv; aquí la duración se
     mide entre la primera y la última pasada del propio archivo, de modo que no hay bordes, y
     con tolerancia pasaría sin detectarse una lectura faltante en medio de un contenedor. La
     tolerancia de los bordes se aplicará en la tarea 4.1.12, frente a corridas.csv;
  b) que ninguna fila tenga un campo vacío;
  c) que entre pasadas consecutivas medie 1 s ± 50 ms;
  d) que usage_usec de cpu.stat nunca decrezca en ningún contenedor;
  e) en cada pasada, anon + file + kernel + sock de memory.stat frente a memory.current, e
     informa la diferencia máxima por contenedor. Es la comprobación pendiente de la entrada 18
     de docs/decisiones-pendientes.md: aquí solo se informa, y el criterio se fija en WP 4.2.

Uso:
    validate_capture.py contenedores_<corrida>.csv

Sale con código 0 si pasan a), b), c) y d); con 1 si falla alguna, o si el archivo no tiene
el formato del lector, con un mensaje que dice cuál; y con 2 si no puede leerse el archivo.

Usa solo la biblioteca estándar de Python.
"""

import csv
import re
import sys
from collections import defaultdict

HEADER = ["id_corrida", "t_us", "contenedor", "archivo", "campo", "valor"]

INTERVAL_US = 1_000_000
GAP_TOLERANCE_US = 50_000

MEMORY_COMPONENTS = ("anon", "file", "kernel", "sock")

INTEGER_PATTERN = re.compile(r"[0-9]+")

# Cuántos números de línea se muestran como ejemplo en cada fallo.
EXAMPLES = 5


def examples(lines):
    shown = ", ".join(str(n) for n in lines[:EXAMPLES])
    return shown + (", ..." if len(lines) > EXAMPLES else "")


def main(argv):
    if len(argv) != 2:
        print("uso: validate_capture.py contenedores_<corrida>.csv", file=sys.stderr)
        return 2
    path = argv[1]
    try:
        f = open(path, newline="")
    except OSError as e:
        print(f"no se puede leer {path}: {e}", file=sys.stderr)
        return 2

    failures = []

    # Lectura en una sola pasada sobre el archivo.
    empty_lines = []        # b) filas con algún campo vacío o con columnas de menos o de más
    format_lines = []       # t_us o valor que no son enteros
    readings = defaultdict(list)               # (contenedor, archivo, campo) -> [t_us]
    fields = set()                             # (archivo, campo) presentes en el archivo
    containers = []                            # en orden de aparición
    passes = set()                             # t_us distintos
    usage = defaultdict(list)                  # contenedor -> [(t_us, usage_usec)]
    memory = defaultdict(dict)                 # (contenedor, t_us) -> {campo: valor}
    rows = 0

    with f:
        reader = csv.reader(f)
        header = next(reader, None)
        if header != HEADER:
            print(f"formato: la cabecera no es la del lector: {header}")
            print("Resultado: falla en formato")
            return 1
        for row in reader:
            rows += 1
            line = reader.line_num
            if len(row) != len(HEADER) or any(value == "" for value in row):
                empty_lines.append(line)
                continue
            _, t_us, container, file_name, field, value = row
            if not INTEGER_PATTERN.fullmatch(t_us) or not INTEGER_PATTERN.fullmatch(value):
                format_lines.append(line)
                continue
            t_us = int(t_us)
            value = int(value)
            if container not in containers:
                containers.append(container)
            readings[(container, file_name, field)].append(t_us)
            fields.add((file_name, field))
            passes.add(t_us)
            if file_name == "cpu.stat" and field == "usage_usec":
                usage[container].append((t_us, value))
            elif file_name == "memory.current" or (
                    file_name == "memory.stat" and field in MEMORY_COMPONENTS):
                memory[(container, t_us)][field] = value

    print(f"Archivo: {path}")
    if not passes:
        print(f"Filas: {rows} · ninguna lectura válida")
        print("Resultado: falla en a)")
        return 1

    ordered = sorted(passes)
    first, last = ordered[0], ordered[-1]
    duration_us = last - first
    print(f"Filas: {rows} · pasadas: {len(ordered)} · contenedores: {len(containers)} "
          f"({', '.join(containers)})")
    print(f"Duración entre la primera y la última pasada: {duration_us / 1e6:.3f} s · "
          f"lecturas esperadas por contenedor y campo: {len(ordered)}, una por pasada")
    print()

    if format_lines:
        print(f"formato: {len(format_lines)} filas con t_us o valor no enteros "
              f"(líneas {examples(format_lines)}): FALLA")
        failures.append("formato")

    # a) Lecturas por contenedor y campo: cada par debe aparecer exactamente una vez en cada
    # pasada del archivo, sin tolerancia. Se comprueba la presencia en cada pasada, y no solo
    # el recuento, para que una fila repetida en una pasada no compense una que falta en otra.
    # Cada contenedor debe tener además todos los campos que aparecen en el archivo: un campo
    # que falta en un contenedor no aparece en ninguna pasada.
    bad_series = defaultdict(list)
    for container in containers:
        for file_name, field in sorted(fields):
            times = readings.get((container, file_name, field), [])
            if len(times) != len(passes) or set(times) != passes:
                bad_series[container].append(len(set(times)))
    if bad_series:
        print("a) Lecturas por contenedor y campo: FALLA")
        for container, ns in bad_series.items():
            print(f"   {container}: {len(ns)} de {len(fields)} campos no están exactamente una "
                  f"vez en cada una de las {len(passes)} pasadas (presentes en {min(ns)} a "
                  f"{max(ns)})")
        failures.append("a)")
    else:
        print("a) Lecturas por contenedor y campo: pasa")

    # b) Campos vacíos.
    if empty_lines:
        print(f"b) Campos vacíos: FALLA en {len(empty_lines)} filas "
              f"(líneas {examples(empty_lines)})")
        failures.append("b)")
    else:
        print("b) Campos vacíos: pasa")

    # c) Intervalo entre pasadas consecutivas.
    gaps = [b - a for a, b in zip(ordered, ordered[1:])]
    if gaps:
        bad_gaps = [g for g in gaps if abs(g - INTERVAL_US) > GAP_TOLERANCE_US]
        span = f"mín {min(gaps) / 1000:.1f} ms, máx {max(gaps) / 1000:.1f} ms"
        if bad_gaps:
            print(f"c) Intervalo entre pasadas, 1 s ± 50 ms: FALLA en {len(bad_gaps)} de "
                  f"{len(gaps)} ({span})")
            failures.append("c)")
        else:
            print(f"c) Intervalo entre pasadas, 1 s ± 50 ms: pasa ({span})")
    else:
        print("c) Intervalo entre pasadas: una sola pasada, nada que comprobar")

    # d) usage_usec nunca decrece.
    decreasing = {}
    for container, values in usage.items():
        values.sort()
        drops = sum(1 for (_, a), (_, b) in zip(values, values[1:]) if b < a)
        if drops:
            decreasing[container] = drops
    if decreasing:
        print("d) usage_usec no decreciente: FALLA")
        for container, drops in decreasing.items():
            print(f"   {container}: descensos: {drops}")
        failures.append("d)")
    else:
        print("d) usage_usec no decreciente: pasa")

    # e) memory.current frente a anon + file + kernel + sock, solo informativa.
    print("e) memory.current − (anon + file + kernel + sock), por contenedor; solo se informa:")
    differences = defaultdict(list)
    for (container, _), values in memory.items():
        if "current" in values and all(c in values for c in MEMORY_COMPONENTS):
            differences[container].append(
                values["current"] - sum(values[c] for c in MEMORY_COMPONENTS))
    for container in containers:
        ds = differences.get(container)
        if not ds:
            print(f"   {container}: sin pasadas con los cinco valores")
            continue
        worst = max(ds, key=abs)
        print(f"   {container}: máx |dif| {abs(worst) / 1024:.0f} KiB ({worst:+d} B) en "
              f"{len(ds)} pasadas; rango [{min(ds) / 1024:+.0f}, {max(ds) / 1024:+.0f}] KiB")

    print()
    if failures:
        print(f"Resultado: falla en {', '.join(failures)}")
        return 1
    print("Resultado: pasa")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
