#!/usr/bin/env python3
"""Diagnóstico de fijación de hilos virtuales (entradas 14 y 19 de docs/decisiones-pendientes.md).

No es una corrida de medición: no pasa por measurement/session.py ni entra en ninguna serie, y no
aplica la configuración del equipo de las sesiones. Su objetivo es explicar por qué los portadores
de hilos virtuales de los workers REST crecen con la concurrencia (entrada 19, sesión v422). Los
tiempos de estas corridas no son medidas: la grabación JFR, con umbral 0 ms en eventos frecuentes,
añade sobrecarga a los procesos.

Ejecuta las dos versiones, primero rest y después grpc. Para cada una:
 1. Despliega los cuatro servicios con deploy/diagnostics/compose.pinning.yml encima del
    despliegue de la versión: una grabación JFR por servicio, con los ajustes de
    deploy/diagnostics/pinning.jfc.
 2. Espera a que estén listos: «Started … in» en su registro y el puerto en escucha.
 3. Cuenta los hilos de cada servicio (/proc/<pid>/task/*/comm, el método del paso 10 del
    registro; entrada 19): antes de la carga.
 4. Lanza k6 con measurement/k6/run.sh y script.js tal cual, con DURATION_S = calentamiento +
    carga, y le da la orden de carga.
 5. Cuenta los hilos al terminar el calentamiento y nada más terminar la carga, antes de que el
    planificador retire los portadores ociosos, a los 30 s.
 6. Detiene los servicios con un plazo explícito, para que cada JVM vuelque su grabación al
    salir; copia las grabaciones con docker cp desde los contenedores detenidos y guarda su
    salida; baja el despliegue con los perfiles medicion y visualizacion.

Antes de desplegar nada se niega a correr si el árbol no está limpio, si las imágenes de alguna
de las dos versiones no pasan la comprobación de procedencia del registro (etiqueta de HEAD,
atestación, misma base y misma suma de domain; entrada 36), si quedan contenedores o redes de los
dos proyectos o hay otro contenedor en marcha, o si el override cambia algo distinto de lo
previsto: JDK_JAVA_OPTIONS tiene que ser exactamente el valor base más la grabación. No construye
imágenes: eso lo hace measurement/build_images.py.

Se detiene, y lo registra, si falta la grabación de algún servicio, si algún contenedor terminó
con un código de salida distinto del esperado, si k6 falla o si no se puede bajar el despliegue.
Si la primera versión falla, la segunda no se ejecuta. El despliegue se baja siempre, también
ante un fallo o una señal (Ctrl-C, SIGTERM, SIGHUP).

Salida, en runs/diag-fijacion/<id>/, con <id> = <fecha UTC>-<versión>-c<N>:
  <servicio>.jfr              la grabación de cada servicio
  <servicio>.log              su salida estándar y de error, con marcas de tiempo
  k6_<id>.csv.gz              la salida en bruto de k6
  hilos.json                  los recuentos de hilos por nombre en los tres momentos
  diagnostico.json            parámetros, revisión, imágenes, JDK_JAVA_OPTIONS efectivos,
                              marcas de tiempo, códigos de salida, volumen de eventos por tipo y
                              servicio, incidencias y resultado
  registro.log                la salida de cada orden

Uso:
    python3 measurement/diagnostics/pinning_run.py --concurrency <N> \
        --payload <pequeno|mediano|grande> --warmup-s <s> --load-s <s>

--payload es el nivel de payload, que pasa a los workers en SCATTERGATHER_PAYLOAD durante todo el
diagnóstico, como en el registro de ejecución (tarea 5.3.1). El diagnóstico del 9 nov 2026 se
corrió con --payload base, la etiqueta anterior a la tarea 5.2.2, cuyas respuestas son las del
nivel pequeno.

Sale con 0 si las dos versiones se completaron; con 1 si se negó a correr o alguna falló; y con
130 si se interrumpió. El análisis lo hace measurement/diagnostics/analyze_pinning.py.

Usa solo la biblioteca estándar de Python y la herramienta jfr del equipo.
"""

import argparse
import copy
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

MEASUREMENT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(MEASUREMENT))

