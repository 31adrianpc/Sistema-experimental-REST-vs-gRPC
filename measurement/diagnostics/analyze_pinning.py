#!/usr/bin/env python3
"""Análisis del diagnóstico de fijación de hilos virtuales (entradas 14 y 19).

Lee solo runs/diag-fijacion/<id>/, lo que deja measurement/diagnostics/pinning_run.py, y escribe en
esa misma carpeta resumen.json y resumen.md. No modifica nada de lo leído. Las grabaciones se leen
con la herramienta jfr del equipo, en flujo, evento a evento y por tipo de evento:
- jdk.ThreadStart y jdk.ThreadEnd, pocos, con jfr print --json: marcas en nanosegundos y la pila
  completa de cada creación de portador.
- Los eventos de bloqueo, que pueden ser millones, con la salida de texto de jfr print, agregados
  al vuelo. La salida JSON repite en cada marco la cadena entera de cargadores de clases: unos
  390 KB por evento con 64 marcos, cientos de GB por grabación. La de texto ocupa unos 7 KB. A
  cambio, sus marcas tienen resolución de milisegundo, suficiente para asignar la fase, y sus
  duraciones unas tres cifras significativas; en esta corrida las duraciones no son medidas.
Los eventos leídos de cada tipo se comparan con los que contó jfr summary al terminar la corrida
(diagnostico.json); si no coinciden, el análisis falla en lugar de escribir un resumen incompleto.

Para cada servicio informa:
- Los eventos de jdk.VirtualThreadPinned, jdk.JavaMonitorWait, jdk.JavaMonitorEnter y
  jdk.VirtualThreadSubmitFailed: número por fase y por tipo de hilo, duraciones, la pila agrupada
  por marco de origen y, en la fase de carga, las duraciones por tipo de hilo, por categoría de
  marco y por clase de monitor.
- Los portadores creados (jdk.ThreadStart de los hilos ForkJoinPool-<n>-worker-<m>), con la fase,
  el mecanismo —compensación o creación por demanda— y la pila de cada creación; y los que se
  retiraron (jdk.ThreadEnd).
- Los recuentos de hilos en los tres momentos de hilos.json, frente a la sesión v422 (entrada 19).
- Las solicitudes y los fallos que registró k6, para saber si la corrida es utilizable. Los tiempos
  de respuesta no se analizan: no son medidas, por la sobrecarga de la grabación.

Definiciones:
- Marco de origen: el primer marco de la pila, desde la cima, cuya clase no es del JDK (java.,
  javax., jdk., sun., com.sun.). Operación: el marco del JDK inmediatamente anterior, la API que
  ese código llamó; en una compensación, el marco que llamó a jdk.internal.misc.Blocker.begin.
  Marco superior: el primero de la pila, donde ocurre la espera.
- Hilo: el nombre del hilo del evento con cada número sustituido por N (HttpClient-N-SelectorManager),
  o «(sin nombre)», como los hilos virtuales del executor del fan-out.
- Marcas de pila: prefijos de clase cuya presencia en la pila se cuenta aparte, en la fase de
  carga: ChunkedInputFilter (lectura de un cuerpo troceado en Tomcat) y jdk.internal.net.http
  (el HttpClient de la JDK).
- Categoría de un marco: propio (pe.edu.pucp.scattergather), spring, tomcat (Tomcat y Coyote),
  grpc-netty, jdk-httpclient (java.net.http y jdk.internal.net.http), jdk (el resto del JDK) u
  otro.
- Código propio: cualquier marco de pe.edu.pucp.scattergather; se señala aparte.
- Fases, por las marcas de diagnostico.json: arranque, hasta la orden de carga; calentamiento,
  hasta el fin del calentamiento; carga, hasta el fin de la carga; cierre, después.

Uso:
    python3 measurement/diagnostics/analyze_pinning.py <id> [<id> ...]

Sale con 0 si analizó todas las corridas pedidas y con 1 si alguna no existe o no se pudo leer.
Escribe su avance en la salida de error.

Usa solo la biblioteca estándar de Python y la herramienta jfr del equipo.
"""

import csv
import gzip
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
OUT_DIR = REPO / "runs" / "diag-fijacion"
SERVICES = ("orchestrator-service", "catalog-service", "inventory-service", "pricing-service")
WORKERS = SERVICES[1:]
MOMENTS = ("antes_de_la_carga", "fin_del_calentamiento", "fin_de_la_carga")
PHASES = ("arranque", "calentamiento", "carga", "cierre")
KINDS = ("virtual", "plataforma")

BLOCKING_EVENTS = ("jdk.VirtualThreadPinned", "jdk.JavaMonitorWait", "jdk.JavaMonitorEnter",
                   "jdk.VirtualThreadSubmitFailed")
