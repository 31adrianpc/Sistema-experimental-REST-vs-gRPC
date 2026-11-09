#!/usr/bin/env python3
"""Análisis del diagnóstico de fijación de hilos virtuales (entradas 14 y 19).

Lee solo runs/diag-fijacion/<id>/, lo que deja measurement/diagnostics/pinning_run.py, y escribe en
esa misma carpeta resumen.json y resumen.md. No modifica nada de lo leído. Las grabaciones se leen
con la herramienta jfr del equipo (jfr print --json), en flujo, evento a evento.

Para cada servicio informa:
- Los eventos de jdk.VirtualThreadPinned, jdk.JavaMonitorWait, jdk.JavaMonitorEnter y
  jdk.VirtualThreadSubmitFailed: número por fase y por tipo de hilo, duraciones, y la pila
  agrupada por marco de origen.
- Los portadores creados (jdk.ThreadStart de los hilos ForkJoinPool-<n>-worker-<m>), con la fase,
  el mecanismo —compensación o creación por demanda— y la pila de cada creación; y los que se
  retiraron (jdk.ThreadEnd).
- Los recuentos de hilos en los tres momentos de hilos.json, frente a la sesión v422 (entrada 19).
- Las solicitudes y los fallos que registró k6, para saber si la corrida es utilizable. Los tiempos
  no se analizan: no son medidas, por la sobrecarga de la grabación.

Definiciones:
- Marco de origen: el primer marco de la pila, desde la cima, cuya clase no es del JDK (java.,
  javax., jdk., sun., com.sun.). Operación: el marco del JDK inmediatamente anterior, la API que
  ese código llamó; en una compensación, el marco que llamó a jdk.internal.misc.Blocker.begin.
- Código propio: cualquier marco de pe.edu.pucp.scattergather; se señala aparte.
- Fases, por las marcas de diagnostico.json: arranque, hasta la orden de carga; calentamiento,
  hasta el fin del calentamiento; carga, hasta el fin de la carga; cierre, después.

Uso:
    python3 measurement/diagnostics/analyze_pinning.py <id> [<id> ...]

Sale con 0 si analizó todas las corridas pedidas y con 1 si alguna no existe o no se pudo leer.

Usa solo la biblioteca estándar de Python y la herramienta jfr del equipo.
"""

import csv
import gzip
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
OUT_DIR = REPO / "runs" / "diag-fijacion"
SERVICES = ("orchestrator-service", "catalog-service", "inventory-service", "pricing-service")
WORKERS = SERVICES[1:]
MOMENTS = ("antes_de_la_carga", "fin_del_calentamiento", "fin_de_la_carga")
PHASES = ("arranque", "calentamiento", "carga", "cierre")

BLOCKING_EVENTS = ("jdk.VirtualThreadPinned", "jdk.JavaMonitorWait", "jdk.JavaMonitorEnter",
                   "jdk.VirtualThreadSubmitFailed")
THREAD_EVENTS = ("jdk.ThreadStart", "jdk.ThreadEnd")
# La profundidad que registra JFR por defecto. jfr print muestra solo 5 marcos si no se le pide
# más, y con 5 la pila de un portador de compensación se corta antes de llegar al hilo virtual.
STACK_DEPTH = 64
JDK_PREFIXES = ("java.", "javax.", "jdk.", "sun.", "com.sun.")
OWN_PREFIX = "pe.edu.pucp.scattergather."
CARRIER = re.compile(r"(ForkJoinPool-[0-9]+)-worker-[0-9]+")
# El kernel trunca el nombre de los hilos a 15 caracteres; así cuenta la entrada 19 los portadores.
CARRIER_COMM = "ForkJoinPool-1-"
# Hilos propios de la grabación (JFR Recorder Thread, JFR Periodic Tasks), que las corridas de v422
# no tenían: se descuentan del total para compararlo con la referencia.
JFR_COMM = "JFR "
BLOCKER_BEGIN = "jdk.internal.misc.Blocker.begin"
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


class AnalysisError(Exception):
    """Una corrida que no se puede analizar."""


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


