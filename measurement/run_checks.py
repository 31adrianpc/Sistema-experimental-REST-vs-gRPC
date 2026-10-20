"""Criterios de validez de una corrida, calculados sobre sus archivos (tarea 4.1.12).

Lo usa measurement/harness.py. Son funciones puras sobre los archivos de runs/<id_corrida>/: no
lanzan nada ni consultan a nadie, para que puedan probarse con archivos sintéticos.

Los criterios son los de la Tabla H.5 del anexo H (H.2.5), con la regla de registros esperados
de H.5.4 y la desviación aprobada para el balance de flujo: se comprueba sobre la corrida
completa, entre una lectura de Prometheus anterior a la primera solicitud y otra posterior a la
última respuesta, y debe ser exacto (entrada 35 de docs/decisiones-pendientes.md).

Una solicitud pertenece a la fase en que termina (H.5.2). Su fin es t_inicio_us + duracion_ms de
solicitudes_<corrida>.csv, en nanosegundos, y las fases son intervalos semiabiertos [inicio, fin).

Usa solo la biblioteca estándar de Python.
"""

import csv
import gzip
import re
import zlib
from collections import defaultdict
from decimal import Decimal

import validate_capture

US_PER_S = 1_000_000
NS_PER_US = 1_000
NS_PER_MS = 1_000_000

# Tasa de error bajo carga: menor que el 1 % de las solicitudes de la fase de medición (H.2.5).
MAX_ERROR_RATE = Decimal("0.01")
OK_STATUS = 200

# Prometheus ajusta la marca de cada lectura hasta 2 ms para alinearla con la hora programada
# (entrada 35). Las lecturas que delimitan el balance deben quedar fuera de la carga también con
# ese margen.
BALANCE_MARGIN_US = 2_000

NO_LABELS = validate_capture.NO_LABELS
UP = ("up", NO_LABELS)
FANOUT_COUNT = ("scattergather_fanout_seconds_count", NO_LABELS)
TIMEOUTS = tuple(("scattergather_failures_total", f"branch={branch};cause=timeout")
                 for branch in validate_capture.BRANCHES)
EXPECTED_SERIES = validate_capture.EXPECTED_SERIES

# k6 escribe las duraciones con seis decimales de milisegundo (measurement/convert_k6.py).
DURATION_PATTERN = re.compile(r"([0-9]+)\.([0-9]{6})")
INTEGER_PATTERN = re.compile(r"[0-9]+")

RAW_DURATION = "http_req_duration"
RAW_REQUESTS = "http_reqs"


def request_end_ns(start_us, duration_ms):
    """Fin de una solicitud en ns: t_inicio_us + duracion_ms, con aritmética entera exacta."""
    match = DURATION_PATTERN.fullmatch(duration_ms)
    if not match or not INTEGER_PATTERN.fullmatch(start_us):
        raise ValueError(f"solicitud mal formada: {start_us!r}, {duration_ms!r}")
    return (int(start_us) * NS_PER_US + int(match.group(1)) * NS_PER_MS
            + int(match.group(2)))


def _request_rows(path):
    with open(path, newline="") as f:
        reader = csv.reader(f)
        header = next(reader, None)
        if header != validate_capture.REQUESTS_HEADER:
            raise ValueError(f"{path}: cabecera inesperada: {header}")
        for row in reader:
            if len(row) != len(validate_capture.REQUESTS_HEADER):
                raise ValueError(f"{path}, línea {reader.line_num}: {len(row)} columnas")
            yield row


def scan_requests(path):
    """Primera pasada sobre solicitudes_<corrida>.csv.

    Devuelve las filas, el inicio de la primera solicitud (L0, en µs), el fin de la última (en
    ns) y las respuestas 200. Sin filas, L0 y el fin son None.
    """
    rows = ok = 0
    first_start_us = last_end_ns = None
    for _, start_us, duration_ms, status in _request_rows(path):
        rows += 1
        start = int(start_us)
        end = request_end_ns(start_us, duration_ms)
        if first_start_us is None or start < first_start_us:
            first_start_us = start
        if last_end_ns is None or end > last_end_ns:
            last_end_ns = end
        if int(status) == OK_STATUS:
            ok += 1
    return {"filas": rows, "primera_solicitud_us": first_start_us,
            "ultima_respuesta_ns": last_end_ns, "respuestas_200": ok}


