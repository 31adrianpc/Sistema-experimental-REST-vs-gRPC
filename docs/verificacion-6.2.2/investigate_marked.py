#!/usr/bin/env python3
"""Investigación de las corridas marcadas por el cribado de H.6.8 (tarea 6.2.2, bloque 3).

Guion de solo lectura, fuera del repositorio. No modifica nada de runs/ ni del repositorio: lee
runs/r6/analisis/cribado.csv, los metadatos, los archivos de cada corrida, runs/r6/corridas.csv,
runs/r6/analisis/comprobaciones.csv y el manifiesto docs/verificacion-6.2.1.sha256, y escribe
solo en ~/r6-verificacion-6.2.2/investigacion/.

Las referencias son las de A2 = 98d92ec, tomadas con git show y guardadas en
~/r6-verificacion-6.2.2/investigacion/a2/: el código que decide la validez (run_checks.py,
validate_capture.py, run_record.py y las constantes de espera de harness.py), lo que pide el
registro para el equipo (host_config.requested_state y mismatches) y los límites de los
contenedores (deploy/compose.common.yml y los dos despliegues que lo heredan).

Criterios, por corrida marcada:
a) Validez de H.2.5 (Tabla H.5 y las cuatro causas de la entrada 36): lo registrado en los
   metadatos y en corridas.csv, y además recalculado sobre los archivos con las funciones de A2:
   tasa de error, vencimientos, up, captura (códigos de salida de los observadores, archivos,
   validadores de A2 vueltos a ejecutar, filas de solicitudes frente a las enviadas y frente a
   las http_reqs de la salida en bruto, carga dentro de la ventana, series de H.5.4 y balance de
   flujo), muerte de contenedor y límites de espera. La causa «equipo» se comprueba en d).
b) Estrangulamiento: aumento de nr_throttled y throttled_usec en la ventana, de los siete
   contenedores, de los metadatos y recalculado del archivo del lector.
c) Límites de CPU y de memoria de los siete contenedores, de los metadatos y de corridas.csv,
   frente a los declarados en A2.
d) Estado del equipo al empezar y al terminar frente a host_config.requested_state() de A2.
e) Procedencia: la misma revisión, las mismas imágenes y la misma suma de domain que las demás
   corridas de su versión, sobre las 162 de la serie.
Además, integridad: la suma SHA-256 de cada archivo de la corrida frente al manifiesto de 6.2.1.

Los detalles no dan valores de las variables de respuesta ni cifras de las que se deduzcan.

Uso: python3 investigate_marked.py
"""

import csv
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import yaml

REPO = Path("/home/apc/Documentos/Tesis/tesis-rest-vs-grpc")
RUNS = REPO / "runs"
SERIES = "r6"
OUT = Path.home() / "r6-verificacion-6.2.2" / "investigacion"
A2_DIR = OUT / "a2"
A2 = "98d92ec"
A2_FULL = "98d92ec6c23409888323543ba6a607a01e472e75"
DATASET_SHA256 = "b388f991370e614444705a16fa1aabbf378b97f2625498ce270f641c2b53a3d0"
CRIBADO_SHA256 = "9ed4f65138fc38bebfbeab8cd9c40177f1504c2aaee5e9453deaab648d109bbe"
MANIFEST = REPO / "docs" / "verificacion-6.2.1.sha256"
A2_FILES = ("measurement/run_checks.py", "measurement/validate_capture.py",
            "measurement/run_record.py", "measurement/host_config.py",
            "measurement/harness.py", "deploy/compose.common.yml",
            "deploy/docker-compose.rest.yml", "deploy/docker-compose.grpc.yml")

SERVICES = ("orchestrator-service", "catalog-service", "inventory-service", "pricing-service")
OBSERVED = SERVICES + ("prometheus", "k6", "cgroup-reader")
OBSERVERS_EXIT = ("k6", "lector", "exportador", "conversor")
LIMIT_KEYS = ("cpuset", "mem_limit", "memswap_limit", "cpus", "cpu_quota", "cpu_period",
              "cpu_shares", "mem_reservation", "cpu_count", "cpu_percent")
