#!/usr/bin/env python3
"""Autorrevisión del dataset consolidado de la campaña r6 (actividad V6.1).

Guion de solo lectura: lee dataset/r6-dataset.csv y dataset/r6-diccionario.csv, no escribe nada
y termina con código 1 si alguna comprobación falla. Solo usa la biblioteca estándar.

Comprobaciones:
a) Completitud: la SHA-256 del dataset; 162 filas y 59 columnas, con la cabecera del
   diccionario en su orden; ninguna celda vacía ni NA; los campos numéricos, finitos; las 162
   válidas y con captura; los 18 escenarios con las réplicas 1-9, una vez cada una; las
   posiciones 1-162, una vez cada una; id_corrida coherente con sus campos; el bloque coherente
   con la lista_sha256, las posiciones y las réplicas; la marca del cribado coherente con sus
   variables (35 corridas y 70 marcas, verificacion-6.2.2.md), y las lecturas de memoria
   excluidas en la fase, 5 en 5 corridas, con una pasada excluida de la suma en cada una y en
   ninguna otra (verificacion-6.2.3.md, sección 4). Las 13 de plan-r6.md, observación d, son las
   de toda la corrida, y el dataset no las recoge.
b) Relaciones entre columnas: percentiles ordenados; media de R ≥ fan-out; cada rama ≤ fan-out;
   N_ef ≤ N; 0 ≤ U ≤ 1; D, memoria y Z positivas; máximo de memoria ≥ media.
c) Identidades: D = U · ncpu / X, con el número de CPU del conjunto de cada contenedor en
   deploy/compose.common.yml; d_suma_servicios = suma de las cuatro d de servicio;
   N_ef = X · R y Z = N / X − R. Las dos últimas se definen con todas las solicitudes de la fase,
   y aquí se comprueban con X y R de las respuestas 200, que son las mismas porque la serie no
   tiene errores ni vencimientos (plan-r6.md, revisión de la validez de la serie completa).
d) Deriva de la memoria: por escenario, la mediana, el mínimo y el máximo de la pendiente de la
   memoria del sistema de las 9 réplicas, en MiB/min y en porcentaje de la media por minuto.

Uso, desde la raíz del repositorio: python3 docs/verificacion-v6.1/self_review.py
"""

import csv
import hashlib
import math
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DATASET = REPO / "dataset" / "r6-dataset.csv"
DICTIONARY = REPO / "dataset" / "r6-diccionario.csv"
DATASET_SHA256 = "7143103b3a7f7d13c2e204198fa309ad2308d9b09082fb30eaef44cfecb55c5c"

VERSIONS = ("grpc", "rest")
CONCURRENCIES = (1, 10, 50)
PAYLOADS = ("pequeno", "mediano", "grande")
REPLICAS = range(1, 10)
# Las seis variables de respuesta, en el orden de las columnas del dataset, que es el de
# cribado_variables. No es el de la Tabla H.12.
RESPONSES = ("x_200_por_s", "r_mediana_ms", "r_p99_ms", "d_suma_servicios_ms",
             "mem_media_suma_servicios_mib", "fanout_media_ms")
SERVICES = ("orquestador", "catalogo", "inventario", "precios")
# CPU del conjunto de cada contenedor (deploy/compose.common.yml): orquestador 8-11, catalog
# 0-1, inventory 2-3, pricing 4-5, lector y Prometheus 6-7, k6 12-15.
NCPU = {"orquestador": 4, "catalogo": 2, "inventario": 2, "precios": 2,
        "k6": 4, "prometheus": 2, "lector": 2}
# Bloques de la campaña (plan-r6.md, tabla de las listas).
BLOCKS = {
    1: ("2360f987cfdf9d17548f66e19b1318556e27a807c2d8ad4c11de247c57a15ecf", 1, 54, 1, 3),
    2: ("e3efd2bba8ae1046e90f4423b2020ad82d3c28b2e42ab608333344724c3b8ceb", 55, 108, 4, 6),
    3: ("5e02df9a9b31db16844076f8404372c1480f651e6b2f47e881e578b6ff17cd92", 109, 162, 7, 9),
}
TEXT_COLUMNS = {"id_corrida", "version", "payload", "lista_sha256", "captura", "valida",
                "cribado_marcada", "cribado_variables"}
# Tolerancia relativa de las identidades: la del redondeo de la aritmética de doble precisión.
REL_TOL = 1e-9

failures = []


def check(name, ok, detail=""):
    print(f"[{'OK' if ok else 'FALLA'}] {name}" + (f": {detail}" if detail else ""))
    if not ok:
        failures.append(name)


def rel_err(a, b):
    return abs(a - b) / max(abs(a), abs(b))