THREAD_EVENTS = ("jdk.ThreadStart", "jdk.ThreadEnd")
# La profundidad que registra JFR por defecto. jfr print muestra solo 5 marcos si no se le pide
# más, y con 5 la pila de un portador de compensación se corta antes de llegar al hilo virtual.
STACK_DEPTH = 64
JDK_PREFIXES = ("java.", "javax.", "jdk.", "sun.", "com.sun.")
OWN_PREFIX = "pe.edu.pucp.scattergather."
CATEGORIES = (("propio", (OWN_PREFIX,)),
              ("spring", ("org.springframework.",)),
              ("tomcat", ("org.apache.tomcat.", "org.apache.coyote.", "org.apache.catalina.")),
              ("grpc-netty", ("io.grpc.", "io.netty.")),
              ("jdk-httpclient", ("java.net.http.", "jdk.internal.net.http.")),
              ("jdk", JDK_PREFIXES))
CARRIER = re.compile(r"(ForkJoinPool-[0-9]+)-worker-[0-9]+")
# El kernel trunca el nombre de los hilos a 15 caracteres; así cuenta la entrada 19 los portadores.
CARRIER_COMM = "ForkJoinPool-1-"
# Hilos propios de la grabación (JFR Recorder Thread, JFR Periodic Tasks), que las corridas de v422
# no tenían: se descuentan del total para compararlo con la referencia.
JFR_COMM = "JFR "
BLOCKER_BEGIN = "jdk.internal.misc.Blocker.begin"
STACK_MARKERS = {"chunked": "org.apache.coyote.http11.filters.ChunkedInputFilter.",
                 "httpclient": "jdk.internal.net.http."}
THREAD_NAME = re.compile(r'^"(.*?)" \(')
DIGITS = re.compile(r"[0-9]+")
GROUPS_IN_MD = 12
FRAMES_IN_MD = 24

# Sesión v422 (revisión 8958dd5, 27 oct 2026), rango de las réplicas. Se escriben aquí porque el
# análisis lee solo runs/diag-fijacion/. De dónde sale cada valor:
# - "total", de orquestadores y workers: la tabla «Recuento por N (sesión v422)» de la entrada 19
#   de docs/decisiones-pendientes.md.
# - "portadores" de los workers: esa misma entrada 19 (2, 10–11 y 38–41 en REST; 2, con un 3
#   aislado con N = 10, en gRPC).
# - "portadores" de los orquestadores: los metadatos de las 24 corridas de v422,
#   runs/v422-p*/metadatos_*.json, campo hilos.por_nombre, contando los nombres que empiezan por
#   ForkJoinPool-1-; leídos en el reconocimiento de este diagnóstico (4–5 en REST, 4 en gRPC).
V422 = {
    ("rest", 1): {"orquestador": {"total": (38, 39), "portadores": (4, 5)},
                  "worker": {"total": (27, 27), "portadores": (2, 2)}},
    ("rest", 10): {"orquestador": {"total": (38, 39), "portadores": (4, 5)},
                   "worker": {"total": (35, 36), "portadores": (10, 11)}},
    ("rest", 50): {"orquestador": {"total": (38, 38), "portadores": (4, 4)},
                   "worker": {"total": (63, 66), "portadores": (38, 41)}},
    ("grpc", 1): {"orquestador": {"total": (35, 35), "portadores": (4, 4)},
                  "worker": {"total": (25, 25), "portadores": (2, 2)}},
    ("grpc", 10): {"orquestador": {"total": (35, 35), "portadores": (4, 4)},
                   "worker": {"total": (25, 26), "portadores": (2, 3)}},
    ("grpc", 50): {"orquestador": {"total": (35, 35), "portadores": (4, 4)},
                   "worker": {"total": (25, 25), "portadores": (2, 2)}},
}

TIMESTAMP = re.compile(r"^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.(\d+))?(Z|[+-]\d\d:\d\d)$")
DURATION = re.compile(r"^PT(?:([0-9]+)H)?(?:([0-9]+)M)?(?:([0-9.]+)S)?$")
SEPARATORS = re.compile(r"[\s,]*")
# Salida de texto de jfr print, con TZ=UTC.
TEXT_EVENT = re.compile(r"^(jdk\.[A-Za-z]+) \{$")
TEXT_FIELD = re.compile(r"^  ([A-Za-z]+) = (.*)$")
TEXT_TIME = re.compile(r"^(\d\d):(\d\d):(\d\d)(?:\.(\d+))? \((\d{4})-(\d\d)-(\d\d)\)$")
TEXT_DURATION_PART = re.compile(r"([0-9]+(?:\.[0-9]+)?)\s*(ns|us|ms|s|m|h|d)\b")
TEXT_FRAME = re.compile(r"^(.*?)\((.*)\)(?: line: ([0-9]+))?$")
UNIT_MS = {"ns": 1e-6, "us": 1e-3, "ms": 1.0, "s": 1e3, "m": 6e4, "h": 3.6e6, "d": 8.64e7}