US_PER_S = 1_000_000
CRITERIA = ("a", "b", "c", "d", "e", "integridad")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch_a2():
    """Copia de A2 con git show; devuelve [(archivo, sha256)]."""
    sources = []
    for rel in A2_FILES:
        target = A2_DIR / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        content = subprocess.run(["git", "-C", str(REPO), "show", f"{A2}:{rel}"],
                                 check=True, capture_output=True).stdout
        target.write_bytes(content)
        sources.append((rel, hashlib.sha256(content).hexdigest()))
    return sources


def load_a2_modules():
    sys.path.insert(0, str(A2_DIR / "measurement"))
    import host_config  # noqa: E402
    import run_checks  # noqa: E402
    import run_record  # noqa: E402
    return run_checks, run_record, host_config


def harness_constants():
    text = (A2_DIR / "measurement" / "harness.py").read_text()
    margin = re.search(r"^K6_END_MARGIN_S = ([0-9 +]+)$", text, re.MULTILINE).group(1)
    reading = re.search(r"^READING_TIMEOUT_S = ([0-9]+)$", text, re.MULTILINE).group(1)
    return sum(int(p) for p in margin.split("+")), int(reading)


# c) Límites declarados en A2.

def memory_bytes(text):
    units = {"k": 1024, "m": 1024 ** 2, "g": 1024 ** 3}
    text = str(text).lower()
    return int(text[:-1]) * units[text[-1]] if text[-1] in units else int(text)


def declared_limits():
    """{contenedor: límites esperados en el cgroup} de compose.common.yml de A2, y las claves de
    límites que los despliegues de cada versión redefinen (deben ser ninguna)."""
    common = yaml.safe_load((A2_DIR / "deploy" / "compose.common.yml").read_text())["services"]
    expected = {}
    for name in OBSERVED:
        service = common[name]
        quota = any(k in service for k in ("cpus", "cpu_quota", "cpu_period", "cpu_count",
                                            "cpu_percent"))
        expected[name] = {
            "cpuset.cpus.effective": str(service["cpuset"]),
            "memory.max": str(memory_bytes(service["mem_limit"])),
            "memory.swap.max": str(memory_bytes(service["memswap_limit"])
                                   - memory_bytes(service["mem_limit"])),
            # Sin cuota declarada, la del cgroup es «max» con el periodo por defecto del kernel.
            "cpu.max": None if quota else "max 100000",
        }
    overrides = {}
    for version in ("rest", "grpc"):
        deploy = yaml.safe_load(
            (A2_DIR / "deploy" / f"docker-compose.{version}.yml").read_text())["services"]
        found = []
        for name in OBSERVED:
            entry = deploy[name]
            if entry.get("extends") != {"file": "compose.common.yml", "service": name}:
                found.append(f"{name}: no hereda de compose.common.yml")
            found += [f"{name}: redefine {k}" for k in LIMIT_KEYS if k in entry]
        overrides[version] = found
    return expected, overrides


# Una corrida.

def check(results, criterion, name, passes, detail=""):
    results.append((criterion, name, bool(passes), detail))