import harness  # noqa: E402
import host_config  # noqa: E402
import provenance  # noqa: E402
import run_record  # noqa: E402
from run_record import SERVICES, VERSIONS  # noqa: E402

REPO = MEASUREMENT.parent
OUT_DIR = REPO / "runs" / "diag-fijacion"
OVERRIDE = REPO / "deploy" / "diagnostics" / "compose.pinning.yml"
JFC = REPO / "deploy" / "diagnostics" / "pinning.jfc"
K6 = harness.K6

# Lo que el override añade a JDK_JAVA_OPTIONS, detrás del valor de deploy/compose.common.yml.
DIAG_JAVA_OPTIONS = ("-XX:StartFlightRecording=name=diag-fijacion,settings=/diag/pinning.jfc,"
                     "filename=/tmp/recording.jfr,dumponexit=true,maxsize=0")
JFR_IN_CONTAINER = "/tmp/recording.jfr"
JFC_MOUNT = {"type": "bind", "source": str(JFC), "target": "/diag/pinning.jfc",
             "read_only": True, "bind": {"create_host_path": False}}

PAYLOADS = run_record.PAYLOAD_LEVELS
# Plazo de docker compose stop: lo que tiene cada JVM, tras SIGTERM, para cerrar Spring y volcar la
# grabación antes de que Docker la mate. El volcado de una grabación de pocos minutos tarda
# segundos; el plazo deja margen.
STOP_GRACE_S = 60
# Código de salida de una JVM que termina por SIGTERM tras ejecutar sus hooks de cierre: 128 + 15.
SERVICE_EXIT_CODE = 143
# La grabación alarga el arranque; el registro usa 60 s.
READY_TIMEOUT_S = 120
MOMENTS = ("antes_de_la_carga", "fin_del_calentamiento", "fin_de_la_carga")
SUMMARY_LINE = re.compile(r"^\s*(jdk\.\S+)\s+([0-9]+)\s+([0-9]+)\s*$")
NOTE = ("Corrida de diagnóstico, no de medición (entradas 14 y 19 de "
        "docs/decisiones-pendientes.md). Los tiempos de esta corrida no son medidas: la grabación "
        "JFR, con umbral 0 ms en eventos frecuentes, añade sobrecarga a los procesos. No se aplica "
        "la configuración del equipo de las sesiones de medición.")


class DiagnosticError(Exception):
    """Fallo que impide empezar o continuar el diagnóstico."""


def compose(version, *args):
    return ["docker", "compose", "-f", str(REPO / harness.COMPOSE_FILES[version]),
            "-f", str(OVERRIDE), *args]


def profile_args():
    return [a for p in harness.PROFILES for a in ("--profile", p)]


def effective_config(version, with_override):
    files = ["-f", str(REPO / harness.COMPOSE_FILES[version])]
    if with_override:
        files += ["-f", str(OVERRIDE)]
    result = harness.command(["docker", "compose", *files, *profile_args(), "config",
                              "--format", "json"])
    if result.returncode != 0:
        raise DiagnosticError(f"docker compose config falló: {harness.last_line(result.stderr)}")
    return json.loads(result.stdout)