class AnalysisError(Exception):
    """Una corrida que no se puede analizar."""


def progress(text):
    print(f"analyze_pinning: {text}", file=sys.stderr, flush=True)


def epoch_us(text):
    """Microsegundos desde la época de una marca ISO 8601, con cualquier número de decimales."""
    match = TIMESTAMP.match(text)
    if match is None:
        raise AnalysisError(f"marca de tiempo no reconocida: {text}")
    base, fraction, zone = match.groups()
    moment = datetime.fromisoformat(base + ("+00:00" if zone == "Z" else zone))
    micros = int((fraction or "0")[:6].ljust(6, "0"))
    return int(moment.timestamp()) * 1_000_000 + micros


def duration_ms(text):
    if text is None:
        return None
    match = DURATION.match(text)
    if match is None:
        raise AnalysisError(f"duración no reconocida: {text}")
    hours, minutes, seconds = match.groups()
    return ((int(hours or 0) * 60 + int(minutes or 0)) * 60 + float(seconds or 0)) * 1000


def text_time_us(text):
    """Microsegundos desde la época de una marca de la salida de texto, «hh:mm:ss.fff (fecha)»."""
    match = TEXT_TIME.match(text)
    if match is None:
        raise AnalysisError(f"marca de tiempo no reconocida: {text}")
    hh, mm, ss, fraction, year, month, day = match.groups()
    moment = datetime(int(year), int(month), int(day), int(hh), int(mm), int(ss),
                      tzinfo=timezone.utc)
    return int(moment.timestamp()) * 1_000_000 + int((fraction or "0")[:6].ljust(6, "0"))


def text_duration_ms(text):
    """Milisegundos de una duración de la salida de texto: «0.0314 ms», «1 m 2 s», «0 s»."""
    if text is None or text == "N/A":
        return None
    parts = TEXT_DURATION_PART.findall(text)
    if not parts:
        raise AnalysisError(f"duración no reconocida: {text}")
    return sum(float(value) * UNIT_MS[unit] for value, unit in parts)


def text_frame(line):
    """«pkg.Clase.metodo(Args) line: N» → «pkg.Clase.metodo:N», como frame_text."""
    match = TEXT_FRAME.match(line)
    if match is None:
        return line
    name, _, number = match.groups()
    return f"{name}:{number}" if number else name


class JfrProcess:
    """jfr print como proceso hijo. Se mata siempre al salir: si el lector deja de leer, jfr no
    termina solo, porque Java ignora el error al escribir en una tubería cerrada."""

    def __init__(self, args, env=None):
        self.process = subprocess.Popen(["jfr", "print", *args], stdout=subprocess.PIPE,
                                        stderr=subprocess.PIPE, text=True, env=env)

    def __enter__(self):
        return self.process

    def __exit__(self, *exc):
        if self.process.poll() is None:
            self.process.kill()
        self.process.wait()
        return False


def jfr_events(path, types):
    """Eventos de una grabación, uno a uno, de jfr print --json, sin cargar la salida entera."""
    with JfrProcess(["--json", "--stack-depth", str(STACK_DEPTH), "--events", ",".join(types),
                     str(path)]) as process:
        decoder = json.JSONDecoder()
        buffer, pos, started, finished = "", 0, False, False
        for chunk in iter(lambda: process.stdout.read(1 << 20), ""):
            buffer = buffer[pos:] + chunk
            pos = 0
            if not started:
                start = buffer.find('"events": [')
                if start < 0:
                    continue
                pos, started = start + len('"events": ['), True
            while not finished:
                pos = SEPARATORS.match(buffer, pos).end()
                if pos >= len(buffer):
                    break
                if buffer[pos] == "]":
                    finished = True
                    break
                try:
                    event, pos = decoder.raw_decode(buffer, pos)
                except json.JSONDecodeError:
                    break
                yield event
        stderr = process.stderr.read()
        if process.wait() != 0 or not finished:
            raise AnalysisError(f"jfr print {path.name} falló o no terminó la lista de eventos: "
                                f"{stderr.strip()}")