def investigate(args):
    run_id, registry_row, checks_row, manifest_entries, expected_limits, overrides, \
        provenance_ref, k6_margin_s, reading_timeout_s = args
    run_checks, run_record, host_config = load_a2_modules()
    folder = RUNS / run_id
    meta = json.loads((folder / f"metadatos_{run_id}.json").read_text())
    files = {key: folder / f"{key}_{run_id}.csv" for key in
             ("contenedores", "incidencias", "orquestador", "solicitudes")}
    files["k6"] = folder / f"k6_{run_id}.csv.gz"
    row = meta["fila_corridas"]
    params = meta["parametros"]
    version = params["version"]
    validity = meta["validez"]
    results = []

    # a) Validez de H.2.5.
    check(results, "a", "resultado completada", meta["resultado"] == "completada",
          meta["resultado"])
    check(results, "a", "valida en los metadatos, sin causas",
          meta["valida"] is True and meta["causas"] == [] and row["valida"] == "true"
          and row["causa_invalidez"] == "", f"causas: {meta['causas']}")
    check(results, "a", "con captura y sin criterios no evaluados",
          meta["modo_captura"] == "si" and params["captura"] == "si"
          and meta["criterios_no_evaluados"] == [], str(meta["criterios_no_evaluados"]))
    check(results, "a", "fila de corridas.csv igual a la de los metadatos",
          registry_row == row)
    check(results, "a", "valida en comprobaciones.csv",
          checks_row["valida"] == "si" and checks_row["captura"] == "si")

    t0, t1 = int(row["t_inicio_us"]), int(row["t_fin_us"])
    requests = run_checks.scan_requests(files["solicitudes"])
    load_start = requests["primera_solicitud_us"]
    m0, m1 = run_record.measurement_marks(t0, t1, load_start, params["calentamiento_s"],
                                          params["medicion_s"])
    check(results, "a", "marcas de la medición recalculadas iguales a las registradas",
          (m0, m1) == (int(row["t_inicio_medicion_us"]), int(row["t_fin_medicion_us"])))
    rate = run_checks.error_rate(files["solicitudes"], m0, m1)
    check(results, "a", "tasa_error < 1 % (recalculada)", rate["pasa"],
          f"{rate['errores']} errores; estados: {sorted(rate['por_estado'])}")
    check(results, "a", "tasa_error en los metadatos", validity["tasa_error"]["pasa"]
          and validity["tasa_error"]["errores"] == rate["errores"])

    series = run_checks.load_orchestrator(files["orquestador"])
    timeouts = run_checks.timeouts(series)
    check(results, "a", "vencimientos = 0 en toda la corrida (recalculado)", timeouts["pasa"],
          timeouts["detalle"] + f"; en la primera lectura: {timeouts.get('en_la_primera_lectura')}")
    check(results, "a", "vencimientos en los metadatos", validity["vencimientos"]["pasa"]
          and validity["vencimientos"]["total"] == timeouts["total"])
    up = run_checks.up_check(series)
    check(results, "a", "up = 1 en todas las lecturas (recalculado)", up["pasa"],
          f"{up['lecturas_up_distinto_de_1']} lecturas con up ≠ 1")
    check(results, "a", "up en los metadatos", validity["up"]["pasa"])

    codes = meta["codigos_salida"]
    check(results, "a", "captura: observadores con código 0",
          all(codes.get(n) == 0 for n in OBSERVERS_EXIT),
          ", ".join(f"{n}={codes.get(n)}" for n in OBSERVERS_EXIT))
    check(results, "a", "captura: los cinco archivos existen",
          all(files[k].exists() for k in files))
    sent = int(row["solicitudes_enviadas"])
    for key in ("contenedores", "orquestador", "solicitudes"):
        cmd = [sys.executable, str(A2_DIR / "measurement" / "validate_capture.py"),
               str(files[key])] + ([str(sent)] if key == "solicitudes" else [])
        out = subprocess.run(cmd, capture_output=True, text=True)
        verdict = re.search(r"^Resultado: (.*)$", out.stdout, re.MULTILINE)
        verdict = verdict.group(1) if verdict else None
        check(results, "a", f"captura: validador de A2 de {key} (vuelto a ejecutar)",
              out.returncode == 0 and verdict == "pasa",
              f"código {out.returncode}, resultado {verdict}")
        recorded = meta["validadores"][key]
        check(results, "a", f"captura: validador de {key} en los metadatos",
              recorded["codigo"] == 0 and recorded["resultado"] == "pasa")
    raw = run_checks.tolerant_raw_scan(files["k6"])
    check(results, "a", "captura: filas de solicitudes = enviadas = http_reqs en bruto",
          requests["filas"] == sent == raw["solicitudes_enviadas"] and raw["error"] is None,
          f"bruto: {raw['error'] or 'leído completo'}")
    last_end_us = requests["ultima_respuesta_ns"] // 1000
    check(results, "a", "captura: la carga cabe en [t_inicio_us, t_fin_us]",
          t0 < load_start <= last_end_us < t1)
    window_c = run_checks.window_containers(files["contenedores"], t0, t1, OBSERVED)
    check(results, "a", "captura: series del lector, regla de H.5.4 (recalculada)",
          window_c["pasa"], f"{window_c['fuera_de_tolerancia']} fuera de tolerancia, "
          f"faltan {window_c['faltan']}")
    window_o = run_checks.window_orchestrator(series, t0, t1)
    check(results, "a", "captura: series del orquestador, regla de H.5.4 (recalculada)",
          window_o["pasa"], f"{window_o['fuera_de_tolerancia']} fuera de tolerancia, "
          f"faltan {window_o['faltan']}")
    balance = run_checks.flow_balance(series, requests["respuestas_200"], load_start,
                                      requests["ultima_respuesta_ns"])
    check(results, "a", "captura: balance de flujo exacto (recalculado)", balance["pasa"],
          f"diferencia {balance.get('diferencia')}")
    check(results, "a", "captura en los metadatos",
          validity["captura"]["pasa"] and validity["captura"]["problemas"] == []
          and validity["balance_de_flujo"]["pasa"] and validity["series_contenedores"]["pasa"]
          and validity["series_orquestador"]["pasa"] and validity["solicitudes"]["pasa"])
    incidents = run_checks.read_incidents(files["incidencias"])
    check(results, "a", "captura: sin incidencias del lector", incidents == []
          and validity["incidencias_lector"] == [], f"{len(incidents)} incidencias")

    deaths = []
    for name in OBSERVED:
        container = meta["contenedores"][name]
        cause = run_checks.death_cause(name, {"State": container["estado_final"]})
        events = container["memory_events"]
        if cause or container["estado_final"].get("OOMKilled") or events["oom"] \
                or events["oom_kill"] or events["oom_group_kill"]:
            deaths.append(cause or f"{name}: eventos de OOM {events}")
    check(results, "a", "muerte_contenedor: los siete en marcha al terminar, sin OOM",
          not deaths, "; ".join(deaths))

    marks = meta["marcas_us"]
    duration_s = params["calentamiento_s"] + params["medicion_s"] + params["cierre_s"]
    waits = meta["limites_de_espera_s"]
    k6_wait_s = (marks["k6_fin"] - marks["orden_de_carga"]) / US_PER_S
    after_s = (marks["lectura_posterior"] - marks["k6_fin"]) / US_PER_S
    check(results, "a", "limite_espera: fin de k6 dentro de duración + margen de A2",
          waits["fin_de_k6"] == duration_s + k6_margin_s
          and k6_wait_s <= duration_s + k6_margin_s,
          f"límite {duration_s + k6_margin_s} s")
    check(results, "a", "limite_espera: lectura posterior a la carga dentro del límite de A2",
          waits["lecturas_previa_y_posterior"] == reading_timeout_s
          and 0 < after_s <= reading_timeout_s, f"límite {reading_timeout_s} s")
    check(results, "a", "orden de las marcas de la corrida",
          marks["t_inicio"] == t0 and marks["t_fin"] == t1
          and t0 < marks["lectura_previa"] < marks["orden_de_carga"] < marks["k6_fin"]
          < marks["lectura_posterior"] < t1)
    check(results, "a", "comprobación propia: 10 000 o más respuestas 200 en la medición "
          "(no es criterio)", checks_row["menos_de_10000"] == "no")

    # b) Estrangulamiento.
    recorded = validity["series_contenedores"]["estrangulamiento"]
    recomputed = window_c["estrangulamiento"]
    nonzero = [f"{c}: {v}" for c, v in recomputed.items() if any(v.values())]
    check(results, "b", "los siete contenedores presentes en el recálculo",
          set(recomputed) == set(OBSERVED))
    check(results, "b", "nr_throttled y throttled_usec sin aumento en la ventana (recalculado)",
          not nonzero, "; ".join(nonzero) or "0 y 0 en los siete")
    check(results, "b", "estrangulamiento de los metadatos igual al recalculado",
          recorded == recomputed)

    # c) Límites.
    for name in OBSERVED:
        limits = meta["contenedores"][name]["limites"]
        expected = expected_limits[name]
        bad = [f"{k}={limits.get(k)!r}, declarado {v!r}" for k, v in expected.items()
               if limits.get(k) != v]
        check(results, "c", f"límites de {name} frente a A2", not bad, "; ".join(bad))
    cpu_field = ";".join(f"{s}={expected_limits[s]['cpuset.cpus.effective']}" for s in SERVICES)
    mem_field = ";".join(f"{s}={expected_limits[s]['memory.max']}" for s in SERVICES)
    check(results, "c", "limite_cpu y limite_memoria de corridas.csv frente a A2",
          row["limite_cpu"] == cpu_field and row["limite_memoria"] == mem_field)
    check(results, "c", f"el despliegue {version} de A2 no redefine límites",
          not overrides[version], "; ".join(overrides[version]))

    # d) Equipo.
    requested = host_config.requested_state()
    host = meta["equipo"]
    check(results, "d", "lo pedido en los metadatos = requested_state() de A2",
          host["pedido"] == requested)
    for moment in ("al_empezar", "al_terminar"):
        found = host_config.mismatches(host[moment], requested)
        check(results, "d", f"estado {moment.replace('_', ' ')} = lo pedido", not found,
              "; ".join(found))
    check(results, "d", "estado al terminar idéntico al de empezar",
          host["al_empezar"] == host["al_terminar"])

    # e) Procedencia frente a las demás corridas de su versión.
    values = provenance_fields(meta)
    for field, value in values.items():
        reference = provenance_ref[version][field]
        check(results, "e", f"{field} igual al de las demás corridas de {version}",
              len(reference) == 1 and value in reference,
              "" if len(reference) == 1 else f"{len(reference)} valores en la versión")
    revisions = [v for f, v in values.items() if "revision" in f]
    check(results, "e", "revisión y etiquetas de revisión = A2", all(v == A2_FULL
                                                                    for v in revisions))
    domains = {v for f, v in values.items() if f.endswith("suma_domain")}
    check(results, "e", "la misma suma de domain en la fila y en los cuatro servicios",
          len(domains) == 1)

    # Integridad frente al manifiesto de 6.2.1.
    present = sorted(p.name for p in folder.iterdir())
    listed = sorted(Path(rel).name for rel, _ in manifest_entries)
    bad = [rel for rel, digest in manifest_entries if sha256(RUNS / rel) != digest]
    check(results, "integridad", "los archivos de la carpeta son los del manifiesto",
          present == listed, f"{len(present)} en la carpeta, {len(listed)} en el manifiesto")
    check(results, "integridad", "SHA-256 iguales a las del manifiesto de 6.2.1", not bad,
          "; ".join(bad))

    scenario = f"{version}/{params['concurrencia']}/{params['payload']}"
    return run_id, scenario, results


