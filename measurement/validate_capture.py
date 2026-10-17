#!/usr/bin/env python3
"""Validador de captura del lector de cgroups (tarea 4.1.11), de Prometheus (tarea 4.1.7) y de
k6 (tarea 4.1.9).

Recibe uno de los tres archivos de captura y reconoce cuál es por su cabecera.

contenedores_<corrida>.csv, del lector de cgroups. Comprueba:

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

orquestador_<corrida>.csv, del exportador de Prometheus. Comprueba, con la misma regla exacta:

  a) que cada par de metrica y etiquetas aparezca en todas las lecturas del archivo, es decir,
     en cada valor distinto de t_us, sin tolerancia, por el mismo motivo que en el del lector;
  b) que ninguna fila tenga un campo vacío;
  c) que entre lecturas consecutivas medie 1 s ± 50 ms;
  d) que los contadores, las series terminadas en _count, _sum y _total, nunca decrezcan;
  e) que up valga 1 en todas las lecturas: 0 es una lectura fallida;
  f) que estén las 24 series del orquestador más up, y ninguna otra.

solicitudes_<corrida>.csv, del conversor de k6 (measurement/convert_k6.py). Recibe además las
solicitudes enviadas que informa el propio k6, las filas http_reqs de su salida en bruto,
que cuenta y escribe el conversor, y comprueba:

  a) que el número de filas sea igual al de solicitudes enviadas (anexo H, H.5.4). Las dos
     cifras salen de las mismas muestras de k6, de modo que esto comprueba la conversión, no la
     captura; la comprobación independiente de k6 es el balance de flujo contra el orquestador;
  b) que ninguna fila tenga un campo vacío;
  c) que estado_http sea un entero. 0 es la convención de k6 para una solicitud sin respuesta,
     y cuenta como error;
  d) que duracion_ms sea un decimal con punto, no negativo.
  Y que t_inicio_us sea un entero, como comprobación de formato. Informa además cuántas filas
  hay de cada estado_http.

Uso:
    validate_capture.py contenedores_<corrida>.csv
    validate_capture.py orquestador_<corrida>.csv
    validate_capture.py solicitudes_<corrida>.csv <solicitudes_enviadas>

Sale con código 0 si pasan todas las comprobaciones salvo la e) del lector, que solo informa;
con 1 si falla alguna, o si el archivo no tiene el formato de ninguno de los tres, con un
mensaje que dice cuál; y con 2 si no puede leerse el archivo o los argumentos no corresponden
al archivo.

Usa solo la biblioteca estándar de Python.
"""

import csv
import re
import sys
from collections import Counter, defaultdict
from decimal import Decimal

CONTAINERS_HEADER = ["id_corrida", "t_us", "contenedor", "archivo", "campo", "valor"]
ORCHESTRATOR_HEADER = ["id_corrida", "t_us", "metrica", "etiquetas", "valor"]
REQUESTS_HEADER = ["id_corrida", "t_inicio_us", "duracion_ms", "estado_http"]

INTERVAL_US = 1_000_000
GAP_TOLERANCE_US = 50_000

MEMORY_COMPONENTS = ("anon", "file", "kernel", "sock")

INTEGER_PATTERN = re.compile(r"[0-9]+")
# Valor de Prometheus: decimal con punto, como lo escribe su API. NaN e Inf no pasan.
DECIMAL_PATTERN = re.compile(r"-?[0-9]+(\.[0-9]+)?")

# Series que expone el orquestador (tarea 4.1.6, D-250), como pares de metrica y etiquetas
# tal como los escribe el exportador, más up.
NO_LABELS = "-"
BRANCHES = ("catalog", "inventory", "pricing")
CAUSES = ("error", "invalid_response", "timeout")
EXPECTED_SERIES = frozenset(
    [("up", NO_LABELS),
     ("scattergather_fanout_seconds_count", NO_LABELS),
     ("scattergather_fanout_seconds_sum", NO_LABELS),
     ("scattergather_fanout_seconds_max", NO_LABELS),
     ("scattergather_rejected_total", NO_LABELS),
     ("scattergather_heap_used_bytes", NO_LABELS),
     ("scattergather_heap_committed_bytes", NO_LABELS)]
    + [(f"scattergather_branch_seconds_{suffix}", f"branch={branch}")
       for branch in BRANCHES for suffix in ("count", "sum", "max")]
    + [("scattergather_failures_total", f"branch={branch};cause={cause}")
       for branch in BRANCHES for cause in CAUSES])
COUNTER_SUFFIXES = ("_count", "_sum", "_total")

# Cuántos números de línea, o cuántas lecturas, se muestran como ejemplo en cada fallo.
EXAMPLES = 5


def examples(lines):
    shown = ", ".join(str(n) for n in lines[:EXAMPLES])
    return shown + (", ..." if len(lines) > EXAMPLES else "")


def moments(times, first):
    """Lecturas como t_us y su distancia a la primera lectura del archivo, para ubicarlas."""
    return examples([f"{t} (+{(t - first) / 1e6:.3f} s)" for t in sorted(times)])


