"""Pruebas del análisis de una serie (tarea 4.2.1), sobre datos sintéticos."""

import contextlib
import csv
import gzip
import hashlib
import io
import json
import math
import tempfile
import unittest
from pathlib import Path

import analyze_series as an
import run_record

S = 1_000_000
MS_NS = 1_000_000


class StatisticsTest(unittest.TestCase):

    def test_nearest_rank(self):
        values = list(range(1, 11))
        self.assertEqual(an.nearest_rank(values, 50), 5)
        self.assertEqual(an.nearest_rank(values, 90), 9)
        self.assertEqual(an.nearest_rank(values, 95), 10)
        self.assertEqual(an.nearest_rank(values, 99), 10)
        self.assertEqual(an.nearest_rank([7], 50), 7)
        self.assertIsNone(an.nearest_rank([], 50))
        # 200 valores: el p99 es el de rango 198, no una interpolación.
        self.assertEqual(an.nearest_rank(list(range(1, 201)), 99), 198)

    def test_sample_sd_and_cv(self):
        self.assertAlmostEqual(an.sample_sd([10, 12, 14]), 2.0)
        self.assertIsNone(an.sample_sd([10]))
        self.assertAlmostEqual(an.coefficient_of_variation([10, 12, 14]), 2.0 / 12)


class UnpairedIntervalTest(unittest.TestCase):
    """Jain (1991), §13.4.2, p. 210, contra un ejemplo resuelto a mano.

    a = 10, 12, 14: media 12, s_a² = 4, s_a²/n_a = 4/3.
    b = 20, 22, 24, 26: media 23, s_b² = 20/3, s_b²/n_b = 5/3.
    s = √(4/3 + 5/3) = √3 = 1,7321.
    ν = 3² / [(1/4)(4/3)² + (1/5)(5/3)²] − 2 = 9 / (4/9 + 5/9) − 2 = 7, exactamente.
    t[0,975; 7] = 2,365; intervalo 11 ∓ 2,365 · √3 = (6,9037; 15,0963).
    """

    def test_hand_example(self):
        ci = an.unpaired_ci([10, 12, 14], [20, 22, 24, 26])
        self.assertAlmostEqual(ci["diferencia"], 11)
        self.assertAlmostEqual(ci["s"], math.sqrt(3))
        self.assertEqual(ci["nu"], 7.0)
        self.assertEqual(ci["nu_usado"], 7)
        self.assertEqual(ci["t"], 2.365)
        self.assertAlmostEqual(ci["inferior"], 11 - 2.365 * math.sqrt(3))
        self.assertAlmostEqual(ci["superior"], 11 + 2.365 * math.sqrt(3))
        self.assertAlmostEqual(ci["inferior"], 6.9037, places=4)
        self.assertAlmostEqual(ci["superior"], 15.0963, places=4)
        self.assertIsNone(ci["nota"])

    def test_fractional_nu_rounded_down(self):
        # a = 1, 2, 3 (s²/n = 1/3); b = 1, 3, 5 (s²/n = 4/3): ν = (5/3)² / (1/36 + 4/9) − 2
        # = (25/9) / (17/36) − 2 = 100/17 − 2 = 3,882 → 3.
        ci = an.unpaired_ci([1, 2, 3], [1, 3, 5])
        self.assertAlmostEqual(ci["nu"], 100 / 17 - 2)
        self.assertEqual(ci["nu_usado"], 3)
        self.assertEqual(ci["t"], 3.182)

    def test_t_table_limits(self):
        self.assertEqual(an.t_quantile(0.4), (1, 12.706, "ν = 0.400 < 1: se usa ν = 1"))
        self.assertEqual(an.t_quantile(1.99)[:2], (1, 12.706))
        self.assertEqual(an.t_quantile(30.5)[:2], (30, 2.042))
        self.assertEqual(an.t_quantile(45)[0], 30)
        self.assertIsNotNone(an.t_quantile(45)[2])

    def test_too_few_observations(self):
        self.assertIsNone(an.unpaired_ci([1], [1, 2]))
        self.assertIsNone(an.unpaired_ci([1, 2], []))


class OverheadVerdictTest(unittest.TestCase):
    """Resultado de la sobrecarga frente al 5 % de H.5.1: cumple, no cumple o no concluyente."""

    def test_verdict_of_the_interval(self):
        self.assertEqual(an.overhead_verdict(0.01, 0.049), an.COMPLIES)
        self.assertEqual(an.overhead_verdict(0.051, 0.09), an.FAILS)
        self.assertEqual(an.overhead_verdict(0.03, 0.07), an.INCONCLUSIVE)
        # Un extremo igual al 5 %: el intervalo lo contiene.
        self.assertEqual(an.overhead_verdict(0.01, 0.05), an.INCONCLUSIVE)
        self.assertEqual(an.overhead_verdict(0.05, 0.09), an.INCONCLUSIVE)
        self.assertIsNone(an.overhead_verdict(None, None))

    def run_stub(self, version, capture, x):
        return type("RunStub", (), dict(version=version, capture=capture, x=x, valid=True,
                                        concurrency=10, r={50: 1.0}, utilization={}))()

    def test_one_case_of_each_result_in_sobrecarga_csv(self):
        """X con captura 99, 100 y 101 en las tres versiones ficticias. Con varianzas iguales
        (s²/n = 1/3), s = √(2/3), ν = 6 y t = 2,447: el intervalo de la diferencia es
        d ∓ 1,998. d = 2: [0,002; 3,998]/102, superior 3,9 %: cumple. d = 10: [8,0; 12,0]/110,
        inferior 7,3 %: no cumple. d = 5,3: [3,3; 7,3]/105,3, de 3,1 % a 6,9 %: no
        concluyente."""
        runs = []
        for version, shift in (("rest", 2.0), ("grpc", 10.0)):
            runs += [self.run_stub(version, "si", x) for x in (99.0, 100.0, 101.0)]
            runs += [self.run_stub(version, "no", x + shift) for x in (99.0, 100.0, 101.0)]
        with tempfile.TemporaryDirectory() as d:
            results = an.overhead(runs, Path(d))
            with open(Path(d) / "sobrecarga.csv") as f:
                rows = {r["version"]: r for r in csv.DictReader(f)}
            self.assertEqual(results["rest"]["resultado"], an.COMPLIES)
            self.assertEqual(rows["rest"]["resultado_h51"], "cumple")
            self.assertEqual(rows["rest"]["nu_usado"], "6")
            self.assertEqual(results["grpc"]["resultado"], an.FAILS)
            self.assertEqual(rows["grpc"]["resultado_h51"], "no cumple")
            runs = [self.run_stub("rest", "si", x) for x in (99.0, 100.0, 101.0)]
            runs += [self.run_stub("rest", "no", x + 5.3) for x in (99.0, 100.0, 101.0)]
            results = an.overhead(runs, Path(d))
            with open(Path(d) / "sobrecarga.csv") as f:
                row = next(csv.DictReader(f))
        self.assertEqual(results["rest"]["resultado"], an.INCONCLUSIVE)
        self.assertEqual(row["resultado_h51"], "no concluyente")
        self.assertAlmostEqual(float(row["reduccion_inferior"]), (5.3 - 2.447 * math.sqrt(2 / 3))
                               / 105.3, places=5)


