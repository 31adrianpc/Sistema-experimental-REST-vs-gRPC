#!/usr/bin/env python3
"""Tarea 6.2.1, bloque 1.3: captura del 100 % (H.5.4) de las 162 corridas de r6, a partir de las
salidas existentes de runs/r6/analisis/ y de los metadatos que escribió el registro de ejecución
en cada corrida. No ejecuta el análisis. Solo lectura."""
import csv, json, sys
from collections import Counter
from pathlib import Path

RUNS = Path(sys.argv[1])
AN = RUNS / "r6" / "analisis"
with open(RUNS / "r6" / "corridas.csv", newline="") as f:
    reg = list(csv.DictReader(f))
ids = [r["id_corrida"] for r in reg]

with open(AN / "indicador_r4.csv", newline="") as f:
    ind = list(csv.DictReader(f))
total = ind[-1]; ind = ind[:-1]
cols = [c for c in ind[0] if c not in ("id_corrida",)]
print("indicador_r4.csv:", len(ind), "filas de corrida; mismas corridas que corridas.csv:",
      [r["id_corrida"] for r in ind] == ids)
for c in cols:
    print(f"  {c}: {dict(Counter(r[c] for r in ind))}")
print("  fila final todas_las_corridas_con_captura:", total["sin_campos_vacios"])

# Cruce con los metadatos: los valores que resume el indicador y los que no.
agg = Counter(); details = {"series_c": Counter(), "series_o": Counter(), "esperadas": Counter(),
                            "dif_balance": Counter(), "margen_pre_ms": [], "margen_post_ms": []}
observers = Counter(); obs_bad = []
for r in reg:
    rid = r["id_corrida"]
    m = json.load(open(RUNS / rid / f"metadatos_{rid}.json"))
    v = m["validez"]
    sc, so, s, b = v["series_contenedores"], v["series_orquestador"], v["solicitudes"], v["balance_de_flujo"]
    agg["series_contenedores_pasa"] += sc["pasa"]
    agg["series_orquestador_pasa"] += so["pasa"]
    details["series_c"][(sc["tolerancia"], sc["fuera_de_tolerancia"], len(sc["faltan"]), len(sc["contenedores"]))] += 1
    details["series_o"][(so["tolerancia"], so["fuera_de_tolerancia"], len(so["faltan"]), so["claves"])] += 1
    details["esperadas"][(sc["esperadas"], so["esperadas"])] += 1
    agg["filas_igual_enviadas"] += (s["filas"] == s["solicitudes_enviadas"] == int(r["solicitudes_enviadas"])) and s["pasa"]
    agg["balance_pasa"] += b["pasa"]
    details["dif_balance"][b["diferencia"]] += 1
    agg["balance_aumento_igual_200"] += b["aumento"] == b["respuestas_200"]
    details["margen_pre_ms"].append((s["primera_solicitud_us"] - b["p_pre_us"]) / 1000)
    details["margen_post_ms"].append((b["p_post_us"] * 1000 - s["ultima_respuesta_ns"]) / 1e6)
    outs = [x["salida"] for x in m["validadores"].values()]
    agg["campos_vacios_pasa_3"] += len(outs) == 3 and all("b) Campos vacíos: pasa" in o for o in outs)
    agg["validadores_codigo_0"] += all(x["codigo"] == 0 for x in m["validadores"].values())
    agg["captura_pasa"] += v["captura"]["pasa"] and not v["captura"]["problemas"]
    agg["incidencias_lector_vacias"] += v["incidencias_lector"] == []
    agg["up_pasa"] += v["up"]["pasa"] and v["up"]["lecturas_up_distinto_de_1"] == 0
    agg["vencimientos_0"] += v["vencimientos"]["total"] == 0
    agg["tasa_error_0"] += v["tasa_error"]["errores"] == 0
    agg["estrangulamiento_0"] += all(e["nr_throttled"] == 0 for e in sc["estrangulamiento"].values())
    codes = m["codigos_salida"]
    observers[tuple(sorted(codes.items()))] += 1
    agg["resultado_completada"] += m["resultado"] == "completada"
    agg["criterios_no_evaluados_vacio"] += m["criterios_no_evaluados"] == []
    agg["valida_meta_y_registro"] += m["valida"] is True and r["valida"] == "true" and m["causas"] == []
    agg["causa_invalidez_vacia"] += r["causa_invalidez"] == ""
    agg["modo_captura_si"] += m["modo_captura"] == "si" and m["parametros"]["captura"] == "si"
print("\nmetadatos de las 162 corridas (número de corridas que cumplen):")
for k, n in agg.items():
    print(f"  {k}: {n}")
print("  series del lector (tolerancia, fuera de tolerancia, claves que faltan, contenedores):", dict(details["series_c"]))
print("  series del orquestador (tolerancia, fuera de tolerancia, claves que faltan, claves):", dict(details["series_o"]))
print("  lecturas esperadas (lector, orquestador):", dict(details["esperadas"]))
print("  diferencia del balance de flujo:", dict(details["dif_balance"]))
pre, post = details["margen_pre_ms"], details["margen_post_ms"]
print(f"  P_pre antes de la primera solicitud: mín {min(pre):.3f} ms, máx {max(pre):.3f} ms (margen exigido 2 ms)")
print(f"  P_post después de la última respuesta: mín {min(post):.3f} ms, máx {max(post):.3f} ms (margen exigido 2 ms)")
print("  códigos de salida de los observadores:", {str(dict(k)): n for k, n in observers.items()})
