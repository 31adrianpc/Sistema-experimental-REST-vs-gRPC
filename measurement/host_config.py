#!/usr/bin/env python3
"""Configuración del equipo durante las sesiones de medición (tarea 4.1.12).

Aplica y revierte la configuración de la entrada 31 de docs/decisiones-pendientes.md: regulador
performance y no_turbo = 1 en intel_pstate, y user.slice confinado a las CPU 16-19, los núcleos
E, para que el escritorio no use los núcleos P de los contenedores. Como opción desactivada por
defecto, confina además el workqueue writeback del kernel a un conjunto de CPU (entrada 35),
hasta que WP 4.2 decida si hace falta. Y lee el estado real del equipo, sin privilegios, para que
el registro de ejecución lo compare con lo pedido y lo registre.

Dos usos.

Como módulo, sin privilegios: read_state, requested_state y mismatches. Lo importan
measurement/harness.py y measurement/session.py. Todo lo que leen es legible por cualquier
usuario.

Como programa, con privilegios. La sesión lo lanza una sola vez con sudo, que pide la contraseña:

    sudo python3 -I measurement/host_config.py hold --session-pid <pid> [--writeback-cpus <lista>]

Lee el estado original, aplica la configuración y espera, sin consumir CPU, a una señal
(SIGTERM, SIGINT o SIGHUP) o a que termine el proceso de la sesión. Entonces revierte a los
valores originales y comprueba que quedaron. Así la configuración se revierte también si la
sesión falla, se interrumpe con Ctrl-C o muere: sudo reenvía al programa las señales que recibe
(man sudo, «Signal handling»), y la muerte de la sesión se detecta con un pidfd, incluso si fue
por SIGKILL.

    sudo python3 -I measurement/host_config.py restore --state '<json>'

restaura un estado guardado, por si el propio programa no hubiera podido revertir. La sesión
imprime este comando, con su estado original, al empezar. Todos los cambios son de tiempo de
ejecución: un reinicio del equipo también los deshace.

Con -I, Python no añade el directorio del programa a sys.path. Por eso el programa, que corre como
root, es autónomo: no importa nada del repositorio.

Sale con código 0 si aplicó y revirtió, o restauró, y el estado final es el original; con 1 si el
estado final no es el original; y con 2 si no pudo aplicar o los argumentos no son válidos.

Usa solo la biblioteca estándar de Python.
"""

import argparse
import json
import os
import re
import select
import signal
import subprocess
import sys

# Rutas relativas a la raíz del sistema de archivos. Las pruebas usan otra raíz.
CPU_DIR = "sys/devices/system/cpu"
PSTATE_STATUS = CPU_DIR + "/intel_pstate/status"
NO_TURBO = CPU_DIR + "/intel_pstate/no_turbo"
GOVERNOR_FILE = "cpufreq/scaling_governor"
EPP_FILE = "cpufreq/energy_performance_preference"
USER_SLICE = "sys/fs/cgroup/user.slice"
WRITEBACK_CPUMASK = "sys/devices/virtual/workqueue/writeback/cpumask"

# Lo que se pide durante una sesión (entrada 31).
PSTATE_MODE = "active"
GOVERNOR = "performance"
NO_TURBO_ON = "1"
DESKTOP_CPUS = "16-19"

STOP_SIGNALS = (signal.SIGTERM, signal.SIGINT, signal.SIGHUP)
CPU_NAME = re.compile(r"cpu[0-9]+")
CPU_LIST = re.compile(r"[0-9]+(-[0-9]+)?(,[0-9]+(-[0-9]+)?)*")

NAME = "host_config"


class ConfigError(Exception):
    """No se pudo aplicar la configuración, o los argumentos no son válidos. Código 2."""


def parse_cpu_list(text):
    """Conjunto de CPU de una lista como «16-19» o «0-1,4». La cadena vacía es el vacío."""
    text = text.strip()
    if not text:
        return set()
    if not CPU_LIST.fullmatch(text):
        raise ValueError(f"lista de CPU no válida: {text!r}")
    cpus = set()
    for part in text.split(","):
        first, _, last = part.partition("-")
        cpus.update(range(int(first), int(last or first) + 1))
    return cpus


def format_cpu_list(cpus):
    """Lista de CPU en el formato del kernel: rangos unidos por comas."""
    ranges = []
    for cpu in sorted(cpus):
        if ranges and cpu == ranges[-1][1] + 1:
            ranges[-1][1] = cpu
        else:
            ranges.append([cpu, cpu])
    return ",".join(str(a) if a == b else f"{a}-{b}" for a, b in ranges)


