#!/usr/bin/env python3
"""Sesión de medición: una lista de corridas, en el orden dado (tareas 4.1.12 y 4.2.1).

Recibe una lista de corridas y llama al registro de ejecución (measurement/harness.py) una vez
por cada una, en el orden del archivo. El orden aleatorio no se genera aquí: lo trae la lista
(WP 5.3).

Uso:
    python3 measurement/session.py <serie> <lista.csv>

La lista es un CSV con la cabecera

    version,concurrencia,payload,replica,posicion,calentamiento_s,medicion_s,cierre_s,captura

y una corrida por fila, todos los campos obligatorios, precedida opcionalmente de líneas de
metadatos «# clave: valor» —la semilla de measurement/make_run_list.py, la lista de origen de
measurement/remaining_runs.py—, que se copian a los metadatos de cada corrida (tarea 5.3.1).
payload es el nivel de payload: pequeno, mediano o grande. captura es «si» o «no»: si la corrida
levanta el lector de cgroups y Prometheus (measurement/harness.py, modo sin captura). No tiene
valor por defecto, y una lista con la cabecera anterior a la tarea 4.2.1, sin esa columna, se
rechaza entera. La serie forma parte del id de cada corrida, y sus corridas se registran en
runs/<serie>/corridas.csv. Una serie admite varias sesiones, cada una con su lista, siempre que
ninguno de sus ids esté ya registrado; el id lleva la posición, de modo que basta con que las
posiciones no se repitan. Es lo que permite, tras una sesión detenida, seguir en la misma serie con
la lista de las corridas restantes (measurement/remaining_runs.py).

Secuencia:
 1. Valida la lista entera, comprueba que la serie puede usar su registro —no existe el registro
    antiguo, runs/corridas.csv, ni una carpeta runs/<serie>/ que no lo contenga— y que ninguno de
    los ids de la lista existe en él ni como carpeta.
 2. Comprueba que no hay en marcha ningún contenedor ajeno al sistema, que correría fuera del
    confinamiento, y la procedencia de las imágenes de las versiones de la lista: árbol limpio,
    etiqueta de revisión, atestación, suma de domain. Antes de pedir la contraseña, de modo que
    un rechazo no toca el equipo. El registro de ejecución repite las dos comprobaciones antes de
    cada corrida.
 3. Aplica la configuración del equipo de la entrada 31 —regulador performance, no_turbo = 1,
    user.slice y el workqueue writeback del kernel en las CPU 16-19— con
    measurement/host_config.py, lanzado una sola vez con sudo, que pide la contraseña en la
    terminal. Espera a que el estado real coincida con lo pedido. Imprime antes el comando para
    restaurar a mano el estado original.
 4. Ejecuta las corridas. Una corrida inválida no detiene la sesión; un fallo del equipo o de
    la procedencia, una corrida abortada o una interrupción, sí.
 5. Revierte la configuración, también si algo falla o se interrumpe, y comprueba que el estado
    real vuelve a ser el original.

Ctrl-C detiene la sesión: la corrida en curso se registra como interrumpida, el despliegue se
baja y la configuración se revierte. sudo reenvía la señal al programa de configuración, que
revierte en cuanto la recibe; y si la sesión muriera sin poder avisarle, revierte al detectarlo.

Sale con 0 si ejecutó todas las corridas, válidas o no; con 1 si se detuvo por un fallo o no
pudo empezar; y con 130 si se interrumpió.

Usa solo la biblioteca estándar de Python.
"""

import argparse
import json
import os
import signal
import subprocess
import sys
import time

import harness
import host_config
import provenance
import run_record
from harness import REPO, HarnessContext, Interrupted, SignalGuard

HOST_CONFIG = REPO / "measurement" / "host_config.py"
APPLY_TIMEOUT_S = 300
REVERT_TIMEOUT_S = 60


def say(text):
    print(f"[sesión] {text}", flush=True)