def jfr_text_records(path, types):
    """Eventos de bloqueo de una grabación, uno a uno, de la salida de texto de jfr print.

    Cada uno, normalizado: tipo, marca, duración, si el hilo es virtual, clase del monitor y pila.
    """
    env = dict(os.environ, TZ="UTC")
    with JfrProcess(["--stack-depth", str(STACK_DEPTH), "--events", ",".join(types),
                     str(path)], env=env) as process:
        record, in_stack = None, False
        for line in process.stdout:
            line = line.rstrip("\n")
            if record is None:
                match = TEXT_EVENT.match(line)
                if match:
                    record = {"type": match.group(1), "fields": {}, "frames": [],
                              "truncated": False}
                    in_stack = False
                continue
            if in_stack:
                if line == "  ]":
                    in_stack = False
                else:
                    frame = line.strip()
                    if frame == "...":
                        record["truncated"] = True
                    else:
                        record["frames"].append(text_frame(frame))
                continue
            if line == "}":
                yield normalize_text(record)
                record = None
                continue
            if line == "  stackTrace = [":
                in_stack = True
                continue
            match = TEXT_FIELD.match(line)
            if match:
                record["fields"][match.group(1)] = match.group(2)
        stderr = process.stderr.read()
        if process.wait() != 0 or record is not None:
            raise AnalysisError(f"jfr print {path.name} falló o dejó un evento a medias: "
                                f"{stderr.strip()}")


def normalize_text(record):
    fields = record["fields"]
    if "startTime" not in fields:
        raise AnalysisError(f"evento {record['type']} sin startTime")
    monitor = fields.get("monitorClass")
    thread = THREAD_NAME.match(fields.get("eventThread", ""))
    thread = DIGITS.sub("N", thread.group(1)) if thread else ""
    return {"type": record["type"], "start_us": text_time_us(fields["startTime"]),
            "thread": thread or "(sin nombre)",
            "duration_ms": text_duration_ms(fields.get("duration")),
            "virtual": fields.get("eventThread", "").endswith(", virtual)"),
            "monitor": monitor.split(" (classLoader", 1)[0] if monitor else None,
            "frames": record["frames"], "truncated": record["truncated"]}


def frame_text(frame):
    method = frame["method"]
    cls = method["type"]["name"].replace("/", ".")
    line = frame.get("lineNumber")
    return f"{cls}.{method['name']}" + (f":{line}" if line not in (None, -1) else "")


def frame_name(text):
    """Clase y método de un marco, sin la línea."""
    return text.rsplit(":", 1)[0] if ":" in text else text


def is_jdk(text):
    return text.startswith(JDK_PREFIXES)


def category(frame):
    if frame is None:
        return "sin pila"
    if frame == "(solo marcos del JDK)":
        return "solo-jdk"
    for name, prefixes in CATEGORIES:
        if frame.startswith(prefixes):
            return name
    return "otro"


def stack_of(values):
    trace = values.get("stackTrace") or {}
    return [frame_text(f) for f in (trace.get("frames") or [])], bool(trace.get("truncated"))


def origin(frames):
    """(marco de origen, operación, primer marco de código propio) de una pila."""
    own = next((f for f in frames if f.startswith(OWN_PREFIX)), None)
    for i, frame in enumerate(frames):
        if not is_jdk(frame):
            return frame, (frames[i - 1] if i > 0 else None), own
    return "(solo marcos del JDK)", (frames[0] if frames else None), own


def phase_of(t_us, marks):
    if t_us < marks["orden_de_carga"]:
        return "arranque"
    if t_us < marks["fin_del_calentamiento"]:
        return "calentamiento"
    if t_us <= marks["fin_de_la_carga"]:
        return "carga"
    return "cierre"


def percentile(sorted_values, q):
    if not sorted_values:
        return None
    index = min(len(sorted_values) - 1, max(0, round(q * (len(sorted_values) - 1))))
    return sorted_values[index]


def duration_stats(values):
    values = sorted(v for v in values if v is not None)
    if not values:
        return None
    return {"n": len(values), "suma_ms": round(sum(values), 3),
            "min_ms": round(values[0], 4), "p50_ms": round(percentile(values, 0.5), 4),
            "p90_ms": round(percentile(values, 0.9), 4),
            "p99_ms": round(percentile(values, 0.99), 4), "max_ms": round(values[-1], 4)}


def bump(counter, key, duration):
    entry = counter.setdefault(key, {"eventos": 0, "suma_ms": 0.0})
    entry["eventos"] += 1
    entry["suma_ms"] += duration or 0.0


def rounded(counter):
    """Contadores ordenados por tiempo acumulado; conserva los recuentos de marcas de pila."""
    return {k: {**v, "suma_ms": round(v["suma_ms"], 3)}
            for k, v in sorted(counter.items(), key=lambda item: -item[1]["suma_ms"])}