def check_gaps(ordered, label):
    """Comprobación c), común a los dos archivos. Devuelve True si pasa."""
    gaps = [b - a for a, b in zip(ordered, ordered[1:])]
    if not gaps:
        print(f"c) Intervalo entre {label}: una sola, nada que comprobar")
        return True
    bad_gaps = [g for g in gaps if abs(g - INTERVAL_US) > GAP_TOLERANCE_US]
    span = f"mín {min(gaps) / 1000:.1f} ms, máx {max(gaps) / 1000:.1f} ms"
    if bad_gaps:
        print(f"c) Intervalo entre {label}, 1 s ± 50 ms: FALLA en {len(bad_gaps)} de "
              f"{len(gaps)} ({span})")
        return False
    print(f"c) Intervalo entre {label}, 1 s ± 50 ms: pasa ({span})")
    return True


def validate_containers(path, reader):
    """Comprobaciones del archivo del lector de cgroups. Devuelve las que fallan."""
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

    for row in reader:
        rows += 1
        line = reader.line_num
        if len(row) != len(CONTAINERS_HEADER) or any(value == "" for value in row):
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
        return ["a)"]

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
    if not check_gaps(ordered, "pasadas"):
        failures.append("c)")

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

    return failures


def validate_orchestrator(path, reader):
    """Comprobaciones del archivo del exportador de Prometheus. Devuelve las que fallan."""
    failures = []

    empty_lines = []        # b) filas con algún campo vacío o con columnas de menos o de más
    format_lines = []       # t_us no entero o valor no decimal
    series = defaultdict(list)                 # (metrica, etiquetas) -> [(t_us, valor)]
    passes = set()                             # t_us distintos: las lecturas
    rows = 0

    for row in reader:
        rows += 1
        line = reader.line_num
        if len(row) != len(ORCHESTRATOR_HEADER) or any(value == "" for value in row):
            empty_lines.append(line)
            continue
        _, t_us, metric, tags, value = row
        if not INTEGER_PATTERN.fullmatch(t_us) or not DECIMAL_PATTERN.fullmatch(value):
            format_lines.append(line)
            continue
        t_us = int(t_us)
        series[(metric, tags)].append((t_us, Decimal(value)))
        passes.add(t_us)

    print(f"Archivo: {path}")
    if not passes:
        print(f"Filas: {rows} · ninguna lectura válida")
        return ["a)"]

    ordered = sorted(passes)
    first, last = ordered[0], ordered[-1]
    print(f"Filas: {rows} · lecturas: {len(ordered)} · series: {len(series)}")
    print(f"Duración entre la primera y la última lectura: {(last - first) / 1e6:.3f} s · "
          f"lecturas esperadas por serie: {len(ordered)}, una por lectura")
    print()

    if format_lines:
        print(f"formato: {len(format_lines)} filas con t_us no entero o valor no decimal "
              f"(líneas {examples(format_lines)}): FALLA")
        failures.append("formato")

    # a) Lecturas por serie: cada par de metrica y etiquetas, exactamente una vez en cada
    # lectura del archivo, sin tolerancia y por presencia, como en el archivo del lector. Se
    # informa en qué lecturas falta alguna serie, para poder ubicar el fallo en el tiempo.
    bad_series = 0
    missing_at = set()
    for values in series.values():
        times = [t for t, _ in values]
        if len(times) != len(passes) or set(times) != passes:
            bad_series += 1
            missing_at |= passes - set(times)
    if bad_series:
        print(f"a) Lecturas por serie: FALLA en {bad_series} de {len(series)} series, que no "
              f"están exactamente una vez en cada una de las {len(passes)} lecturas")
        if missing_at:
            print(f"   lecturas en que falta alguna: {len(missing_at)}: "
                  f"{moments(missing_at, first)}")
        failures.append("a)")
    else:
        print("a) Lecturas por serie: pasa")

    # b) Campos vacíos.
    if empty_lines:
        print(f"b) Campos vacíos: FALLA en {len(empty_lines)} filas "
              f"(líneas {examples(empty_lines)})")
        failures.append("b)")
    else:
        print("b) Campos vacíos: pasa")

    # c) Intervalo entre lecturas consecutivas.
    if not check_gaps(ordered, "lecturas"):
        failures.append("c)")

    # d) Los contadores nunca decrecen. El máximo de los temporizadores (_max) y los indicadores
    # del heap no son contadores: pueden bajar.
    decreasing = {}
    for (metric, tags), values in series.items():
        if metric.endswith(COUNTER_SUFFIXES):
            values.sort()
            drops = sum(1 for (_, a), (_, b) in zip(values, values[1:]) if b < a)
            if drops:
                decreasing[(metric, tags)] = drops
    if decreasing:
        print("d) Contadores no decrecientes: FALLA")
        for (metric, tags), drops in sorted(decreasing.items()):
            print(f"   {metric} {tags}: descensos: {drops}")
        failures.append("d)")
    else:
        print("d) Contadores no decrecientes: pasa")

    # e) up vale 1 en todas las lecturas.
    failed = {t for t, value in series.get(("up", NO_LABELS), []) if value != 1}
    if failed:
        print(f"e) up = 1 en todas las lecturas: FALLA en {len(failed)}: "
              f"{moments(failed, first)}")
        failures.append("e)")
    else:
        print("e) up = 1 en todas las lecturas: pasa")

    # f) Las 24 series del orquestador más up, ni más ni menos.
    missing = EXPECTED_SERIES - set(series)
    extra = set(series) - EXPECTED_SERIES
    if missing or extra:
        print(f"f) Series esperadas, {len(EXPECTED_SERIES)}: FALLA")
        for label, group in (("faltan", missing), ("sobran", extra)):
            if group:
                shown = examples([f"{metric} {tags}" for metric, tags in sorted(group)])
                print(f"   {label} {len(group)}: {shown}")
        failures.append("f)")
    else:
        print(f"f) Series esperadas, {len(EXPECTED_SERIES)}: pasa")

    return failures


