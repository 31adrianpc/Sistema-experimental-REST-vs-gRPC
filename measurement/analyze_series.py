#!/usr/bin/env python3
"""Análisis de una serie de corridas (tarea 4.2.1): la prueba preliminar de WP 4.2.

Lee el registro de una serie, runs/<serie>/corridas.csv, y las carpetas y los metadatos de sus
corridas, y escribe en runs/<serie>/analisis/ ocho archivos. No modifica nada de lo leído.

Uso:
    python3 measurement/analyze_series.py <serie> [--runs-dir <directorio>] [--bloques <tabla>]

--bloques (tarea 6.2.3): la tabla de bloques de la serie, un CSV con la cabecera
lista_sha256,bloque, que asigna a cada corrida el bloque de la lista con que se ejecutó, por el
lista_sha256 de sus metadatos. Una corrida cuya suma no esté en la tabla es un error, y el análisis
termina con código 2 sin escribir nada. Sin el argumento, el bloque de dataset_corridas.csv es NA.
La de la serie r6 es measurement/listas/r6-bloques.csv.

Convenciones:
- La fase de medición es [t_inicio_medicion_us, t_fin_medicion_us), de corridas.csv.
- Una solicitud pertenece a la fase en que termina: t_inicio_us + duracion_ms (H.5.2).
- L0 es el inicio de la primera solicitud de solicitudes_<id>.csv, el menor t_inicio_us, como en
  el registro de ejecución.
- Percentiles por rango más cercano.
- Dos bases, según el uso. El throughput X y las medidas del tiempo de respuesta (media, mediana,
  p90, p95 y p99) usan solo las respuestas 200 de la fase: el servicio prestado correctamente de
  H.2.1. Las leyes operacionales, N_ef = X_todas · R_todas y Z = N / X_todas − R_todas, usan todas
  las solicitudes que terminan en la fase, con cualquier código, el 0 incluido: un usuario virtual
  recorre su ciclo con cualquier resultado, y la ley de Little solo es exacta con todas.
- La utilización de un contenedor es la diferencia de usage_usec entre la primera y la última
  pasada del lector dentro de la fase, entre el tiempo transcurrido entre ellas y el número de CPU
  de su conjunto (cpuset.cpus.effective, de los metadatos). La demanda de CPU es esa CPU por
  segundo entre X, en ms por solicitud 200.
- La memoria de un servicio es anon + kernel + sock de memory.stat (entrada 18).
- Lecturas de memoria inconsistentes (tarea 5.3.1): una pasada de un servicio en que
  (anon + kernel + sock) − memory.current supera INCONSISTENT_MEMORY_BYTES. Se excluye de todos los
  cálculos que usan esa lectura: la media y el máximo de la memoria del servicio; la suma de
  servicios, de la que se excluye la pasada entera, porque exige los cuatro servicios en la misma
  pasada; y la trayectoria de memoria del servicio en el calentamiento, en la que el promedio de
  ese segundo usa solo las réplicas con lectura válida. No invalida la corrida. Su media y su
  máximo son de la fase; memory.current, sock y memory.current − (anon + file + kernel + sock),
  de todas las pasadas de la corrida, como el rango del heap usado del orquestador, de todas sus
  lecturas. La media del fan-out es el aumento de _sum entre el de _count entre la primera y la
  última lectura de Prometheus dentro de la fase.
- Los agregados entre corridas —calentamiento, sobrecarga y varianza— usan solo corridas válidas.
- Una celda es una combinación de versión, concurrencia y nivel de payload (tarea 5.3.1): el
  calentamiento y la varianza se calculan por celda, y nunca mezclan niveles de payload. La
  sobrecarga se calcula, como en R4, solo por versión, con N = 10: la serie que la mide no debe
  mezclar niveles.
- Las corridas sin el campo captura en sus metadatos son anteriores a la tarea 4.2.1, y todas se
  ejecutaron con captura.

Archivos:
1. resumen_corridas.csv: una fila por corrida de corridas.csv. Las columnas que una corrida sin
   captura no tiene van con «-».
2. calentamiento.csv y trayectorias_<versión>_c<N>_<payload>.csv, para cada celda con captura: trayectorias por segundos desde L0, hasta L0 + calentamiento + medición, del tiempo
   medio de respuesta y de la memoria de cada servicio; su promedio entre réplicas; el método de
   eliminación de datos iniciales (Jain, 1991, pp. 424–426) para l = 0…l_max sobre el promedio,
   con l_max = 60 o, en trayectorias más cortas, su longitud menos 10; el codo y el calentamiento
   propuesto.
3. sobrecarga.csv: X con captura y sin ella, con N = 10, el intervalo de confianza de su
   diferencia para observaciones no pareadas (Jain, 1991, §13.4.2, p. 210) y el resultado frente a
   H.5.1: cumple, no cumple o no concluyente.
4. varianza.csv: media, desviación y coeficiente de variación entre réplicas, por celda.
5. indicador_r4.csv: las comprobaciones de captura de cada corrida con captura.
6. comprobaciones.csv (tarea 5.3.1): una fila por corrida, con las respuestas 200 de la fase de
   medición y si son menos de MIN_OK_REQUESTS, los bytes que k6 recibe por iteración en la fase y
   las lecturas de memoria inconsistentes excluidas de cada servicio, en toda la corrida.
   La primera es una comprobación propia, no un criterio de validez: no invalida nada.
7. bytes_k6.csv (tarea 5.3.1): los bytes por iteración de k6 por versión y nivel de payload, sobre
   las corridas válidas: mínimo, media y máximo. Es el tamaño del tramo del orquestador a k6, que
   es HTTP/REST en las dos versiones, con cabeceras y troceado: no compara los protocolos
   internos. Los tamaños de los mensajes internos los calcula measurement/message-sizes.
8. dataset_corridas.csv (tarea 6.2.3): una fila por corrida de corridas.csv con los campos del
   dataset, en precisión completa —los dígitos de repr, sin exponente— y NA en los ausentes: la
   identificación y el bloque; las seis variables de respuesta de H.6.3 (Tabla H.12); y como
   descriptivas, la media, el p90 y el p95 del tiempo de respuesta, la utilización y la demanda de
   cada contenedor, la media y el máximo de la memoria de cada servicio, el máximo de la suma de
   servicios, el tiempo medio de cada rama, N_ef y Z, las lecturas excluidas de la fase y las
   pendientes de la memoria.
   - La demanda del sistema es la suma de las cuatro demandas de servicio: la CPU de los cuatro
     servicios en la fase entre las respuestas 200 de la fase, una razón de sumas (H.2.1).
   - La media y el máximo de la memoria del sistema son los de la serie de sumas de servicios de la
     fase, sin las pasadas con alguna lectura inconsistente o incompleta. Esas pasadas son las
     pasadas excluidas de la suma; las lecturas excluidas de un servicio son sus lecturas
     inconsistentes de la fase.
   - El tiempo medio de una rama se calcula como el del fan-out, con
     scattergather_branch_seconds_sum y _count de su etiqueta branch.
   - La pendiente de la memoria (H.5.2; definición del autor) es la de mínimos cuadrados de la
     memoria en uso frente al tiempo, sobre las pasadas de la fase sin lecturas inconsistentes,
     en MiB por minuto, de cada servicio y de la suma de servicios. Es descriptiva: sin intervalo
     ni prueba.

Bytes por iteración: la métrica data_received de la salida en bruto de k6, k6_<id>.csv.gz, que
k6 emite una vez por iteración con los bytes recibidos en ella. El script envía una solicitud por
iteración, de modo que es lo recibido por solicitud, cabeceras incluidas, sea cual sea su código.
Pertenece a la fase de medición la que tiene su marca en ella.

Usa solo la biblioteca estándar de Python.
"""