class BlockingSummary:
    """Eventos de un tipo en un servicio, agrupados por marco de origen."""

    def __init__(self):
        self.total = 0
        self.by_phase = {p: 0 for p in PHASES}
        self.by_kind = {k: 0 for k in KINDS}
        self.durations = []
        self.truncated = 0
        self.groups = {}
        self.load_durations = {k: [] for k in KINDS}
        self.load_top_category = {}
        self.load_origin_category = {}
        self.load_monitor = {}
        self.load_threads = {}
        self.load_markers = {}

    def add(self, record, marks):
        frames = record["frames"]
        source, operation, own = origin(frames)
        top = frames[0] if frames else None
        duration = record["duration_ms"]
        phase = phase_of(record["start_us"], marks)
        kind = "virtual" if record["virtual"] else "plataforma"
        monitor = record["monitor"]
        self.total += 1
        self.by_phase[phase] += 1
        self.by_kind[kind] += 1
        self.durations.append(duration)
        self.truncated += record["truncated"]
        if phase == "carga":
            self.load_durations[kind].append(duration)
            bump(self.load_top_category, f"{category(top)} / {kind}", duration)
            bump(self.load_origin_category, f"{category(source)} / {kind}", duration)
            if monitor:
                bump(self.load_monitor, f"{monitor} / {kind}", duration)
            marks_in_stack = [m for m, prefix in STACK_MARKERS.items()
                              if any(f.startswith(prefix) for f in frames)]
            for marker in marks_in_stack:
                bump(self.load_markers, marker, duration)
            key = f"{kind} | {record['thread']} | {top} | origen {category(source)}"
            bump(self.load_threads, key, duration)
            entry = self.load_threads[key]
            for marker in marks_in_stack:
                entry[marker] = entry.get(marker, 0) + 1
        group = self.groups.setdefault(source, {
            "eventos": 0, "por_fase": {p: 0 for p in PHASES},
            "por_tipo_de_hilo": {k: 0 for k in KINDS}, "duraciones": [], "duraciones_carga": [],
            "operaciones": {}, "marcos_superiores": {}, "clases_de_monitor": {},
            "codigo_propio": {}, "pila": frames, "pila_truncada": record["truncated"]})
        group["eventos"] += 1
        group["por_fase"][phase] += 1
        group["por_tipo_de_hilo"][kind] += 1
        group["duraciones"].append(duration)
        if phase == "carga":
            group["duraciones_carga"].append(duration)
        for key, value in (("operaciones", operation), ("marcos_superiores", top),
                           ("clases_de_monitor", monitor), ("codigo_propio", own)):
            if value is not None:
                group[key][value] = group[key].get(value, 0) + 1

    def result(self):
        groups = []
        for source, g in sorted(self.groups.items(), key=lambda item: -item[1]["eventos"]):
            groups.append({"marco_de_origen": source, "categoria": category(source),
                           "eventos": g["eventos"], "por_fase": g["por_fase"],
                           "por_tipo_de_hilo": g["por_tipo_de_hilo"],
                           "duracion": duration_stats(g["duraciones"]),
                           "duracion_carga": duration_stats(g["duraciones_carga"]),
                           "operaciones": g["operaciones"],
                           "marcos_superiores": dict(sorted(g["marcos_superiores"].items(),
                                                            key=lambda item: -item[1])),
                           "clases_de_monitor": g["clases_de_monitor"],
                           "codigo_propio": g["codigo_propio"],
                           "pila_de_ejemplo": g["pila"],
                           "pila_de_ejemplo_truncada": g["pila_truncada"]})
        return {"eventos": self.total, "por_fase": self.by_phase,
                "por_tipo_de_hilo": self.by_kind, "duracion": duration_stats(self.durations),
                "pilas_truncadas": self.truncated,
                "carga": {
                    "duracion_por_tipo_de_hilo": {k: duration_stats(v)
                                                  for k, v in self.load_durations.items()},
                    "por_categoria_marco_superior": rounded(self.load_top_category),
                    "por_categoria_origen": rounded(self.load_origin_category),
                    "por_clase_de_monitor": rounded(self.load_monitor),
                    "por_hilo_y_marco_superior": rounded(self.load_threads),
                    "con_marca_en_pila": rounded(self.load_markers)},
                "grupos": groups}


def carrier_start(values, marks):
    """Un portador creado: su nombre, fase, mecanismo, operación, origen y pila."""
    name = (values.get("thread") or {}).get("javaName") or ""
    frames, truncated = stack_of(values)
    names = [frame_name(f) for f in frames]
    if "java.util.concurrent.ForkJoinPool.tryCompensate" in names:
        mechanism = "compensación"
    elif "java.util.concurrent.ForkJoinPool.signalWork" in names:
        mechanism = "demanda (signalWork)"
    else:
        mechanism = "otro"
    operation = None
    if BLOCKER_BEGIN in names:
        index = names.index(BLOCKER_BEGIN)
        operation = frames[index + 1] if index + 1 < len(frames) else None
    source, jdk_operation, own = origin(frames)
    t_us = epoch_us(values["startTime"])
    return {"hilo": name, "pool": CARRIER.fullmatch(name).group(1),
            "inicio_utc": values["startTime"], "fase": phase_of(t_us, marks),
            "mecanismo": mechanism, "operacion": operation or jdk_operation,
            "marco_de_origen": source, "codigo_propio": own,
            "hilo_padre": (values.get("parentThread") or {}).get("javaName"),
            "pila_truncada": truncated, "pila": frames}


