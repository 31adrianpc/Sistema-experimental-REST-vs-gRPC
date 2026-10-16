#!/usr/bin/env python3
"""Lector de cgroups del sistema experimental (tarea 4.1.11).

Es el observador del punto P3 del anexo H (H.3 y H.4): lee, desde fuera de los procesos
medidos y sin modificarlos, los contadores que el kernel mantiene para cada contenedor en su
grupo de control (cgroup v2).

Qué lee. Cada segundo, en una sola pasada, tres archivos del cgroup de cada contenedor
observado: cpu.stat, memory.stat y memory.current. Los copia completos y sin procesar, sin
filtrar campos, a contenedores_<corrida>.csv, en formato largo: una fila por campo de un
archivo de un contenedor en una pasada (H.5.3). No calcula nada. La CPU se obtiene en el
análisis como diferencia entre lecturas, y la memoria, como suma de campos de memory.stat
(entrada 18 de docs/decisiones-pendientes.md): Jain recomienda dejar el observador tan simple
como sea posible y llevar la complejidad al análisis.

Uso:
    reader.py <id_corrida> <directorio_de_salida> <nombre>=<id_de_contenedor> ...

Cada contenedor se identifica por su id completo, de 64 caracteres hexadecimales, y lleva el
nombre de su servicio, que es el que se escribe en la columna contenedor. El lector se añade a
sí mismo con el nombre cgroup-reader, el de su servicio de Compose, y localiza su propio cgroup
en /proc/self/cgroup.

Acceso a los cgroups. El contenedor del lector se crea con el espacio de nombres de cgroup del
equipo (cgroup: host en Compose). Docker monta entonces en /sys/fs/cgroup la jerarquía completa
del equipo, en solo lectura, y /proc/self/cgroup da la ruta del propio cgroup dentro de ella.
No hace falta el socket de Docker, ni modo privilegiado, ni capacidades añadidas.

Salida, en el directorio indicado:
    contenedores_<corrida>.csv  id_corrida, t_us, contenedor, archivo, campo, valor
    incidencias_<corrida>.csv   id_corrida, t_us, contenedor, tipo, detalle

Los dos archivos se crean al arrancar, con su cabecera, y el lector no arranca si ya existen,
para no sobrescribir nunca una corrida anterior. Ante SIGTERM o SIGINT, termina la pasada en
curso, cierra los archivos y sale con código 0.

Usa solo la biblioteca estándar de Python.
"""

import argparse
import csv
import os
import re
import signal
import sys
import time

CGROUP_ROOT = "/sys/fs/cgroup"

# Con el driver de cgroups systemd, que es el de Docker en el equipo de medición, el cgroup de
# cada contenedor es system.slice/docker-<id completo>.scope (verificacion-cgroups-r3.md, §2).
CONTAINER_CGROUP = CGROUP_ROOT + "/system.slice/docker-{}.scope"

SELF_NAME = "cgroup-reader"

# Los tres archivos que se copian, en el orden en que se leen. memory.stat y memory.current
# van seguidos, para que la suma de componentes de la entrada 18 y el total que se compara con
# ella se lean lo más cerca posible en el tiempo.
FILES = ("cpu.stat", "memory.stat", "memory.current")

# memory.current tiene un único valor y ningún nombre de campo; se escribe con este.
CURRENT_FIELD = "current"

# Intervalo de muestreo de H.5.1, provisional: se amplía si la sobrecarga medida en R4 supera
# el 5 %.
INTERVAL_S = 1

STOP_SIGNALS = {signal.SIGTERM, signal.SIGINT}

CONTAINERS_HEADER = ("id_corrida", "t_us", "contenedor", "archivo", "campo", "valor")
INCIDENTS_HEADER = ("id_corrida", "t_us", "contenedor", "tipo", "detalle")

# El id de corrida forma parte de los nombres de archivo: solo letras, dígitos, punto, guion
# y guion bajo.
RUN_ID_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
NAME_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
CONTAINER_ID_PATTERN = re.compile(r"[0-9a-f]{64}")
VALUE_PATTERN = re.compile(r"[0-9]+")


class StartupError(Exception):
    """Error de configuración detectado antes de la primera pasada."""


def parse_args(argv):
    parser = argparse.ArgumentParser(
        prog="reader.py",
        description="Copia cpu.stat, memory.stat y memory.current de cada contenedor, "
                    "cada segundo, a contenedores_<corrida>.csv.")
    parser.add_argument("run_id", metavar="id_corrida")
    parser.add_argument("out_dir", metavar="directorio_de_salida")
    parser.add_argument("containers", metavar="nombre=id_de_contenedor", nargs="+")
    return parser.parse_args(argv)