import argparse
import csv
import gzip
import json
import math
import sys
from collections import defaultdict
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

import run_checks
import run_record
import validate_capture
from run_record import SERVICES

REPO = Path(__file__).resolve().parent.parent
DEFAULT_RUNS_DIR = REPO / "runs"
OUTPUT_DIR = "analisis"

US_PER_S = 1_000_000
NS_PER_US = 1_000
NS_PER_MS = 1_000_000
NS_PER_S = 1_000_000_000
MIB = 1024 * 1024
OK_STATUS = 200
NA = "-"

READER = "cgroup-reader"
CONTAINERS = SERVICES + ("k6", "prometheus", READER)
LABELS = {"orchestrator-service": "orquestador", "catalog-service": "catalogo",
          "inventory-service": "inventario", "pricing-service": "precios", "k6": "k6",
          "prometheus": "prometheus", READER: "lector"}
ORCHESTRATOR = SERVICES[0]

# Campos del lector que usa el análisis, por archivo del cgroup.
READER_FIELDS = {("cpu.stat", "usage_usec"): "usage_usec",
                 ("memory.stat", "anon"): "anon", ("memory.stat", "file"): "file",
                 ("memory.stat", "kernel"): "kernel", ("memory.stat", "sock"): "sock",
                 ("memory.current", "current"): "current"}

FANOUT_SUM = ("scattergather_fanout_seconds_sum", run_checks.NO_LABELS)
FANOUT_COUNT = run_checks.FANOUT_COUNT
HEAP_USED = ("scattergather_heap_used_bytes", run_checks.NO_LABELS)
# Ramas del fan-out, con la etiqueta del servicio que llaman.
BRANCH_LABELS = dict(zip(validate_capture.BRANCHES, ("catalogo", "inventario", "precios")))
BRANCH_SUM = "scattergather_branch_seconds_sum"
BRANCH_COUNT = "scattergather_branch_seconds_count"

# dataset_corridas.csv (tarea 6.2.3): valor ausente y cabecera de la tabla de bloques.
DATASET_NA = "NA"
BLOCKS_HEADER = ["lista_sha256", "bloque"]
US_PER_MIN = 60 * US_PER_S

# Comprobación propia de la tarea 5.3.1: una corrida con menos respuestas 200 que esto en la fase de
# medición se señala en comprobaciones.csv. No es un criterio de validez.
MIN_OK_REQUESTS = 10_000

# Lectura de memoria inconsistente (tarea 5.3.1): (anon + kernel + sock) − memory.current por encima
# de esto, en la misma pasada. En v422 y v531 la diferencia es negativa en todas las pasadas salvo
# dos, de 21 y 395 MiB, con un sock de 22 y 397 MiB.
INCONSISTENT_MEMORY_BYTES = MIB

# Métrica de k6 con los bytes recibidos en cada iteración, en la salida en bruto.
K6_DATA_RECEIVED = "data_received"

PERCENTILES = (50, 90, 95, 99)

# Eliminación de datos iniciales (Jain, 1991, pp. 424–426) y regla del codo (decisión del autor,
# 26 oct 2026; piso absoluto, tarea 5.3.1): el codo es el menor l en [0, l_max] con
# |rc(l_max) − rc(l)| ≤ máx(KNEE_TOLERANCE · |rc(l_max)|, KNEE_ABSOLUTE_FLOOR): lo que le queda
# por recorrer a rc hasta su valor final es a lo sumo un 1 % del transitorio, o el piso absoluto
# si ese 1 % es menor. Si |rc| < 0,01 en todo [0, l_max], no hay transitorio y el codo es 0; si el
# codo pasa de l_max − 5, la trayectoria no se estabilizó y no hay codo. Los umbrales son una
# elección propia: Jain presenta los métodos como heurísticos (p. 423).
# l_max = 60, o la longitud de la trayectoria menos 10 si es más corta.
MAX_DELETED_S = 60
TAIL_KEPT_S = 10
# Lo que rc puede tener aún por recorrer en el codo, como fracción de |rc(l_max)|: un 1 % del
# transitorio. Sustituye al criterio anterior, |rc(l)| ≥ 0,99 · |rc(l_max)|.
KNEE_TOLERANCE = 0.01
# Piso absoluto de esa tolerancia (tarea 5.3.1): el cambio residual tolerado en la media, un 0,1 %
# de la media. Sin él, en un transitorio pequeño, el 1 % de |rc(l_max)| exigiría detener derivas
# lentas de una fracción de un 0,1 %, y el codo caería al final de la deriva y no del transitorio.
KNEE_ABSOLUTE_FLOOR = 0.001
NO_TRANSIENT = 0.01
KNEE_MARGIN_S = 5
WARMUP_ROUNDING_S = 5

# Sobrecarga de la captura (anexo H, H.5.1), con N = 10, frente al 5 % (Jain, 1991, Tabla 7.1,
# p. 100), con tres resultados fijados antes de la sesión v422 (decisión del autor, 26 oct 2026):
# cumple si el extremo superior de la reducción relativa del throughput es menor que el 5 % (se
# mantiene 1 s); no cumple si el extremo inferior es mayor (el intervalo pasa a 2 s en las dos
# versiones); y no concluyente si el intervalo contiene el 5 %: la diferencia frente al valor de
# referencia no es significativa y hacen falta más corridas (Jain, 1991, p. 210, paso 7).
OVERHEAD_CONCURRENCY = 10
OVERHEAD_LIMIT = 0.05
COMPLIES, FAILS, INCONCLUSIVE = "cumple", "no cumple", "no concluyente"


def overhead_verdict(low, high, limit=OVERHEAD_LIMIT):
    """Resultado frente a H.5.1 del intervalo [low, high] de la reducción relativa del
    throughput: cumple, no cumple o no concluyente; None sin intervalo."""
    if low is None or high is None:
        return None
    if high < limit:
        return COMPLIES
    if low > limit:
        return FAILS
    return INCONCLUSIVE

# Cuantiles t[0,975; ν] para ν = 1…30. Los grados no enteros se redondean hacia abajo (entrada 5).
T_975 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306,
         9: 2.262, 10: 2.228, 11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131,
         16: 2.120, 17: 2.110, 18: 2.101, 19: 2.093, 20: 2.086, 21: 2.080, 22: 2.074,
         23: 2.069, 24: 2.064, 25: 2.060, 26: 2.056, 27: 2.052, 28: 2.048, 29: 2.045,
         30: 2.042}


# Estadística.