def check_count(service, kind, read, expected):
    if read != expected:
        raise AnalysisError(f"{service}: se leyeron {read} eventos {kind} y jfr summary contó "
                            f"{expected}")


def analyze_recording(service, path, marks, summary_counts):
    counts = {}
    starts, ends = [], []
    progress(f"{path.parent.name} {service}: {', '.join(THREAD_EVENTS)} (JSON)")
    for event in jfr_events(path, THREAD_EVENTS):
        kind, values = event["type"], event["values"]
        counts[kind] = counts.get(kind, 0) + 1
        name = (values.get("thread") or {}).get("javaName") or ""
        if not CARRIER.fullmatch(name):
            continue
        if kind == "jdk.ThreadStart":
            starts.append(carrier_start(values, marks))
        else:
            ends.append({"hilo": name, "inicio_utc": values["startTime"],
                         "fase": phase_of(epoch_us(values["startTime"]), marks)})
    blocking = {t: BlockingSummary() for t in BLOCKING_EVENTS}
    for kind in BLOCKING_EVENTS:
        if summary_counts.get(kind, 0) == 0:
            continue
        progress(f"{path.parent.name} {service}: {kind}, {summary_counts[kind]} eventos (texto)")
        for record in jfr_text_records(path, (kind,)):
            counts[record["type"]] = counts.get(record["type"], 0) + 1
            blocking[record["type"]].add(record, marks)
    for kind in THREAD_EVENTS + BLOCKING_EVENTS:
        check_count(service, kind, counts.get(kind, 0), summary_counts.get(kind, 0))
    starts.sort(key=lambda s: epoch_us(s["inicio_utc"]))
    creations = {}
    for start in starts:
        key = (start["fase"], start["mecanismo"], start["operacion"], start["marco_de_origen"])
        creations[key] = creations.get(key, 0) + 1
    return {
        "eventos_leidos": counts,
        "bloqueos": {t: blocking[t].result() for t in BLOCKING_EVENTS},
        "portadores_creados": starts,
        "creaciones_agrupadas": [
            {"fase": k[0], "mecanismo": k[1], "operacion": k[2], "marco_de_origen": k[3],
             "portadores": n} for k, n in sorted(creations.items(),
                                                 key=lambda item: (PHASES.index(item[0][0]),
                                                                   -item[1]))],
        "portadores_retirados": {p: sum(1 for e in ends if e["fase"] == p) for p in PHASES},
    }


def thread_table(threads, version, concurrency):
    table = {}
    for service in SERVICES:
        role = "orquestador" if service == SERVICES[0] else "worker"
        rows = {}
        for moment in MOMENTS:
            reading = (threads.get(moment) or {}).get(service) or {}
            if "por_nombre" not in reading:
                rows[moment] = {"error": reading.get("error", "sin lectura")}
                continue
            names = reading["por_nombre"]
            rows[moment] = {"total": reading["total"],
                            "total_sin_jfr": reading["total"] - sum(
                                n for k, n in names.items() if k.startswith(JFR_COMM)),
                            "portadores": sum(n for k, n in names.items()
                                              if k.startswith(CARRIER_COMM)),
                            "terminados_al_leer": reading.get("terminados_al_leer")}
        first = ((threads.get(MOMENTS[0]) or {}).get(service) or {}).get("por_nombre") or {}
        last = ((threads.get(MOMENTS[-1]) or {}).get(service) or {}).get("por_nombre") or {}
        changed = {k: [first.get(k, 0), last.get(k, 0)] for k in sorted(set(first) | set(last))
                   if first.get(k, 0) != last.get(k, 0)}
        table[service] = {"momentos": rows, "cambios_antes_y_al_final": changed,
                          "v422": V422.get((version, concurrency), {}).get(role)}
    return table


def k6_counts(path):
    requests = failed = 0
    with gzip.open(path, "rt", newline="") as f:
        reader = csv.reader(f)
        header = next(reader)
        name, value = header.index("metric_name"), header.index("metric_value")
        for row in reader:
            if row[name] == "http_reqs":
                requests += 1
            elif row[name] == "http_req_failed" and float(row[value]) != 0:
                failed += 1
    return {"solicitudes": requests, "fallidas": failed}


