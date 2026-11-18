"""Control negativo del guion de investigación: sobre una copia temporal de r6-p0071, con
alteraciones deliberadas, cada criterio debe dar «no cumple». No toca runs/."""
import copy, csv, json, shutil, tempfile
from pathlib import Path
import investigate_marked as im

RUN = "r6-p0071-grpc-c50-grande-r4"
im.fetch_a2()
limits, overrides = im.declared_limits()
margin, reading = im.harness_constants()
registry = {r["id_corrida"]: r for r in csv.DictReader(open(im.RUNS / "r6" / "corridas.csv"))}
checks = {r["id_corrida"]: r for r in csv.DictReader(open(im.RUNS / "r6/analisis/comprobaciones.csv"))}
manifest = [tuple(reversed(l.split("  ", 1))) for l in im.MANIFEST.read_text().splitlines() if RUN in l]
meta0 = json.loads((im.RUNS / RUN / f"metadatos_{RUN}.json").read_text())
ref = {"grpc": {f: {v: 81} for f, v in im.provenance_fields(meta0).items()}}

with tempfile.TemporaryDirectory() as d:
    runs = Path(d)
    shutil.copytree(im.RUNS / RUN, runs / RUN)
    meta = copy.deepcopy(meta0)
    meta["equipo"]["al_terminar"]["governors"]["cpu9"] = "powersave"          # d
    meta["contenedores"]["k6"]["estado_final"]["Running"] = False             # a
    meta["contenedores"]["k6"]["estado_final"]["ExitCode"] = 137
    meta["contenedores"]["catalog-service"]["limites"]["memory.max"] = "536870912"  # c
    meta["validez"]["series_contenedores"]["estrangulamiento"]["k6"]["nr_throttled"] = 4  # b
    meta["procedencia"]["imagenes"]["pricing-service"]["suma_domain"] = "0" * 64  # e
    (runs / RUN / f"metadatos_{RUN}.json").write_text(json.dumps(meta))
    # a, tasa de error: 2 % de las solicitudes de la medición con estado 500.
    path = runs / RUN / f"solicitudes_{RUN}.csv"
    rows = list(csv.reader(open(path)))
    for row in rows[1::50]:
        row[3] = "500"
    with open(path, "w", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows(rows)
    im.RUNS = runs
    _, _, results = im.investigate((RUN, registry[RUN], checks[RUN], manifest, limits,
                                    overrides, ref, margin, reading))
for c, n, p, det in results:
    if not p:
        print(f"[{c}] no cumple: {n}: {det[:110]}")
