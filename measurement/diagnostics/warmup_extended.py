#!/usr/bin/env python3
"""Diagnóstico extendido del calentamiento de una serie (tarea 5.3.1).

La regla oficial del calentamiento (H.5.2; measurement/analyze_series.py) evalúa el método de
eliminación de datos iniciales hasta l_max = 60 s, de modo que nunca da un codo mayor de 55 s:
un transitorio más largo sale «sin codo». Este diagnóstico no la sustituye ni la modifica: aplica
los mismos umbrales con l_max = longitud de la trayectoria − 60 s, para ver dónde acaba un
transitorio largo, como el de la serie v533, con 175 s de calentamiento.

Uso:
    python3 measurement/diagnostics/warmup_extended.py <serie> [--runs-dir <directorio>]

Construye las trayectorias igual que el análisis de la serie, con sus mismas funciones —
analyze_series.load_series, average_trajectories, deletion_curve y knee—: por celda (versión,
concurrencia y payload), con las corridas válidas con captura, el promedio segundo a segundo de
las réplicas del tiempo medio de respuesta y de la memoria de cada servicio. Para cada una:

- el codo extendido: la regla de analyze_series.knee —codo 0 si |rc| < 0,01 en todo [0, l_max];
  si no, el menor l con |rc(l_max) − rc(l)| ≤ máx(0,01 · |rc(l_max)|, 0,001), aceptado si
  l ≤ l_max − 5— sobre la curva rc(l) con l_max = longitud − EXTENDED_TAIL_S;
- rc(l) cada 10 s, de 0 a l_max;
- el codo de la regla oficial, tal como está, aplicada a los primeros OFFICIAL_LENGTH_S segundos
  de la trayectoria: los 55 s de calentamiento y los 60 s de medición de R5;
- los segundos promediados con menos réplicas, como en calentamiento.csv: las lecturas de memoria
  inconsistentes se excluyen igual que en el análisis de la serie.

Escribe en runs/<serie>/diagnostico_calentamiento/calentamiento_extendido.csv y no modifica nada
de lo leído. No es parte del análisis oficial de la serie.

Usa solo la biblioteca estándar de Python.
"""

import argparse
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import analyze_series as an  # noqa: E402

OUTPUT_DIR = "diagnostico_calentamiento"
OUTPUT_FILE = "calentamiento_extendido.csv"

# Lo que se deja sin eliminar al final de la trayectoria: l_max = longitud − EXTENDED_TAIL_S.
EXTENDED_TAIL_S = 60
# Longitud de la trayectoria de R5, calentamiento de 55 s y medición de 60 s, a la que se aplica
# la regla oficial para comparar.
OFFICIAL_LENGTH_S = 115
RC_STEP_S = 10


def extended_curve(trajectory):
    """Curva rc(l) del método de eliminación con l_max = longitud − EXTENDED_TAIL_S."""
    return an.deletion_curve(trajectory, l_max=len(trajectory) - EXTENDED_TAIL_S)


def extended_knee(trajectory):
    """Codo extendido de una trayectoria, con los umbrales de la regla oficial (an.knee)."""
    return an.knee([rc for _, _, rc in extended_curve(trajectory)])


def official_knee(trajectory):
    """Codo de la regla oficial aplicada a los primeros OFFICIAL_LENGTH_S segundos."""
    return an.knee([rc for _, _, rc in an.deletion_curve(trajectory[:OFFICIAL_LENGTH_S])])


def cells(runs):
    """Corridas por celda, con el criterio de analyze_series.warmup: válidas, con captura y con
    solicitudes; en cada celda, por réplica y posición."""
    groups = defaultdict(list)
    for run in runs:
        if run.capture == "si" and run.valid and run.requests:
            groups[run.cell()].append(run)
    for group in groups.values():
        group.sort(key=lambda r: (r.replica, r.position))
    return dict(sorted(groups.items()))


def diagnose(runs):
    """Filas del diagnóstico: una por celda y trayectoria."""
    rows = []
    for (version, concurrency, payload), group in cells(runs).items():
        for name in an.TRAJECTORIES:
            per_run = [an.run_trajectory(r, name) for r in group]
            averaged = an.average_trajectories(per_run)
            curve = extended_curve(averaged)
            rc = [value for _, _, value in curve]
            rows.append({
                "version": version, "concurrencia": concurrency, "payload": payload,
                "trayectoria": name, "replicas": len(group), "segundos": len(averaged),
                "segundos_con_menos_replicas": an.seconds_with_fewer_replicas(per_run),
                "l_max_extendido": len(curve) - 1, "codo_extendido": an.knee(rc),
                "codo_oficial_115": official_knee(averaged),
                "rc": {l: rc[l] for l in range(0, len(rc), RC_STEP_S)},
            })
    return rows


def write(rows, path):
    steps = sorted({l for row in rows for l in row["rc"]})
    header = ["version", "concurrencia", "payload", "trayectoria", "replicas", "segundos",
              "segundos_con_menos_replicas", "l_max_extendido", "codo_extendido",
              "codo_oficial_115"]
    header += [f"rc_l{l}" for l in steps]
    table = []
    for row in rows:
        table.append([row["version"], row["concurrencia"], row["payload"], row["trayectoria"],
                      row["replicas"], row["segundos"], row["segundos_con_menos_replicas"],
                      row["l_max_extendido"],
                      "sin codo" if row["codo_extendido"] is None else row["codo_extendido"],
                      "sin codo" if row["codo_oficial_115"] is None else row["codo_oficial_115"]]
                     + [an.fmt(row["rc"].get(l), 5) for l in steps])
    an.write_csv(path, header, table)


def parse_args(argv):
    parser = argparse.ArgumentParser(prog="warmup_extended.py",
                                     description="Diagnóstico extendido del calentamiento.")
    parser.add_argument("series", metavar="serie")
    parser.add_argument("--runs-dir", default=str(an.DEFAULT_RUNS_DIR), metavar="directorio")
    return parser.parse_args(argv)


def main(argv):
    args = parse_args(argv)
    if not an.run_record.LABEL_PATTERN.fullmatch(args.series):
        print(f"warmup_extended: serie no válida: {args.series!r}", file=sys.stderr)
        return 2
    try:
        runs = an.load_series(args.runs_dir, args.series)
    except (OSError, ValueError) as e:
        print(f"warmup_extended: {e}", file=sys.stderr)
        return 2
    rows = diagnose(runs)
    out_dir = Path(args.runs_dir) / args.series / OUTPUT_DIR
    out_dir.mkdir(exist_ok=True)
    write(rows, out_dir / OUTPUT_FILE)
    for row in rows:
        knee = row["codo_extendido"]
        print(f"{row['version']} c{row['concurrencia']} {row['payload']} {row['trayectoria']}: "
              f"codo extendido {'sin codo' if knee is None else f'{knee} s'} (l_max "
              f"{row['l_max_extendido']}); regla oficial sobre {OFFICIAL_LENGTH_S} s: "
              f"{'sin codo' if row['codo_oficial_115'] is None else row['codo_oficial_115']}")
    print(f"Archivo en {out_dir / OUTPUT_FILE}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