def analyze(run_id):
    run_dir = OUT_DIR / run_id
    try:
        with open(run_dir / "diagnostico.json") as f:
            diag = json.load(f)
        with open(run_dir / "hilos.json") as f:
            threads = json.load(f)["hilos"]
    except (OSError, ValueError, KeyError) as e:
        raise AnalysisError(f"{run_id}: no se puede leer: {e}") from None
    missing = [m for m in ("orden_de_carga", "fin_del_calentamiento", "fin_de_la_carga")
               if m not in diag["marcas_utc"]]
    if missing:
        raise AnalysisError(f"{run_id}: faltan las marcas {', '.join(missing)}; la corrida no "
                            f"llegó al fin de la carga ({diag.get('resultado')})")
    marks = {k: epoch_us(v) for k, v in diag["marcas_utc"].items()}
    services = {}
    for service in SERVICES:
        path = run_dir / f"{service}.jfr"
        recorded = diag.get("jfr", {}).get(service)
        if not path.is_file() or recorded is None:
            services[service] = {"error": "falta la grabación o su recuento en diagnostico.json"}
            continue
        counts = {k: v["eventos"] for k, v in recorded["eventos_por_tipo"].items()}
        services[service] = analyze_recording(service, path, marks, counts)
    k6 = run_dir / f"k6_{run_id}.csv.gz"
    progress(f"{run_id}: k6")
    summary = {
        "nota": diag.get("nota"),
        "id": run_id, "version": diag["version"], "concurrencia": diag["concurrencia"],
        "revision": diag["revision"], "resultado_de_la_corrida": diag["resultado"],
        "incidencias": diag["incidencias"], "marcas_utc": diag["marcas_utc"],
        "duracion_carga_s": round((marks["fin_de_la_carga"] - marks["fin_del_calentamiento"])
                                  / 1e6, 3),
        "profundidad_de_pila_leida": STACK_DEPTH,
        "k6": k6_counts(k6) if k6.is_file() else {"error": "falta la salida de k6"},
        "hilos": thread_table(threads, diag["version"], diag["concurrencia"]),
        "servicios": services,
    }
    with open(run_dir / "resumen.json", "w") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
        f.write("\n")
    with open(run_dir / "resumen.md", "w") as f:
        f.write(markdown(summary))
    return summary


def fmt_range(r):
    if not r:
        return "—"
    return str(r[0]) if r[0] == r[1] else f"{r[0]}–{r[1]}"


def fmt_stats(stats):
    if not stats:
        return "—"
    return (f"n {stats['n']}; p50 {stats['p50_ms']} ms; p99 {stats['p99_ms']} ms; "
            f"máx {stats['max_ms']} ms; suma {stats['suma_ms']} ms")


def fmt_counter(counter, limit=8):
    items = list(counter.items())[:limit]
    return "; ".join(f"`{k}` {v['eventos']} ev., {v['suma_ms']} ms" for k, v in items) or "—"