def check_override(base, over):
    """Comprueba que el override cambia solo lo previsto y devuelve los JDK_JAVA_OPTIONS efectivos.

    Deshace sobre una copia de la configuración con override los tres cambios previstos y exige
    que el resultado sea idéntico a la configuración base: así ningún límite, cpuset, flag ni
    variable puede cambiar sin que el diagnóstico se niegue a correr.
    """
    undone = copy.deepcopy(over)
    for key in [k for k in undone if k.startswith("x-")]:
        del undone[key]
    options = {}
    for service in SERVICES:
        svc = undone["services"][service]
        expected = (base["services"][service]["environment"]["JDK_JAVA_OPTIONS"] + " "
                    + DIAG_JAVA_OPTIONS)
        got = svc.get("environment", {}).get("JDK_JAVA_OPTIONS")
        if got != expected:
            raise DiagnosticError(f"{service}: JDK_JAVA_OPTIONS efectivo {got!r}, se esperaba "
                                  f"{expected!r}")
        options[service] = got
        svc["environment"]["JDK_JAVA_OPTIONS"] = (
            base["services"][service]["environment"]["JDK_JAVA_OPTIONS"])
        volumes = list(svc.get("volumes", []))
        if JFC_MOUNT not in volumes:
            raise DiagnosticError(f"{service}: falta el montaje de {JFC}")
        volumes.remove(JFC_MOUNT)
        if volumes:
            svc["volumes"] = volumes
        else:
            svc.pop("volumes", None)
    for volume in undone["services"][K6].get("volumes", []):
        if volume.get("target") == "/runs":
            if volume.get("source") != str(OUT_DIR):
                raise DiagnosticError(f"k6: /runs se monta desde {volume.get('source')}, no "
                                      f"desde {OUT_DIR}")
            volume["source"] = str(harness.RUNS_DIR)
    if undone != base:
        differing = sorted(s for s in set(base["services"]) | set(undone["services"])
                           if base["services"].get(s) != undone["services"].get(s))
        others = sorted(k for k in set(base) | set(undone)
                        if k != "services" and base.get(k) != undone.get(k))
        raise DiagnosticError("el override cambia más de lo previsto: servicios "
                              f"{differing or '—'}, claves {others or '—'}")
    return options


def check_no_project_leftovers():
    for project in provenance.PROJECTS.values():
        label = f"label=com.docker.compose.project={project}"
        left = (harness.command(["docker", "ps", "-a", "-q", "--filter", label]).stdout.split()
                + harness.command(["docker", "network", "ls", "-q", "--filter",
                                   label]).stdout.split())
        if left:
            raise DiagnosticError(f"quedan contenedores o redes del proyecto {project}: bájalo "
                                  f"con --profile medicion --profile visualizacion down")


def preflight():
    """Todo lo que se comprueba antes de desplegar nada, para las dos versiones."""
    if os.getuid() != harness.OWNER_UID:
        raise DiagnosticError(f"corre como el usuario {harness.OWNER_UID}, dueño de runs/")
    if shutil.which("jfr") is None:
        raise DiagnosticError("no está la herramienta jfr en el equipo")
    changes = provenance.git_changes(REPO)
    if changes:
        raise DiagnosticError(f"el árbol de trabajo no está limpio ({len(changes)} cambios): "
                              + "; ".join(changes[:5]))
    head = provenance.git_head(REPO)
    docker = harness.command(["docker", "version", "--format", "{{.Server.Version}}"])
    if docker.returncode != 0:
        raise DiagnosticError(f"Docker no responde: {docker.stderr.strip()}")
    check_no_project_leftovers()
    harness.check_no_foreign_containers()
    cache = provenance.ProvenanceCache()
    versions = {}
    for version in VERSIONS:
        images = provenance.check_version(version, head, cache)
        options = check_override(effective_config(version, False),
                                 effective_config(version, True))
        versions[version] = {"images": images, "options": options}
    return {"head": head, "docker": docker.stdout.strip(), "versions": versions}


def container_id(version, service, log):
    result = harness.command(compose(version, "ps", "-q", "--all", service), log, "compose")
    ids = result.stdout.split()
    if result.returncode != 0 or len(ids) != 1:
        raise DiagnosticError(f"no se encuentra un único contenedor de {service}")
    return ids[0]


def read_threads(containers):
    counts = {}
    for service, cid in containers.items():
        info = harness.inspect(cid)
        pid = None if info is None else info["State"].get("Pid")
        if not pid:
            counts[service] = {"pid": pid, "error": "el contenedor no tiene proceso en marcha"}
            continue
        try:
            counts[service] = harness.thread_names(pid)
        except OSError as e:
            counts[service] = {"pid": pid, "error": f"{type(e).__name__}: {e}"}
    return counts