def cpus_to_mask(cpus):
    """Máscara hexadecimal, sin prefijo, como la que escribe y lee el kernel."""
    return format(sum(1 << cpu for cpu in cpus), "x")


def mask_to_cpus(mask):
    """Conjunto de CPU de una máscara hexadecimal; el kernel separa grupos de 32 bits con comas."""
    value = int(mask.replace(",", "").strip() or "0", 16)
    return {bit for bit in range(value.bit_length()) if value >> bit & 1}


def _path(root, rel):
    return os.path.join(root, rel)


def _read(root, rel):
    with open(_path(root, rel)) as f:
        return f.read().strip()


def _read_optional(root, rel):
    try:
        return _read(root, rel)
    except OSError:
        return None


def cpus_with_governor(root="/"):
    """Nombres de las CPU con regulador (cpu0, cpu1, ...), en orden numérico."""
    names = [n for n in os.listdir(_path(root, CPU_DIR))
             if CPU_NAME.fullmatch(n)
             and os.path.exists(_path(root, f"{CPU_DIR}/{n}/{GOVERNOR_FILE}"))]
    return sorted(names, key=lambda n: int(n[3:]))


def read_allowed_cpus(systemctl="systemctl"):
    """AllowedCPUs de user.slice según systemd: la configuración, no el efecto."""
    result = subprocess.run([systemctl, "show", "user.slice", "-p", "AllowedCPUs", "--value"],
                            capture_output=True, text=True, check=True)
    return result.stdout.strip()


def read_state(root="/", systemctl="systemctl"):
    """Estado real del equipo, leído de sysfs, del cgroup de user.slice y de systemd.

    El efecto del confinamiento es cpuset.cpus.effective de user.slice; AllowedCPUs, de systemd,
    es lo configurado, y es el valor que se restaura al revertir.
    """
    cpus = cpus_with_governor(root)
    return {
        "intel_pstate_status": _read_optional(root, PSTATE_STATUS),
        "governors": {cpu: _read(root, f"{CPU_DIR}/{cpu}/{GOVERNOR_FILE}") for cpu in cpus},
        "energy_performance_preference": {
            cpu: _read_optional(root, f"{CPU_DIR}/{cpu}/{EPP_FILE}") for cpu in cpus},
        "no_turbo": _read_optional(root, NO_TURBO),
        "user_slice_allowed_cpus": read_allowed_cpus(systemctl),
        "user_slice_cpuset_cpus": _read_optional(root, f"{USER_SLICE}/cpuset.cpus"),
        "user_slice_cpuset_cpus_effective": _read_optional(
            root, f"{USER_SLICE}/cpuset.cpus.effective"),
        "writeback_cpumask": _read_optional(root, WRITEBACK_CPUMASK),
    }


def requested_state(writeback_cpus=None):
    """Lo que se pide durante una sesión. writeback_cpus es una lista de CPU, o None."""
    if writeback_cpus is not None:
        if not parse_cpu_list(writeback_cpus):
            raise ValueError("la lista de CPU del writeback no puede estar vacía")
        writeback_cpus = format_cpu_list(parse_cpu_list(writeback_cpus))
    return {
        "intel_pstate_status": PSTATE_MODE,
        "governor": GOVERNOR,
        "no_turbo": NO_TURBO_ON,
        "user_slice_cpus": DESKTOP_CPUS,
        "writeback_cpus": writeback_cpus,
    }


def mismatches(state, requested):
    """Diferencias entre el estado real y lo pedido, como frases; vacía si coinciden."""
    found = []
    if state["intel_pstate_status"] != requested["intel_pstate_status"]:
        found.append(f"intel_pstate en modo {state['intel_pstate_status']!r}, no "
                     f"{requested['intel_pstate_status']!r}")
    other = {cpu: g for cpu, g in state["governors"].items() if g != requested["governor"]}
    if not state["governors"]:
        found.append("no hay ninguna CPU con regulador")
    elif other:
        shown = ", ".join(f"{cpu}={g}" for cpu, g in other.items())
        found.append(f"regulador distinto de {requested['governor']}: {shown}")
    if state["no_turbo"] != requested["no_turbo"]:
        found.append(f"no_turbo = {state['no_turbo']!r}, no {requested['no_turbo']!r}")
    effective = state["user_slice_cpuset_cpus_effective"]
    if effective is None or parse_cpu_list(effective) != parse_cpu_list(
            requested["user_slice_cpus"]):
        found.append(f"user.slice en las CPU {effective!r}, no {requested['user_slice_cpus']!r}")
    if requested["writeback_cpus"] is not None:
        mask = state["writeback_cpumask"]
        if mask is None or mask_to_cpus(mask) != parse_cpu_list(requested["writeback_cpus"]):
            found.append(f"writeback en la máscara {mask!r}, no en las CPU "
                         f"{requested['writeback_cpus']!r}")
    return found