def markdown(s):
    out = [f"# Diagnóstico de fijación: {s['id']}", "",
           f"> {s['nota']}", "",
           f"- Versión: {s['version']}; N = {s['concurrencia']}; revisión {s['revision']}",
           f"- Resultado de la corrida: {s['resultado_de_la_corrida']}"
           + (f"; incidencias: {'; '.join(s['incidencias'])}" if s["incidencias"] else ""),
           f"- Fase de carga: {s['duracion_carga_s']} s",
           f"- k6: {s['k6']}",
           f"- Pilas leídas con profundidad {s['profundidad_de_pila_leida']}.", "",
           "## Hilos por momento", "",
           "Totales sin los hilos de la propia grabación (`JFR …`), para compararlos con v422; "
           "resumen.json guarda también el total con ellos. Portadores: hilos `ForkJoinPool-1-…`, "
           "como cuenta la entrada 19.", "",
           "| Servicio | Antes de la carga | Fin del calentamiento | Fin de la carga | v422 |",
           "|---|---|---|---|---|"]
    for service, t in s["hilos"].items():
        cells = []
        for moment in MOMENTS:
            row = t["momentos"][moment]
            cells.append(row["error"] if "error" in row
                         else f"{row['total_sin_jfr']} ({row['portadores']} portadores)")
        ref = t["v422"]
        ref_text = (f"{fmt_range(ref['total'])} ({fmt_range(ref['portadores'])} portadores)"
                    if ref else "sin referencia para este N")
        out.append(f"| {service} | " + " | ".join(cells) + f" | {ref_text} |")
    out.append("")
    out.append("Hilos cuyo número cambió entre antes de la carga y el fin de la carga:")
    out.append("")
    for service, t in s["hilos"].items():
        changes = ", ".join(f"`{k}` {a}→{b}" for k, (a, b) in t["cambios_antes_y_al_final"].items())
        out.append(f"- {service}: {changes or 'ninguno'}")
    for service, data in s["servicios"].items():
        out += ["", f"## {service}", ""]
        if "error" in data:
            out.append(data["error"])
            continue
        out.append("Eventos leídos: " + ", ".join(f"{k} {v}" for k, v in
                                                  sorted(data["eventos_leidos"].items())))
        out += ["", "### Portadores creados", ""]
        if data["creaciones_agrupadas"]:
            out += ["| Fase | Mecanismo | Operación | Marco de origen | Portadores |",
                    "|---|---|---|---|---|"]
            for g in data["creaciones_agrupadas"]:
                out.append(f"| {g['fase']} | {g['mecanismo']} | `{g['operacion']}` | "
                           f"`{g['marco_de_origen']}` | {g['portadores']} |")
        else:
            out.append("Ninguno registrado.")
        out.append("")
        out.append("Retirados por fase: " + ", ".join(f"{p} {n}" for p, n in
                                                      data["portadores_retirados"].items()))
        for start in data["portadores_creados"]:
            out += ["", f"- `{start['hilo']}`, {start['fase']}, {start['inicio_utc']}, "
                        f"{start['mecanismo']}, padre `{start['hilo_padre']}`"
                        + (" (pila truncada)" if start["pila_truncada"] else ""), "",
                    "  ```"]
            out += [f"  {f}" for f in start["pila"][:FRAMES_IN_MD]]
            out.append("  ```")
        for kind, b in data["bloqueos"].items():
            out += ["", f"### {kind}", "",
                    f"{b['eventos']} eventos; por fase {b['por_fase']}; por tipo de hilo "
                    f"{b['por_tipo_de_hilo']}; pilas truncadas {b['pilas_truncadas']}.",
                    f"Duración: {fmt_stats(b['duracion'])}."]
            if b["eventos"]:
                load = b["carga"]
                out += ["", "Fase de carga:", ""]
                for k in KINDS:
                    out.append(f"- hilos {k}: {fmt_stats(load['duracion_por_tipo_de_hilo'][k])}")
                out += [f"- por categoría del marco superior: "
                        f"{fmt_counter(load['por_categoria_marco_superior'])}",
                        f"- por categoría del marco de origen: "
                        f"{fmt_counter(load['por_categoria_origen'])}",
                        f"- por clase de monitor: {fmt_counter(load['por_clase_de_monitor'])}",
                        f"- con marca en la pila ({', '.join(STACK_MARKERS)}): "
                        f"{fmt_counter(load['con_marca_en_pila'])}",
                        "- por hilo, marco superior y categoría del origen:"]
                for k, v in list(load["por_hilo_y_marco_superior"].items())[:8]:
                    extra = "".join(f", {m} {v[m]}" for m in STACK_MARKERS if m in v)
                    out.append(f"  - `{k}`: {v['eventos']} ev., {v['suma_ms']} ms{extra}")
            for g in b["grupos"][:GROUPS_IN_MD]:
                out += ["", f"- **`{g['marco_de_origen']}`** ({g['categoria']}): {g['eventos']} "
                            f"eventos; por fase {g['por_fase']}; por tipo de hilo "
                            f"{g['por_tipo_de_hilo']}; en carga: {fmt_stats(g['duracion_carga'])}",
                        f"  - operaciones: {g['operaciones'] or '—'}",
                        f"  - marcos superiores: "
                        f"{dict(list(g['marcos_superiores'].items())[:4]) or '—'}",
                        f"  - clases de monitor: {g['clases_de_monitor'] or '—'}",
                        f"  - código propio: {g['codigo_propio'] or 'ninguno'}", "",
                        "  ```"]
                out += [f"  {f}" for f in g["pila_de_ejemplo"][:FRAMES_IN_MD]]
                if g["pila_de_ejemplo_truncada"]:
                    out.append("  ... (truncada)")
                out.append("  ```")
            if len(b["grupos"]) > GROUPS_IN_MD:
                out.append(f"\n({len(b['grupos']) - GROUPS_IN_MD} grupos más en resumen.json)")
    return "\n".join(out) + "\n"


def main(argv):
    if not argv:
        print("uso: analyze_pinning.py <id> [<id> ...]", file=sys.stderr)
        return 1
    status = 0
    for run_id in argv:
        if "/" in run_id or not (OUT_DIR / run_id).is_dir():
            print(f"analyze_pinning: no existe runs/diag-fijacion/{run_id}/", file=sys.stderr)
            status = 1
            continue
        try:
            analyze(run_id)
        except AnalysisError as e:
            print(f"analyze_pinning: {e}", file=sys.stderr)
            status = 1
            continue
        print(f"analyze_pinning: runs/diag-fijacion/{run_id}/resumen.md")
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