def jfr_summary(path):
    """Eventos por tipo de una grabación, de jfr summary: {tipo: {"eventos", "bytes"}}."""
    result = subprocess.run(["jfr", "summary", str(path)], capture_output=True, text=True)
    if result.returncode != 0:
        raise DiagnosticError(f"jfr summary {path.name} falló: "
                              f"{harness.last_line(result.stderr or result.stdout)}")
    events = {}
    for line in result.stdout.splitlines():
        match = SUMMARY_LINE.match(line)
        if match and int(match.group(2)) > 0:
            events[match.group(1)] = {"eventos": int(match.group(2)),
                                      "bytes": int(match.group(3))}
    return events


class VersionRun:
    """El diagnóstico de una versión, desde que se crea su carpeta hasta que se baja."""

    def __init__(self, version, stamp, args, pre):
        self.version = version
        self.args = args
        self.pre = pre
        self.run_id = f"{stamp}-{version}-c{args.concurrency}"
        self.run_dir = OUT_DIR / self.run_id
        self.run_dir.mkdir(parents=True)
        self.log = harness.RunLog(self.run_dir / "registro.log", self.run_id)
        self.k6_name = f"{provenance.PROJECTS[version]}-{K6}-{self.run_id}"
        self.k6 = None
        self.containers = {}
        self.marks = {}
        self.threads = {}
        self.exit_codes = {}
        self.jfr = {}
        self.incidents = []
        self.result = None

    def mark(self, name):
        t = harness.now_us()
        self.marks[name] = harness.utc(t)
        return t

    def fail(self, text):
        self.incidents.append(text)
        self.log.event(f"incidencia: {text}")

    def execute(self):
        self.log.event(f"despliegue de {self.version} con la grabación JFR")
        result = harness.command(compose(self.version, "up", "-d", "--no-build", "--pull",
                                         "never", *SERVICES), self.log, "compose")
        if result.returncode != 0:
            raise DiagnosticError(f"docker compose up falló: {harness.last_line(result.stderr)}")
        self.mark("despliegue")
        for service in SERVICES:
            cid = container_id(self.version, service, self.log)
            info = harness.inspect(cid)
            expected = self.pre["versions"][self.version]["images"][service].image_id
            if info is None or info["Image"] != expected:
                raise DiagnosticError(f"{service} no ejecuta la imagen comprobada, {expected}")
            self.containers[service] = info["Id"]
        self.wait_ready()
        self.mark("servicios_listos")
        self.threads[MOMENTS[0]] = read_threads(self.containers)

        duration = self.args.warmup_s + self.args.load_s
        self.k6 = harness.Streamed(
            compose(self.version, "run", "--rm", "-T", "--pull", "never", "--name", self.k6_name,
                    "-e", f"RUN_ID={self.run_id}", "-e", f"VUS={self.args.concurrency}",
                    "-e", f"DURATION_S={duration}", K6),
            self.log, K6, stdin=True)
        if self.k6.wait_for(harness.K6_READY, harness.K6_READY_TIMEOUT_S) is None:
            raise DiagnosticError("k6 no quedó preparado")
        self.mark("k6_preparado")
        self.k6.send_line(harness.K6_GO)
        self.mark("orden_de_carga")
        self.log.event(f"carga: N = {self.args.concurrency}, {self.args.warmup_s} s de "
                       f"calentamiento y {self.args.load_s} s de carga")

        if self.k6.wait_for(harness.K6_END, self.args.warmup_s) is not None or self.k6.ended:
            raise DiagnosticError("k6 terminó durante el calentamiento")
        self.mark("fin_del_calentamiento")
        self.threads[MOMENTS[1]] = read_threads(self.containers)

        match = self.k6.wait_for(harness.K6_END, self.args.load_s + harness.K6_END_MARGIN_S)
        if match is None:
            raise DiagnosticError("k6 no avisó de su fin en el plazo")
        self.mark("fin_de_la_carga")
        self.threads[MOMENTS[2]] = read_threads(self.containers)
        self.exit_codes[K6] = int(match.group(1))
        if self.exit_codes[K6] != 0:
            self.fail(f"k6 terminó con código {self.exit_codes[K6]}")
        for service, cid in self.containers.items():
            info = harness.inspect(cid)
            if info is None or not info["State"]["Running"]:
                self.fail(f"{service} no seguía en marcha al terminar la carga")

    def wait_ready(self):
        pending = set(SERVICES)
        deadline = time.monotonic() + READY_TIMEOUT_S
        while pending:
            for service in sorted(pending):
                info = harness.inspect(self.containers[service])
                if not info["State"]["Running"]:
                    raise DiagnosticError(f"{service} terminó al arrancar, con código "
                                          f"{info['State']['ExitCode']}")
                logs = harness.command(["docker", "logs", self.containers[service]])
                if (harness.STARTED_LINE.search(logs.stdout + logs.stderr)
                        and harness.PORTS[service] in harness.listening_ports(
                            info["State"]["Pid"])):
                    pending.discard(service)
            if pending and time.monotonic() > deadline:
                raise DiagnosticError(f"no quedaron listos en {READY_TIMEOUT_S} s: "
                                      + ", ".join(sorted(pending)))
            if pending:
                time.sleep(0.25)

    def stop_k6(self):
        """Como el registro: cierra la entrada estándar; si k6 sigue en marcha, docker stop, que
        run.sh reenvía a k6, y si aun así no termina, docker kill."""
        if self.k6 is None:
            return
        self.k6.close_stdin()
        code = self.k6.wait(2)
        if code is None:
            harness.command(["docker", "stop", "--time", str(harness.K6_END_MARGIN_S),
                             self.k6_name], self.log, K6)
            code = self.k6.wait(harness.STOP_TIMEOUT_S)
        if code is None:
            harness.command(["docker", "kill", self.k6_name], self.log, K6)
            code = self.k6.wait(harness.STOP_TIMEOUT_S)
        self.exit_codes["contenedor_k6"] = code

    def collect(self):
        """Detiene los servicios con plazo, comprueba sus códigos de salida y copia grabaciones y
        salidas desde los contenedores detenidos."""
        if not self.containers:
            return
        result = harness.command(compose(self.version, "stop", "--timeout", str(STOP_GRACE_S),
                                         *self.containers), self.log, "compose")
        self.mark("parada")
        if result.returncode != 0:
            self.fail(f"docker compose stop falló: {harness.last_line(result.stderr)}")
        for service, cid in self.containers.items():
            info = harness.inspect(cid)
            state = None if info is None else info["State"]
            code = None if state is None or state["Running"] else state["ExitCode"]
            self.exit_codes[service] = code
            if code != SERVICE_EXIT_CODE:
                oom = " (OOMKilled)" if state and state.get("OOMKilled") else ""
                self.fail(f"{service} terminó con código {code}{oom}, se esperaba "
                          f"{SERVICE_EXIT_CODE}")
            with open(self.run_dir / f"{service}.log", "w") as out:
                subprocess.run(["docker", "logs", "--timestamps", cid], stdout=out,
                               stderr=subprocess.STDOUT)
            target = self.run_dir / f"{service}.jfr"
            harness.command(["docker", "cp", f"{cid}:{JFR_IN_CONTAINER}", str(target)],
                            self.log, "docker cp")
            if not target.is_file() or target.stat().st_size == 0:
                self.fail(f"falta la grabación de {service}")
                continue
            try:
                self.jfr[service] = {"archivo": target.name, "bytes": target.stat().st_size,
                                     "eventos_por_tipo": jfr_summary(target)}
            except DiagnosticError as e:
                self.fail(str(e))

    def cleanup(self):
        try:
            self.stop_k6()
        except Exception as e:
            self.fail(f"error al parar k6: {type(e).__name__}: {e}")
        try:
            self.collect()
        except Exception as e:
            self.fail(f"error al recoger las grabaciones: {type(e).__name__}: {e}")
        down = harness.command(compose(self.version, *profile_args(), "down"), self.log,
                               "compose")
        self.exit_codes["down"] = down.returncode
        if down.returncode != 0:
            self.fail(f"no se pudo bajar el despliegue: {harness.last_line(down.stderr)}")
        self.mark("bajada")

    def write(self):
        pre = self.pre["versions"][self.version]
        record = {
            "nota": NOTE,
            "id": self.run_id,
            "resultado": self.result,
            "incidencias": self.incidents,
            "revision": self.pre["head"],
            "version": self.version,
            "concurrencia": self.args.concurrency,
            "payload": self.args.payload,
            "calentamiento_s": self.args.warmup_s,
            "carga_s": self.args.load_s,
            "duracion_k6_s": self.args.warmup_s + self.args.load_s,
            "archivos_compose": [harness.COMPOSE_FILES[self.version],
                                 str(OVERRIDE.relative_to(REPO))],
            "ajustes_jfr": str(JFC.relative_to(REPO)),
            "imagenes": {s: {"id": pre["images"][s].image_id,
                             "etiqueta_revision": pre["images"][s].revision_label,
                             "suma_domain": pre["images"][s].domain_sum} for s in SERVICES},
            "jdk_java_options": pre["options"],
            "contenedores": self.containers,
            "marcas_utc": self.marks,
            "codigos_salida": self.exit_codes,
            "codigo_salida_esperado_servicios": SERVICE_EXIT_CODE,
            "plazo_parada_s": STOP_GRACE_S,
            "jfr": self.jfr,
            "equipo": host_config.read_state(),
            "docker": self.pre["docker"],
        }
        with open(self.run_dir / "diagnostico.json", "w") as f:
            json.dump(record, f, ensure_ascii=False, indent=2)
            f.write("\n")
        with open(self.run_dir / "hilos.json", "w") as f:
            json.dump({"momentos": list(MOMENTS), "hilos": self.threads}, f,
                      ensure_ascii=False, indent=2)
            f.write("\n")