def differences(state, original):
    """Diferencias entre el estado real y el original en lo que este programa cambia."""
    found = []
    for cpu, governor in original["governors"].items():
        if state["governors"].get(cpu) != governor:
            found.append(f"{cpu}: regulador {state['governors'].get(cpu)!r}, original "
                         f"{governor!r}")
    if state["no_turbo"] != original["no_turbo"]:
        found.append(f"no_turbo {state['no_turbo']!r}, original {original['no_turbo']!r}")
    if state["user_slice_allowed_cpus"] != original["user_slice_allowed_cpus"]:
        found.append(f"AllowedCPUs de user.slice {state['user_slice_allowed_cpus']!r}, original "
                     f"{original['user_slice_allowed_cpus']!r}")
    if (original.get("user_slice_cpuset_cpus_effective") is not None
            and state["user_slice_cpuset_cpus_effective"]
            != original["user_slice_cpuset_cpus_effective"]):
        found.append(f"user.slice en las CPU {state['user_slice_cpuset_cpus_effective']!r}, "
                     f"original {original['user_slice_cpuset_cpus_effective']!r}")
    if (original["writeback_cpumask"] is not None and state["writeback_cpumask"] is not None
            and mask_to_cpus(state["writeback_cpumask"])
            != mask_to_cpus(original["writeback_cpumask"])):
        found.append(f"máscara de writeback {state['writeback_cpumask']!r}, original "
                     f"{original['writeback_cpumask']!r}")
    return found


def restore_state(state):
    """Lo que hace falta de un estado para restaurarlo; es lo que imprime la sesión."""
    keys = ("governors", "no_turbo", "user_slice_allowed_cpus", "writeback_cpumask")
    return {key: state[key] for key in keys}


def _write(root, rel, value):
    with open(_path(root, rel), "w") as f:
        f.write(value)


def _set_allowed_cpus(value, systemctl):
    # --runtime: el cambio no sobrevive a un reinicio. Con el valor vacío, systemd restablece la
    # propiedad, y user.slice vuelve a heredar todas las CPU de su padre.
    subprocess.run([systemctl, "set-property", "--runtime", "user.slice", f"AllowedCPUs={value}"],
                   check=True, capture_output=True, text=True)


def apply(requested, root="/", systemctl="systemctl"):
    """Aplica lo pedido. Lanza OSError o CalledProcessError si algo falla."""
    for cpu in cpus_with_governor(root):
        _write(root, f"{CPU_DIR}/{cpu}/{GOVERNOR_FILE}", requested["governor"])
    _write(root, NO_TURBO, requested["no_turbo"])
    _set_allowed_cpus(requested["user_slice_cpus"], systemctl)
    if requested["writeback_cpus"] is not None:
        _write(root, WRITEBACK_CPUMASK, cpus_to_mask(parse_cpu_list(requested["writeback_cpus"])))


def revert(original, writeback_changed, root="/", systemctl="systemctl"):
    """Vuelve a los valores originales. Intenta cada uno aunque falle otro; devuelve los errores."""
    errors = []

    def attempt(what, action):
        try:
            action()
        except (OSError, subprocess.CalledProcessError) as e:
            detail = e.stderr.strip() if isinstance(e, subprocess.CalledProcessError) else e
            errors.append(f"{what}: {detail}")

    for cpu, governor in original["governors"].items():
        attempt(f"regulador de {cpu}",
                lambda cpu=cpu, governor=governor: _write(
                    root, f"{CPU_DIR}/{cpu}/{GOVERNOR_FILE}", governor))
    attempt("no_turbo", lambda: _write(root, NO_TURBO, original["no_turbo"]))
    attempt("AllowedCPUs de user.slice",
            lambda: _set_allowed_cpus(original["user_slice_allowed_cpus"], systemctl))
    if writeback_changed and original["writeback_cpumask"] is not None:
        attempt("máscara de writeback",
                lambda: _write(root, WRITEBACK_CPUMASK, original["writeback_cpumask"]))
    return errors


def report(message):
    # A la salida de errores, que con sudo va a la terminal del usuario.
    print(f"{NAME}: {message}", file=sys.stderr, flush=True)