def own_cgroup():
    """Ruta del cgroup del propio lector, a partir de /proc/self/cgroup."""
    with open("/proc/self/cgroup") as f:
        for line in f:
            hierarchy, controllers, path = line.rstrip("\n").split(":", 2)
            if hierarchy == "0" and controllers == "":
                # Con el espacio de nombres de cgroup propio del contenedor, la ruta es la
                # raíz del espacio de nombres, y la jerarquía del equipo no es visible.
                if path == "/":
                    raise StartupError(
                        "el lector no ve la jerarquía de cgroups del equipo: el contenedor "
                        "debe crearse con el espacio de nombres de cgroup del equipo "
                        "(cgroup: host)")
                return CGROUP_ROOT + path
    raise StartupError("/proc/self/cgroup no tiene la entrada de cgroup v2")


def build_targets(run_id, pairs):
    """Lista de (nombre, ruta del cgroup), en el orden recibido y con el lector al final."""
    if not RUN_ID_PATTERN.fullmatch(run_id):
        raise StartupError(f"id de corrida no válido: {run_id!r}")
    targets = []
    names = {SELF_NAME}
    for pair in pairs:
        name, sep, container_id = pair.partition("=")
        if not sep or not NAME_PATTERN.fullmatch(name):
            raise StartupError(f"se esperaba nombre=id_de_contenedor: {pair!r}")
        if not CONTAINER_ID_PATTERN.fullmatch(container_id):
            raise StartupError(
                f"{name}: el id de contenedor debe ser el completo, de 64 caracteres "
                f"hexadecimales: {container_id!r}")
        if name in names:
            raise StartupError(f"nombre de contenedor repetido o reservado: {name}")
        names.add(name)
        targets.append((name, CONTAINER_CGROUP.format(container_id)))
    targets.append((SELF_NAME, own_cgroup()))
    return targets


def parse(file_name, text):
    """Pares (campo, valor) de un archivo del cgroup, tal como los escribe el kernel.

    Lanza ValueError si el contenido no tiene la forma esperada: una línea «campo valor» por
    campo en cpu.stat y memory.stat, y un único valor en memory.current, siempre enteros no
    negativos.
    """
    if file_name == "memory.current":
        pairs = [(CURRENT_FIELD, text.strip())]
    else:
        pairs = []
        for line in text.splitlines():
            parts = line.split(" ")
            if len(parts) != 2:
                raise ValueError(f"{file_name}: línea inesperada: {line!r}")
            pairs.append((parts[0], parts[1]))
    for field, value in pairs:
        if not VALUE_PATTERN.fullmatch(value):
            raise ValueError(f"{file_name}: valor no entero en {field}: {value!r}")
    return pairs


def read_container(path):
    """Filas (archivo, campo, valor) de los tres archivos de un contenedor.

    Lanza OSError si alguno no puede leerse, y ValueError si alguno tiene una forma inesperada.
    """
    readings = []
    for file_name in FILES:
        with open(os.path.join(path, file_name)) as f:
            text = f.read()
        for field, value in parse(file_name, text):
            readings.append((file_name, field, value))
    return readings


def check_readable(targets):
    """Lee una vez cada contenedor antes de la primera pasada, sin escribir nada."""
    for name, path in targets:
        try:
            read_container(path)
        except OSError as e:
            raise StartupError(f"{name}: no se puede leer su cgroup: {e}") from e
        except ValueError as e:
            raise StartupError(f"{name}: {e}") from e