def error_rate(path, measure_start_us, measure_end_us):
    """Tasa de error bajo carga (H.2.5) sobre las solicitudes que terminan en la medición.

    Error es todo estado_http distinto de 200, incluido el 0 de una solicitud sin respuesta. La
    corrida no pasa con una tasa del 1 % o más, ni si ninguna solicitud termina en la medición.
    """
    low, high = measure_start_us * NS_PER_US, measure_end_us * NS_PER_US
    total = errors = 0
    by_status = defaultdict(int)
    for _, start_us, duration_ms, status in _request_rows(path):
        if low <= request_end_ns(start_us, duration_ms) < high:
            total += 1
            by_status[int(status)] += 1
            if int(status) != OK_STATUS:
                errors += 1
    rate = Decimal(errors) / Decimal(total) if total else None
    passes = total > 0 and rate < MAX_ERROR_RATE
    if total == 0:
        detail = "ninguna solicitud termina en la fase de medición"
    else:
        detail = f"{rate * 100:.4f} % ({errors} de {total} en la fase de medición)"
    return {"solicitudes_medicion": total, "errores": errors,
            "tasa": None if rate is None else str(rate),
            "por_estado": {str(k): v for k, v in sorted(by_status.items())},
            "pasa": passes, "detalle": detail}


def load_orchestrator(path):
    """orquestador_<corrida>.csv como {(metrica, etiquetas): [(t_us, valor)]}, ordenado por t_us."""
    series = defaultdict(list)
    with open(path, newline="") as f:
        reader = csv.reader(f)
        header = next(reader, None)
        if header != validate_capture.ORCHESTRATOR_HEADER:
            raise ValueError(f"{path}: cabecera inesperada: {header}")
        for row in reader:
            if len(row) != len(validate_capture.ORCHESTRATOR_HEADER):
                raise ValueError(f"{path}, línea {reader.line_num}: {len(row)} columnas")
            _, t_us, metric, tags, value = row
            series[(metric, tags)].append((int(t_us), Decimal(value)))
    for values in series.values():
        values.sort()
    return dict(series)


def reading_times(series):
    """Marcas de todas las lecturas del archivo, ordenadas."""
    return sorted({t for values in series.values() for t, _ in values})


def up_check(series):
    """Ninguna lectura con up distinto de 1."""
    bad = [t for t, value in series.get(UP, []) if value != 1]
    return {"lecturas": len(series.get(UP, [])), "lecturas_up_distinto_de_1": len(bad),
            "marcas": bad[:20], "pasa": not bad and bool(series.get(UP))}


def timeouts(series):
    """Vencimientos de plazo en toda la corrida (H.2.5, con la decisión de contarlos en toda ella).

    Suma de scattergather_failures_total{cause=timeout} de las tres ramas en la última lectura.
    Es el valor absoluto, no un aumento: el orquestador arranca con los contadores en cero en cada
    corrida y nada pasa por el scatter-gather antes de la carga. Se informa además el valor en la
    primera lectura, que debe ser 0.
    """
    times = reading_times(series)
    if not times:
        return {"pasa": False, "detalle": "no hay lecturas del orquestador"}
    first, last = times[0], times[-1]
    by_branch = {}
    at_first = 0
    for key in TIMEOUTS:
        values = dict(series.get(key, []))
        if last not in values or first not in values:
            return {"pasa": False, "detalle": f"falta la serie {key[0]} {key[1]} en la primera "
                                              f"o en la última lectura"}
        by_branch[key[1]] = int(values[last])
        at_first += int(values[first])
    total = sum(by_branch.values())
    return {"total": total, "por_rama": by_branch, "en_la_primera_lectura": at_first,
            "pasa": total == 0,
            "detalle": f"{total} vencimientos" + (
                "" if total == 0 else " (" + ", ".join(
                    f"{k}: {v}" for k, v in by_branch.items() if v) + ")")}