class WarmupTest(unittest.TestCase):
    """Eliminación de datos iniciales y regla del codo (decisión del autor, 26 oct 2026) sobre
    trayectorias sintéticas de 90 s, con l_max = 60."""

    def knee_of(self, trajectory):
        curve = an.deletion_curve(trajectory)
        self.assertEqual(curve[-1][0], 60)
        return an.knee([rc for _, _, rc in curve])

    def test_deletion_curve_by_hand(self):
        # 10 s a 10 y 50 s a 1: media_0 = 150/60 = 2,5; rc(l) = media_l / 2,5 − 1.
        curve = an.deletion_curve([10.0] * 10 + [1.0] * 50, l_max=20)
        self.assertEqual([l for l, _, _ in curve], list(range(21)))
        self.assertAlmostEqual(curve[0][1], 2.5)
        self.assertEqual(curve[0][2], 0)
        self.assertAlmostEqual(curve[5][2], (100 / 55) / 2.5 - 1)
        self.assertAlmostEqual(curve[10][2], -0.6)

    def test_l_max(self):
        self.assertEqual(an.max_deleted(90), 60)
        self.assertEqual(an.max_deleted(70), 60)
        self.assertEqual(an.max_deleted(65), 55)
        self.assertEqual(an.max_deleted(40), 30)
        self.assertEqual(an.deletion_curve([1.0] * 40)[-1][0], 30)
        self.assertEqual(an.deletion_curve([1.0] * 100)[-1][0], 60)
        self.assertEqual(an.deletion_curve([1.0] * 5), [])
        self.assertIsNone(an.knee([]))

    def test_deletion_skips_missing(self):
        curve = an.deletion_curve([None, 4.0, 2.0], l_max=2)
        self.assertEqual([(l, m) for l, m, _ in curve], [(0, 3.0), (1, 3.0), (2, 2.0)])

    def test_a_small_linear_rise_then_plateau(self):
        """(a) Subida lineal del 6 % hasta l = 19 y meseta, en 40 s (l_max = 30).

        Se comprueba la propiedad de la regla, no un valor fijo: el codo no pasa del final de la
        subida; es el menor l con |rc(30) − rc(l)| ≤ máx(0,01 · |rc(30)|, 0,001); y aquí esa
        tolerancia es el piso absoluto, porque el 1 % de |rc(30)| es menor que 0,001.

        Con el piso, el codo de una subida gradual puede caer antes de que la subida termine:
        cuando lo que queda de ella mueve la media menos de un 0,1 %, ese resto ya no cuenta como
        transitorio. Con el criterio anterior al piso, el codo de esta trayectoria caía al final
        de la subida."""
        trajectory = [100 * (1 + 0.06 * min(i, 19) / 19) for i in range(40)]
        curve = an.deletion_curve(trajectory)
        self.assertEqual(curve[-1][0], 30)
        rc = [rc for _, _, rc in curve]
        k = an.knee(rc)
        tolerance = max(an.KNEE_TOLERANCE * abs(rc[30]), an.KNEE_ABSOLUTE_FLOOR)
        self.assertEqual(tolerance, an.KNEE_ABSOLUTE_FLOOR)
        self.assertIsNotNone(k)
        self.assertGreater(k, 0)
        self.assertLessEqual(k, 19)
        self.assertLessEqual(abs(rc[30] - rc[k]), tolerance)
        self.assertGreater(abs(rc[30] - rc[k - 1]), tolerance)

    def test_a_prime_same_rise_in_90_s_is_no_transient(self):
        """(a') La misma subida en 90 s (l_max = 60) mueve la media menos de un 1 %
        (max |rc| = 0,63 %): cuenta como «sin transitorio» y el codo es 0."""
        trajectory = [100 * (1 + 0.06 * min(i, 19) / 19) for i in range(90)]
        rc = [rc for _, _, rc in an.deletion_curve(trajectory)]
        self.assertLess(max(abs(v) for v in rc), an.NO_TRANSIENT)
        self.assertEqual(self.knee_of(trajectory), 0)

    def test_b_large_early_drop(self):
        """(b) Caída grande concentrada al principio: codo en el fin de la caída, l = 5.
        media_0 = 270/90 = 3; rc(60) = −2/3; rc(4) = (90/86)/3 − 1 = −0,651, a 0,016 de rc(60),
        más que la tolerancia, 0,01 · 2/3 = 0,0067; rc(5) = rc(60)."""
        trajectory = [100.0, 50.0, 20.0, 10.0, 5.0] + [1.0] * 85
        self.assertEqual(self.knee_of(trajectory), 5)

    def test_c_flat_with_small_noise(self):
        """(c) Plana con ruido menor que el 1 %: sin transitorio, codo 0."""
        noise = (0.4, -0.3, 0.1, -0.45, 0.25, -0.1, 0.35)
        trajectory = [100 + noise[i % len(noise)] for i in range(90)]
        self.assertEqual(self.knee_of(trajectory), 0)

    def test_d_continuous_ramp(self):
        """(d) Rampa continua: rc no se estabiliza, y no queda a menos del 1 % de rc(60) hasta
        l = 60 > 55: sin codo."""
        self.assertIsNone(self.knee_of([float(i) for i in range(90)]))

    def test_e_step_then_slow_drift_below_the_floor(self):
        """(e) Escalón de 110 a 100 durante 20 s, seguido de una deriva lenta que baja la media un
        0,095 % en los 95 s siguientes, en 115 s (l_max = 60): por debajo del piso absoluto de un
        0,1 %, la deriva no retrasa el codo, que queda en el final del escalón."""
        trajectory = [110.0 if i < 20 else 100.0 - 0.095 * (i - 20) / 94 for i in range(115)]
        curve = an.deletion_curve(trajectory)
        self.assertEqual(curve[-1][0], 60)
        rc = [rc for _, _, rc in curve]
        # La tolerancia es el piso: el 1 % de |rc(60)| es menor.
        self.assertLess(an.KNEE_TOLERANCE * abs(rc[-1]), an.KNEE_ABSOLUTE_FLOOR)
        self.assertLessEqual(abs(an.knee(rc) - 20), 2)

    def test_absolute_floor_is_one_per_mille(self):
        self.assertEqual(an.KNEE_ABSOLUTE_FLOOR, 0.001)
        self.assertEqual(an.KNEE_TOLERANCE, 0.01)

    def test_proposed_warmup(self):
        self.assertEqual(an.proposed_warmup([12, 4, 17]), 20)
        self.assertEqual(an.proposed_warmup([15, 0]), 15)
        self.assertEqual(an.proposed_warmup([0]), 0)
        self.assertIsNone(an.proposed_warmup([12, None]))
        self.assertIsNone(an.proposed_warmup([]))

    def test_average_between_replicas(self):
        self.assertEqual(an.average_trajectories([[1.0, None, 3.0], [3.0, 2.0]]),
                         [2.0, 2.0, 3.0])