def nearest_rank(ordered, p):
    """Percentil p (entero, 1–100) por rango más cercano de una lista ordenada; None si vacía."""
    if not ordered:
        return None
    rank = -(-p * len(ordered) // 100)
    return ordered[max(rank, 1) - 1]


def mean(values):
    return sum(values) / len(values) if values else None


def sample_sd(values):
    """Desviación típica muestral, con n − 1; None con menos de dos valores."""
    if len(values) < 2:
        return None
    m = mean(values)
    return math.sqrt(sum((v - m) ** 2 for v in values) / (len(values) - 1))


def coefficient_of_variation(values):
    sd, m = sample_sd(values), mean(values)
    return None if sd is None or not m else sd / m


def least_squares_slope(points):
    """Pendiente por mínimos cuadrados de [(x, y)], Σ(x − x̄)(y − ȳ) / Σ(x − x̄)², con fracciones
    exactas: con marcas en microsegundos desde 1970, los cuadrados rondan 10³⁰ y en coma flotante
    perderían las cifras de la pendiente. None con menos de dos puntos o sin variación en x."""
    if len(points) < 2:
        return None
    xs = [Fraction(x) for x, _ in points]
    ys = [Fraction(y) for _, y in points]
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx == 0:
        return None
    return float(sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx)


def memory_slope_mib_per_min(series):
    """Pendiente de la memoria [(t_us, bytes)] en MiB por minuto."""
    return least_squares_slope([(Fraction(t, US_PER_MIN), Fraction(v, MIB)) for t, v in series])


def t_quantile(nu):
    """t[0,975; ν] de la tabla, con ν redondeado hacia abajo. Devuelve (ν usado, t, nota)."""
    note = None
    used = math.floor(nu)
    if used < 1:
        used, note = 1, f"ν = {float(nu):.3f} < 1: se usa ν = 1"
    elif used > max(T_975):
        used, note = max(T_975), f"ν = {float(nu):.3f} > 30: se usa ν = 30"
    return used, T_975[used], note


def unpaired_ci(a, b):
    """Intervalo de confianza del 95 % de media(b) − media(a), observaciones no pareadas.

    Jain (1991), §13.4.2, «Unpaired Observations», p. 210, pasos 4 a 6:
        s = sqrt(s_a²/n_a + s_b²/n_b)
        ν = (s_a²/n_a + s_b²/n_b)² / [(1/(n_a+1))·(s_a²/n_a)² + (1/(n_b+1))·(s_b²/n_b)²] − 2
        (media_b − media_a) ∓ t[0,975; ν]·s
    Las varianzas y ν se calculan con fracciones exactas sobre los valores recibidos: así un ν
    que vale exactamente un entero no cae por debajo por el redondeo binario y pierde un grado
    al redondearlo hacia abajo. Devuelve None si algún grupo tiene menos de dos observaciones.
    """
    if len(a) < 2 or len(b) < 2:
        return None

    def variance_of_mean(values):
        exact = [Fraction(v) for v in values]
        m = sum(exact) / len(exact)
        return sum((v - m) ** 2 for v in exact) / (len(exact) - 1) / len(exact)

    na, nb = len(a), len(b)
    va, vb = variance_of_mean(a), variance_of_mean(b)
    diff = mean(b) - mean(a)
    s = math.sqrt(va + vb)
    denominator = va ** 2 / (na + 1) + vb ** 2 / (nb + 1)
    if denominator == 0:
        return {"diferencia": diff, "s": 0.0, "nu": None, "nu_usado": None, "t": None,
                "inferior": diff, "superior": diff, "nota": "varianzas nulas"}
    nu = (va + vb) ** 2 / denominator - 2
    used, t, note = t_quantile(nu)
    return {"diferencia": diff, "s": s, "nu": float(nu), "nu_usado": used, "t": t,
            "inferior": diff - t * s, "superior": diff + t * s, "nota": note}


# Calentamiento.

def max_deleted(length):
    """l_max de una trayectoria de length segundos: 60, o length − 10 si es más corta."""
    return min(MAX_DELETED_S, length - TAIL_KEPT_S)


def deletion_curve(trajectory, l_max=None):
    """Método de eliminación de datos iniciales: para l = 0…l_max, la media de la trayectoria
    sin sus l primeros segundos y rc(l) = (media_l − media_0) / media_0.

    l_max es, por defecto, max_deleted(len(trajectory)). Los segundos sin dato (None) no cuentan
    en las medias. Devuelve [(l, media_l, rc_l)]; vacía si l_max < 0.
    """
    if l_max is None:
        l_max = max_deleted(len(trajectory))
    curve = []
    base = None
    for deleted in range(0, min(l_max, len(trajectory) - 1) + 1):
        values = [v for v in trajectory[deleted:] if v is not None]
        if not values:
            break
        m = mean(values)
        if deleted == 0:
            base = m
        curve.append((deleted, m, (m - base) / base if base else None))
    return curve


def knee(rc):
    """Codo de la curva rc(l), l = 0…l_max (la lista entera): el menor l con
    |rc(l_max) − rc(l)| ≤ máx(0,01 · |rc(l_max)|, 0,001). 0 si |rc| < 0,01 en todo [0, l_max]:
    sin transitorio. None si el codo pasa de l_max − 5, o si no hay curva: la trayectoria no se
    estabilizó.
    """
    if not rc or any(v is None for v in rc):
        return None
    l_max = len(rc) - 1
    if max(abs(v) for v in rc) < NO_TRANSIENT:
        return 0
    tolerance = max(KNEE_TOLERANCE * abs(rc[l_max]), KNEE_ABSOLUTE_FLOOR)
    found = next(l for l, v in enumerate(rc) if abs(rc[l_max] - v) <= tolerance)
    return None if found > l_max - KNEE_MARGIN_S else found


def proposed_warmup(knees):
    """Máximo de los codos, redondeado hacia arriba a un múltiplo de 5 s; None si alguno no tiene
    codo (calentamiento indeterminado) o no hay ninguno."""
    if not knees or any(k is None for k in knees):
        return None
    return -(-max(knees) // WARMUP_ROUNDING_S) * WARMUP_ROUNDING_S


def second_of_request(end_ns, load_start_us):
    """Segundo desde L0 en que termina una solicitud: floor((fin − L0) / 1 s)."""
    return (end_ns - load_start_us * NS_PER_US) // NS_PER_S


def second_of_pass(t_us, load_start_us):
    """Segundo desde L0 de una pasada del lector: floor((t − L0) / 1 s)."""
    return (t_us - load_start_us) // US_PER_S


def in_phase(t_us, start_us, end_us):
    return start_us <= t_us < end_us


def seconds_with_fewer_replicas(trajectories):
    """Segundos de average_trajectories que se promediaron con menos réplicas que trayectorias,
    por un segundo sin dato en alguna: una lectura excluida o una pasada que no cayó en él."""
    length = max((len(t) for t in trajectories), default=0)
    return sum(1 for second in range(length)
               if sum(1 for t in trajectories if second < len(t) and t[second] is not None)
               < len(trajectories))


def average_trajectories(trajectories):
    """Promedio segundo a segundo de varias trayectorias, con los segundos que tengan dato."""
    length = max((len(t) for t in trajectories), default=0)
    averaged = []
    for second in range(length):
        values = [t[second] for t in trajectories if second < len(t) and t[second] is not None]
        averaged.append(mean(values))
    return averaged


# Lectura de una corrida.

def cpu_count(cpuset):
    """CPU de un conjunto como «8-11» o «0-1,4»; None si no se obtuvo."""
    if not cpuset or cpuset == run_record.NOT_OBTAINED:
        return None
    total = 0
    for part in cpuset.split(","):
        low, _, high = part.partition("-")
        total += int(high or low) - int(low) + 1
    return total


def read_requests(path, measure_start_us, measure_end_us, trajectory_s):
    """Solicitudes de la fase y trayectoria del tiempo de respuesta, en dos pasadas: la primera
    da L0 (run_checks.scan_requests), y la segunda asigna cada solicitud a su fase y a su
    segundo. La trayectoria usa solo las respuestas 200, como R."""
    load_start = run_checks.scan_requests(path)["primera_solicitud_us"]
    low, high = measure_start_us * NS_PER_US, measure_end_us * NS_PER_US
    ok_ns = []
    all_count = all_sum_ns = 0
    by_second_sum = [0] * trajectory_s
    by_second_count = [0] * trajectory_s
    for _, start_us, duration_ms, status in run_checks._request_rows(path):
        end_ns = run_checks.request_end_ns(start_us, duration_ms)
        duration_ns = end_ns - int(start_us) * NS_PER_US
        ok = int(status) == OK_STATUS
        if low <= end_ns < high:
            all_count += 1
            all_sum_ns += duration_ns
            if ok:
                ok_ns.append(duration_ns)
        if ok and load_start is not None:
            second = second_of_request(end_ns, load_start)
            if 0 <= second < trajectory_s:
                by_second_sum[second] += duration_ns
                by_second_count[second] += 1
    ok_ns.sort()
    trajectory = [s / c / NS_PER_MS if c else None
                  for s, c in zip(by_second_sum, by_second_count)]
    return {"l0_us": load_start, "ok_ns": ok_ns, "all_count": all_count,
            "all_sum_ns": all_sum_ns, "trajectory_r_ms": trajectory}


def read_k6_bytes(path, measure_start_us, measure_end_us):
    """Bytes de data_received por iteración en la fase de medición: {"n", "min", "max", "sum"},
    o None si la salida en bruto no tiene la métrica. Recorre el archivo línea a línea."""
    low, high = measure_start_us * NS_PER_US, measure_end_us * NS_PER_US
    prefix = K6_DATA_RECEIVED + ","
    seen = False
    count = total = 0
    smallest = largest = None
    with gzip.open(path, "rt", newline="") as f:
        for line in f:
            if not line.startswith(prefix):
                continue
            seen = True
            fields = line.split(",", 3)
            stamp = int(fields[1])
            if not low <= stamp < high:
                continue
            whole, _, fraction = fields[2].partition(".")
            if fraction.strip("0"):
                raise ValueError(f"{path}: data_received no entero: {fields[2]}")
            value = int(whole)
            count += 1
            total += value
            smallest = value if smallest is None else min(smallest, value)
            largest = value if largest is None else max(largest, value)
    if not seen:
        return None
    return {"n": count, "min": smallest, "max": largest, "sum": total}


def read_containers(path):
    """contenedores_<id>.csv como {contenedor: {t_us: {campo: valor}}}, solo con los campos del
    análisis."""
    data = defaultdict(lambda: defaultdict(dict))
    with open(path, newline="") as f:
        reader = csv.reader(f)
        next(reader, None)
        for row in reader:
            if len(row) != 6:
                continue
            key = READER_FIELDS.get((row[3], row[4]))
            if key is not None:
                data[row[2]][int(row[1])][key] = int(row[5])
    return data


def memory_in_use(fields):
    """anon + kernel + sock de una pasada (entrada 18), o None si falta algún campo o la lectura
    es inconsistente."""
    try:
        value = fields["anon"] + fields["kernel"] + fields["sock"]
    except KeyError:
        return None
    return None if inconsistent_memory(fields) else value


def inconsistent_memory(fields):
    """Si (anon + kernel + sock) − memory.current de la pasada supera INCONSISTENT_MEMORY_BYTES.
    Sin alguno de los cuatro valores no se puede decidir, y la lectura no se marca."""
    try:
        excess = fields["anon"] + fields["kernel"] + fields["sock"] - fields["current"]
    except KeyError:
        return False
    return excess > INCONSISTENT_MEMORY_BYTES


class Run:
    """Una corrida del registro de la serie, con lo que el análisis calcula de sus archivos."""

    def __init__(self, runs_dir, row):
        self.row = row
        self.id = row["id_corrida"]
        self.version = row["version"]
        self.concurrency = int(row["concurrencia"])
        self.payload = row["payload"]
        self.replica = int(row["replica"])
        self.position = int(row["posicion"])
        self.valid = row["valida"] == "true"
        self.causes = row["causa_invalidez"]
        self.m0 = int(row["t_inicio_medicion_us"])
        self.m1 = int(row["t_fin_medicion_us"])
        self.dir = Path(runs_dir) / self.id
        self.meta = self._json(f"metadatos_{self.id}.json") or {}
        self.list_sha256 = (self.meta.get("sesion") or {}).get("lista_sha256")
        params = self.meta.get("parametros", {})
        self.legacy = "captura" not in params
        self.capture = params.get("captura", "si")
        self.warmup_s = params.get("calentamiento_s")
        self.measurement_s = params.get("medicion_s")
        self.trajectory_s = (self.warmup_s + self.measurement_s
                             if self.warmup_s is not None and self.measurement_s is not None
                             else 0)
        self.requests = None
        self.containers = None
        self.orchestrator = None
        self.k6_bytes = None
        self.load()

    def _json(self, name):
        try:
            with open(self.dir / name) as f:
                return json.load(f)
        except (FileNotFoundError, ValueError):
            return None

    def path(self, prefix, suffix=".csv"):
        return self.dir / f"{prefix}_{self.id}{suffix}"

    def load(self):
        if self.path("solicitudes").exists():
            self.requests = read_requests(self.path("solicitudes"), self.m0, self.m1,
                                          self.trajectory_s)
        if self.capture == "si" and self.path("contenedores").exists():
            self.containers = read_containers(self.path("contenedores"))
        if self.capture == "si" and self.path("orquestador").exists():
            self.orchestrator = run_checks.load_orchestrator(self.path("orquestador"))
        if self.path("k6", ".csv.gz").exists():
            self.k6_bytes = read_k6_bytes(self.path("k6", ".csv.gz"), self.m0, self.m1)
        self.compute()

    # Cálculos de una corrida.

    def compute(self):
        self.phase_s = (self.m1 - self.m0) / US_PER_S
        r = self.requests
        self.x = self.x_all = self.r_all_s = self.n_ef = self.z_s = None
        self.r = {}
        if r is not None and self.phase_s > 0:
            ok_ms = [ns / NS_PER_MS for ns in r["ok_ns"]]
            self.x = len(ok_ms) / self.phase_s
            self.r = {"media": mean(ok_ms),
                      **{p: nearest_rank(ok_ms, p) for p in PERCENTILES}}
            if r["all_count"]:
                self.x_all = r["all_count"] / self.phase_s
                self.r_all_s = r["all_sum_ns"] / r["all_count"] / NS_PER_S
                self.n_ef = self.x_all * self.r_all_s
                self.z_s = self.concurrency / self.x_all - self.r_all_s
        self.utilization, self.demand_ms = {}, {}
        self.memory = {}
        self.memory_sum_mean = None
        self.trajectory_mem = {}
        self.excluded_readings = {}
        # Para dataset_corridas.csv: series de la fase [(t_us, bytes)], de cada servicio y de la
        # suma de servicios, sin lecturas inconsistentes; lecturas excluidas de la fase y pasadas
        # excluidas de la suma.
        self.memory_phase = {}
        self.memory_sum_series = []
        self.excluded_phase_readings = {}
        self.excluded_sum_passes = None
        if self.containers is not None:
            self.compute_containers()
        self.fanout_ms = self.heap_min = self.heap_max = None
        self.branch_ms = {}
        if self.orchestrator is not None:
            self.compute_orchestrator()

    def cpus(self, container):
        limits = (self.meta.get("contenedores", {}).get(container) or {}).get("limites") or {}
        return cpu_count(limits.get("cpuset.cpus.effective"))

    def compute_containers(self):
        for container in CONTAINERS:
            passes = self.containers.get(container)
            if not passes:
                continue
            phase = sorted(t for t in passes
                           if in_phase(t, self.m0, self.m1) and "usage_usec" in passes[t])
            if len(phase) >= 2:
                first, last = phase[0], phase[-1]
                rate = (passes[last]["usage_usec"] - passes[first]["usage_usec"]) / (last - first)
                cpus = self.cpus(container)
                if cpus:
                    self.utilization[container] = rate / cpus
                if self.x:
                    self.demand_ms[container] = rate / self.x * 1000
        for service in SERVICES:
            passes = self.containers.get(service)
            if not passes:
                continue
            self.excluded_readings[service] = sum(inconsistent_memory(f) for f in passes.values())
            self.excluded_phase_readings[service] = sum(
                inconsistent_memory(f) for t, f in passes.items() if in_phase(t, self.m0, self.m1))
            in_use = [memory_in_use(f) for t, f in passes.items() if in_phase(t, self.m0, self.m1)]
            in_use = [v for v in in_use if v is not None]
            self.memory_phase[service] = sorted(
                (t, memory_in_use(f)) for t, f in passes.items()
                if in_phase(t, self.m0, self.m1) and memory_in_use(f) is not None)
            residue = [f["current"] - (f["anon"] + f["file"] + f["kernel"] + f["sock"])
                       for f in passes.values()
                       if all(k in f for k in ("current", "anon", "file", "kernel", "sock"))]
            self.memory[service] = {
                "media": mean(in_use), "maximo": max(in_use, default=None),
                "current_max": max((f["current"] for f in passes.values() if "current" in f),
                                   default=None),
                "sock_max": max((f["sock"] for f in passes.values() if "sock" in f),
                                default=None),
                "residuo_max": max(residue, default=None)}
        sums = []
        times = set.intersection(*(set(self.containers.get(s, {})) for s in SERVICES))
        for t in sorted(times):
            if in_phase(t, self.m0, self.m1):
                values = [memory_in_use(self.containers[s][t]) for s in SERVICES]
                if None not in values:
                    sums.append(sum(values))
                    self.memory_sum_series.append((t, sum(values)))
        self.memory_sum_mean = mean(sums)
        phase_passes = {t for s in SERVICES for t in self.containers.get(s, {})
                        if in_phase(t, self.m0, self.m1)}
        self.excluded_sum_passes = len(phase_passes) - len(sums)
        l0 = self.requests["l0_us"] if self.requests else None
        if l0 is not None and self.trajectory_s:
            for service in SERVICES:
                buckets = defaultdict(list)
                for t, fields in self.containers.get(service, {}).items():
                    second = second_of_pass(t, l0)
                    value = memory_in_use(fields)
                    if 0 <= second < self.trajectory_s and value is not None:
                        buckets[second].append(value / MIB)
                self.trajectory_mem[service] = [mean(buckets[s]) if buckets[s] else None
                                                for s in range(self.trajectory_s)]

    def timer_mean_ms(self, sum_key, count_key):
        """Media de un temporizador del orquestador en la fase, en ms: el aumento de _sum entre el
        aumento de _count, entre la primera y la última lectura de la fase que tienen los dos.
        None con menos de dos lecturas o sin aumento de _count."""
        sums = [(t, v) for t, v in self.orchestrator.get(sum_key, [])
                if in_phase(t, self.m0, self.m1)]
        counts = dict((t, v) for t, v in self.orchestrator.get(count_key, [])
                      if in_phase(t, self.m0, self.m1))
        sums = [(t, v) for t, v in sums if t in counts]
        if len(sums) >= 2:
            (t0, s0), (t1, s1) = sums[0], sums[-1]
            delta = counts[t1] - counts[t0]
            if delta:
                return float((s1 - s0) / delta) * 1000
        return None

    def compute_orchestrator(self):
        self.fanout_ms = self.timer_mean_ms(FANOUT_SUM, FANOUT_COUNT)
        for branch in BRANCH_LABELS:
            tags = f"branch={branch}"
            self.branch_ms[branch] = self.timer_mean_ms((BRANCH_SUM, tags), (BRANCH_COUNT, tags))
        heap = [float(v) for _, v in self.orchestrator.get(HEAP_USED, [])]
        if heap:
            self.heap_min, self.heap_max = min(heap) / MIB, max(heap) / MIB

    def threads(self, service):
        entry = (self.meta.get("hilos") or {}).get(service)
        if not entry:
            return None
        return entry.get("total", "error" if "error" in entry else None)

    def memory_events(self, service):
        return (self.meta.get("contenedores", {}).get(service) or {}).get("memory_events") or {}

    def k6_below_orchestrator(self):
        u_k6, u_orq = self.utilization.get("k6"), self.utilization.get(ORCHESTRATOR)
        if u_k6 is None or u_orq is None:
            return None
        return u_k6 < u_orq

    def demand_sum_services(self):
        values = [self.demand_ms.get(s) for s in SERVICES]
        return None if None in values else sum(values)

    def label(self):
        return f"r{self.replica}p{self.position}"

    def cell(self):
        """Celda de la corrida: versión, concurrencia y nivel de payload."""
        return (self.version, self.concurrency, self.payload)

    def ok_requests(self):
        """Respuestas 200 de la fase de medición, o None sin el archivo de solicitudes."""
        return None if self.requests is None else len(self.requests["ok_ns"])


# Formato.

def fmt(value, digits=3):
    if value is None:
        return NA
    if isinstance(value, bool):
        return "si" if value else "no"
    if isinstance(value, str):
        return value
    if isinstance(value, int):
        return str(value)
    return f"{value:.{digits}f}"


def write_csv(path, header, rows):
    with open(path, "w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


# 1. resumen_corridas.csv.

def summary_header():
    header = ["id_corrida", "version", "concurrencia", "payload", "replica", "captura", "valida",
              "causas",
              "x_200_por_s", "r_media_ms", "r_mediana_ms", "r_p90_ms", "r_p95_ms", "r_p99_ms",
              "x_todas_por_s", "r_todas_media_ms", "n_ef", "z_us"]
    for c in CONTAINERS:
        header += [f"u_{LABELS[c]}", f"d_{LABELS[c]}_ms"]
    header.append("k6_menor_que_orquestador")
    for s in SERVICES:
        label = LABELS[s]
        header += [f"mem_media_mib_{label}", f"mem_max_mib_{label}", f"current_max_mib_{label}",
                   f"events_max_{label}", f"oom_kill_{label}", f"sock_max_mib_{label}",
                   f"residuo_max_mib_{label}"]
    header += ["fanout_media_ms", "heap_usado_min_mib", "heap_usado_max_mib"]
    header += [f"hilos_{LABELS[s]}" for s in SERVICES]
    return header


def summary_row(run):
    def mib(value):
        return None if value is None else value / MIB
    row = [run.id, run.version, run.concurrency, run.payload, run.replica, run.capture,
           fmt(run.valid), run.causes or NA,
           fmt(run.x, 1), fmt(run.r.get("media"), 4), fmt(run.r.get(50), 4),
           fmt(run.r.get(90), 4), fmt(run.r.get(95), 4), fmt(run.r.get(99), 4),
           fmt(run.x_all, 1), fmt(None if run.r_all_s is None else run.r_all_s * 1000, 4),
           fmt(run.n_ef, 3), fmt(None if run.z_s is None else run.z_s * US_PER_S, 1)]
    for c in CONTAINERS:
        row += [fmt(run.utilization.get(c), 4), fmt(run.demand_ms.get(c), 4)]
    row.append(fmt(run.k6_below_orchestrator()))
    for s in SERVICES:
        m = run.memory.get(s, {})
        events = run.memory_events(s)
        row += [fmt(mib(m.get("media"))), fmt(mib(m.get("maximo"))),
                fmt(mib(m.get("current_max"))), fmt(events.get("max")),
                fmt(events.get("oom_kill")), fmt(mib(m.get("sock_max"))),
                fmt(mib(m.get("residuo_max")))]
    row += [fmt(run.fanout_ms, 4), fmt(run.heap_min, 1), fmt(run.heap_max, 1)]
    row += [fmt(run.threads(s)) for s in SERVICES]
    return row


# 2. Calentamiento.

TRAJECTORIES = ("r_media_ms",) + tuple(f"mem_mib_{LABELS[s]}" for s in SERVICES)


def run_trajectory(run, name):
    if name == "r_media_ms":
        return run.requests["trajectory_r_ms"] if run.requests else []
    service = next(s for s in SERVICES if name == f"mem_mib_{LABELS[s]}")
    return run.trajectory_mem.get(service, [])


def warmup(runs, out_dir):
    """Escribe calentamiento.csv y las trayectorias. Devuelve (codos, propuesto) para el
    resumen."""
    groups = defaultdict(list)
    for run in runs:
        if run.capture == "si" and run.valid and run.requests:
            groups[run.cell()].append(run)
    knees = []
    summary_rows = []
    for (version, concurrency, payload), group in sorted(groups.items()):
        group.sort(key=lambda r: (r.replica, r.position))
        columns, curves = {}, {}
        for name in TRAJECTORIES:
            per_run = [run_trajectory(run, name) for run in group]
            averaged = average_trajectories(per_run)
            curve = deletion_curve(averaged)
            k = knee([rc for _, _, rc in curve])
            knees.append(((version, concurrency, payload, name), k))
            summary_rows.append([version, concurrency, payload, name, len(group), len(averaged),
                                 seconds_with_fewer_replicas(per_run), len(curve) - 1,
                                 NA if k is None else k, "" if k is not None else "sin codo"])
            columns[name] = (per_run, averaged)
            curves[name] = curve
        header = ["segundo"]
        for name in TRAJECTORIES:
            header += [f"{name}_{run.label()}" for run in group]
            header += [f"{name}_promedio", f"{name}_media_sin_l", f"{name}_rc"]
        length = max(len(columns[name][1]) for name in TRAJECTORIES)
        rows = []
        for second in range(length):
            row = [second]
            for name in TRAJECTORIES:
                per_run, averaged = columns[name]
                row += [fmt(t[second] if second < len(t) else None, 4) for t in per_run]
                row.append(fmt(averaged[second] if second < len(averaged) else None, 4))
                curve = curves[name]
                if second < len(curve):
                    row += [fmt(curve[second][1], 4), fmt(curve[second][2], 5)]
                else:
                    row += [NA, NA]
            rows.append(row)
        write_csv(out_dir / f"trayectorias_{version}_c{concurrency}_{payload}.csv", header, rows)
    proposal = proposed_warmup([k for _, k in knees])
    missing = [key for key, k in knees if k is None]
    note = ""
    if missing:
        note = "sin codo: " + "; ".join(f"{v} c{n} {p} {t}" for v, n, p, t in missing)
        present = [k for _, k in knees if k is not None]
        if present:
            note += (f"; máximo de los que tienen codo: {max(present)} s, redondeado "
                     f"{proposed_warmup(present)} s")
    summary_rows.append(["propuesto", "", "", "", "", "", "", "",
                         "indeterminado" if proposal is None else proposal, note])
    write_csv(out_dir / "calentamiento.csv",
              ["version", "concurrencia", "payload", "trayectoria", "replicas", "segundos",
               "segundos_con_menos_replicas", "l_max", "codo_s", "nota"], summary_rows)
    return knees, proposal, note


# 3. Sobrecarga.

def overhead(runs, out_dir):
    rows = []
    results = {}
    for version in run_record.VERSIONS:
        group = [r for r in runs if r.version == version and r.valid
                 and r.concurrency == OVERHEAD_CONCURRENCY and r.x is not None]
        with_capture = [r for r in group if r.capture == "si"]
        without = [r for r in group if r.capture == "no"]
        if not with_capture and not without:
            continue
        x_si, x_no = [r.x for r in with_capture], [r.x for r in without]
        ci = unpaired_ci(x_si, x_no)
        mean_no = mean(x_no)
        notes = []
        reduction = low = high = None
        verdict = None
        if ci is None:
            notes.append("menos de dos corridas válidas en algún modo: sin intervalo")
            if x_si and x_no:
                reduction = (mean_no - mean(x_si)) / mean_no
        else:
            if ci["nota"]:
                notes.append(ci["nota"])
            reduction = ci["diferencia"] / mean_no
            low, high = ci["inferior"] / mean_no, ci["superior"] / mean_no
            verdict = overhead_verdict(low, high)
        results[version] = {"reduccion": reduction, "inferior": low, "superior": high,
                            "resultado": verdict, "n": (len(x_si), len(x_no))}
        rows.append([
            version, len(x_si), fmt(mean(x_si), 1), fmt(sample_sd(x_si), 1),
            len(x_no), fmt(mean_no, 1), fmt(sample_sd(x_no), 1),
            fmt(None if not (x_si and x_no) else mean_no - mean(x_si), 1),
            fmt(ci and ci["s"], 2), fmt(ci and ci["nu"], 3), fmt(ci and ci["nu_usado"]),
            fmt(ci and ci["t"], 3), fmt(ci and ci["inferior"], 1), fmt(ci and ci["superior"], 1),
            fmt(reduction, 5), fmt(low, 5), fmt(high, 5), fmt(verdict),
            fmt(mean([r.r.get(50) for r in with_capture if r.r.get(50) is not None]), 4),
            fmt(mean([r.r.get(50) for r in without if r.r.get(50) is not None]), 4),
            fmt(mean([r.utilization[READER] for r in with_capture
                      if READER in r.utilization]), 5),
            fmt(mean([r.utilization["prometheus"] for r in with_capture
                      if "prometheus" in r.utilization]), 5),
            "; ".join(notes)])
    write_csv(out_dir / "sobrecarga.csv",
              ["version", "n_si", "x_media_si", "x_desv_si", "n_no", "x_media_no", "x_desv_no",
               "diferencia_no_menos_si", "s", "nu", "nu_usado", "t_0975", "ic_inferior",
               "ic_superior", "reduccion", "reduccion_inferior", "reduccion_superior",
               "resultado_h51", "r_mediana_media_si_ms", "r_mediana_media_no_ms",
               "u_lector_media_si", "u_prometheus_media_si", "nota"], rows)
    return results


# 4. Varianza.

VARIANCE_METRICS = (
    ("x_200", lambda r: r.x),
    ("r_mediana_ms", lambda r: r.r.get(50)),
    ("r_p99_ms", lambda r: r.r.get(99)),
    ("d_orquestador_ms", lambda r: r.demand_ms.get(ORCHESTRATOR)),
    ("d_suma_servicios_ms", lambda r: r.demand_sum_services()),
    ("mem_media_suma_servicios_mib",
     lambda r: None if r.memory_sum_mean is None else r.memory_sum_mean / MIB),
)


def variance(runs, out_dir):
    groups = defaultdict(list)
    for run in runs:
        if run.capture == "si" and run.valid:
            groups[run.cell()].append(run)
    header = ["version", "concurrencia", "payload", "n"]
    for name, _ in VARIANCE_METRICS:
        header += [f"{name}_media", f"{name}_desv", f"{name}_cv"]
    rows = []
    for (version, concurrency, payload), group in sorted(groups.items()):
        row = [version, concurrency, payload, len(group)]
        for _, metric in VARIANCE_METRICS:
            values = [v for v in (metric(r) for r in group) if v is not None]
            row += [fmt(mean(values), 4), fmt(sample_sd(values), 4),
                    fmt(coefficient_of_variation(values), 5)]
        rows.append(row)
    write_csv(out_dir / "varianza.csv", header, rows)
    return rows


# 6 y 7. Comprobaciones de la tarea 5.3.1 y bytes del tramo hacia k6.

def checks(runs, out_dir):
    """Escribe comprobaciones.csv. Devuelve las corridas con menos de MIN_OK_REQUESTS
    respuestas 200 en la fase de medición."""
    rows = []
    few = []
    for run in runs:
        ok = run.ok_requests()
        below = None if ok is None else ok < MIN_OK_REQUESTS
        if below:
            few.append(run)
        b = run.k6_bytes
        rows.append([run.id, run.version, run.concurrency, run.payload, run.capture,
                     fmt(run.valid), fmt(ok), fmt(below),
                     fmt(b and b["n"]), fmt(b and b["min"]),
                     fmt(b["sum"] / b["n"] if b and b["n"] else None, 2), fmt(b and b["max"])]
                    + [fmt(run.excluded_readings.get(s)) for s in SERVICES])
    write_csv(out_dir / "comprobaciones.csv",
              ["id_corrida", "version", "concurrencia", "payload", "captura", "valida",
               "solicitudes_200_medicion", f"menos_de_{MIN_OK_REQUESTS}", "iteraciones_k6",
               "bytes_k6_min", "bytes_k6_media", "bytes_k6_max"]
              + [f"lecturas_memoria_excluidas_{LABELS[s]}" for s in SERVICES], rows)
    return few


def k6_bytes(runs, out_dir):
    """Escribe bytes_k6.csv: bytes por iteración por versión y nivel de payload, sobre las
    iteraciones de la fase de medición de las corridas válidas."""
    groups = defaultdict(list)
    for run in runs:
        if run.valid and run.k6_bytes and run.k6_bytes["n"]:
            groups[(run.version, run.payload)].append(run)
    rows = []
    for (version, payload), group in sorted(groups.items()):
        n = sum(r.k6_bytes["n"] for r in group)
        rows.append([version, payload, len(group), n,
                     min(r.k6_bytes["min"] for r in group),
                     fmt(sum(r.k6_bytes["sum"] for r in group) / n, 2),
                     max(r.k6_bytes["max"] for r in group)])
    write_csv(out_dir / "bytes_k6.csv",
              ["version", "payload", "corridas", "iteraciones", "bytes_min", "bytes_media",
               "bytes_max"], rows)
    return rows


# 5. Indicador de R4.

def check(validity, key):
    entry = validity.get(key)
    return None if entry is None else bool(entry.get("pasa"))


def validator(meta, key):
    entry = (meta.get("validadores") or {}).get(key)
    return None if entry is None else entry.get("codigo") == 0


def no_empty_fields(meta):
    """La comprobación b) de los tres validadores, leída de su salida en los metadatos."""
    outputs = [v.get("salida", "") for v in (meta.get("validadores") or {}).values()]
    if len(outputs) < 3:
        return None
    return all("b) Campos vacíos: pasa" in out for out in outputs)


INDICATOR_CHECKS = (
    ("series_contenedores", lambda m: check(m.get("validez", {}), "series_contenedores")),
    ("series_orquestador", lambda m: check(m.get("validez", {}), "series_orquestador")),
    ("validador_contenedores", lambda m: validator(m, "contenedores")),
    ("validador_orquestador", lambda m: validator(m, "orquestador")),
    ("validador_solicitudes", lambda m: validator(m, "solicitudes")),
    ("filas_igual_http_reqs", lambda m: check(m.get("validez", {}), "solicitudes")),
    ("balance_de_flujo", lambda m: check(m.get("validez", {}), "balance_de_flujo")),
    ("sin_campos_vacios", no_empty_fields),
)


def indicator(runs, out_dir):
    rows = []
    every = True
    count = 0
    for run in runs:
        if run.capture != "si":
            continue
        count += 1
        results = [f(run.meta) for _, f in INDICATOR_CHECKS]
        every = every and all(r is True for r in results)
        rows.append([run.id, fmt(run.valid)] + [fmt(r) for r in results])
    complies = every and count > 0
    rows.append(["todas_las_corridas_con_captura", "",
                 *[""] * (len(INDICATOR_CHECKS) - 1), fmt(complies)])
    write_csv(out_dir / "indicador_r4.csv",
              ["id_corrida", "valida"] + [name for name, _ in INDICATOR_CHECKS], rows)
    return complies, count


# 8. dataset_corridas.csv (tarea 6.2.3).

def full(value):
    """Valor de dataset_corridas.csv en precisión completa: los dígitos de repr de un float, que
    lo reproducen exactamente, escritos sin exponente; NA si falta."""
    if value is None:
        return DATASET_NA
    if isinstance(value, bool):
        return "si" if value else "no"
    if isinstance(value, (int, str)):
        return str(value)
    if not math.isfinite(value):
        raise ValueError(f"valor no finito en el dataset: {value!r}")
    return format(Decimal(repr(float(value))), "f")


def load_block_table(path):
    """Tabla de bloques: {lista_sha256: bloque}. ValueError si la cabecera no es
    lista_sha256,bloque, si un bloque no es un entero positivo o si una suma se repite."""
    with open(path, newline="") as f:
        reader = csv.reader(f)
        if next(reader, None) != BLOCKS_HEADER:
            raise ValueError(f"{path}: la cabecera no es {','.join(BLOCKS_HEADER)}")
        table = {}
        for row in reader:
            if len(row) != 2 or not row[1].isdigit() or int(row[1]) < 1:
                raise ValueError(f"{path}, línea {reader.line_num}: fila no válida: {row}")
            if row[0] in table:
                raise ValueError(f"{path}: lista_sha256 repetido: {row[0]}")
            table[row[0]] = int(row[1])
    return table


def assign_blocks(runs, table):
    """Bloque de cada corrida, {id_corrida: bloque}, por el lista_sha256 de sus metadatos; sin
    tabla, None en todas. ValueError si alguna suma no está en la tabla: no se deriva un NA."""
    if table is None:
        return {run.id: None for run in runs}
    unknown = [run for run in runs if run.list_sha256 not in table]
    if unknown:
        raise ValueError("lista_sha256 fuera de la tabla de bloques: " + "; ".join(
            f"{run.id} ({run.list_sha256})" for run in unknown))
    return {run.id: table[run.list_sha256] for run in runs}


def dataset_header():
    header = ["id_corrida", "version", "concurrencia", "payload", "replica", "posicion", "bloque",
              "lista_sha256", "captura", "valida",
              # Las seis variables de respuesta de H.6.3 (Tabla H.12).
              "x_200_por_s", "r_mediana_ms", "r_p99_ms", "d_suma_servicios_ms",
              "mem_media_suma_servicios_mib", "fanout_media_ms",
              # Descriptivas.
              "r_media_ms", "r_p90_ms", "r_p95_ms"]
    for c in CONTAINERS:
        header += [f"u_{LABELS[c]}", f"d_{LABELS[c]}_ms"]
    for s in SERVICES:
        header += [f"mem_media_mib_{LABELS[s]}", f"mem_max_mib_{LABELS[s]}"]
    header.append("mem_max_suma_servicios_mib")
    header += [f"rama_media_ms_{label}" for label in BRANCH_LABELS.values()]
    header += ["n_ef", "z_us"]
    header += [f"lecturas_excluidas_medicion_{LABELS[s]}" for s in SERVICES]
    header.append("pasadas_excluidas_suma_servicios")
    header += [f"mem_pendiente_mib_min_{LABELS[s]}" for s in SERVICES]
    header.append("mem_pendiente_mib_min_suma_servicios")
    return header


def dataset_row(run, block):
    def mib(value):
        return None if value is None else value / MIB

    def slope(series):
        return memory_slope_mib_per_min(series) if series else None
    sums = [v for _, v in run.memory_sum_series]
    row = [run.id, run.version, run.concurrency, run.payload, run.replica, run.position, block,
           run.list_sha256, run.capture, run.valid,
           run.x, run.r.get(50), run.r.get(99), run.demand_sum_services(),
           mib(run.memory_sum_mean), run.fanout_ms,
           run.r.get("media"), run.r.get(90), run.r.get(95)]
    for c in CONTAINERS:
        row += [run.utilization.get(c), run.demand_ms.get(c)]
    for s in SERVICES:
        m = run.memory.get(s, {})
        row += [mib(m.get("media")), mib(m.get("maximo"))]
    row.append(mib(max(sums, default=None)))
    row += [run.branch_ms.get(branch) for branch in BRANCH_LABELS]
    row += [run.n_ef, None if run.z_s is None else run.z_s * US_PER_S]
    row += [run.excluded_phase_readings.get(s) for s in SERVICES]
    row.append(run.excluded_sum_passes)
    row += [slope(run.memory_phase.get(s)) for s in SERVICES]
    row.append(slope(run.memory_sum_series))
    return [full(v) for v in row]


def dataset(runs, blocks, out_dir):
    rows = [dataset_row(run, blocks[run.id]) for run in runs]
    write_csv(out_dir / "dataset_corridas.csv", dataset_header(), rows)
    return rows


# Programa.

def load_series(runs_dir, series):
    registry = Path(runs_dir) / series / run_record.REGISTRY_NAME
    with open(registry, newline="") as f:
        rows = list(csv.DictReader(f))
    if rows and tuple(rows[0]) != run_record.CORRIDAS_HEADER:
        raise ValueError(f"{registry} no tiene la cabecera de H.5.3")
    return [Run(runs_dir, row) for row in rows]


def percent(value, digits=1):
    return NA if value is None else f"{value * 100:.{digits}f} %"


def print_summary(series, runs, out_dir, knees, proposal, note, overhead_results, complies,
                  count, few, bytes_rows):
    valid = sum(r.valid for r in runs)
    with_capture = sum(r.capture == "si" for r in runs)
    print(f"Serie {series}: {len(runs)} corridas, {valid} válidas; {with_capture} con captura y "
          f"{len(runs) - with_capture} sin captura")
    if any(r.legacy for r in runs):
        print("  (corridas sin el campo captura: anteriores a la tarea 4.2.1, todas con captura)")
    print(f"{'corrida':<34} {'cap':>3} {'válida':>6} {'X 200/s':>9} {'R med ms':>9} "
          f"{'R p99 ms':>9} {'U orq':>6} {'U k6':>6}")
    for r in runs:
        print(f"{r.id:<34} {r.capture:>3} {fmt(r.valid):>6} {fmt(r.x, 1):>9} "
              f"{fmt(r.r.get(50), 3):>9} {fmt(r.r.get(99), 3):>9} "
              f"{percent(r.utilization.get(ORCHESTRATOR)):>6} "
              f"{percent(r.utilization.get('k6')):>6}")
    print("Calentamiento (codo en s por trayectoria):")
    by_group = defaultdict(list)
    for (version, concurrency, payload, name), k in knees:
        by_group[(version, concurrency, payload)].append(
            f"{name}={'sin codo' if k is None else k}")
    for (version, concurrency, payload), items in sorted(by_group.items()):
        print(f"  {version} c{concurrency} {payload}: " + ", ".join(items))
    print(f"  propuesto: {'indeterminado' if proposal is None else f'{proposal} s'}"
          + (f" ({note})" if note else ""))
    print(f"Sobrecarga (N = {OVERHEAD_CONCURRENCY}; frente al {OVERHEAD_LIMIT:.0%} de H.5.1: "
          f"cumple, no cumple o no concluyente):")
    for version, res in overhead_results.items():
        print(f"  {version}: n = {res['n'][0]} con captura, {res['n'][1]} sin; reducción "
              f"{percent(res['reduccion'], 2)} (IC 95 %: {percent(res['inferior'], 2)} a "
              f"{percent(res['superior'], 2)}); resultado: {fmt(res['resultado'])}")
    print(f"Indicador de R4: {count} corridas con captura; todas cumplen las comprobaciones de "
          f"captura: {fmt(complies)}")
    print(f"Corridas con menos de {MIN_OK_REQUESTS} respuestas 200 en la medición (comprobación, "
          f"no criterio de validez): {len(few)}"
          + (": " + ", ".join(r.id for r in few) if few else ""))
    print("Bytes por iteración de k6, tramo del orquestador a k6 (no los mensajes internos):")
    for version, payload, _, _, low, average, high in bytes_rows:
        print(f"  {version} {payload}: mínimo {low}, media {average}, máximo {high}")
    print(f"Archivos en {out_dir}")


def parse_args(argv):
    parser = argparse.ArgumentParser(prog="analyze_series.py",
                                     description="Analiza una serie de corridas.")
    parser.add_argument("series", metavar="serie")
    parser.add_argument("--runs-dir", default=str(DEFAULT_RUNS_DIR), metavar="directorio")
    parser.add_argument("--bloques", metavar="tabla",
                        help="CSV lista_sha256,bloque con el bloque de cada lista de la serie")
    return parser.parse_args(argv)


def main(argv):
    args = parse_args(argv)
    if not run_record.LABEL_PATTERN.fullmatch(args.series):
        print(f"analyze_series: serie no válida: {args.series!r}", file=sys.stderr)
        return 2
    try:
        runs = load_series(args.runs_dir, args.series)
        blocks = assign_blocks(runs, None if args.bloques is None
                               else load_block_table(args.bloques))
    except (OSError, ValueError) as e:
        print(f"analyze_series: {e}", file=sys.stderr)
        return 2
    out_dir = Path(args.runs_dir) / args.series / OUTPUT_DIR
    out_dir.mkdir(exist_ok=True)
    write_csv(out_dir / "resumen_corridas.csv", summary_header(),
              [summary_row(r) for r in runs])
    knees, proposal, note = warmup(runs, out_dir)
    overhead_results = overhead(runs, out_dir)
    variance(runs, out_dir)
    complies, count = indicator(runs, out_dir)
    few = checks(runs, out_dir)
    bytes_rows = k6_bytes(runs, out_dir)
    dataset(runs, blocks, out_dir)
    print_summary(args.series, runs, out_dir, knees, proposal, note, overhead_results,
                  complies, count, few, bytes_rows)
    print(f"Dataset por corrida: {len(runs)} filas en dataset_corridas.csv; bloques "
          + ("de " + args.bloques if args.bloques else "NA (sin --bloques)"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