def validate_requests(path, reader, sent):
    """Comprobaciones del archivo del conversor de k6. Devuelve las que fallan."""
    failures = []

    empty_lines = []        # b) filas con algún campo vacío o con columnas de menos o de más
    status_lines = []       # c) estado_http que no es entero
    duration_lines = []     # d) duracion_ms que no es decimal o es negativa
    start_lines = []        # t_inicio_us que no es entero
    statuses = Counter()
    rows = 0

    for row in reader:
        rows += 1
        line = reader.line_num
        if len(row) != len(REQUESTS_HEADER) or any(value == "" for value in row):
            empty_lines.append(line)
            continue
        _, t_start, duration, status = row
        if not INTEGER_PATTERN.fullmatch(t_start):
            start_lines.append(line)
        if not DECIMAL_PATTERN.fullmatch(duration) or Decimal(duration) < 0:
            duration_lines.append(line)
        if INTEGER_PATTERN.fullmatch(status):
            statuses[int(status)] += 1
        else:
            status_lines.append(line)

    print(f"Archivo: {path}")
    print(f"Filas: {rows} · solicitudes enviadas según k6: {sent}")
    print("Filas por estado_http: "
          + (", ".join(f"{code}: {n}" for code, n in sorted(statuses.items())) or "ninguna"))
    print()

    if start_lines:
        print(f"formato: {len(start_lines)} filas con t_inicio_us no entero "
              f"(líneas {examples(start_lines)}): FALLA")
        failures.append("formato")

    # a) Filas frente a solicitudes enviadas, sin tolerancia.
    if rows != sent:
        print(f"a) Filas igual a solicitudes enviadas: FALLA ({rows} filas, {sent} enviadas, "
              f"diferencia {rows - sent:+d})")
        failures.append("a)")
    else:
        print("a) Filas igual a solicitudes enviadas: pasa")

    # b) Campos vacíos.
    if empty_lines:
        print(f"b) Campos vacíos: FALLA en {len(empty_lines)} filas "
              f"(líneas {examples(empty_lines)})")
        failures.append("b)")
    else:
        print("b) Campos vacíos: pasa")

    # c) estado_http entero.
    if status_lines:
        print(f"c) estado_http entero: FALLA en {len(status_lines)} filas "
              f"(líneas {examples(status_lines)})")
        failures.append("c)")
    else:
        print("c) estado_http entero: pasa")

    # d) duracion_ms decimal no negativo.
    if duration_lines:
        print(f"d) duracion_ms decimal no negativa: FALLA en {len(duration_lines)} filas "
              f"(líneas {examples(duration_lines)})")
        failures.append("d)")
    else:
        print("d) duracion_ms decimal no negativa: pasa")

    return failures


USAGE = ("uso: validate_capture.py contenedores_<corrida>.csv | orquestador_<corrida>.csv | "
         "solicitudes_<corrida>.csv <solicitudes_enviadas>")


def main(argv):
    if len(argv) not in (2, 3):
        print(USAGE, file=sys.stderr)
        return 2
    path = argv[1]
    sent = None
    if len(argv) == 3:
        if not INTEGER_PATTERN.fullmatch(argv[2]):
            print(f"solicitudes enviadas debe ser un entero no negativo: {argv[2]!r}",
                  file=sys.stderr)
            return 2
        sent = int(argv[2])
    try:
        f = open(path, newline="")
    except OSError as e:
        print(f"no se puede leer {path}: {e}", file=sys.stderr)
        return 2

    with f:
        reader = csv.reader(f)
        header = next(reader, None)
        # Solo el archivo de k6 recibe las solicitudes enviadas, y siempre las recibe.
        if (header == REQUESTS_HEADER) != (sent is not None):
            print(USAGE, file=sys.stderr)
            return 2
        if header == CONTAINERS_HEADER:
            failures = validate_containers(path, reader)
        elif header == ORCHESTRATOR_HEADER:
            failures = validate_orchestrator(path, reader)
        elif header == REQUESTS_HEADER:
            failures = validate_requests(path, reader, sent)
        else:
            print(f"formato: la cabecera no es la del lector, la del exportador ni la de k6: "
                  f"{header}")
            print("Resultado: falla en formato")
            return 1

    print()
    if failures:
        print(f"Resultado: falla en {', '.join(failures)}")
        return 1
    print("Resultado: pasa")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