def jfr_events(path, types):
    """Eventos de una grabación, uno a uno, de jfr print --json, sin cargar la salida entera."""
    process = subprocess.Popen(
        ["jfr", "print", "--json", "--stack-depth", str(STACK_DEPTH), "--events",
         ",".join(types), str(path)],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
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


def thread_kind(values):
    thread = values.get("eventThread") or {}
    return "virtual" if thread.get("virtual") else "plataforma"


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


class BlockingSummary:
    """Eventos de un tipo en un servicio, agrupados por marco de origen."""

    def __init__(self):
        self.total = 0
        self.by_phase = {p: 0 for p in PHASES}
        self.by_kind = {"virtual": 0, "plataforma": 0}
        self.durations = []
        self.truncated = 0
        self.groups = {}

    def add(self, values, marks):
        frames, truncated = stack_of(values)
        source, operation, own = origin(frames)
        duration = duration_ms(values.get("duration"))
        phase = phase_of(epoch_us(values["startTime"]), marks)
        kind = thread_kind(values)
        self.total += 1
        self.by_phase[phase] += 1
        self.by_kind[kind] += 1
        self.durations.append(duration)
        self.truncated += truncated
        group = self.groups.setdefault(source, {
            "eventos": 0, "por_fase": {p: 0 for p in PHASES},
            "por_tipo_de_hilo": {"virtual": 0, "plataforma": 0}, "duraciones": [],
            "operaciones": {}, "clases_de_monitor": {}, "codigo_propio": {}, "pila": frames})
        group["eventos"] += 1
        group["por_fase"][phase] += 1
        group["por_tipo_de_hilo"][kind] += 1
        group["duraciones"].append(duration)
        if operation is not None:
            group["operaciones"][operation] = group["operaciones"].get(operation, 0) + 1
        monitor = (values.get("monitorClass") or {}).get("name")
        if monitor:
            monitor = monitor.replace("/", ".")
            group["clases_de_monitor"][monitor] = group["clases_de_monitor"].get(monitor, 0) + 1
        if own is not None:
            group["codigo_propio"][own] = group["codigo_propio"].get(own, 0) + 1

    def result(self):
        groups = []
        for source, g in sorted(self.groups.items(), key=lambda item: -item[1]["eventos"]):
            groups.append({"marco_de_origen": source, "eventos": g["eventos"],
                           "por_fase": g["por_fase"], "por_tipo_de_hilo": g["por_tipo_de_hilo"],
                           "duracion": duration_stats(g["duraciones"]),
                           "operaciones": g["operaciones"],
                           "clases_de_monitor": g["clases_de_monitor"],
                           "codigo_propio": g["codigo_propio"], "pila_de_ejemplo": g["pila"]})
        return {"eventos": self.total, "por_fase": self.by_phase,
                "por_tipo_de_hilo": self.by_kind, "duracion": duration_stats(self.durations),
                "pilas_truncadas": self.truncated, "grupos": groups}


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


def analyze_recording(path, marks):
    blocking = {t: BlockingSummary() for t in BLOCKING_EVENTS}
    starts, ends = [], []
    counts = {}
    for event in jfr_events(path, BLOCKING_EVENTS + THREAD_EVENTS):
        kind, values = event["type"], event["values"]
        counts[kind] = counts.get(kind, 0) + 1
        if kind in blocking:
            blocking[kind].add(values, marks)
            continue
        name = (values.get("thread") or {}).get("javaName") or ""
        if not CARRIER.fullmatch(name):
            continue
        if kind == "jdk.ThreadStart":
            starts.append(carrier_start(values, marks))
        else:
            ends.append({"hilo": name, "inicio_utc": values["startTime"],
                         "fase": phase_of(epoch_us(values["startTime"]), marks)})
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
        for row in csv.DictReader(f):
            if row["metric_name"] == "http_reqs":
                requests += 1
            elif row["metric_name"] == "http_req_failed" and float(row["metric_value"]) != 0:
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
        services[service] = (analyze_recording(path, marks) if path.is_file()
                             else {"error": "falta la grabación"})
    k6 = run_dir / f"k6_{run_id}.csv.gz"
    summary = {
        "nota": diag.get("nota"),
        "id": run_id, "version": diag["version"], "concurrencia": diag["concurrencia"],
        "revision": diag["revision"], "resultado_de_la_corrida": diag["resultado"],
        "incidencias": diag["incidencias"], "marcas_utc": diag["marcas_utc"],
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


def markdown(s):
    out = [f"# Diagnóstico de fijación: {s['id']}", "",
           f"> {s['nota']}", "",
           f"- Versión: {s['version']}; N = {s['concurrencia']}; revisión {s['revision']}",
           f"- Resultado de la corrida: {s['resultado_de_la_corrida']}"
           + (f"; incidencias: {'; '.join(s['incidencias'])}" if s["incidencias"] else ""),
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
            for g in b["grupos"][:GROUPS_IN_MD]:
                out += ["", f"- **`{g['marco_de_origen']}`**: {g['eventos']} eventos; por fase "
                            f"{g['por_fase']}; por tipo de hilo {g['por_tipo_de_hilo']}; "
                            f"{fmt_stats(g['duracion'])}",
                        f"  - operaciones: {g['operaciones'] or '—'}",
                        f"  - clases de monitor: {g['clases_de_monitor'] or '—'}",
                        f"  - código propio: {g['codigo_propio'] or 'ninguno'}", "",
                        "  ```"]
                out += [f"  {f}" for f in g["pila_de_ejemplo"][:FRAMES_IN_MD]]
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
