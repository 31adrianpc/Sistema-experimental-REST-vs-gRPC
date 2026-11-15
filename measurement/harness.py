#!/usr/bin/env python3
"""Registro de ejecución: una corrida completa (tareas 4.1.12 y 4.2.1).

Ejecuta UNA corrida a partir de parámetros explícitos, ninguno con valor por defecto: versión,
concurrencia, payload, réplica, posición, las duraciones del calentamiento, la medición y el
cierre y el modo de captura, además de la serie, que forma parte del id. Cada corrida levanta los
servicios desde cero y los baja al terminar (anexo H, H.5.2). Deja todos sus archivos en
runs/<id_corrida>/ y una fila en el registro de su serie, runs/<serie>/corridas.csv, con los campos
de H.5.3. Lo llama measurement/session.py, una vez por corrida y en el mismo proceso; también puede
ejecutarse solo, con el equipo ya configurado.

Secuencia (decisiones de la tarea 4.1.12 en docs/decisiones-pendientes.md):

 0. Comprobación previa, sin desplegar nada. Si falla, no hay intento ni fila, y la sesión se
    detiene: árbol limpio; imágenes con la etiqueta de HEAD y con atestación; la misma suma de
    domain y la misma base en las cuatro; ningún contenedor ni red de los dos proyectos; ningún
    otro contenedor en marcha en el equipo; no existe el registro antiguo, runs/corridas.csv, ni
    una carpeta runs/<serie>/ que no sea el registro de la serie; el id no existe; el estado real
    del equipo es el pedido.
    Superada, se crea runs/<id>/: desde ahí el intento queda siempre registrado.
 1. Despliegue: docker compose up de los cuatro servicios.
 2. Servicios listos, sin enviarles ninguna solicitud: la línea «Started … in» de Spring Boot en
    su registro y su puerto en escucha en /proc/<pid>/net. Se leen sus límites del cgroup.
    catalog e inventory tienen que haber declarado en su registro, exactamente una vez, el nivel
    de payload de la corrida; si no, la corrida se aborta (tarea 5.3.1).
 3. Prometheus, hasta su primera lectura con up = 1.
 4. k6, retenido por su entrada estándar antes de enviar nada (measurement/k6/run.sh).
 5. El lector de cgroups, con los cuatro servicios, Prometheus, k6 y él mismo, hasta su primera
    pasada.
 6. t_inicio_us.
 7. Una lectura de Prometheus posterior a t_inicio_us, y la orden de carga a k6. Sin esa
    lectura no se envía carga.
 8. La carga: calentamiento, medición y cierre, hasta que k6 avisa de que terminó.
 9. Una lectura de Prometheus posterior al fin de k6 más 2 ms.
10. Estado final del equipo y de los contenedores; t_fin_us.
11. Parada del lector y, después, de k6, cuyo cgroup existe así en todas las pasadas del lector.
12. Exportación de Prometheus en (t_inicio_us, t_fin_us], registros de los servicios y bajada del
    despliegue con los perfiles medicion y visualizacion.
13. Conversión de k6, validadores, criterios de validez, metadatos y fila del registro de la
    serie.

Nivel de payload (tarea 5.3.1). Durante toda la corrida, cada orden de Compose y cada proceso que
lanza el arnés reciben la variable SCATTERGATHER_PAYLOAD con la etiqueta del parámetro payload,
que deploy/compose.common.yml pasa a los tres workers. Va en todas las órdenes y no solo en el up
de los servicios: Compose compara la configuración de un servicio en cada orden, y sin la variable
la vería cambiada. catalog e inventory escriben al arrancar «Nivel de payload: etiqueta=<nivel>
delta=<Δ>» (PayloadSizePolicy, en domain); el paso 2 exige esa línea con la etiqueta de la
corrida, y la etiqueta y el Δ declarados van a los metadatos. Que la línea falte o no coincida es
un fallo anterior a la carga: la corrida se aborta y la sesión se detiene.

Los pasos 11 a 13 se ejecutan siempre, también ante un error o una interrupción, y una señal que
llegue durante ellos se atiende al terminar la corrida.

En el paso 10 se leen además, desde el equipo, los hilos del proceso principal de cada uno de los
cuatro servicios (/proc/<pid>/task/*/comm, método de la entrada 19): el total y el recuento por
nombre van a los metadatos. Si una lectura falla, se anota y la corrida no se invalida.

Modo sin captura (--capture no, tarea 4.2.1). Para medir la sobrecarga de la captura (anexo H,
H.5.1), comparando el throughput de k6 entre corridas con captura y sin ella. No se levantan ni
Prometheus ni el lector: se omiten los pasos 3, 5 y 9, el paso 7 da la orden de carga sin lectura
previa, t_inicio_us se toma con k6 ya retenido y la ventana se cierra cuando k6 avisa de su fin.
k6 registra igual, Micrometer sigue en el orquestador, y el resto de la secuencia no cambia,
incluida la bajada con los dos perfiles. La validez se decide solo con los criterios que no
dependen de Prometheus ni del lector: tasa_error, muerte_contenedor (los cuatro servicios y k6),
equipo, limite_espera de k6 y, de captura, las filas de solicitudes frente a http_reqs, el
validador de solicitudes y los códigos de salida de k6 y del conversor. Los metadatos registran el
modo y los criterios no evaluados.

Resultado de cada intento:
- completada: los criterios de validez de H.2.5 deciden si es válida. Una corrida inválida no
  detiene la sesión, salvo que el estado del equipo haya cambiado durante ella.
- interrumpida: una señal (Ctrl-C, SIGTERM, SIGHUP) antes de t_fin_us. Se registra como no
  válida, con la causa «interrumpida: …», y la sesión se detiene.
- abortada: un fallo del entorno o del propio arnés una vez creada la carpeta. Son abortos
  todos los fallos anteriores a la carga, incluida la falta de la lectura de Prometheus previa a
  ella: sin carga enviada, el fallo es del entorno y no de la corrida. Se registra como no
  válida, con la causa «abortada: …», y la sesión se detiene. Superar un límite de espera
  después de dar la orden de carga invalida la corrida, y la sesión sigue.

Uso:
    harness.py --series <serie> --version <rest|grpc> --concurrency <N> --payload <etiqueta>
               --replica <r> --position <p> --warmup-s <s> --measurement-s <s> --cooldown-s <s>
               --capture <si|no>

Sale con 0 si la corrida se completó, sea válida o no; con 1 si se negó a correr o la corrida
se abortó o pide detener la sesión; y con 130 si se interrumpió.

Usa solo la biblioteca estándar de Python.
"""

import argparse
import contextlib
import fcntl
import hashlib
import json
import os
import queue
import re
import signal
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import host_config
import provenance
import run_checks
import run_record
from run_record import NOT_OBTAINED, SERVICES, RunParams

REPO = Path(__file__).resolve().parent.parent
MEASUREMENT = REPO / "measurement"
RUNS_DIR = REPO / "runs"
LOCK_FILE = RUNS_DIR / ".lock"
COMPOSE_FILES = {"rest": "deploy/docker-compose.rest.yml",
                 "grpc": "deploy/docker-compose.grpc.yml"}