def flow_balance(series, ok_responses, first_start_us, last_end_ns):
    """Balance de flujo sobre la corrida completa, exacto (desviación aprobada de H.5.4).

    Respuestas 200 de k6 frente al aumento de scattergather_fanout_seconds_count entre P_pre, la
    última lectura con marca anterior a la primera solicitud menos el margen, y P_post, la primera
    con marca posterior a la última respuesta más el margen. Las dos lecturas quedan así sin
    carga, y la diferencia debe ser 0.
    """
    if first_start_us is None:
        return {"pasa": False, "detalle": "no hay solicitudes"}
    fanout = dict(series.get(FANOUT_COUNT, []))
    before = [t for t in fanout if t < first_start_us - BALANCE_MARGIN_US]
    after = [t for t in fanout
             if t * NS_PER_US > last_end_ns + BALANCE_MARGIN_US * NS_PER_US]
    if not before or not after:
        missing = "anterior a la primera solicitud" if not before else \
            "posterior a la última respuesta"
        return {"pasa": False, "detalle": f"no hay lectura del orquestador {missing}"}
    pre, post = max(before), min(after)
    increase = int(fanout[post] - fanout[pre])
    balance = ok_responses - increase
    return {"p_pre_us": pre, "p_post_us": post, "fanout_count_pre": int(fanout[pre]),
            "fanout_count_post": int(fanout[post]), "aumento": increase,
            "respuestas_200": ok_responses, "diferencia": balance, "pasa": balance == 0,
            "detalle": f"diferencia {balance:+d} ({ok_responses} respuestas 200, aumento "
                       f"{increase})"}


def expected_readings(t_start_us, t_end_us):
    """Lecturas esperadas en [t_inicio, t_fin] (H.5.4): la duración entre 1 s, hacia abajo."""
    return (t_end_us - t_start_us) // US_PER_S


def _window_result(counts, expected, missing):
    """Resultado de la regla de H.5.4 sobre {clave: lecturas en la ventana}."""
    bad = {key: n for key, n in counts.items() if abs(n - expected) > 1}
    shown = sorted(bad.items())[:10]
    return {"esperadas": expected, "tolerancia": 1, "claves": len(counts),
            "fuera_de_tolerancia": len(bad),
            "ejemplos": [f"{' '.join(key)}: {n}" for key, n in shown],
            "faltan": sorted(missing), "pasa": not bad and not missing}


def window_containers(path, t_start_us, t_end_us, expected_containers):
    """Regla de series muestreadas de H.5.4 sobre contenedores_<corrida>.csv.

    Para cada campo de cada contenedor, las lecturas con t_us en [t_inicio, t_fin] deben ser
    ⌊duración / 1 s⌋ con una de tolerancia. El conjunto de campos es la unión de los de todos los
    contenedores, de modo que un campo que falta en un contenedor cuenta como cero lecturas. Los
    validadores, sobre el archivo completo, detectan además una lectura que falta en medio, que
    la tolerancia de los bordes no cubre.

    Devuelve también, por contenedor, el aumento de nr_throttled y throttled_usec en la ventana:
    el estrangulamiento se registra y no invalida (H.2.5).
    """
    times = defaultdict(set)
    fields = set()
    containers = set()
    throttling = defaultdict(dict)
    with open(path, newline="") as f:
        reader = csv.reader(f)
        header = next(reader, None)
        if header != validate_capture.CONTAINERS_HEADER:
            raise ValueError(f"{path}: cabecera inesperada: {header}")
        for row in reader:
            if len(row) != len(validate_capture.CONTAINERS_HEADER):
                continue
            _, t_us, container, file_name, field, value = row
            t = int(t_us)
            containers.add(container)
            fields.add((file_name, field))
            if t_start_us <= t <= t_end_us:
                times[(container, file_name, field)].add(t)
                if file_name == "cpu.stat" and field in ("nr_throttled", "throttled_usec"):
                    first_last = throttling[container].setdefault(field, [t, value, t, value])
                    if t < first_last[0]:
                        first_last[0:2] = [t, value]
                    if t > first_last[2]:
                        first_last[2:4] = [t, value]
    counts = {(c, fn, fd): len(times.get((c, fn, fd), ()))
              for c in containers for fn, fd in fields}
    result = _window_result(counts, expected_readings(t_start_us, t_end_us),
                            set(expected_containers) - containers)
    result["contenedores"] = sorted(containers)
    result["estrangulamiento"] = {
        container: {field: int(v[3]) - int(v[1]) for field, v in values.items()}
        for container, values in sorted(throttling.items())}
    return result