def finish_revert(original, writeback_changed, root, systemctl):
    """Revierte, relee el estado y comprueba que es el original. Devuelve el código de salida."""
    errors = revert(original, writeback_changed, root, systemctl)
    for error in errors:
        report(f"error al revertir: {error}")
    try:
        found = differences(read_state(root, systemctl), original)
    except (OSError, subprocess.CalledProcessError) as e:
        found = [f"no se pudo releer el estado: {e}"]
    for item in found:
        report(f"tras revertir: {item}")
    if errors or found:
        report("la configuración NO quedó revertida del todo")
        return 1
    report("configuración revertida; el estado es el original")
    return 0


def hold(session_pid, writeback_cpus, root="/", systemctl="systemctl"):
    """Aplica, espera a una señal o a la muerte de la sesión, y revierte."""
    received = []

    # Las señales se atienden con un manejador que solo anota la señal, y con un descriptor de
    # aviso que despierta la espera. Se instalan antes de aplicar: una señal que llegue mientras
    # se aplica deja la configuración aplicada y se revierte en cuanto termina la aplicación.
    wake_read, wake_write = os.pipe()
    os.set_blocking(wake_write, False)
    signal.set_wakeup_fd(wake_write)
    for sig in STOP_SIGNALS:
        signal.signal(sig, lambda signum, frame: received.append(signum))

    try:
        session = os.pidfd_open(session_pid)
    except ProcessLookupError:
        report(f"no existe el proceso de la sesión, {session_pid}: no se aplica nada")
        return 2
    requested = requested_state(writeback_cpus)
    original = read_state(root, systemctl)
    report("estado original: " + json.dumps(restore_state(original), sort_keys=True))

    try:
        apply(requested, root, systemctl)
    except (OSError, subprocess.CalledProcessError) as e:
        detail = e.stderr.strip() if isinstance(e, subprocess.CalledProcessError) else e
        report(f"no se pudo aplicar la configuración: {detail}")
        finish_revert(original, writeback_cpus is not None, root, systemctl)
        return 2
    report("configuración aplicada: regulador " + requested["governor"] + ", no_turbo "
           + requested["no_turbo"] + ", user.slice en las CPU " + requested["user_slice_cpus"]
           + ("" if writeback_cpus is None else f", writeback en las CPU {writeback_cpus}"))

    reason = None
    while not received:
        ready, _, _ = select.select([session, wake_read], [], [])
        if session in ready:
            reason = "terminó el proceso de la sesión"
            break
        os.read(wake_read, 64)
    if received:
        reason = f"señal {signal.Signals(received[0]).name}"
    report(f"{reason}: revierto")
    return finish_revert(original, writeback_cpus is not None, root, systemctl)


def parse_args(argv):
    parser = argparse.ArgumentParser(
        prog="host_config.py",
        description="Aplica y revierte la configuración del equipo durante una sesión de "
                    "medición.")
    # Solo para las pruebas: otra raíz del sistema de archivos y otro systemctl.
    parser.add_argument("--root", default="/", help=argparse.SUPPRESS)
    parser.add_argument("--systemctl", default="systemctl", help=argparse.SUPPRESS)
    commands = parser.add_subparsers(dest="command", required=True)
    hold_parser = commands.add_parser("hold", help="aplica, espera y revierte")
    hold_parser.add_argument("--session-pid", type=int, required=True)
    hold_parser.add_argument("--writeback-cpus", default=None)
    restore_parser = commands.add_parser("restore", help="restaura un estado guardado")
    restore_parser.add_argument("--state", required=True,
                                help="JSON con governors, no_turbo, user_slice_allowed_cpus y "
                                     "writeback_cpumask")
    return parser.parse_args(argv)


def main(argv):
    args = parse_args(argv)
    if args.root == "/" and os.geteuid() != 0:
        report("hace falta ejecutarlo como root (con sudo)")
        return 2
    if args.command == "hold":
        if args.writeback_cpus is not None:
            try:
                requested_state(args.writeback_cpus)
            except ValueError as e:
                report(str(e))
                return 2
        return hold(args.session_pid, args.writeback_cpus, args.root, args.systemctl)
    try:
        state = json.loads(args.state)
        original = {key: state[key] for key in
                    ("governors", "no_turbo", "user_slice_allowed_cpus", "writeback_cpumask")}
        if not isinstance(original["governors"], dict) or not all(
                CPU_NAME.fullmatch(cpu) for cpu in original["governors"]):
            raise ValueError("governors debe ser un objeto {cpuN: regulador}")
    except (ValueError, KeyError, TypeError) as e:
        report(f"estado no válido: {e}")
        return 2
    original["user_slice_cpuset_cpus_effective"] = None
    return finish_revert(original, True, args.root, args.systemctl)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