PROFILES = ("medicion", "visualizacion")

# Los observadores escriben en runs/ como el usuario 1000 (deploy/compose.common.yml), que es el
# dueño del repositorio; el arnés corre como ese usuario, nunca como root.
OWNER_UID = 1000

PORTS = {"orchestrator-service": 8080, "catalog-service": 8081, "inventory-service": 8082,
         "pricing-service": 8083}
PROMETHEUS_PORT = 9090
PROMETHEUS = "prometheus"
K6 = "k6"
READER = provenance.READER_SERVICE
EXPORTER = "prometheus-export"
OBSERVED = SERVICES + (PROMETHEUS, K6, READER)

# Límites de espera, en segundos. El de las lecturas de Prometheus de los pasos 7 y 9 son cinco
# intervalos de lectura: la siguiente lectura llega en 1 s, visible en la API unos 0,1 s después,
# y una lectura fallida no alarga la espera, porque Prometheus guarda up = 0 en su marca.
READY_TIMEOUT_S = 60
PROMETHEUS_FIRST_TIMEOUT_S = 60
K6_READY_TIMEOUT_S = 30
READER_FIRST_PASS_TIMEOUT_S = 30
READING_TIMEOUT_S = 5
# gracefulStop del escenario de k6 (measurement/k6/script.js), más un margen.
K6_END_MARGIN_S = 35 + 60
STOP_TIMEOUT_S = 30
POLL_S = 0.1
# Margen sobre el fin de k6 para la lectura posterior: el ajuste de marcas de Prometheus.
READING_MARGIN_US = run_checks.BALANCE_MARGIN_US

K6_READY = "k6/run.sh: preparado"
K6_GO = "carga"
K6_END = re.compile(r"k6/run\.sh: fin rc=([0-9]+)")
STARTED_LINE = re.compile(r"\bStarted \S+ in [0-9.]+ seconds\b")
# Línea de arranque con el nivel de payload (PayloadSizePolicy.startupLine, en domain), y los
# servicios que la escriben: pricing recibe la variable pero no la lee.
PAYLOAD_VARIABLE = "SCATTERGATHER_PAYLOAD"
PAYLOAD_LINE = re.compile(r"Nivel de payload: etiqueta=(\S*) delta=(\S*)$", re.MULTILINE)
PAYLOAD_SERVICES = ("catalog-service", "inventory-service")
TCP_LISTEN = "0A"
VALIDATOR_RESULT = re.compile(r"^Resultado: (.*)$", re.MULTILINE)

# Límites del cgroup que se leen de cada contenedor: de los cuatro servicios en el paso 2, y de
# cada observador al anotarlo, para calcular su utilización como fracción de su conjunto de CPU.
LIMIT_FILES = ("cpuset.cpus.effective", "memory.max", "memory.swap.max", "cpu.max")

# Criterios que una corrida sin captura no evalúa, porque dependen de Prometheus o del lector.
NOT_EVALUATED_WITHOUT_CAPTURE = (
    "vencimientos", "up", "balance_de_flujo", "series_contenedores", "series_orquestador",
    "validador_contenedores", "validador_orquestador", "codigo_lector", "codigo_exportador",
    "limite_espera de la lectura posterior a la carga", "carga_en_ventana")

STEPS = {0: "comprobación previa", 1: "despliegue", 2: "servicios listos", 3: "Prometheus",
         4: "k6 preparado", 5: "lector", 6: "inicio de la ventana",
         7: "lectura previa a la carga", 8: "carga", 9: "lectura posterior a la carga",
         10: "estado final", 11: "parada de los observadores", 12: "exportación y bajada",
         13: "conversión y validación"}


class Interrupted(BaseException):
    """Una señal de parada: Ctrl-C, SIGTERM o SIGHUP. Lleva el nombre de la señal."""


class HarnessError(Exception):
    """Fallo que impide ejecutar la corrida según el protocolo. Detiene la sesión."""


class HostError(HarnessError):
    """El estado real del equipo no es el pedido."""


class EnvironmentFailure(HarnessError):
    """Docker no responde, quedan contenedores previos, falla una orden de Compose, etc."""


class SetupFailure(HarnessError):
    """Fallo antes de la carga, una vez creada la carpeta: la corrida se aborta."""


def now_us():
    return time.time_ns() // 1000


def utc(t_us):
    return datetime.fromtimestamp(t_us / 1e6, timezone.utc).isoformat(timespec="microseconds")


class SignalGuard:
    """Convierte SIGINT, SIGTERM y SIGHUP en Interrupted, salvo durante un tramo protegido.

    Dentro de shield(), la señal se anota y se atiende al salir: la parada de los observadores,
    la bajada del despliegue y el registro de la corrida no se cortan a medias.
    """

    def __init__(self):
        self.shielded = False
        self.deferred = None

    def install(self):
        for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
            signal.signal(sig, self._handle)

    def _handle(self, signum, frame):
        name = signal.Signals(signum).name
        if self.shielded:
            if self.deferred is None:
                self.deferred = name
                print(f"\n{name} recibida: termino de registrar la corrida en curso y detengo la "
                      f"sesión.", file=sys.stderr, flush=True)
            return
        raise Interrupted(name)

    @contextlib.contextmanager
    def shield(self):
        previous = self.shielded
        self.shielded = True
        try:
            yield
        finally:
            self.shielded = previous


@contextlib.contextmanager
def runs_lock():
    """Una sola sesión o corrida a la vez: los dos despliegues publican los mismos puertos."""
    RUNS_DIR.mkdir(exist_ok=True)
    with open(LOCK_FILE, "w") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise EnvironmentFailure("otra sesión o corrida tiene el registro en uso "
                                     f"({LOCK_FILE})") from None
        yield


class RunLog:
    """registro_<id>.log: la salida de cada orden y cada paso, con su hora UTC."""

    def __init__(self, path, run_id):
        self.file = open(path, "a", buffering=1)
        self.run_id = run_id
        self.lock = threading.Lock()

    def write(self, source, text):
        if not text:
            return
        stamp = utc(now_us())
        with self.lock:
            for line in text.splitlines():
                self.file.write(f"{stamp} [{source}] {line}\n")

    def event(self, text):
        self.write("arnés", text)
        print(f"[{self.run_id}] {text}", flush=True)

    def close(self):
        self.file.close()


def command(args, log=None, source=None, timeout=None):
    """Ejecuta una orden corta en su propia sesión y deja su salida en el registro."""
    result = subprocess.run(args, cwd=REPO, capture_output=True, text=True, timeout=timeout,
                            start_new_session=True)
    if log is not None:
        log.write(source or args[0], f"$ {' '.join(args)}  → {result.returncode}")
        log.write(source or args[0], result.stdout)
        log.write(source or args[0], result.stderr)
    return result