def window_orchestrator(series, t_start_us, t_end_us):
    """Regla de series muestreadas de H.5.4 sobre las series del orquestador y up."""
    counts = {key: sum(1 for t, _ in series.get(key, []) if t_start_us <= t <= t_end_us)
              for key in set(series) | EXPECTED_SERIES}
    missing = {" ".join(key) for key in EXPECTED_SERIES - set(series)}
    return _window_result(counts, expected_readings(t_start_us, t_end_us), missing)


def tolerant_raw_scan(raw_path):
    """Solicitudes enviadas e inicio de la primera, leídos de la salida en bruto de k6 hasta donde
    se pueda leer.

    Para una corrida interrumpida o abortada, cuya salida puede estar truncada: cuenta las filas
    http_reqs y toma el menor inicio de las muestras de http_req_duration hasta el primer error de
    lectura o de descompresión. Sin archivo, 0 y None.
    """
    sent = 0
    first_start_us = None
    error = None
    try:
        with gzip.open(raw_path, "rt", newline="") as f:
            reader = csv.reader(f)
            header = next(reader, None)
            for row in reader:
                if len(row) < 3:
                    continue
                if row[0] == RAW_REQUESTS:
                    sent += 1
                elif row[0] == RAW_DURATION:
                    match = DURATION_PATTERN.fullmatch(row[2])
                    if match and INTEGER_PATTERN.fullmatch(row[1]):
                        duration_ns = int(match.group(1)) * NS_PER_MS + int(match.group(2))
                        start = (int(row[1]) - duration_ns) // NS_PER_US
                        if first_start_us is None or start < first_start_us:
                            first_start_us = start
    except FileNotFoundError:
        error = "no existe la salida en bruto"
    except (OSError, EOFError, zlib.error, csv.Error) as e:
        error = f"lectura interrumpida: {e}"
    return {"solicitudes_enviadas": sent, "primera_solicitud_us": first_start_us, "error": error}


def death_cause(name, inspected):
    """Causa de la muerte de un contenedor a partir de docker inspect, o None si sigue en marcha.

    inspected es el resultado de docker inspect, o None si el contenedor ya no existe.
    """
    if inspected is None:
        return f"{name}: el contenedor ya no existe"
    state = inspected.get("State", {})
    if state.get("Running"):
        return None
    parts = [f"código de salida {state.get('ExitCode')}"]
    if state.get("OOMKilled"):
        parts.insert(0, "matado por falta de memoria (OOMKilled)")
    elif state.get("ExitCode") == 3:
        # La JVM sale con 3 ante un OutOfMemoryError (-XX:+ExitOnOutOfMemoryError, entrada 5).
        parts.append("posible OutOfMemoryError de la JVM")
    if state.get("Error"):
        parts.append(f"error: {state['Error']}")
    parts.append(f"terminó {state.get('FinishedAt')}")
    return f"{name}: {', '.join(parts)}"


def read_incidents(path):
    """Filas de incidencias_<corrida>.csv, del lector, como diccionarios."""
    try:
        with open(path, newline="") as f:
            return list(csv.DictReader(f))
    except FileNotFoundError:
        return []