def run_version(version, stamp, args, pre, guard):
    """Ejecuta el diagnóstico de una versión. Devuelve True si se completó sin incidencias."""
    with guard.shield():
        run = VersionRun(version, stamp, args, pre)
    interrupted = guard.deferred
    guard.deferred = None
    try:
        if interrupted is not None:
            raise harness.Interrupted(interrupted)
        run.execute()
    except harness.Interrupted as e:
        interrupted = str(e)
        run.fail(f"interrumpida por {interrupted}")
    except Exception as e:
        detail = str(e) if isinstance(e, DiagnosticError) else f"{type(e).__name__}: {e}"
        run.fail(detail)
    with guard.shield():
        run.cleanup()
        if interrupted is not None:
            run.result = f"interrumpida: {interrupted}"
        elif run.incidents:
            run.result = "fallida"
        else:
            run.result = "completa"
        run.write()
        run.log.event(f"resultado: {run.result}; salida en {run.run_dir.relative_to(REPO)}")
        run.log.close()
    deferred = guard.deferred
    guard.deferred = None
    if interrupted is not None or deferred is not None:
        raise harness.Interrupted(interrupted or deferred)
    return run.result == "completa"


def positive(text):
    value = int(text)
    if value <= 0:
        raise argparse.ArgumentTypeError(f"debe ser un entero positivo: {text}")
    return value


def parse_args(argv):
    parser = argparse.ArgumentParser(
        prog="pinning_run.py",
        description="Diagnóstico de fijación de hilos virtuales, en las dos versiones.")
    parser.add_argument("--concurrency", required=True, type=positive)
    parser.add_argument("--payload", required=True, choices=PAYLOADS)
    parser.add_argument("--warmup-s", required=True, type=positive)
    parser.add_argument("--load-s", required=True, type=positive)
    return parser.parse_args(argv)


def main(argv):
    args = parse_args(argv)
    guard = harness.SignalGuard()
    guard.install()
    try:
        with harness.runs_lock(), harness.payload_environment(args.payload):
            pre = preflight()
            OUT_DIR.mkdir(exist_ok=True)
            stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
            for version in VERSIONS:
                if not run_version(version, stamp, args, pre, guard):
                    print(f"pinning_run: {version} terminó con incidencias; se detiene",
                          file=sys.stderr)
                    return 1
    except (DiagnosticError, harness.HarnessError, provenance.ProvenanceError) as e:
        print(f"pinning_run: no se ejecuta el diagnóstico: {e}", file=sys.stderr)
        return 1
    except harness.Interrupted as e:
        print(f"pinning_run: interrumpido por {e}", file=sys.stderr)
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
