#!/usr/bin/env python3
"""Tarea 6.2.1, bloque 1.1 y 1.2 (parte común): inventario de las corridas de la serie r6,
cabeceras de los tres CSV de H.5.3 y tipos de corridas.csv. Solo lectura."""
import csv, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path

RUNS = Path(sys.argv[1])
SERIE = "r6"
REG = RUNS / SERIE / "corridas.csv"

H = {"solicitudes": ["id_corrida", "t_inicio_us", "duracion_ms", "estado_http"],
     "contenedores": ["id_corrida", "t_us", "contenedor", "archivo", "campo", "valor"],
     "orquestador": ["id_corrida", "t_us", "metrica", "etiquetas", "valor"]}
CORRIDAS = ["id_corrida", "version", "concurrencia", "payload", "replica", "posicion",
            "t_inicio_us", "t_inicio_medicion_us", "t_fin_medicion_us", "t_fin_us",
            "revision", "suma_domain", "imagen", "kernel", "limite_cpu", "limite_memoria",
            "solicitudes_enviadas", "valida", "causa_invalidez"]
INT = re.compile(r"[0-9]+")
US16 = re.compile(r"[0-9]{16}")
HEX = lambda n: re.compile(f"[0-9a-f]{{{n}}}")

with open(REG, newline="") as f:
    rows = list(csv.reader(f))
header, data = rows[0], rows[1:]
print("corridas.csv: cabecera igual a H.5.3:", header == CORRIDAS, "· filas:", len(data))
problems = []
ids = []
for r in data:
    d = dict(zip(header, r))
    ids.append(d["id_corrida"])
    if len(r) != len(CORRIDAS):
        problems.append((d["id_corrida"], "número de campos"))
    m = re.fullmatch(r"r6-p(\d{4})-(rest|grpc)-c(\d+)-(pequeno|mediano|grande)-r(\d+)", d["id_corrida"])
    if not m or (int(m[1]), m[2], m[3], m[4], m[5]) != (int(d["posicion"]), d["version"],
                                                         d["concurrencia"], d["payload"], d["replica"]):
        problems.append((d["id_corrida"], "id no corresponde a sus campos"))
    for k in ("concurrencia", "replica", "posicion", "solicitudes_enviadas"):
        if not INT.fullmatch(d[k]): problems.append((d["id_corrida"], k))
    for k in ("t_inicio_us", "t_inicio_medicion_us", "t_fin_medicion_us", "t_fin_us"):
        if not US16.fullmatch(d[k]): problems.append((d["id_corrida"], k))
    t = [int(d[k]) for k in ("t_inicio_us", "t_inicio_medicion_us", "t_fin_medicion_us", "t_fin_us")]
    if not t[0] < t[1] < t[2] < t[3]: problems.append((d["id_corrida"], "orden de marcas"))
    if t[2] - t[1] != 60_000_000: problems.append((d["id_corrida"], "medición ≠ 60 s"))
    if not HEX(40).fullmatch(d["revision"]): problems.append((d["id_corrida"], "revision"))
    if not HEX(64).fullmatch(d["suma_domain"]): problems.append((d["id_corrida"], "suma_domain"))
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", d["imagen"]): problems.append((d["id_corrida"], "imagen"))
    if d["valida"] not in ("true", "false"): problems.append((d["id_corrida"], "valida"))
    if d["valida"] == "true" and d["causa_invalidez"] != "": problems.append((d["id_corrida"], "causa en válida"))
    for k in CORRIDAS[:-1]:
        if d[k] == "": problems.append((d["id_corrida"], f"vacío {k}"))
    if not re.fullmatch(r"orchestrator-service=[0-9,-]+;catalog-service=[0-9,-]+;inventory-service=[0-9,-]+;pricing-service=[0-9,-]+", d["limite_cpu"]):
        problems.append((d["id_corrida"], "limite_cpu"))
    if not re.fullmatch(r"orchestrator-service=\d+;catalog-service=\d+;inventory-service=\d+;pricing-service=\d+", d["limite_memoria"]):
        problems.append((d["id_corrida"], "limite_memoria"))
print("corridas.csv: problemas de tipo/formato:", problems or "ninguno")
for k in ("revision", "suma_domain", "imagen", "kernel", "limite_cpu", "limite_memoria", "valida"):
    print(f"  valores distintos de {k}: {len(set(dict(zip(header, r))[k] for r in data))}")
print("  ids únicos:", len(set(ids)), "· posiciones:", sorted(int(dict(zip(header, r))["posicion"]) for r in data) == list(range(1, 163)))
cells = Counter((dict(zip(header, r))["version"], dict(zip(header, r))["concurrencia"], dict(zip(header, r))["payload"]) for r in data)
print("  celdas:", len(cells), "· réplicas por celda:", sorted(set(cells.values())))

# Inventario de carpetas.
dirs = sorted(p.name for p in RUNS.iterdir() if p.is_dir() and p.name.startswith("r6-p"))
print("\ncarpetas runs/r6-p*:", len(dirs), "· sobran:", sorted(set(dirs) - set(ids)) or "ninguna",
      "· faltan:", sorted(set(ids) - set(dirs)) or "ninguna")
expected = {"solicitudes_{}.csv", "contenedores_{}.csv", "orquestador_{}.csv",
            "metadatos_{}.json", "registro_{}.log"}
others = {"k6_{}.csv.gz", "incidencias_{}.csv"}
kinds = defaultdict(lambda: [0, 0])
total = 0
nfiles = 0
missing, extra, badhead, subdirs = [], [], [], []
for rid in ids:
    d = RUNS / rid
    names = {}
    for p in d.iterdir():
        if p.is_dir() or p.is_symlink():
            subdirs.append(str(p)); continue
        names[p.name] = p.stat().st_size
    for pat in expected | others:
        n = pat.format(rid)
        if n not in names: missing.append(n)
    for n in names:
        if n not in {pat.format(rid) for pat in expected | others}: extra.append(f"{rid}/{n}")
    for n, s in names.items():
        kind = n.split("_")[0] + ("." + n.split(".", 1)[1] if "." in n else "")
        kinds[kind][0] += 1; kinds[kind][1] += s
        total += s; nfiles += 1
    for k, h in H.items():
        with open(d / f"{k}_{rid}.csv", newline="") as f:
            if next(csv.reader(f)) != h: badhead.append(f"{k}_{rid}.csv")
    with open(d / f"incidencias_{rid}.csv") as f:
        inc = f.read().splitlines()
    if inc != ["id_corrida,t_us,contenedor,tipo,detalle"]:
        extra.append(f"{rid}: incidencias con filas: {len(inc) - 1}")
    json.load(open(d / f"metadatos_{rid}.json"))
print("faltan archivos:", missing or "ninguno")
print("archivos no previstos / incidencias con filas:", extra or "ninguno")
print("subdirectorios o enlaces:", subdirs or "ninguno")
print("cabeceras distintas de H.5.3:", badhead or "ninguna")
print(f"archivos: {nfiles} · bytes: {total} ({total / 2**30:.3f} GiB)")
for k, (n, s) in sorted(kinds.items()):
    print(f"  {k:<22} {n:>4} archivos  {s:>14} B  {s / 2**30:8.3f} GiB")