class AssignmentTest(unittest.TestCase):
    """Asignación de solicitudes y pasadas a la fase y a los segundos desde L0."""

    L0 = 1_000 * S

    def test_phase_is_half_open(self):
        self.assertTrue(an.in_phase(10, 10, 20))
        self.assertTrue(an.in_phase(19, 10, 20))
        self.assertFalse(an.in_phase(20, 10, 20))
        self.assertFalse(an.in_phase(9, 10, 20))

    def test_second_of_request(self):
        l0_ns = self.L0 * 1000
        self.assertEqual(an.second_of_request(l0_ns, self.L0), 0)
        self.assertEqual(an.second_of_request(l0_ns + 999_999_999, self.L0), 0)
        self.assertEqual(an.second_of_request(l0_ns + 1_000_000_000, self.L0), 1)
        self.assertEqual(an.second_of_request(l0_ns - 1, self.L0), -1)

    def test_second_of_pass(self):
        self.assertEqual(an.second_of_pass(self.L0 - 200_000, self.L0), -1)
        self.assertEqual(an.second_of_pass(self.L0 + 800_000, self.L0), 0)
        self.assertEqual(an.second_of_pass(self.L0 + S, self.L0), 1)

    def test_requests_belong_to_the_phase_in_which_they_end(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "solicitudes_t.csv"
            L0 = self.L0
            rows = [
                (L0, "500.000000", 200),               # L0; termina en +0,5 s, segundo 0
                (L0 + 600_000, "500.000000", 200),     # termina en +1,1 s: fase y segundo 1
                (L0 + 900_000, "100.000000", 200),     # termina en +1,0 s: inicio de la fase
                (L0 + 2_500_000, "500.000000", 200),   # termina en +3,0 s: fuera, segundo 3
                (L0 + 1_500_000, "2.000000", 0),       # error en la fase; fuera de la trayectoria
                (L0 + 2_000_000, "999.999999", 200),   # termina 1 ns antes del fin de la fase
            ]
            with open(path, "w") as f:
                f.write("id_corrida,t_inicio_us,duracion_ms,estado_http\n")
                for start, duration, status in rows:
                    f.write(f"t,{start},{duration},{status}\n")
            r = an.read_requests(path, L0 + S, L0 + 3 * S, trajectory_s=3)
        self.assertEqual(r["l0_us"], L0)
        self.assertEqual(r["all_count"], 4)
        self.assertEqual(r["all_sum_ns"], (500 + 100 + 2) * MS_NS + 999_999_999)
        self.assertEqual(r["ok_ns"], [100 * MS_NS, 500 * MS_NS, 999_999_999])
        # Segundo 0: 500 ms; segundo 1: 500 y 100 ms; segundo 2: 999,999999 ms; el de +3,0 s
        # queda fuera de la trayectoria de 3 s.
        self.assertEqual(r["trajectory_r_ms"], [500.0, 300.0, 999.999999])

    def test_cpu_count(self):
        self.assertEqual(an.cpu_count("8-11"), 4)
        self.assertEqual(an.cpu_count("6-7"), 2)
        self.assertEqual(an.cpu_count("0-1,4,6-7"), 5)
        self.assertIsNone(an.cpu_count(None))
        self.assertIsNone(an.cpu_count(run_record.NOT_OBTAINED))


class InconsistentMemoryTest(unittest.TestCase):
    """Lecturas de memoria inconsistentes (tarea 5.3.1): (anon + kernel + sock) − current por encima
    de 1 MiB en la misma pasada."""

    MIB = an.MIB

    def fields(self, anon, kernel, sock, current):
        return {"anon": anon, "file": 0, "kernel": kernel, "sock": sock, "current": current}

    def test_reading_that_meets_the_condition(self):
        # La pasada de v531-p0020: sock de 397 MiB con memory.current de 609 MiB.
        reading = self.fields(603 * self.MIB, 3 * self.MIB, 397 * self.MIB, 609 * self.MIB)
        self.assertTrue(an.inconsistent_memory(reading))
        self.assertIsNone(an.memory_in_use(reading))

    def test_reading_that_does_not(self):
        reading = self.fields(603 * self.MIB, 3 * self.MIB, 1 * self.MIB, 609 * self.MIB)
        self.assertFalse(an.inconsistent_memory(reading))
        self.assertEqual(an.memory_in_use(reading), 607 * self.MIB)
        # Justo en el umbral, 1 MiB exacto, no se marca: la condición es «más de 1 MiB».
        edge = self.fields(600 * self.MIB, 0, 0, 599 * self.MIB)
        self.assertFalse(an.inconsistent_memory(edge))
        # Sin memory.current no se puede decidir y la lectura se conserva.
        unknown = {"anon": 900 * self.MIB, "kernel": 0, "sock": 0}
        self.assertFalse(an.inconsistent_memory(unknown))
        self.assertEqual(an.memory_in_use(unknown), 900 * self.MIB)

    def test_fewer_replicas_are_counted(self):
        self.assertEqual(an.seconds_with_fewer_replicas([[1, 2, 3], [1, None, 3], [1, 2]]), 2)
        self.assertEqual(an.average_trajectories([[1, 2, 3], [3, None, 5]]), [2, 2, 4])


class SeriesTest(unittest.TestCase):
    """Una serie sintética de dos corridas, una con captura y otra sin ella, de extremo a
    extremo: lo que se calcula de cada una y que la corrida sin captura lleva «-»."""

    L0 = 2_000 * S

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.runs = Path(self.dir.name)
        self.spike = False
        self.spike_outside = False

    def make_run(self, position, capture, payload="base", list_sha256="d" * 64):
        run_id = f"t-p{position:04d}-rest-c2-{payload}-r1"
        run_dir = self.runs / run_id
        run_dir.mkdir()
        L0 = self.L0
        m0, m1 = L0 + S, L0 + 3 * S
        # Una respuesta 200 de 1 ms que termina cada 10 ms desde +0,001 s hasta +3,991 s, y un
        # error de 1 ms que termina en +2,0005 s.
        with open(run_dir / f"solicitudes_{run_id}.csv", "w") as f:
            f.write("id_corrida,t_inicio_us,duracion_ms,estado_http\n")
            for k in range(400):
                f.write(f"{run_id},{L0 + k * 10_000},1.000000,200\n")
            f.write(f"{run_id},{L0 + 1_999_500},1.000000,0\n")
        if capture == "si":
            # Salida en bruto de k6 con data_received al final de cada solicitud: 355 bytes en las
            # pares y 357 en las impares, y una línea de otra métrica que se ignora. En la fase
            # terminan las solicitudes 100 a 299: media 356.
            with gzip.open(run_dir / f"k6_{run_id}.csv.gz", "wt") as f:
                f.write("metric_name,timestamp,metric_value,error_code,status,extra_tags,"
                        "metadata\n")
                for k in range(400):
                    end_ns = (L0 + k * 10_000 + 1_000) * 1_000
                    f.write(f"http_reqs,{end_ns},1.000000,,200,,\n")
                    f.write(f"data_received,{end_ns},{355 + 2 * (k % 2)}.000000,,,,\n")
        meta = {"parametros": {"captura": capture, "calentamiento_s": 1, "medicion_s": 2},
                "contenedores": {}, "hilos": {s: {"total": 40} for s in run_record.SERVICES},
                "validez": {}, "validadores": {}, "sesion": {"lista_sha256": list_sha256}}
        for s in run_record.SERVICES:
            meta["contenedores"][s] = {"limites": {"cpuset.cpus.effective": "0-3"},
                                       "memory_events": {"max": 0, "oom_kill": 0}}
        if capture == "si":
            for name, cpus in (("k6", "12-15"), ("prometheus", "6-7"), ("cgroup-reader", "6-7")):
                meta["contenedores"][name] = {"limites": {"cpuset.cpus.effective": cpus}}
            with open(run_dir / f"contenedores_{run_id}.csv", "w") as f:
                f.write("id_corrida,t_us,contenedor,archivo,campo,valor\n")
                for k in range(5):
                    t = L0 - 200_000 + k * S   # pasadas en −0,2, +0,8, +1,8, +2,8 y +3,8 s
                    for c in an.CONTAINERS:
                        usage = k * (2 * S if c == "orchestrator-service" else S // 10)
                        mem = (100 + k) * an.MIB
                        f.write(f"{run_id},{t},{c},cpu.stat,usage_usec,{usage}\n")
                        for field, value in (("anon", mem), ("file", 0), ("kernel", an.MIB),
                                             ("sock", 4096)):
                            f.write(f"{run_id},{t},{c},memory.stat,{field},{value}\n")
                        current = mem + an.MIB + 4096 + 8192
                        if (self.spike and c == "orchestrator-service" and k == 2):
                            # Pasada de +1,8 s, en la fase: sock de 300 MiB que memory.current no
                            # refleja. Lectura inconsistente, que se excluye.
                            f.write(f"{run_id},{t},{c},memory.stat,sock,{300 * an.MIB}\n")
                        if (self.spike_outside and c == "orchestrator-service" and k == 4):
                            # Pasada de +3,8 s, fuera de la fase: inconsistente, pero no es una
                            # lectura excluida de la fase.
                            f.write(f"{run_id},{t},{c},memory.stat,sock,{300 * an.MIB}\n")
                        f.write(f"{run_id},{t},{c},memory.current,current,{current}\n")
            with open(run_dir / f"orquestador_{run_id}.csv", "w") as f:
                f.write("id_corrida,t_us,metrica,etiquetas,valor\n")
                for k in range(5):
                    t = L0 - 500_000 + k * S   # −0,5, +0,5, +1,5, +2,5 y +3,5 s
                    f.write(f"{run_id},{t},scattergather_fanout_seconds_count,-,{100 * k}\n")
                    f.write(f"{run_id},{t},scattergather_fanout_seconds_sum,-,{0.08 * k}\n")
                    f.write(f"{run_id},{t},scattergather_heap_used_bytes,-,"
                            f"{(20 + 10 * k) * an.MIB}\n")
                    # Ramas: 100 llamadas por segundo cada una, de 0,3, 0,2 y 0,5 ms.
                    for branch, seconds in (("catalog", 3), ("inventory", 2), ("pricing", 5)):
                        f.write(f"{run_id},{t},scattergather_branch_seconds_count,"
                                f"branch={branch},{100 * k}\n")
                        f.write(f"{run_id},{t},scattergather_branch_seconds_sum,"
                                f"branch={branch},{seconds * k / 100}\n")
        with open(run_dir / f"metadatos_{run_id}.json", "w") as f:
            json.dump(meta, f)
        row = dict(zip(run_record.CORRIDAS_HEADER, [
            run_id, "rest", "2", payload, "1", str(position), str(L0 - S), str(m0), str(m1),
            str(L0 + 5 * S), "a" * 40, "b" * 64, "sha256:c", "k", "x", "y", "401", "true", ""]))
        return row

    def test_two_runs(self):
        rows = [self.make_run(1, "si"), self.make_run(2, "no")]
        (self.runs / "t").mkdir()
        with open(self.runs / "t" / "corridas.csv", "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=run_record.CORRIDAS_HEADER,
                                    lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        before = sorted((p, p.stat().st_mtime_ns) for p in self.runs.rglob("*") if p.is_file())
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = an.main(["t", "--runs-dir", str(self.runs)])
        self.assertEqual(code, 0)
        self.assertIn("Serie t: 2 corridas", out.getvalue())
        after = sorted((p, p.stat().st_mtime_ns) for p in self.runs.rglob("*")
                       if p.is_file() and "analisis" not in p.parts)
        self.assertEqual(before, after)   # no modifica nada de lo leído

        out_dir = self.runs / "t" / "analisis"
        self.assertEqual(sorted(p.name for p in out_dir.iterdir()),
                         ["bytes_k6.csv", "calentamiento.csv", "comprobaciones.csv",
                          "dataset_corridas.csv", "indicador_r4.csv", "resumen_corridas.csv", "sobrecarga.csv",
                          "trayectorias_rest_c2_base.csv", "varianza.csv"])
        with open(out_dir / "resumen_corridas.csv") as f:
            si, no = list(csv.DictReader(f))
        # Fase [+1, +3) s: 200 respuestas 200 y 1 error, en 2 s.
        self.assertEqual(si["x_200_por_s"], "100.0")
        self.assertEqual(si["x_todas_por_s"], "100.5")
        self.assertEqual(si["r_mediana_ms"], "1.0000")
        self.assertEqual(si["r_p99_ms"], "1.0000")
        self.assertAlmostEqual(float(si["n_ef"]), 0.1005, delta=0.001)   # 100,5/s · 1 ms
        self.assertEqual(si["z_us"], "18900.5")    # 2/100,5 s − 1 ms
        # Pasadas de la fase: +1,8 y +2,8 s. El orquestador usa 2 CPU·s por s de sus 4 CPU.
        self.assertEqual(si["u_orquestador"], "0.5000")
        self.assertEqual(si["d_orquestador_ms"], "20.0000")   # 2 / 100 · 1000
        self.assertEqual(si["u_k6"], "0.0250")                # 0,1 / 4
        self.assertEqual(si["u_lector"], "0.0500")            # 0,1 / 2
        self.assertEqual(si["k6_menor_que_orquestador"], "si")
        # anon + kernel + sock en la fase: pasadas 2 y 3 (102 y 103 MiB más 1 MiB y 4 KiB).
        self.assertEqual(si["mem_media_mib_orquestador"], f"{103.5 + 4096 / an.MIB:.3f}")
        self.assertEqual(si["mem_max_mib_orquestador"], f"{104 + 4096 / an.MIB:.3f}")
        self.assertEqual(si["current_max_mib_orquestador"],
                         f"{105 + (4096 + 8192) / an.MIB:.3f}")
        self.assertEqual(si["residuo_max_mib_orquestador"], f"{8192 / an.MIB:.3f}")
        self.assertEqual(si["fanout_media_ms"], "0.8000")     # lecturas +1,5 y +2,5 s
        self.assertEqual(si["heap_usado_min_mib"], "20.0")
        self.assertEqual(si["heap_usado_max_mib"], "60.0")
        self.assertEqual(si["hilos_orquestador"], "40")
        # La corrida sin captura tiene k6, eventos de memoria e hilos, y «-» en lo demás.
        self.assertEqual(no["captura"], "no")
        self.assertEqual(no["x_200_por_s"], "100.0")
        for column in ("u_orquestador", "d_orquestador_ms", "u_k6", "k6_menor_que_orquestador",
                       "mem_media_mib_orquestador", "current_max_mib_catalogo",
                       "fanout_media_ms", "heap_usado_max_mib"):
            self.assertEqual(no[column], "-", column)
        self.assertEqual(no["events_max_orquestador"], "0")
        self.assertEqual(no["hilos_precios"], "40")

        self.assertEqual(si["payload"], "base")
        with open(out_dir / "comprobaciones.csv") as f:
            checks = {r["id_corrida"]: r for r in csv.DictReader(f)}
        first = checks[rows[0]["id_corrida"]]
        # 200 respuestas 200 en la fase: por debajo de las 10 000 de la comprobación.
        self.assertEqual(first["solicitudes_200_medicion"], "200")
        self.assertEqual(first["menos_de_10000"], "si")
        self.assertEqual(first["iteraciones_k6"], "200")
        self.assertEqual((first["bytes_k6_min"], first["bytes_k6_media"], first["bytes_k6_max"]),
                         ("355", "356.00", "357"))
        second = checks[rows[1]["id_corrida"]]
        self.assertEqual(second["bytes_k6_media"], "-")   # sin salida en bruto de k6
        with open(out_dir / "bytes_k6.csv") as f:
            (bytes_row,) = list(csv.DictReader(f))
        self.assertEqual((bytes_row["version"], bytes_row["payload"], bytes_row["corridas"],
                          bytes_row["iteraciones"], bytes_row["bytes_media"]),
                         ("rest", "base", "1", "200", "356.00"))
        self.assertIn("menos de 10000 respuestas 200 en la medición (comprobación, no criterio "
                      "de validez): 2", out.getvalue())

        with open(out_dir / "trayectorias_rest_c2_base.csv") as f:
            trajectory = list(csv.DictReader(f))
        self.assertEqual(len(trajectory), 3)   # calentamiento + medición
        self.assertEqual(trajectory[0]["r_media_ms_promedio"], "1.0000")
        # Pasada de +0,8 s en el segundo 0: 101 MiB + 1 MiB + 4 KiB.
        self.assertEqual(trajectory[0]["mem_mib_orquestador_promedio"],
                         f"{102 + 4096 / an.MIB:.4f}")
        with open(out_dir / "indicador_r4.csv") as f:
            indicator = list(csv.reader(f))
        self.assertEqual(len(indicator), 3)   # la corrida con captura y la línea final
        self.assertEqual(indicator[-1][-1], "no")   # sus metadatos no traen las comprobaciones
        with open(out_dir / "sobrecarga.csv") as f:
            self.assertEqual(len(list(csv.reader(f))), 1)   # ninguna corrida con N = 10

    def test_payload_levels_are_not_mixed(self):
        """Dos corridas de la misma versión y N con distinto nivel de payload son dos celdas: dos
        trayectorias y dos filas de varianza, cada una con n = 1."""
        rows = [self.make_run(1, "si", "pequeno"), self.make_run(2, "si", "grande")]
        (self.runs / "t").mkdir()
        with open(self.runs / "t" / "corridas.csv", "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=run_record.CORRIDAS_HEADER,
                                    lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(an.main(["t", "--runs-dir", str(self.runs)]), 0)
        out_dir = self.runs / "t" / "analisis"
        names = sorted(p.name for p in out_dir.iterdir() if p.name.startswith("trayectorias"))
        self.assertEqual(names, ["trayectorias_rest_c2_grande.csv",
                                 "trayectorias_rest_c2_pequeno.csv"])
        with open(out_dir / "varianza.csv") as f:
            variance = [(r["payload"], r["n"]) for r in csv.DictReader(f)]
        self.assertEqual(variance, [("grande", "1"), ("pequeno", "1")])
        with open(out_dir / "calentamiento.csv") as f:
            payloads = {r["payload"] for r in csv.DictReader(f) if r["version"] == "rest"}
        self.assertEqual(payloads, {"pequeno", "grande"})
        with open(out_dir / "bytes_k6.csv") as f:
            self.assertEqual([r["payload"] for r in csv.DictReader(f)], ["grande", "pequeno"])

    def test_inconsistent_reading_is_excluded_everywhere(self):
        """Una lectura inconsistente del orquestador en la fase: fuera de su media y su máximo, de
        la suma de servicios y de la trayectoria, y contada en comprobaciones.csv."""
        self.spike = True
        rows = [self.make_run(1, "si")]
        (self.runs / "t").mkdir()
        with open(self.runs / "t" / "corridas.csv", "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=run_record.CORRIDAS_HEADER,
                                    lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(an.main(["t", "--runs-dir", str(self.runs)]), 0)
        out_dir = self.runs / "t" / "analisis"
        with open(out_dir / "resumen_corridas.csv") as f:
            (summary,) = list(csv.DictReader(f))
        # Fase: pasadas de +1,8 y +2,8 s. La de +1,8 queda fuera: solo la de +2,8 s, con 103 MiB de
        # anon, 1 MiB de kernel y 4 KiB de sock.
        self.assertEqual(summary["mem_media_mib_orquestador"], f"{104 + 4096 / an.MIB:.3f}")
        self.assertEqual(summary["mem_max_mib_orquestador"], f"{104 + 4096 / an.MIB:.3f}")
        self.assertEqual(summary["mem_media_mib_catalogo"], f"{103.5 + 4096 / an.MIB:.3f}")
        with open(out_dir / "comprobaciones.csv") as f:
            (checks,) = list(csv.DictReader(f))
        self.assertEqual(checks["lecturas_memoria_excluidas_orquestador"], "1")
        self.assertEqual(checks["lecturas_memoria_excluidas_catalogo"], "0")
        run = an.load_series(self.runs, "t")[0]
        # La suma de servicios solo con la pasada de +2,8 s, la pasada entera: cuatro servicios de
        # 103 MiB de anon, 1 MiB de kernel y 4 KiB de sock.
        self.assertAlmostEqual(run.memory_sum_mean, 4 * (104 * an.MIB + 4096))
        # Trayectoria: la pasada de +1,8 s cae en el segundo 1, que se queda sin dato.
        self.assertIsNone(run.trajectory_mem["orchestrator-service"][1])
        self.assertIsNotNone(run.trajectory_mem["catalog-service"][1])
        with open(out_dir / "calentamiento.csv") as f:
            fewer = {r["trayectoria"]: r["segundos_con_menos_replicas"]
                     for r in csv.DictReader(f) if r["version"] == "rest"}
        self.assertEqual(fewer["mem_mib_orquestador"], "1")
        self.assertEqual(fewer["mem_mib_catalogo"], "0")

    # dataset_corridas.csv (tarea 6.2.3).

    def write_registry(self, rows):
        (self.runs / "t").mkdir()
        with open(self.runs / "t" / "corridas.csv", "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=run_record.CORRIDAS_HEADER,
                                    lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)

    def read_dataset(self):
        with open(self.runs / "t" / "analisis" / "dataset_corridas.csv", newline="") as f:
            reader = csv.reader(f)
            header = next(reader)
            return header, [dict(zip(header, row)) for row in reader]

    def test_dataset_of_two_runs(self):
        rows = [self.make_run(1, "si"), self.make_run(2, "no")]
        self.write_registry(rows)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(an.main(["t", "--runs-dir", str(self.runs)]), 0)
        header, (si, no) = self.read_dataset()
        self.assertEqual(header, an.dataset_header())
        self.assertEqual(len(header), 57)
        self.assertEqual([si["id_corrida"], no["id_corrida"]], [r["id_corrida"] for r in rows])
        self.assertEqual((si["version"], si["concurrencia"], si["payload"], si["replica"],
                          si["posicion"], si["lista_sha256"], si["captura"], si["valida"]),
                         ("rest", "2", "base", "1", "1", "d" * 64, "si", "si"))
        self.assertEqual(si["bloque"], "NA")   # sin --bloques
        # Las seis variables de respuesta.
        self.assertEqual(si["x_200_por_s"], "100.0")
        self.assertEqual(si["r_mediana_ms"], "1.0")
        self.assertEqual(si["r_p99_ms"], "1.0")
        # Demanda del sistema, razón de sumas: entre las pasadas de +1,8 y +2,8 s, el orquestador
        # usa 2 CPU·s y cada worker 0,1, 2,3 CPU·s en 1 s, entre 100 respuestas 200 por segundo:
        # 23 ms de CPU por solicitud. Es la suma de las cuatro demandas de servicio.
        demand = float(si["d_suma_servicios_ms"])
        self.assertAlmostEqual(demand, (2 * S + 3 * (S // 10)) / S / 100 * 1000)
        self.assertAlmostEqual(demand, sum(float(si[f"d_{an.LABELS[s]}_ms"])
                                           for s in run_record.SERVICES))
        # Memoria del sistema: pasadas de +1,8 y +2,8 s, cuatro servicios de (102 o 103) MiB de
        # anon, 1 MiB de kernel y 4 KiB de sock.
        self.assertEqual(float(si["mem_media_suma_servicios_mib"]), 4 * (103.5 + 4096 / an.MIB))
        self.assertEqual(float(si["mem_max_suma_servicios_mib"]), 4 * (104 + 4096 / an.MIB))
        self.assertAlmostEqual(float(si["fanout_media_ms"]), 0.8)
        # Ramas, con las lecturas de Prometheus de +1,5 y +2,5 s.
        self.assertAlmostEqual(float(si["rama_media_ms_catalogo"]), 0.3)
        self.assertAlmostEqual(float(si["rama_media_ms_inventario"]), 0.2)
        self.assertAlmostEqual(float(si["rama_media_ms_precios"]), 0.5)
        # La memoria de cada servicio crece 1 MiB por segundo: 60 MiB/min, 240 la suma.
        for s in run_record.SERVICES:
            self.assertEqual(si[f"mem_pendiente_mib_min_{an.LABELS[s]}"], "60.0")
            self.assertEqual(si[f"lecturas_excluidas_medicion_{an.LABELS[s]}"], "0")
        self.assertEqual(si["mem_pendiente_mib_min_suma_servicios"], "240.0")
        self.assertEqual(si["pasadas_excluidas_suma_servicios"], "0")
        # Las columnas que ya están en el resumen coinciden hasta su redondeo.
        with open(self.runs / "t" / "analisis" / "resumen_corridas.csv") as f:
            summary = next(csv.DictReader(f))
        shared = [c for c in header if c in summary and c not in
                  ("id_corrida", "version", "concurrencia", "payload", "replica", "captura")]
        self.assertIn("z_us", shared)
        for column in shared:
            if column == "valida":
                self.assertEqual(si[column], summary[column])
                continue
            digits = len(summary[column].partition(".")[2])
            self.assertEqual(f"{float(si[column]):.{digits}f}", summary[column], column)
        # Sin captura: NA en todo lo que viene del lector y de Prometheus.
        self.assertEqual((no["captura"], no["x_200_por_s"]), ("no", "100.0"))
        for column in ("d_suma_servicios_ms", "mem_media_suma_servicios_mib", "fanout_media_ms",
                       "u_orquestador", "mem_max_mib_precios", "mem_max_suma_servicios_mib",
                       "rama_media_ms_catalogo", "lecturas_excluidas_medicion_catalogo",
                       "pasadas_excluidas_suma_servicios", "mem_pendiente_mib_min_orquestador",
                       "mem_pendiente_mib_min_suma_servicios"):
            self.assertEqual(no[column], "NA", column)

    def test_dataset_excludes_the_pass_with_an_inconsistent_reading(self):
        """Una lectura inconsistente del orquestador en la fase y otra fuera de ella: la de la fase
        se cuenta y deja fuera la pasada entera de la suma; la de fuera no cuenta en la fase."""
        self.spike = self.spike_outside = True
        self.write_registry([self.make_run(1, "si")])
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(an.main(["t", "--runs-dir", str(self.runs)]), 0)
        _, (row,) = self.read_dataset()
        self.assertEqual(row["lecturas_excluidas_medicion_orquestador"], "1")
        self.assertEqual(row["lecturas_excluidas_medicion_catalogo"], "0")
        self.assertEqual(row["pasadas_excluidas_suma_servicios"], "1")
        with open(self.runs / "t" / "analisis" / "comprobaciones.csv") as f:
            checks = next(csv.DictReader(f))
        self.assertEqual(checks["lecturas_memoria_excluidas_orquestador"], "2")   # toda la corrida
        # La suma solo con la pasada de +2,8 s: media y máximo iguales.
        self.assertEqual(float(row["mem_media_suma_servicios_mib"]), 4 * (104 + 4096 / an.MIB))
        self.assertEqual(row["mem_max_suma_servicios_mib"], row["mem_media_suma_servicios_mib"])
        # Con un solo punto no hay pendiente; el catálogo conserva sus dos pasadas.
        self.assertEqual(row["mem_pendiente_mib_min_orquestador"], "NA")
        self.assertEqual(row["mem_pendiente_mib_min_suma_servicios"], "NA")
        self.assertEqual(row["mem_pendiente_mib_min_catalogo"], "60.0")

    def test_blocks_from_the_table(self):
        rows = [self.make_run(1, "si", list_sha256="1" * 64),
                self.make_run(2, "si", list_sha256="2" * 64)]
        self.write_registry(rows)
        table = self.runs / "bloques.csv"
        table.write_text(f"lista_sha256,bloque\n{'2' * 64},2\n{'1' * 64},1\n")
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(an.main(["t", "--runs-dir", str(self.runs), "--bloques",
                                      str(table)]), 0)
        _, dataset = self.read_dataset()
        self.assertEqual([r["bloque"] for r in dataset], ["1", "2"])
        self.assertIn("bloques de " + str(table), out.getvalue())

    def test_unknown_list_sum_is_an_error_and_writes_nothing(self):
        self.write_registry([self.make_run(1, "si", list_sha256="1" * 64),
                             self.make_run(2, "si", list_sha256="3" * 64)])
        table = self.runs / "bloques.csv"
        table.write_text(f"lista_sha256,bloque\n{'1' * 64},1\n")
        with contextlib.redirect_stderr(io.StringIO()) as err:
            code = an.main(["t", "--runs-dir", str(self.runs), "--bloques", str(table)])
        self.assertEqual(code, 2)
        self.assertIn("t-p0002-rest-c2-base-r1 (" + "3" * 64 + ")", err.getvalue())
        self.assertFalse((self.runs / "t" / "analisis").exists())


class DatasetFunctionsTest(unittest.TestCase):
    """Formato, pendiente y tabla de bloques de dataset_corridas.csv (tarea 6.2.3)."""

    def test_full_precision_without_exponent(self):
        self.assertEqual(an.full(None), "NA")
        self.assertEqual(an.full(True), "si")
        self.assertEqual(an.full(162), "162")
        self.assertEqual(an.full("rest"), "rest")
        self.assertEqual(an.full(100.0), "100.0")
        self.assertEqual(an.full(3e-05), "0.00003")
        self.assertEqual(an.full(1.25e16), "12500000000000000")
        self.assertEqual(an.full(-0.5), "-0.5")
        for value in (1 / 3, 2 / 3 * 1e-7, 123456.789e3, math.pi):
            text = an.full(value)
            self.assertNotIn("e", text.lower())
            self.assertEqual(float(text), value)   # sin redondeo: reproduce el float
        with self.assertRaises(ValueError):
            an.full(float("nan"))

    def test_slope_of_a_known_line(self):
        # y = 3x + e, con e = +1, −1, −1, +1 ortogonal a x: la pendiente es 3 exactamente.
        self.assertEqual(an.least_squares_slope([(0, 1), (1, 2), (2, 5), (3, 10)]), 3.0)
        self.assertIsNone(an.least_squares_slope([(1, 1)]))
        self.assertIsNone(an.least_squares_slope([(1, 1), (1, 2)]))

    def test_memory_slope_with_absolute_timestamps(self):
        """Pasadas cada segundo en marcas de 2026, con 0,5 MiB más por pasada y un ruido
        ortogonal al tiempo: 30 MiB/min exactos, que la coma flotante no conservaría con
        cuadrados de 10³⁰."""
        t0 = 1_794_818_867_494_894
        noise = (4096, -4096, -4096, 4096)
        series = [(t0 + k * S, 700 * an.MIB + k * an.MIB // 2 + noise[k % 4]) for k in range(60)]
        self.assertEqual(an.memory_slope_mib_per_min(series), 30.0)
        falling = [(t, 900 * an.MIB - k * (an.MIB // 4)) for k, (t, _) in enumerate(series)]
        self.assertEqual(an.memory_slope_mib_per_min(falling), -15.0)

    def stub(self, run_id, sha):
        return type("RunStub", (), dict(id=run_id, list_sha256=sha))()

    def test_block_of_each_run_from_its_list_sum(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "bloques.csv"
            path.write_text("lista_sha256,bloque\naa,1\nbb,2\ncc,3\n")
            table = an.load_block_table(path)
        self.assertEqual(table, {"aa": 1, "bb": 2, "cc": 3})
        runs = [self.stub("p1", "cc"), self.stub("p2", "aa"), self.stub("p3", "bb")]
        # El bloque sale de la suma, no de la posición.
        self.assertEqual(an.assign_blocks(runs, table), {"p1": 3, "p2": 1, "p3": 2})
        self.assertEqual(an.assign_blocks(runs, None), {"p1": None, "p2": None, "p3": None})
        with self.assertRaisesRegex(ValueError, r"p4 \(dd\); p5 \(None\)"):
            an.assign_blocks(runs + [self.stub("p4", "dd"), self.stub("p5", None)], table)

    def test_malformed_block_tables(self):
        cases = {"cabecera": "sha,bloque\naa,1\n", "no entero": "lista_sha256,bloque\naa,x\n",
                 "cero": "lista_sha256,bloque\naa,0\n",
                 "repetida": "lista_sha256,bloque\naa,1\naa,2\n"}
        with tempfile.TemporaryDirectory() as d:
            for name, text in cases.items():
                with self.subTest(name):
                    path = Path(d) / "bloques.csv"
                    path.write_text(text)
                    with self.assertRaises(ValueError):
                        an.load_block_table(path)

    def test_r6_table(self):
        """La tabla versionada de r6 asigna los bloques 1 a 3 a los SHA-256 de sus tres listas."""
        listas = Path(__file__).resolve().parent.parent / "listas"
        table = an.load_block_table(listas / "r6-bloques.csv")
        expected = {}
        for block in (1, 2, 3):
            data = (listas / f"r6-block{block}.csv").read_bytes()
            expected[hashlib.sha256(data).hexdigest()] = block
        self.assertEqual(table, expected)


if __name__ == "__main__":
    unittest.main()
