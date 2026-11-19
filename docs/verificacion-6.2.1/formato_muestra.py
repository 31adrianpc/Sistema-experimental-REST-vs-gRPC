#!/usr/bin/env python3
"""Las pasadas del lector se aceptan hasta una pasada (1 s ± 50 ms) fuera de
[t_inicio_us, t_fin_us], la tolerancia de bordes de H.5.4, y se cuentan aparte.

Tarea 6.2.1, bloque 1.2: tipos de los tres CSV de H.5.3 en una muestra de 18 corridas, la de
menor posición de cada celda (versión, N, payload). Lee todas las filas de cada archivo de la
muestra. Solo lectura."""
import csv, sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

RUNS = Path(sys.argv[1])
with open(RUNS / "r6" / "corridas.csv", newline="") as f:
    rows = list(csv.DictReader(f))
first = {}
for r in sorted(rows, key=lambda r: int(r["posicion"])):
    first.setdefault((r["version"], int(r["concurrencia"]), r["payload"]), r)
sample = sorted(first.values(), key=lambda r: int(r["posicion"]))
print("muestra:", len(sample), "corridas:", ", ".join(f"p{int(r['posicion'])}" for r in sample))

def intval(s):
    if not s.isdigit(): raise ValueError(s)
    return int(s)

def dec(s):
    if "," in s or "e" in s.lower(): raise ValueError(s)
    return Decimal(s)

total_bad = 0
for r in sample:
    rid = r["id_corrida"]; d = RUNS / rid
    t0, t1 = int(r["t_inicio_us"]), int(r["t_fin_us"])
    bad = []
    # solicitudes: id (texto), t_inicio_us (entero, µs), duracion_ms (decimal), estado_http (entero)
    n = 0; decs = 0; tmin = tmax = None; dmax = Decimal(0)
    with open(d / f"solicitudes_{rid}.csv", newline="") as f:
        it = csv.reader(f); next(it)
        for row in it:
            n += 1
            try:
                ok = (len(row) == 4 and row[0] == rid)
                t = intval(row[1]); du = dec(row[2]); intval(row[3])
                decs += "." in row[2]
                ok = ok and t0 <= t <= t1 and du >= 0
                end_us = t + du * 1000
                ok = ok and end_us <= t1
                tmin = t if tmin is None else min(tmin, t); tmax = t if tmax is None else max(tmax, t)
                dmax = max(dmax, du)
            except (ValueError, InvalidOperation):
                ok = False
            if not ok: bad.append(("solicitudes", n, row))
    rows_ok = n == int(r["solicitudes_enviadas"])
    # contenedores: id, t_us (entero, µs), contenedor, archivo, campo (texto), valor (entero)
    nc = 0; passes = set(); cmin = cmax = None
    with open(d / f"contenedores_{rid}.csv", newline="") as f:
        it = csv.reader(f); next(it)
        for row in it:
            nc += 1
            try:
                t = intval(row[1]); intval(row[5])
                ok = len(row) == 6 and row[0] == rid and all(row[2:5]) and t0 - 1_050_000 <= t <= t1 + 1_050_000
                passes.add(t); cmin = t if cmin is None else min(cmin, t); cmax = t if cmax is None else max(cmax, t)
            except (ValueError, IndexError):
                ok = False
            if not ok: bad.append(("contenedores", nc, row))
    # orquestador: id, t_us (entero, µs), metrica, etiquetas (texto), valor (decimal)
    no = 0; reads = set(); odec = 0
    with open(d / f"orquestador_{rid}.csv", newline="") as f:
        it = csv.reader(f); next(it)
        for row in it:
            no += 1
            try:
                t = intval(row[1]); dec(row[4]); odec += "." in row[4]
                ok = len(row) == 5 and row[0] == rid and row[2] and row[3] and t0 <= t <= t1
                reads.add(t)
            except (ValueError, InvalidOperation, IndexError):
                ok = False
            if not ok: bad.append(("orquestador", no, row))
    total_bad += len(bad)
    print(f"{rid}: solicitudes {n} filas (= enviadas: {rows_ok}), {decs} con punto decimal, "
          f"t_inicio_us en [{(tmin - t0) / 1e6:.3f}, {(tmax - t0) / 1e6:.3f}] s desde t_inicio_us, "
          f"duracion_ms máx {dmax}; contenedores {nc} filas, {len(passes)} pasadas en "
          f"[{(cmin - t0) / 1e6:.3f}, {(cmax - t0) / 1e6:.3f}] s ({sum(t < t0 for t in passes)} antes de t_inicio_us, {sum(t > t1 for t in passes)} después de t_fin_us); orquestador {no} filas, "
          f"{len(reads)} lecturas, {odec} valores con punto; no conformes: {len(bad)}")
    for b in bad[:3]: print("   ", b)
print("total de filas no conformes en la muestra:", total_bad)