def main():
    # a) Completitud.
    digest = hashlib.sha256(DATASET.read_bytes()).hexdigest()
    check("SHA-256 del dataset", digest == DATASET_SHA256, digest)

    with open(DATASET, newline="") as f:
        reader = csv.reader(f)
        header = next(reader)
        raw = list(reader)
    with open(DICTIONARY, newline="") as f:
        dictionary = [r["columna"] for r in csv.DictReader(f)]
    check("162 filas", len(raw) == 162, str(len(raw)))
    check("59 columnas en la cabecera y en cada fila",
          len(header) == 59 and all(len(r) == 59 for r in raw))
    check("cabecera igual a las columnas del diccionario, en su orden", header == dictionary)
    rows = [dict(zip(header, r)) for r in raw]
    empty = [(r["id_corrida"], c) for r in rows for c, v in r.items() if v.strip() in ("", "NA")]
    check("ninguna celda vacía ni NA", not empty, f"{len(empty)} celdas")

    numeric = [c for c in header if c not in TEXT_COLUMNS]
    bad = []
    for r in rows:
        for c in numeric:
            try:
                v = float(r[c])
            except ValueError:
                bad.append((r["id_corrida"], c))
                continue
            if not math.isfinite(v):
                bad.append((r["id_corrida"], c))
            r[c] = v
    check(f"las {len(numeric)} columnas numéricas, finitas", not bad, f"{len(bad)} celdas")
    check("las 162 válidas", all(r["valida"] == "si" for r in rows))
    check("las 162 con captura", all(r["captura"] == "si" for r in rows))

    cells = defaultdict(list)
    for r in rows:
        cells[(r["version"], int(r["concurrencia"]), r["payload"])].append(int(r["replica"]))
    expected = {(v, n, p) for v in VERSIONS for n in CONCURRENCIES for p in PAYLOADS}
    check("18 escenarios, los del diseño", set(cells) == expected, str(len(cells)))
    check("réplicas 1-9 una vez en cada escenario",
          all(sorted(reps) == list(REPLICAS) for reps in cells.values()))
    positions = sorted(int(r["posicion"]) for r in rows)
    check("posiciones 1-162 una vez cada una", positions == list(range(1, 163)))

    pattern = re.compile(r"^r6-p(\d{4})-(rest|grpc)-c(\d+)-(pequeno|mediano|grande)-r(\d+)$")
    inconsistent = []
    for r in rows:
        m = pattern.match(r["id_corrida"])
        if not m or (int(m[1]), m[2], int(m[3]), m[4], int(m[5])) != (
                int(r["posicion"]), r["version"], int(r["concurrencia"]), r["payload"],
                int(r["replica"])):
            inconsistent.append(r["id_corrida"])
    check("id_corrida único y coherente con sus campos",
          not inconsistent and len({r["id_corrida"] for r in rows}) == 162,
          ", ".join(inconsistent))

    bad_blocks = []
    for r in rows:
        sha, p0, p1, q0, q1 = BLOCKS.get(int(r["bloque"]), (None, 0, -1, 0, -1))
        if not (r["lista_sha256"] == sha and p0 <= r["posicion"] <= p1
                and q0 <= r["replica"] <= q1):
            bad_blocks.append(r["id_corrida"])
    check("bloque coherente con lista_sha256, posición y réplica", not bad_blocks,
          ", ".join(bad_blocks))
    per_block = Counter(int(r["bloque"]) for r in rows)
    check("54 corridas por bloque", all(per_block[b] == 54 for b in BLOCKS), str(dict(per_block)))

    bad_marks, marks = [], 0
    for r in rows:
        variables = [] if r["cribado_variables"] == "ninguna" else r["cribado_variables"].split(";")
        ordered = [v for v in RESPONSES if v in variables]
        if (r["cribado_marcada"] != ("si" if variables else "no") or variables != ordered
                or len(set(variables)) != len(variables)):
            bad_marks.append(r["id_corrida"])
        marks += len(variables)
    marked = sum(r["cribado_marcada"] == "si" for r in rows)
    check("marca del cribado coherente con sus variables, en el orden de las columnas",
          not bad_marks,
          ", ".join(bad_marks))
    check("35 corridas marcadas y 70 marcas", (marked, marks) == (35, 70), f"{marked} y {marks}")

    excluded = {s: int(sum(r[f"lecturas_excluidas_medicion_{s}"] for r in rows))
                for s in SERVICES}
    runs_excluded = {r["id_corrida"] for r in rows
                     if any(r[f"lecturas_excluidas_medicion_{s}"] for s in SERVICES)}
    runs_passes = {r["id_corrida"] for r in rows if r["pasadas_excluidas_suma_servicios"]}
    check("5 lecturas de memoria excluidas en la fase, en 5 corridas (0, 4, 1 y 0)",
          (sum(excluded.values()), len(runs_excluded)) == (5, 5)
          and [excluded[s] for s in SERVICES] == [0, 4, 1, 0],
          f"{excluded}, {len(runs_excluded)} corridas")
    check("una pasada excluida de la suma en esas 5 corridas y en ninguna otra",
          runs_passes == runs_excluded
          and all(r["pasadas_excluidas_suma_servicios"] == 1 for r in rows
                  if r["id_corrida"] in runs_passes),
          ", ".join(sorted(runs_passes)))

    # b) Relaciones entre columnas.
    def relation(name, predicate):
        broken = [r["id_corrida"] for r in rows if not predicate(r)]
        check(name, not broken, f"{len(broken)} corridas: {', '.join(broken[:5])}"
              if broken else "162 corridas")

    relation("mediana ≤ p90 ≤ p95 ≤ p99",
             lambda r: r["r_mediana_ms"] <= r["r_p90_ms"] <= r["r_p95_ms"] <= r["r_p99_ms"])
    relation("media de R ≥ fan-out medio", lambda r: r["r_media_ms"] >= r["fanout_media_ms"])
    relation("cada rama ≤ fan-out medio",
             lambda r: all(r[f"rama_media_ms_{s}"] <= r["fanout_media_ms"] for s in SERVICES[1:]))
    relation("N_ef ≤ N", lambda r: r["n_ef"] <= r["concurrencia"])
    relation("0 ≤ U ≤ 1 en los siete contenedores",
             lambda r: all(0 <= r[f"u_{c}"] <= 1 for c in NCPU))
    relation("D positiva en los siete contenedores y en la suma",
             lambda r: all(r[f"d_{c}_ms"] > 0 for c in NCPU) and r["d_suma_servicios_ms"] > 0)
    relation("memoria media y máxima positivas, por servicio y suma",
             lambda r: all(r[f"mem_{k}_mib_{s}"] > 0 for k in ("media", "max") for s in SERVICES)
             and r["mem_media_suma_servicios_mib"] > 0 and r["mem_max_suma_servicios_mib"] > 0)
    relation("Z positiva", lambda r: r["z_us"] > 0)
    relation("máximo de memoria ≥ media, por servicio y suma",
             lambda r: all(r[f"mem_max_mib_{s}"] >= r[f"mem_media_mib_{s}"] for s in SERVICES)
             and r["mem_max_suma_servicios_mib"] >= r["mem_media_suma_servicios_mib"])

    # c) Identidades.
    def identity(name, pairs):
        errors = [(rel_err(a, b), rid) for rid, a, b in pairs]
        worst = max(errors)
        check(name, worst[0] <= REL_TOL,
              f"{len(errors)} pares, error relativo máximo {worst[0]:.2e} ({worst[1]})")

    identity("D = U · ncpu / X, siete contenedores",
             [(r["id_corrida"], r[f"d_{c}_ms"], r[f"u_{c}"] * NCPU[c] / r["x_200_por_s"] * 1000)
              for r in rows for c in NCPU])
    identity("d_suma_servicios = suma de las cuatro d de servicio",
             [(r["id_corrida"], r["d_suma_servicios_ms"], sum(r[f"d_{s}_ms"] for s in SERVICES))
              for r in rows])
    identity("N_ef = X · R",
             [(r["id_corrida"], r["n_ef"], r["x_200_por_s"] * r["r_media_ms"] / 1000)
              for r in rows])
    identity("Z = N / X − R",
             [(r["id_corrida"], r["z_us"],
               (r["concurrencia"] / r["x_200_por_s"] - r["r_media_ms"] / 1000) * 1e6)
              for r in rows])

    # d) Deriva de la memoria del sistema por escenario.
    print("\nDeriva de la memoria del sistema por escenario, 9 réplicas: pendiente en MiB/min "
          "(mediana, mínimo, máximo); porcentaje por minuto de cada corrida, pendiente entre su "
          "media (mediana, mínimo, máximo); y mediana de la pendiente entre mediana de la "
          "memoria")
    groups = defaultdict(list)
    for r in rows:
        groups[(r["version"], int(r["concurrencia"]), r["payload"])].append(r)
    for key in sorted(groups, key=lambda k: (k[0], k[1], PAYLOADS.index(k[2]))):
        g = groups[key]
        slope = [r["mem_pendiente_mib_min_suma_servicios"] for r in g]
        mean = [r["mem_media_suma_servicios_mib"] for r in g]
        pct = [s / m * 100 for s, m in zip(slope, mean)]
        print(f"  {key[0]:4} N={key[1]:<2} {key[2]:7}  "
              f"{statistics.median(slope):6.2f} [{min(slope):6.2f}, {max(slope):6.2f}] MiB/min  "
              f"{statistics.median(pct):6.3f} [{min(pct):6.3f}, {max(pct):6.3f}] %/min  "
              f"{statistics.median(slope) / statistics.median(mean) * 100:6.3f} %/min")

    print(f"\n{len(failures)} comprobaciones fallidas" if failures
          else "\nTodas las comprobaciones se cumplen")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