def wait_state(predicate, helper, timeout):
    """Espera a que el estado real del equipo cumpla predicate mientras el ayudante siga vivo."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        state = host_config.read_state()
        if predicate(state):
            return state
        if helper is not None and helper.poll() is not None:
            return None
        time.sleep(0.5)
    return None


def start_helper():
    """Lanza host_config.py con sudo, en el grupo de procesos de la terminal: sudo necesita la
    terminal para pedir la contraseña, y así un Ctrl-C le llega.

    La entrada estándar es /dev/null. sudo pide la contraseña por /dev/tty, no por la entrada
    estándar; y con use_pty, si la entrada estándar es la terminal, sudo la pone en modo crudo
    mientras vive el programa, y los saltos de línea de la sesión dejan de volver al principio de
    la línea. El programa no lee su entrada."""
    args = ["sudo", "python3", "-I", str(HOST_CONFIG), "hold", "--session-pid", str(os.getpid())]
    return subprocess.Popen(args, stdin=subprocess.DEVNULL)


def stop_helper(helper):
    """Pide al ayudante que revierta (SIGTERM, que sudo reenvía) y espera a que termine."""
    if helper.poll() is None:
        try:
            helper.send_signal(signal.SIGTERM)
        except PermissionError:
            say("no se pudo enviar SIGTERM a sudo; el ayudante revertirá al terminar la sesión")
            return None
    try:
        return helper.wait(timeout=REVERT_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        return None


def parse_args(argv):
    parser = argparse.ArgumentParser(prog="session.py",
                                     description="Ejecuta una lista de corridas.")
    parser.add_argument("series", metavar="serie")
    parser.add_argument("run_list", metavar="lista.csv")
    return parser.parse_args(argv)


def main(argv):
    args = parse_args(argv)
    guard = SignalGuard()
    guard.install()
    try:
        runs = run_record.parse_run_list(args.run_list, args.series)
        list_meta = run_record.list_metadata(args.run_list)
        requested = host_config.requested_state()
    except (OSError, ValueError) as e:
        say(f"lista no válida: {e}")
        return 1
    list_sha256 = harness.file_sha256(args.run_list)

    helper = None
    initial = None
    code = 0
    try:
        with harness.runs_lock():
            registry = harness.series_registry(args.series)
            existing = run_record.recorded_ids(registry)
            taken = [p.run_id for p in runs
                     if p.run_id in existing or (harness.RUNS_DIR / p.run_id).exists()]
            if taken:
                raise harness.HarnessError("ya existen las corridas " + ", ".join(taken))

            harness.check_no_foreign_containers()
            head = provenance.git_head(REPO)
            ctx = HarnessContext(requested=requested, guard=guard)
            for version in sorted({p.version for p in runs}):
                say(f"comprobando las imágenes de {version} (atestación y suma de domain)")
                if provenance.git_changes(REPO):
                    raise provenance.ProvenanceError("el árbol de trabajo no está limpio")
                provenance.check_version(version, head, ctx.cache)
            say(f"{len(runs)} corridas de la serie {args.series}, revisión {head}")

            initial = host_config.read_state()
            if initial["intel_pstate_status"] != host_config.PSTATE_MODE:
                raise harness.HostError(f"intel_pstate no está en modo {host_config.PSTATE_MODE}")
            if initial["writeback_cpumask"] is None:
                raise harness.HostError(f"no existe /{host_config.WRITEBACK_CPUMASK}: no se puede "
                                        f"confinar el writeback")
            restore = json.dumps(host_config.restore_state(initial), separators=(",", ":"))
            say("si la configuración del equipo no se revirtiera, restáurala con:")
            print(f"  sudo python3 -I {HOST_CONFIG} restore --state '{restore}'", flush=True)
            say("aplico la configuración del equipo; sudo pedirá la contraseña")
            helper = start_helper()
            if wait_state(lambda s: not host_config.mismatches(s, requested), helper,
                          APPLY_TIMEOUT_S) is None:
                raise harness.HostError("la configuración del equipo no llegó a aplicarse")
            say("configuración del equipo aplicada")

            for number, params in enumerate(runs, start=1):
                ctx.session = {"serie": args.series, "lista": os.path.abspath(args.run_list),
                               "lista_sha256": list_sha256, "lista_metadatos": list_meta,
                               "fila": number,
                               "corridas_en_la_lista": len(runs)}
                say(f"corrida {number} de {len(runs)}: {params.run_id}, captura "
                    f"{params.capture}")
                result = harness.run(params, ctx)
                state = "válida" if result.valid else "NO válida: " + "; ".join(result.causes)
                say(f"{params.run_id}: {result.outcome}, {state}")
                if result.stop_reason:
                    say(f"detengo la sesión: {result.stop_reason}")
                    code = 1
                    break
    except Interrupted as e:
        say(f"sesión interrumpida por {e}")
        code = 130
    except (harness.HarnessError, provenance.ProvenanceError, ValueError) as e:
        say(f"detengo la sesión: {e}")
        code = 1
    finally:
        with guard.shield():
            if helper is not None:
                say("revierto la configuración del equipo")
                helper_code = stop_helper(helper)
                final = wait_state(
                    lambda s: not host_config.differences(s, initial), None, REVERT_TIMEOUT_S)
                if final is None:
                    left = host_config.differences(host_config.read_state(), initial)
                    say("la configuración NO quedó revertida: " + "; ".join(left))
                    code = code or 1
                else:
                    say(f"configuración revertida; el estado es el original (código del "
                        f"ayudante: {helper_code})")
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