def last_line(text):
    """Última línea no vacía de la salida de una orden, para citarla en una causa."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return lines[-1] if lines else "sin mensaje"


def compose(version, *args):
    return ["docker", "compose", "-f", str(REPO / COMPOSE_FILES[version]), *args]


def inspect(ref):
    """docker inspect de un contenedor, o None si no existe."""
    result = command(["docker", "inspect", "--type", "container", ref])
    if result.returncode != 0:
        return None
    return json.loads(result.stdout)[0]


def cgroup_dir(container_id):
    # Driver de cgroups systemd (verificacion-cgroups-r3.md, §2), como el lector.
    return Path(f"/sys/fs/cgroup/system.slice/docker-{container_id}.scope")


def read_cgroup(container_id, name):
    try:
        return (cgroup_dir(container_id) / name).read_text().strip()
    except OSError:
        return None


def parse_flat_keyed(text):
    """Archivo del cgroup con una línea «clave valor» por campo, como memory.events."""
    if text is None:
        return None
    return {key: int(value) for key, value in (line.split() for line in text.splitlines())}


def listening_ports(pid, proc_root="/proc"):
    """Puertos TCP en escucha en el espacio de red de un proceso, de /proc/<pid>/net/tcp{,6}.

    Se leen desde el equipo, sin privilegios y sin abrir ninguna conexión al servicio.
    """
    ports = set()
    for name in ("tcp", "tcp6"):
        try:
            with open(f"{proc_root}/{pid}/net/{name}") as f:
                next(f, None)
                for line in f:
                    fields = line.split()
                    if len(fields) > 3 and fields[3] == TCP_LISTEN:
                        ports.add(int(fields[1].rsplit(":", 1)[1], 16))
        except OSError:
            pass
    return ports


def thread_names(pid, proc_root="/proc"):
    """Hilos de un proceso por nombre, de /proc/<pid>/task/*/comm (método de la entrada 19).

    Se leen desde el equipo y sin privilegios. El kernel trunca los nombres a 15 caracteres, y se
    guardan tal cual, sin agrupar. Un hilo que termina entre el listado y la lectura de su nombre
    no se cuenta, y se informa cuántos fueron. Lanza OSError si no puede listar los hilos.
    """
    names = {}
    vanished = 0
    for task in os.listdir(f"{proc_root}/{pid}/task"):
        try:
            with open(f"{proc_root}/{pid}/task/{task}/comm") as f:
                name = f.read().rstrip("\n")
        except FileNotFoundError:
            vanished += 1
            continue
        names[name] = names.get(name, 0) + 1
    return {"pid": pid, "total": sum(names.values()), "terminados_al_leer": vanished,
            "por_nombre": dict(sorted(names.items()))}


class Streamed:
    """Un proceso largo, en su propia sesión, cuya salida se lee línea a línea en otro hilo."""

    def __init__(self, args, log, source, stdin=False):
        self.process = subprocess.Popen(
            args, cwd=REPO, stdin=subprocess.PIPE if stdin else subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1,
            start_new_session=True)
        self.lines = queue.Queue()
        self.ended = False
        self.log = log
        self.source = source
        threading.Thread(target=self._pump, daemon=True).start()

    def _pump(self):
        for line in self.process.stdout:
            line = line.rstrip("\n")
            self.log.write(self.source, line)
            self.lines.put(line)
        self.lines.put(None)

    def wait_for(self, pattern, timeout):
        """Primera línea que cumple el patrón (match o igualdad), o None si termina el proceso o
        vence el plazo."""
        deadline = time.monotonic() + timeout
        while not self.ended:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return None
            try:
                line = self.lines.get(timeout=min(remaining, 1.0))
            except queue.Empty:
                continue
            if line is None:
                self.ended = True
                return None
            if isinstance(pattern, str):
                if line == pattern:
                    return line
            else:
                match = pattern.fullmatch(line)
                if match:
                    return match
        return None

    def send_line(self, text):
        self.process.stdin.write(text + "\n")
        self.process.stdin.flush()

    def close_stdin(self):
        if self.process.stdin and not self.process.stdin.closed:
            try:
                self.process.stdin.close()
            except BrokenPipeError:
                pass

    def wait(self, timeout):
        try:
            return self.process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            return None


class PrometheusStage:
    """Prometheus: arranque, lecturas de up desde el equipo y exportación."""

    def __init__(self, version, run_id, run_dir, log):
        self.version, self.run_id, self.run_dir, self.log = version, run_id, run_dir, log
        self.container_id = None
        self.address = None

    def start(self):
        result = command(compose(self.version, "up", "-d", "--no-build", "--pull", "never",
                                 PROMETHEUS), self.log, "compose")
        if result.returncode != 0:
            raise SetupFailure(f"no arrancó Prometheus: {last_line(result.stderr)}")
        self.container_id = container_id(self.version, PROMETHEUS, self.log)
        networks = inspect(self.container_id)["NetworkSettings"]["Networks"]
        # Prometheus no publica puertos: el arnés lo consulta desde el equipo por su IP en la red
        # del despliegue, sin docker exec, que añadiría un proceso a su cgroup.
        self.address = f"{next(iter(networks.values()))['IPAddress']}:{PROMETHEUS_PORT}"

    def up_samples(self):
        """Lecturas crudas de up de los últimos 30 s, como [(t_us, valor)]; [] si no responde."""
        url = (f"http://{self.address}/api/v1/query?"
               + urllib.parse.urlencode({"query": "up[30s]"}))
        try:
            with urllib.request.urlopen(url, timeout=1) as response:
                data = json.load(response, parse_float=Decimal)
        except (urllib.error.URLError, OSError, ValueError):
            return []
        result = data.get("data", {}).get("result", [])
        if not result:
            return []
        return [(int(Decimal(t) * 1000) * 1000, Decimal(v)) for t, v in result[0]["values"]]

    def wait_first_up(self, timeout):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            for t, value in self.up_samples():
                if value == 1:
                    return t
            time.sleep(POLL_S)
        return None

    def wait_reading_after(self, after_us, timeout):
        """Marca de la primera lectura posterior a after_us, o None si vence el plazo."""
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            later = [t for t, _ in self.up_samples() if t > after_us]
            if later:
                return min(later)
            time.sleep(POLL_S)
        return None

    def export(self, t_start_us, t_end_us):
        """Lecturas de (t_inicio, t_fin] a orquestador_<id>.csv. Devuelve el código de salida."""
        end_ms = t_end_us // 1000
        duration_ms = end_ms - t_start_us // 1000
        if duration_ms <= 0:
            return None
        result = command(compose(self.version, "run", "--rm", "-T", "--pull", "never", EXPORTER,
                                 self.run_id, str(t_end_us),
                                 f"{duration_ms // 1000}.{duration_ms % 1000:03d}"),
                         self.log, EXPORTER, timeout=120)
        return result.returncode


class K6Stage:
    """k6, retenido por su entrada estándar antes y después de la carga (measurement/k6/run.sh)."""

    def __init__(self, version, run_id, params, log):
        self.version, self.run_id, self.params, self.log = version, run_id, params, log
        self.name = f"{provenance.PROJECTS[version]}-{K6}-{run_id}"
        self.stream = None
        self.container_id = None
        self.released = False
        self.exit_code = None

    def start(self):
        self.stream = Streamed(
            compose(self.version, "run", "--rm", "-T", "--pull", "never", "--name", self.name,
                    "-e", f"RUN_ID={self.run_id}", "-e", f"VUS={self.params.concurrency}",
                    "-e", f"DURATION_S={self.params.duration_s}", K6),
            self.log, K6, stdin=True)
        if self.stream.wait_for(K6_READY, K6_READY_TIMEOUT_S) is None:
            raise SetupFailure("k6 no quedó preparado")
        info = inspect(self.name)
        if info is None or not info["State"]["Running"]:
            raise SetupFailure("el contenedor de k6 no está en marcha")
        self.container_id = info["Id"]

    def release(self):
        self.stream.send_line(K6_GO)
        self.released = True

    def wait_end(self, timeout):
        """Código de salida de k6 cuando avisa de que terminó, o None si vence el plazo."""
        match = self.stream.wait_for(K6_END, timeout)
        return None if match is None else int(match.group(1))

    def stop(self):
        """Cierra la entrada estándar, y el contenedor termina: antes de la orden, sin enviar
        nada; después de la carga, en cuanto ve el cierre. Si sigue en marcha porque la corrida
        se interrumpió durante la carga, docker stop le envía SIGTERM, que run.sh reenvía a k6:
        k6 para la carga de forma ordenada y cierra su salida en bruto. Si aun así no termina,
        se mata."""
        if self.stream is None:
            return None
        self.stream.close_stdin()
        code = self.stream.wait(2)
        if code is None:
            command(["docker", "stop", "--time", str(K6_END_MARGIN_S), self.name], self.log, K6)
            code = self.stream.wait(STOP_TIMEOUT_S)
        if code is None:
            command(["docker", "kill", self.name], self.log, K6)
            code = self.stream.wait(STOP_TIMEOUT_S)
        self.exit_code = code
        return code


class ReaderStage:
    """El lector de cgroups (measurement/cgroup-reader/reader.py)."""

    def __init__(self, version, run_id, run_dir, log):
        self.version, self.run_id, self.run_dir, self.log = version, run_id, run_dir, log
        self.name = f"{provenance.PROJECTS[version]}-{READER}-{run_id}"
        self.data = run_dir / f"contenedores_{run_id}.csv"
        self.stream = None
        self.exit_code = None

    def start(self, targets):
        self.stream = Streamed(
            compose(self.version, "run", "--rm", "-T", "--pull", "never", "--name", self.name,
                    READER, self.run_id, f"/runs/{self.run_id}",
                    *(f"{name}={cid}" for name, cid in targets.items())),
            self.log, READER)
        deadline = time.monotonic() + READER_FIRST_PASS_TIMEOUT_S
        while time.monotonic() < deadline:
            if self.stream.process.poll() is not None:
                raise SetupFailure(f"el lector terminó al arrancar con código "
                                   f"{self.stream.process.returncode}")
            try:
                with open(self.data) as f:
                    if sum(1 for _ in zip(range(2), f)) == 2:
                        return
            except FileNotFoundError:
                pass
            time.sleep(POLL_S)
        raise SetupFailure("el lector no escribió su primera pasada")

    def stop(self):
        if self.stream is None:
            return None
        command(["docker", "stop", self.name], self.log, READER)
        code = self.stream.wait(STOP_TIMEOUT_S)
        if code is None:
            command(["docker", "kill", self.name], self.log, READER)
            code = self.stream.wait(STOP_TIMEOUT_S)
        self.exit_code = code
        return code


def container_id(version, service, log):
    result = command(compose(version, "ps", "-q", "--all", service), log, "compose")
    ids = result.stdout.split()
    if result.returncode != 0 or len(ids) != 1:
        raise SetupFailure(f"no se encuentra un único contenedor de {service}")
    info = inspect(ids[0])
    if info is None:
        raise SetupFailure(f"no se puede inspeccionar el contenedor de {service}")
    return info["Id"]


@dataclass
class HarnessContext:
    """Lo que comparte una sesión entre sus corridas."""
    requested: dict
    guard: SignalGuard
    cache: provenance.ProvenanceCache = field(default_factory=provenance.ProvenanceCache)
    session: dict = None


@dataclass
class RunResult:
    run_id: str
    outcome: str
    valid: bool
    causes: list
    stop_reason: str = None


@dataclass
class Preflight:
    head: str
    images: dict
    host: dict
    system: dict
    registry: Path


def foreign_running(listing):
    """Contenedores en marcha que no son de los dos proyectos del sistema.

    listing es la salida de docker ps con el formato «nombre<TAB>proyecto de Compose», con el
    proyecto vacío si el contenedor no es de Compose.
    """
    projects = set(provenance.PROJECTS.values())
    foreign = []
    for line in listing.splitlines():
        if not line.strip():
            continue
        name, _, project = line.partition("\t")
        if project.strip() not in projects:
            foreign.append(name.strip() + (f" (proyecto {project.strip()})"
                                           if project.strip() else ""))
    return foreign


def check_no_foreign_containers():
    """Ningún otro contenedor en marcha: correría en system.slice, fuera del confinamiento del
    escritorio, y podría usar los núcleos de los servicios medidos."""
    listing = command(["docker", "ps", "--format",
                       '{{.Names}}\t{{.Label "com.docker.compose.project"}}'])
    if listing.returncode != 0:
        raise EnvironmentFailure(f"Docker no responde: {last_line(listing.stderr)}")
    foreign = foreign_running(listing.stdout)
    if foreign:
        raise EnvironmentFailure("hay contenedores en marcha que no son del sistema: "
                                 + ", ".join(foreign))


def series_registry(series):
    """Registro de la serie, runs/<serie>/corridas.csv. Lanza EnvironmentFailure si la serie no
    puede correr: registro antiguo presente, carpeta de la serie sin registro o cabecera ajena."""
    try:
        return run_record.series_registry(RUNS_DIR, series)
    except ValueError as e:
        raise EnvironmentFailure(str(e)) from None


def preflight(params, ctx):
    """Paso 0. Lanza HarnessError o ProvenanceError si la corrida no puede empezar."""
    if os.getuid() != OWNER_UID:
        raise EnvironmentFailure(f"el arnés corre como el usuario {OWNER_UID}, dueño de runs/; "
                                 f"este proceso es el usuario {os.getuid()}")
    registry = series_registry(params.series)
    run_dir = RUNS_DIR / params.run_id
    if run_dir.exists() or params.run_id in run_record.recorded_ids(registry):
        raise HarnessError(f"la corrida {params.run_id} ya existe")
    changes = provenance.git_changes(REPO)
    if changes:
        raise provenance.ProvenanceError(
            f"el árbol de trabajo no está limpio ({len(changes)} cambios): "
            + "; ".join(changes[:5]))
    head = provenance.git_head(REPO)
    docker = command(["docker", "version", "--format", "{{.Server.Version}}"])
    if docker.returncode != 0:
        raise EnvironmentFailure(f"Docker no responde: {docker.stderr.strip()}")
    for project in provenance.PROJECTS.values():
        label = f"label=com.docker.compose.project={project}"
        left = (command(["docker", "ps", "-a", "-q", "--filter", label]).stdout.split()
                + command(["docker", "network", "ls", "-q", "--filter", label]).stdout.split())
        if left:
            raise EnvironmentFailure(f"quedan contenedores o redes del proyecto {project}: "
                                     f"bájalo con --profile medicion --profile visualizacion "
                                     f"down")
    check_no_foreign_containers()
    images = provenance.check_version(params.version, head, ctx.cache)
    host = host_config.read_state()
    found = host_config.mismatches(host, ctx.requested)
    if found:
        raise HostError("el estado del equipo no es el pedido: " + "; ".join(found))
    uname = os.uname()
    system = {
        "uname_r": uname.release, "uname_v": uname.version,
        "docker": docker.stdout.strip(),
        "compose": command(["docker", "compose", "version", "--short"]).stdout.strip(),
        "python": sys.version.split()[0],
    }
    return Preflight(head=head, images=images, host=host, system=system, registry=registry)


class Attempt:
    """Un intento de corrida, desde que se crea su carpeta hasta su fila en el registro."""

    def __init__(self, params, ctx, pre):
        self.params, self.ctx, self.pre = params, ctx, pre
        self.run_id = params.run_id
        self.version = params.version
        self.capture = params.capture == "si"
        self.run_dir = RUNS_DIR / self.run_id
        self.run_dir.mkdir()
        self.log = RunLog(self.run_dir / f"registro_{self.run_id}.log", self.run_id)
        self.outcome = "completada"
        self.outcome_detail = None
        self.step_number = 0
        self.steps = []
        self.causes = []
        self.stop_reason = None
        self.validity = {}
        self.marks = {}
        self.containers = {}
        self.observer_images = {}
        self.limits = None
        self.end_host = None
        self.final_states = {}
        self.memory_events = {}
        self.threads = {}
        self.payload_declared = {}
        self.exit_codes = {}
        self.validators = {}
        self.t_start_us = None
        self.t_end_us = None
        self.prometheus = PrometheusStage(self.version, self.run_id, self.run_dir, self.log)
        self.k6 = K6Stage(self.version, self.run_id, params, self.log)
        self.reader = ReaderStage(self.version, self.run_id, self.run_dir, self.log)
        self.prometheus_started = False
        self.log.event(f"corrida {self.run_id}: {json.dumps(params.as_metadata())}")

    def step(self, number):
        self.step_number = number
        t = now_us()
        self.steps.append({"paso": number, "nombre": STEPS[number], "t_us": t})
        self.log.event(f"paso {number}: {STEPS[number]}")
        return t

    def mark(self, name, t_us=None):
        self.marks[name] = now_us() if t_us is None else t_us
        return self.marks[name]

    def invalid(self, code, detail):
        self.causes.append(f"{code}: {detail}")
        self.log.event(f"causa de invalidez: {code}: {detail}")

    # Pasos 1 a 10.

    def execute(self):
        self.step(1)
        result = command(compose(self.version, "up", "-d", "--no-build", "--pull", "never",
                                 *SERVICES), self.log, "compose")
        if result.returncode != 0:
            raise SetupFailure(f"docker compose up falló: {last_line(result.stderr)}")
        self.mark("up")

        self.step(2)
        for service in SERVICES:
            cid = container_id(self.version, service, self.log)
            image = inspect(cid)["Image"]
            expected = self.pre.images[service].image_id
            if image != expected:
                raise SetupFailure(f"procedencia: {service} ejecuta la imagen {image}, no la "
                                   f"comprobada, {expected}")
            self.containers[service] = cid
        self.wait_services_ready()
        self.check_payload_level()
        self.mark("servicios_listos")
        self.limits = {service: {name: read_cgroup(cid, name) for name in LIMIT_FILES}
                       for service, cid in self.containers.items()}

        if self.capture:
            self.step(3)
            self.prometheus.start()
            self.prometheus_started = True
            self.note_observer(PROMETHEUS, self.prometheus.container_id)
            first = self.prometheus.wait_first_up(PROMETHEUS_FIRST_TIMEOUT_S)
            if first is None:
                raise SetupFailure(f"Prometheus no tuvo una lectura con up = 1 en "
                                   f"{PROMETHEUS_FIRST_TIMEOUT_S} s")
            self.mark("prometheus_primera_lectura", first)
        else:
            self.log.event("corrida sin captura: se omiten los pasos 3, 5 y 9 (Prometheus y el "
                           "lector)")

        self.step(4)
        self.k6.start()
        self.note_observer(K6, self.k6.container_id)
        self.mark("k6_preparado")

        if self.capture:
            self.step(5)
            self.reader.start({name: self.containers[name]
                               for name in SERVICES + (PROMETHEUS, K6)})
            reader = inspect(self.reader.name)
            if reader is not None:
                self.note_observer(READER, reader["Id"])
            self.mark("lector_primera_pasada")

        self.step(6)
        self.t_start_us = self.mark("t_inicio")

        self.step(7)
        self.release_load()

        self.step(8)
        limit = self.params.duration_s + K6_END_MARGIN_S
        code = self.k6.wait_end(limit)
        k6_end = self.mark("k6_fin")
        if code is None:
            self.invalid("limite_espera", f"k6 no avisó de su fin en {limit} s")
        elif self.capture:
            self.exit_codes["k6"] = code

            self.step(9)
            after = self.prometheus.wait_reading_after(k6_end + READING_MARGIN_US,
                                                       READING_TIMEOUT_S)
            if after is None:
                self.invalid("limite_espera", f"sin lectura de Prometheus posterior a la "
                                              f"última respuesta en {READING_TIMEOUT_S} s")
            else:
                self.mark("lectura_posterior", after)
        else:
            self.exit_codes["k6"] = code

        self.step(10)
        self.end_host = host_config.read_state()
        found = host_config.mismatches(self.end_host, self.ctx.requested)
        if found:
            self.invalid("equipo", "el estado cambió durante la corrida: " + "; ".join(found))
            self.stop_reason = "el estado del equipo cambió durante la corrida"
        self.read_final_states()
        self.t_end_us = self.mark("t_fin")

    def release_load(self):
        """Paso 7: espera una lectura de Prometheus posterior a t_inicio_us y da a k6 la orden.

        Esa lectura es la anterior a la carga que delimita el balance de flujo. Si no llega, no se
        envía carga y la corrida se aborta: es un fallo del entorno, como los demás anteriores a
        la carga, y no un resultado de la corrida. Sin captura no hay Prometheus, y la orden se da
        sin lectura previa.
        """
        if not self.capture:
            self.k6.release()
            self.mark("orden_de_carga")
            return
        before = self.prometheus.wait_reading_after(self.t_start_us, READING_TIMEOUT_S)
        if before is None:
            raise SetupFailure(f"sin lectura de Prometheus posterior al inicio de la ventana en "
                               f"{READING_TIMEOUT_S} s; no se envió carga")
        self.mark("lectura_previa", before)
        self.k6.release()
        self.mark("orden_de_carga")

    def wait_services_ready(self):
        """Paso 2: «Started … in» en el registro y el puerto en escucha, en los cuatro."""
        pending = set(SERVICES)
        deadline = time.monotonic() + READY_TIMEOUT_S
        while pending:
            for service in sorted(pending):
                info = inspect(self.containers[service])
                if not info["State"]["Running"]:
                    raise SetupFailure(run_checks.death_cause(service, info))
                logs = command(["docker", "logs", self.containers[service]])
                if (STARTED_LINE.search(logs.stdout + logs.stderr)
                        and PORTS[service] in listening_ports(info["State"]["Pid"])):
                    pending.discard(service)
            if pending and time.monotonic() > deadline:
                raise SetupFailure(f"no quedaron listos en {READY_TIMEOUT_S} s: "
                                   + ", ".join(sorted(pending)))
            if pending:
                time.sleep(0.25)

    def check_payload_level(self):
        """Paso 2: catalog e inventory declaran, una sola vez, el nivel de payload de la corrida.

        Cada corrida levanta los servicios desde cero, de modo que la línea aparece exactamente
        una vez. Lanza SetupFailure si falta, se repite o no tiene la etiqueta de la corrida.
        """
        for service in PAYLOAD_SERVICES:
            logs = command(["docker", "logs", self.containers[service]])
            found = PAYLOAD_LINE.findall(logs.stdout + logs.stderr)
            self.payload_declared[service] = [{"etiqueta": label, "delta": delta}
                                              for label, delta in found]
            if len(found) != 1:
                raise SetupFailure(f"{service} declaró el nivel de payload {len(found)} veces en "
                                   f"su registro; se esperaba una")
            label, delta = found[0]
            if label != self.params.payload:
                raise SetupFailure(f"{service} declara el nivel de payload {label!r} (Δ = "
                                   f"{delta}), y la corrida es {self.params.payload!r}")
            self.log.event(f"{service}: nivel de payload {label}, Δ = {delta}")

    def read_final_states(self):
        for name, cid in self.containers.items():
            info = inspect(cid)
            self.final_states[name] = None if info is None else info["State"]
            if info is not None and info["State"]["Running"]:
                self.memory_events[name] = parse_flat_keyed(read_cgroup(cid, "memory.events"))
            if name in SERVICES:
                self.threads[name] = self.read_threads(info)
            cause = run_checks.death_cause(name, info)
            if cause is not None:
                self.invalid("muerte_contenedor", cause)

    def read_threads(self, info):
        """Hilos del proceso principal de un servicio (State.Pid), o el fallo de la lectura, que
        se anota y no invalida la corrida."""
        pid = None if info is None else info["State"].get("Pid")
        if not pid:
            return {"pid": pid, "error": "el contenedor no tiene proceso en marcha"}
        try:
            return thread_names(pid)
        except OSError as e:
            return {"pid": pid, "error": f"{type(e).__name__}: {e}"}

    # Pasos 11 y 12, siempre.

    def cleanup(self):
        self.step(11)
        if self.capture:
            self.exit_codes["lector"] = self.reader.stop()
        k6_container = self.k6.stop()
        self.exit_codes["contenedor_k6"] = k6_container

        self.step(12)
        if self.prometheus_started and self.t_start_us is not None:
            self.exit_codes["exportador"] = self.prometheus.export(self.t_start_us,
                                                                   self.t_end_us)
        for name in SERVICES + (PROMETHEUS,):
            if name in self.containers:
                logs = command(["docker", "logs", "--timestamps", self.containers[name]])
                self.log.write(f"registro de {name}", logs.stdout + logs.stderr)
        down = command(compose(self.version, *[a for p in PROFILES for a in ("--profile", p)],
                               "down"), self.log, "compose")
        self.exit_codes["down"] = down.returncode
        if down.returncode != 0:
            self.stop_reason = self.stop_reason or "no se pudo bajar el despliegue"

    # Paso 13.

    def files(self):
        names = {"contenedores": f"contenedores_{self.run_id}.csv",
                 "incidencias": f"incidencias_{self.run_id}.csv",
                 "orquestador": f"orquestador_{self.run_id}.csv",
                 "k6": f"k6_{self.run_id}.csv.gz",
                 "solicitudes": f"solicitudes_{self.run_id}.csv"}
        return {key: self.run_dir / name for key, name in names.items()}

    def process(self):
        """Conversión, validadores y criterios. Devuelve (solicitudes enviadas, L0)."""
        self.step(13)
        files = self.files()
        sent = None
        if files["k6"].exists():
            result = command([sys.executable, str(MEASUREMENT / "convert_k6.py"), self.run_id,
                              "--runs-dir", str(self.run_dir)], self.log, "convert_k6",
                             timeout=1800)
            self.exit_codes["conversor"] = result.returncode
            if result.returncode == 0:
                sent = int(result.stdout.strip())
        for key in ("contenedores", "orquestador", "solicitudes"):
            if not files[key].exists() or (key == "solicitudes" and sent is None):
                continue
            args = [sys.executable, str(MEASUREMENT / "validate_capture.py"), str(files[key])]
            if key == "solicitudes":
                args.append(str(sent))
            result = command(args, timeout=1800)
            verdict = VALIDATOR_RESULT.search(result.stdout)
            self.validators[key] = {"codigo": result.returncode,
                                    "resultado": verdict.group(1) if verdict else None,
                                    "salida": result.stdout + result.stderr}
            self.log.write(f"validador {key}", result.stdout + result.stderr)

        load_start = None
        if self.outcome == "completada":
            sent, load_start = self.criteria(files, sent)
        else:
            scan = run_checks.tolerant_raw_scan(files["k6"])
            self.validity["k6_en_bruto"] = scan
            if files["solicitudes"].exists() and sent is not None:
                load_start = run_checks.scan_requests(files["solicitudes"])[
                    "primera_solicitud_us"]
            else:
                load_start = scan["primera_solicitud_us"]
            if sent is None:
                sent = scan["solicitudes_enviadas"]
        return sent or 0, load_start

    def criteria(self, files, sent):
        """Criterios de validez de H.2.5 de una corrida completada.

        Sin captura, solo los que no dependen de Prometheus ni del lector: la tasa de error y, de
        captura, los códigos de salida de k6 y del conversor, los archivos de k6, su validador y
        las filas de solicitudes frente a http_reqs (NOT_EVALUATED_WITHOUT_CAPTURE).
        """
        capture = []
        observers = ("k6", "lector", "exportador", "conversor") if self.capture \
            else ("k6", "conversor")
        for name in observers:
            code = self.exit_codes.get(name)
            if code != 0:
                capture.append(f"{name} terminó con código {code}")
        expected = ("contenedores", "incidencias", "orquestador", "k6", "solicitudes") \
            if self.capture else ("k6", "solicitudes")
        for key in expected:
            if not files[key].exists():
                capture.append(f"falta {files[key].name}")
        for key, verdict in self.validators.items():
            if verdict["codigo"] != 0:
                capture.append(f"validador de {key}: {verdict['resultado']}")

        requests = None
        load_start = None
        if files["solicitudes"].exists() and sent is not None:
            requests = run_checks.scan_requests(files["solicitudes"])
            load_start = requests["primera_solicitud_us"]
            self.validity["solicitudes"] = dict(requests, solicitudes_enviadas=sent,
                                                pasa=requests["filas"] == sent)
            if requests["filas"] != sent:
                capture.append(f"{requests['filas']} filas de solicitudes frente a {sent} "
                               f"enviadas")
            if load_start is not None:
                self.mark("primera_solicitud", load_start)
                self.mark("ultima_respuesta", requests["ultima_respuesta_ns"] // 1000)
                if self.capture and not self.t_start_us < load_start <= \
                        requests["ultima_respuesta_ns"] // 1000 < self.t_end_us:
                    capture.append("la carga no cabe en [t_inicio_us, t_fin_us]")
        if sent is None:
            sent = run_checks.tolerant_raw_scan(files["k6"])["solicitudes_enviadas"]

        if self.capture:
            self.capture_criteria(files, requests, load_start, capture)

        if requests is not None and requests["filas"] > 0:
            m0, m1 = run_record.measurement_marks(self.t_start_us, self.t_end_us, load_start,
                                                  self.params.warmup_s,
                                                  self.params.measurement_s)
            rate = run_checks.error_rate(files["solicitudes"], m0, m1)
            self.validity["tasa_error"] = rate
            if not rate["pasa"]:
                self.invalid("tasa_error", rate["detalle"])
        elif requests is not None:
            self.invalid("tasa_error", "k6 no registró ninguna solicitud")

        self.validity["captura"] = {"pasa": not capture, "problemas": capture}
        if capture:
            self.invalid("captura", ", ".join(capture))
        return sent, load_start

    def capture_criteria(self, files, requests, load_start, capture):
        """Criterios de una corrida con captura que dependen del lector o de Prometheus: series de
        H.5.4, up, vencimientos y balance de flujo. Añade a capture sus problemas de captura."""
        if files["contenedores"].exists():
            window = run_checks.window_containers(files["contenedores"], self.t_start_us,
                                                  self.t_end_us, OBSERVED)
            self.validity["series_contenedores"] = window
            if not window["pasa"]:
                capture.append(f"series de contenedores: {window['fuera_de_tolerancia']} fuera "
                               f"de {window['esperadas']} ± 1"
                               + (f", faltan {', '.join(window['faltan'])}"
                                  if window["faltan"] else ""))
        self.validity["incidencias_lector"] = run_checks.read_incidents(files["incidencias"])

        series = None
        if files["orquestador"].exists():
            series = run_checks.load_orchestrator(files["orquestador"])
            window = run_checks.window_orchestrator(series, self.t_start_us, self.t_end_us)
            self.validity["series_orquestador"] = window
            if not window["pasa"]:
                capture.append(f"series del orquestador: {window['fuera_de_tolerancia']} fuera "
                               f"de {window['esperadas']} ± 1"
                               + (f", faltan {', '.join(window['faltan'])}"
                                  if window["faltan"] else ""))
            up = run_checks.up_check(series)
            self.validity["up"] = up
            if not up["pasa"]:
                self.invalid("up", f"{up['lecturas_up_distinto_de_1']} lecturas con up ≠ 1")
            timeouts = run_checks.timeouts(series)
            self.validity["vencimientos"] = timeouts
            if not timeouts["pasa"]:
                self.invalid("vencimientos", timeouts["detalle"])
        if series is not None and requests is not None:
            balance = run_checks.flow_balance(series, requests["respuestas_200"], load_start,
                                              requests["ultima_respuesta_ns"])
            self.validity["balance_de_flujo"] = balance
            if not balance["pasa"]:
                capture.append(f"balance de flujo: {balance['detalle']}")

    # Registro.

    def row(self, sent, load_start):
        t_end = self.t_end_us
        t_start = self.t_start_us if self.t_start_us is not None else t_end
        m0, m1 = run_record.measurement_marks(t_start, t_end, load_start, self.params.warmup_s,
                                              self.params.measurement_s)
        services = [self.pre.images[s] for s in SERVICES]

        def limit(name):
            if self.limits is None:
                return NOT_OBTAINED
            return ";".join(f"{s}={self.limits[s][name] or NOT_OBTAINED}" for s in SERVICES)

        return run_record.make_row(
            self.params, t_start_us=t_start, t_measure_start_us=m0, t_measure_end_us=m1,
            t_end_us=t_end, revision=self.pre.head, domain_sum=services[0].domain_sum,
            image=services[0].base_digest, kernel=self.pre.system["uname_r"],
            cpu_limits=limit("cpuset.cpus.effective"), memory_limits=limit("memory.max"),
            requests_sent=sent, valid=not self.causes, causes=self.causes)

    def metadata(self, row):
        session = self.ctx.session
        return {
            "id_corrida": self.run_id,
            "resultado": self.outcome,
            "detalle_del_resultado": self.outcome_detail,
            "valida": row["valida"] == "true",
            "causas": self.causes,
            "parametros": self.params.as_metadata(),
            "modo_captura": self.params.capture,
            "criterios_no_evaluados": [] if self.capture else list(NOT_EVALUATED_WITHOUT_CAPTURE),
            "sesion": session,
            "fila_corridas": row,
            "procedencia": {
                "revision": self.pre.head,
                "imagenes": {name: info.as_metadata() if hasattr(info, "as_metadata") else info
                             for name, info in self.pre.images.items()},
                "observadores": self.observer_images,
            },
            "sistema": self.pre.system,
            "equipo": {"pedido": self.ctx.requested, "al_empezar": self.pre.host,
                       "al_terminar": self.end_host},
            "contenedores": {name: {"id": cid,
                                    "limites": (self.limits or {}).get(name),
                                    "estado_final": self.final_states.get(name),
                                    "memory_events": self.memory_events.get(name)}
                             for name, cid in self.containers.items()},
            "hilos": self.threads,
            "nivel_payload": {"variable": PAYLOAD_VARIABLE, "pedido": self.params.payload,
                              "declarado": self.payload_declared},
            "marcas_us": self.marks,
            "pasos": self.steps,
            "codigos_salida": self.exit_codes,
            "validadores": self.validators,
            "validez": self.validity,
            "limites_de_espera_s": {
                "servicios_listos": READY_TIMEOUT_S,
                "prometheus_primera_lectura": PROMETHEUS_FIRST_TIMEOUT_S,
                "k6_preparado": K6_READY_TIMEOUT_S,
                "lector_primera_pasada": READER_FIRST_PASS_TIMEOUT_S,
                "lecturas_previa_y_posterior": READING_TIMEOUT_S,
                "fin_de_k6": self.params.duration_s + K6_END_MARGIN_S},
        }

    def note_observer(self, name, cid):
        """Anota el contenedor de un observador, sus límites del cgroup y su imagen, que se
        registra por su id y por la referencia, fijada por digest en deploy/compose.common.yml."""
        self.containers[name] = cid
        if self.limits is not None:
            self.limits[name] = {limit: read_cgroup(cid, limit) for limit in LIMIT_FILES}
        info = inspect(cid)
        if info is not None:
            self.observer_images[name] = {"id": info["Image"],
                                          "referencia": info["Config"]["Image"]}

    def record(self, sent, load_start):
        row = self.row(sent, load_start)
        meta = self.metadata(row)
        path = self.run_dir / f"metadatos_{self.run_id}.json"
        temp = path.with_suffix(".json.tmp")
        with open(temp, "w") as f:
            json.dump(meta, f, ensure_ascii=False, indent=1, default=str)
            f.write("\n")
        os.replace(temp, path)
        run_record.append_row(self.pre.registry, row)
        state = "válida" if row["valida"] == "true" else "NO válida: " + row["causa_invalidez"]
        self.log.event(f"registrada en {self.pre.registry.relative_to(RUNS_DIR.parent)}: "
                       f"{state}")
        return row


def interrupt(attempt, name):
    """Marca el intento como interrumpido por la señal name, en el paso en curso."""
    attempt.t_end_us = attempt.mark("interrupcion")
    attempt.outcome = "interrumpida"
    attempt.outcome_detail = (f"señal {name} en el paso {attempt.step_number} "
                              f"({STEPS[attempt.step_number]})")
    attempt.causes = [f"interrumpida: {attempt.outcome_detail}"]
    attempt.log.event(attempt.causes[0])


def abort(attempt, error):
    """Marca el intento como abortado por error, en el paso en curso, y pide detener la sesión."""
    attempt.t_end_us = attempt.mark("aborto")
    attempt.outcome = "abortada"
    detail = str(error) if isinstance(error, HarnessError) else f"{type(error).__name__}: {error}"
    attempt.outcome_detail = f"{detail} (paso {attempt.step_number}, " \
                             f"{STEPS[attempt.step_number]})"
    attempt.causes = [f"abortada: {attempt.outcome_detail}"]
    attempt.stop_reason = f"corrida abortada: {detail}"
    attempt.log.event(attempt.causes[0])


@contextlib.contextmanager
def payload_environment(level):
    """SCATTERGATHER_PAYLOAD con la etiqueta de la corrida, para todo lo que lanza el arnés
    mientras dura; al salir, la variable vuelve a su valor anterior, o desaparece."""
    previous = os.environ.get(PAYLOAD_VARIABLE)
    os.environ[PAYLOAD_VARIABLE] = level
    try:
        yield
    finally:
        if previous is None:
            os.environ.pop(PAYLOAD_VARIABLE, None)
        else:
            os.environ[PAYLOAD_VARIABLE] = previous


def run(params, ctx):
    """Ejecuta una corrida. Devuelve RunResult, o lanza Interrupted tras registrarla."""
    with payload_environment(params.payload):
        return run_with_level(params, ctx)


def run_with_level(params, ctx):
    pre = preflight(params, ctx)
    # La carpeta y el registro se crean sin que una señal pueda cortar entre medias: desde que
    # existe la carpeta, el intento tiene que acabar en el registro de la serie.
    with ctx.guard.shield():
        attempt = Attempt(params, ctx, pre)
    interrupted = ctx.guard.deferred
    ctx.guard.deferred = None
    try:
        if interrupted is None:
            attempt.execute()
        else:
            interrupt(attempt, interrupted)
    except Interrupted as e:
        interrupted = str(e)
        interrupt(attempt, interrupted)
    except Exception as e:
        abort(attempt, e)

    with ctx.guard.shield():
        try:
            attempt.cleanup()
        except Exception as e:
            attempt.log.event(f"error al parar o bajar: {type(e).__name__}: {e}")
            attempt.stop_reason = attempt.stop_reason or "error al bajar el despliegue"
        try:
            sent, load_start = attempt.process()
        except Exception as e:
            attempt.log.event(f"error al procesar: {type(e).__name__}: {e}")
            if attempt.outcome == "completada":
                attempt.outcome = "abortada"
                attempt.outcome_detail = f"error al procesar: {type(e).__name__}: {e}"
                attempt.causes.append(f"abortada: {attempt.outcome_detail}")
            attempt.stop_reason = attempt.stop_reason or "error al procesar la corrida"
            scan = run_checks.tolerant_raw_scan(attempt.files()["k6"])
            sent, load_start = scan["solicitudes_enviadas"], scan["primera_solicitud_us"]
        row = attempt.record(sent, load_start)
        attempt.log.close()

    deferred = ctx.guard.deferred
    ctx.guard.deferred = None
    if interrupted is not None or deferred is not None:
        raise Interrupted(interrupted or deferred)
    return RunResult(run_id=params.run_id, outcome=attempt.outcome,
                     valid=row["valida"] == "true", causes=attempt.causes,
                     stop_reason=attempt.stop_reason)


def file_sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_args(argv):
    parser = argparse.ArgumentParser(prog="harness.py",
                                     description="Ejecuta una corrida completa.")
    parser.add_argument("--series", required=True)
    parser.add_argument("--version", required=True, choices=run_record.VERSIONS)
    parser.add_argument("--concurrency", required=True, type=int)
    parser.add_argument("--payload", required=True)
    parser.add_argument("--replica", required=True, type=int)
    parser.add_argument("--position", required=True, type=int)
    parser.add_argument("--warmup-s", required=True, type=int)
    parser.add_argument("--measurement-s", required=True, type=int)
    parser.add_argument("--cooldown-s", required=True, type=int)
    parser.add_argument("--capture", required=True, choices=run_record.CAPTURE_MODES)
    return parser.parse_args(argv)


def main(argv):
    args = parse_args(argv)
    guard = SignalGuard()
    guard.install()
    try:
        params = RunParams(series=args.series, version=args.version,
                           concurrency=args.concurrency, payload=args.payload,
                           replica=args.replica, position=args.position,
                           warmup_s=args.warmup_s, measurement_s=args.measurement_s,
                           cooldown_s=args.cooldown_s, capture=args.capture)
        ctx = HarnessContext(requested=host_config.requested_state(), guard=guard)
        with runs_lock():
            result = run(params, ctx)
    except ValueError as e:
        print(f"harness: {e}", file=sys.stderr)
        return 1
    except (HarnessError, provenance.ProvenanceError) as e:
        print(f"harness: no se ejecuta la corrida: {e}", file=sys.stderr)
        return 1
    except Interrupted as e:
        print(f"harness: interrumpido por {e}", file=sys.stderr)
        return 130
    if result.stop_reason:
        print(f"harness: {result.stop_reason}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