def provenance_fields(meta):
    row, prov, system = meta["fila_corridas"], meta["procedencia"], meta["sistema"]
    fields = {"fila.revision": row["revision"], "fila.suma_domain": row["suma_domain"],
              "fila.imagen": row["imagen"], "fila.kernel": row["kernel"],
              "procedencia.revision": prov["revision"]}
    for name, image in prov["imagenes"].items():
        for key, value in image.items():
            fields[f"imagen.{name}.{key}"] = value
    for name, observer in prov["observadores"].items():
        for key, value in observer.items():
            fields[f"observador.{name}.{key}"] = value
    for key, value in system.items():
        fields[f"sistema.{key}"] = value
    return fields


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    analysis = RUNS / SERIES / "analisis"
    assert sha256(analysis / "dataset_corridas.csv") == DATASET_SHA256
    assert sha256(analysis / "cribado.csv") == CRIBADO_SHA256
    head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], check=True,
                          capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", str(REPO), "status", "--porcelain"], check=True,
                           capture_output=True, text=True).stdout
    sources = fetch_a2()
    expected_limits, overrides = declared_limits()
    k6_margin_s, reading_timeout_s = harness_constants()

    with open(analysis / "cribado.csv", newline="") as f:
        screening = list(csv.DictReader(f))
    marked = sorted({r["id_corrida"] for r in screening if r["marcada"] == "si"})
    with open(RUNS / SERIES / "corridas.csv", newline="") as f:
        registry = {r["id_corrida"]: r for r in csv.DictReader(f)}
    with open(analysis / "comprobaciones.csv", newline="") as f:
        checks = {r["id_corrida"]: r for r in csv.DictReader(f)}
    manifest = defaultdict(list)
    for line in MANIFEST.read_text().splitlines():
        digest, rel = line.split("  ", 1)
        manifest[rel.split("/", 1)[0]].append((rel, digest))

    # Referencia de procedencia: los valores de cada campo en todas las corridas de la versión.
    provenance_ref = defaultdict(lambda: defaultdict(Counter))
    for run_id, reg in registry.items():
        meta = json.loads((RUNS / run_id / f"metadatos_{run_id}.json").read_text())
        for field, value in provenance_fields(meta).items():
            provenance_ref[reg["version"]][field][value] += 1
    provenance_ref = {v: {f: dict(c) for f, c in fields.items()}
                      for v, fields in provenance_ref.items()}

    jobs = [(run_id, registry[run_id], checks[run_id], manifest[run_id], expected_limits,
             overrides, provenance_ref, k6_margin_s, reading_timeout_s) for run_id in marked]
    with ProcessPoolExecutor(max_workers=8) as pool:
        outcomes = list(pool.map(investigate, jobs))

    with open(OUT / "veredictos.csv", "w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["id_corrida", "escenario", "criterio", "comprobacion", "veredicto",
                         "detalle"])
        for run_id, scenario, results in outcomes:
            for criterion, name, passes, detail in results:
                writer.writerow([run_id, scenario, criterion, name,
                                 "cumple" if passes else "no cumple", detail])

    lines = [f"HEAD del repositorio: {head}; cambios en el árbol: {len(dirty.splitlines())}",
             f"Referencias de A2 = {A2_FULL}, con git show:"]
    lines += [f"  {sha}  {rel}" for rel, sha in sources]
    lines += [f"Constantes de espera de A2: margen de fin de k6 {k6_margin_s} s, lectura "
              f"posterior {reading_timeout_s} s",
              "Límites declarados en A2 (compose.common.yml):"]
    lines += [f"  {n}: {expected_limits[n]}" for n in OBSERVED]
    lines += [f"Redefiniciones de límites en el despliegue {v}: {o or 'ninguna'}"
              for v, o in overrides.items()]
    varying = {v: [f for f, c in fields.items() if len(c) > 1]
               for v, fields in provenance_ref.items()}
    lines += [f"Campos de procedencia con más de un valor en {v} (81 corridas): "
              f"{f or 'ninguno'}" for v, f in sorted(varying.items())]
    lines.append(f"Corridas marcadas investigadas: {len(outcomes)}")
    lines.append(f"{'corrida':<32} {'escenario':<17} " + " ".join(f"{c:>10}" for c in CRITERIA)
                 + "  error experimental")
    errors = []
    for run_id, scenario, results in outcomes:
        verdicts = {}
        for c in CRITERIA:
            items = [p for crit, _, p, _ in results if crit == c]
            verdicts[c] = f"{sum(items)}/{len(items)}"
        failed = [(c, n, d) for c, n, p, d in results if not p]
        experimental = [x for x in failed if x[0] in "abcde"
                        and not x[1].startswith("comprobación propia")]
        if failed:
            errors.append((run_id, failed))
        lines.append(f"{run_id:<32} {scenario:<17} "
                     + " ".join(f"{verdicts[c]:>10}" for c in CRITERIA)
                     + f"  {'sí' if experimental else 'no'}")
    lines.append(f"Comprobaciones que no se cumplen: {sum(len(f) for _, f in errors)}")
    for run_id, failed in errors:
        for c, n, d in failed:
            lines.append(f"  {run_id} [{c}] {n}: {d}")
    report = "\n".join(lines) + "\n"
    (OUT / "informe.txt").write_text(report)
    print(report, end="")


if __name__ == "__main__":
    main()