def run(run_id, out_dir, targets):
    data_path = os.path.join(out_dir, f"contenedores_{run_id}.csv")
    incidents_path = os.path.join(out_dir, f"incidencias_{run_id}.csv")
    try:
        data_file = open(data_path, "x", newline="")
        incidents_file = open(incidents_path, "x", newline="")
    except OSError as e:
        raise StartupError(f"no se puede crear el archivo de salida: {e}") from e

    with data_file, incidents_file:
        data = csv.writer(data_file, lineterminator="\n")
        incidents = csv.writer(incidents_file, lineterminator="\n")
        data.writerow(CONTAINERS_HEADER)
        incidents.writerow(INCIDENTS_HEADER)
        data_file.flush()
        incidents_file.flush()

        active = dict(targets)
        print(f"{SELF_NAME}: corrida {run_id}, {len(active)} contenedores: "
              f"{', '.join(active)}", file=sys.stderr)

        # Horario fijo. La pasada k empieza en el instante inicial más k intervalos, medidos
        # con el reloj monotónico, que no se altera si se ajusta la hora del equipo. «Leer y
        # luego esperar 1 s» sumaría al intervalo la duración de cada pasada: las lecturas se
        # irían retrasando y dejarían de estar equiespaciadas. Con lecturas equiespaciadas, el
        # promedio simple de la memoria es una media temporal (H.5.1), y el número de lecturas
        # de una corrida es el que fija la regla de registros esperados (H.5.4).
        start = time.monotonic()
        k = 0
        passes = 0
        while True:
            pass_start = time.monotonic()

            # Una sola marca de tiempo por pasada: el reloj de pared al empezarla. Todas las
            # filas de la pasada la comparten, de modo que los valores de todos los
            # contenedores quedan asignados al mismo instante, como exige H.4, y los
            # componentes de memory.stat que suma la entrada 18 provienen de una misma lectura.
            # Es el reloj de pared, y no el monotónico, porque es el que comparten los tres
            # observadores (H.4): permite alinear estas filas con las de k6 y Prometheus. En
            # microsegundos desde el 1 de enero de 1970 (UTC), como fija H.5.3.
            t_us = time.time_ns() // 1000

            rows = []
            new_incidents = []
            for name, path in list(active.items()):
                try:
                    readings = read_container(path)
                except OSError as e:
                    # Contenedor desaparecido. El lector no se detiene: anota la incidencia,
                    # deja de leer ese contenedor y sigue con los demás. Las filas de ese
                    # contenedor en esta pasada no se escriben, ni siquiera las de los
                    # archivos que sí pudo leer, para que cada pasada tenga de cada contenedor
                    # sus tres archivos o ninguno. Las lecturas que faltan las detecta la
                    # regla de H.5.4.
                    del active[name]
                    new_incidents.append(
                        (run_id, t_us, name, "contenedor_desaparecido",
                         f"{e.strerror}: {e.filename}"))
                    continue
                except ValueError as e:
                    # Contenido con una forma inesperada: tampoco se escriben las filas de
                    # este contenedor en esta pasada, pero se sigue leyendo en las siguientes.
                    new_incidents.append((run_id, t_us, name, "formato_inesperado", str(e)))
                    continue
                for file_name, field, value in readings:
                    rows.append((run_id, t_us, name, file_name, field, value))

            # Las filas de cada pasada se escriben y se vacían al archivo al terminarla, sin
            # esperar al cierre: si el lector muere, se conservan todas las pasadas completas.
            # No se fuerza la escritura a disco (fsync): basta con que los datos estén en el
            # kernel, y así ninguna pasada espera al disco.
            data.writerows(rows)
            data_file.flush()
            passes += 1

            # Si la pasada no cabe en su intervalo, se salta el instante siguiente —y los que
            # hayan pasado ya— y se anota la incidencia, en lugar de empezar tarde la pasada
            # siguiente: así ninguna pasada se desplaza del horario.
            k += 1
            now = time.monotonic()
            if now >= start + k * INTERVAL_S:
                next_k = int((now - start) // INTERVAL_S) + 1
                delay_ms = (pass_start - (start + (k - 1) * INTERVAL_S)) * 1000
                duration_ms = (now - pass_start) * 1000
                new_incidents.append(
                    (run_id, t_us, SELF_NAME, "pasada_excedida",
                     f"empezó con {delay_ms:.1f} ms de retraso y duró {duration_ms:.1f} ms; "
                     f"instantes omitidos: {next_k - k}"))
                k = next_k

            if new_incidents:
                incidents.writerows(new_incidents)
                incidents_file.flush()

            # Señales de parada. SIGTERM, que envía docker stop, y SIGINT están bloqueadas
            # durante todo el programa y solo se atienden aquí, en la espera entre pasadas.
            # Una señal que llega a mitad de una pasada queda pendiente: la pasada termina,
            # sus filas se escriben, y esta espera la recoge de inmediato.
            timeout = start + k * INTERVAL_S - time.monotonic()
            if signal.sigtimedwait(STOP_SIGNALS, max(timeout, 0)) is not None:
                break

    print(f"{SELF_NAME}: detenido tras {passes} pasadas", file=sys.stderr)
    return 0


def main(argv):
    # Se bloquean antes que nada, para que una señal recibida durante el arranque también
    # quede pendiente y no interrumpa el programa a medias.
    signal.pthread_sigmask(signal.SIG_BLOCK, STOP_SIGNALS)
    args = parse_args(argv)
    try:
        targets = build_targets(args.run_id, args.containers)
        check_readable(targets)
        return run(args.run_id, args.out_dir, targets)
    except StartupError as e:
        print(f"{SELF_NAME}: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
