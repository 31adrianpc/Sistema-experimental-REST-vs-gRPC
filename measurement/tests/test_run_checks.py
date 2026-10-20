"""Pruebas de run_checks: los criterios de validez sobre archivos sintéticos."""

import csv
import gzip
import os
import tempfile
import unittest

import run_checks
import validate_capture

S = 1_000_000
RUN = "prueba"


class Files(unittest.TestCase):

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)

    def csv(self, name, header, rows):
        path = os.path.join(self.dir.name, name)
        with open(path, "w", newline="") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(header)
            writer.writerows(rows)
        return path

    def requests(self, rows):
        """rows: (t_inicio_us, duracion_ms como texto, estado)."""
        return self.csv("solicitudes.csv", validate_capture.REQUESTS_HEADER,
                        [(RUN, t, d, s) for t, d, s in rows])

    def orchestrator(self, times, fanout=None, timeouts=None, up=None):
        """Las 25 series en cada marca; fanout, timeouts y up: {t: valor} donde se quieran."""
        rows = []
        for t in times:
            for metric, tags in sorted(validate_capture.EXPECTED_SERIES):
                value = "0"
                if (metric, tags) == run_checks.FANOUT_COUNT and fanout:
                    value = str(fanout.get(t, 0))
                elif (metric, tags) == run_checks.UP:
                    value = str((up or {}).get(t, 1))
                elif (metric, tags) in run_checks.TIMEOUTS and timeouts:
                    value = str(timeouts.get((t, tags), 0))
                rows.append((RUN, t, metric, tags, value))
        return self.csv("orquestador.csv", validate_capture.ORCHESTRATOR_HEADER, rows)


class RequestsTest(Files):

    def test_end_is_exact(self):
        self.assertEqual(run_checks.request_end_ns("1000", "1.000001"), 1_000_000 + 1_000_001)
        with self.assertRaises(ValueError):
            run_checks.request_end_ns("1000", "1.5")

    def test_scan(self):
        path = self.requests([(10 * S, "2.000000", 200), (9 * S, "0.500000", 502),
                              (11 * S, "30000.000000", 0)])
        scan = run_checks.scan_requests(path)
        self.assertEqual(scan["filas"], 3)
        self.assertEqual(scan["primera_solicitud_us"], 9 * S)
        self.assertEqual(scan["ultima_respuesta_ns"], (11 * S + 30 * S) * 1000)
        self.assertEqual(scan["respuestas_200"], 1)

    def test_phase_is_by_end_and_half_open(self):
        # Medición [20 s, 50 s). Una solicitud que empieza en el calentamiento y termina en la
        # medición cuenta en la medición; la que termina justo en 50 s, no.
        path = self.requests([(19 * S, "1000.000000", 502),          # termina en 20 s: dentro
                              (19 * S, "999.999999", 502),           # termina antes: fuera
                              (30 * S, "1.000000", 200),             # dentro
                              (49 * S, "1000.000000", 0),            # termina en 50 s: fuera
                              (49 * S, "999.999999", 200)])          # dentro
        rate = run_checks.error_rate(path, 20 * S, 50 * S)
        self.assertEqual((rate["solicitudes_medicion"], rate["errores"]), (3, 1))

    def test_threshold_is_strictly_below_one_percent(self):
        ok = [(30 * S, "1.000000", 200)] * 99
        self.assertTrue(run_checks.error_rate(
            self.requests(ok + [(30 * S, "1.000000", 200)]), 0, 60 * S)["pasa"])
        self.assertFalse(run_checks.error_rate(
            self.requests(ok + [(30 * S, "1.000000", 0)]), 0, 60 * S)["pasa"])

    def test_no_requests_in_measurement_fails(self):
        rate = run_checks.error_rate(self.requests([(1 * S, "1.000000", 200)]), 20 * S, 50 * S)
        self.assertFalse(rate["pasa"])


class OrchestratorTest(Files):

    def test_balance_uses_unloaded_readings(self):
        # Carga de 10,5 s a 20,5 s; lecturas cada segundo. P_pre = 10 s, P_post = 21 s.
        times = [t * S for t in range(8, 24)]
        fanout = {t: (0 if t <= 10 * S else 7 if t < 21 * S else 100) for t in times}
        series = run_checks.load_orchestrator(self.orchestrator(times, fanout))
        balance = run_checks.flow_balance(series, 100, 10 * S + S // 2, (20 * S + S // 2) * 1000)
        self.assertEqual((balance["p_pre_us"], balance["p_post_us"]), (10 * S, 21 * S))
        self.assertTrue(balance["pasa"])
        self.assertFalse(run_checks.flow_balance(series, 99, 10 * S + S // 2,
                                                 (20 * S + S // 2) * 1000)["pasa"])

    def test_balance_margin_excludes_readings_too_close_to_the_load(self):
        times = [10 * S, 11 * S, 20 * S, 21 * S]
        series = run_checks.load_orchestrator(self.orchestrator(times, {20 * S: 5, 21 * S: 5}))
        # Primera solicitud 1,999 ms después de la lectura de 11 s: no cuenta como previa.
        # Última respuesta 2 ms antes de la lectura de 20 s: tampoco cuenta como posterior.
        balance = run_checks.flow_balance(series, 5, 11 * S + 1_999, (20 * S - 2_000) * 1000)
        self.assertEqual((balance["p_pre_us"], balance["p_post_us"]), (10 * S, 21 * S))

    def test_balance_without_post_reading_fails(self):
        series = run_checks.load_orchestrator(self.orchestrator([10 * S, 11 * S]))
        balance = run_checks.flow_balance(series, 0, 10 * S + S // 2, 11 * S * 1000)
        self.assertFalse(balance["pasa"])
        self.assertIn("posterior", balance["detalle"])

    def test_timeouts_whole_run(self):
        times = [t * S for t in range(5)]
        none = run_checks.timeouts(run_checks.load_orchestrator(self.orchestrator(times)))
        self.assertTrue(none["pasa"])
        some = run_checks.timeouts(run_checks.load_orchestrator(self.orchestrator(
            times, timeouts={(4 * S, "branch=inventory;cause=timeout"): 3})))
        self.assertFalse(some["pasa"])
        self.assertEqual(some["por_rama"]["branch=inventory;cause=timeout"], 3)

    def test_up(self):
        times = [t * S for t in range(5)]
        self.assertTrue(run_checks.up_check(
            run_checks.load_orchestrator(self.orchestrator(times)))["pasa"])
        self.assertFalse(run_checks.up_check(run_checks.load_orchestrator(
            self.orchestrator(times, up={2 * S: 0})))["pasa"])

    def test_window_rule(self):
        # Ventana [0,5 s; 10,5 s]: 10 s, 10 lecturas esperadas; las lecturas en 1..10 s son 10.
        times = [t * S for t in range(0, 13)]
        series = run_checks.load_orchestrator(self.orchestrator(times))
        window = run_checks.window_orchestrator(series, S // 2, 10 * S + S // 2)
        self.assertEqual(window["esperadas"], 10)
        self.assertTrue(window["pasa"])
        # Una serie que falta entera no pasa.
        del series[run_checks.FANOUT_COUNT]
        window = run_checks.window_orchestrator(series, S // 2, 10 * S + S // 2)
        self.assertFalse(window["pasa"])


class ContainersTest(Files):

    FIELDS = (("cpu.stat", "usage_usec"), ("cpu.stat", "nr_throttled"),
              ("memory.current", "current"))

    def containers(self, times, names, skip=()):
        rows = [(RUN, t, c, fn, fd, t // S) for t in times for c in names for fn, fd in self.FIELDS
                if (t, c, fd) not in skip]
        return self.csv("contenedores.csv", validate_capture.CONTAINERS_HEADER, rows)

    def test_edges_tolerate_one_reading(self):
        names = ("a", "b")
        times = [t * S + 300_000 for t in range(0, 12)]
        path = self.containers(times, names)
        # [1 s, 11 s]: 10 esperadas; hay 10 pasadas dentro.
        self.assertTrue(run_checks.window_containers(path, S, 11 * S, names)["pasa"])
        # Una lectura de menos en un borde, dentro de la tolerancia.
        path = self.containers(times, names, skip={(10 * S + 300_000, "a", "current")})
        self.assertTrue(run_checks.window_containers(path, S, 11 * S, names)["pasa"])
        # Dos de menos, fuera.
        path = self.containers(times, names, skip={(10 * S + 300_000, "a", "current"),
                                                   (9 * S + 300_000, "a", "current")})
        result = run_checks.window_containers(path, S, 11 * S, names)
        self.assertFalse(result["pasa"])
        self.assertEqual(result["fuera_de_tolerancia"], 1)

    def test_missing_container_fails(self):
        times = [t * S for t in range(0, 12)]
        path = self.containers(times, ("a",))
        result = run_checks.window_containers(path, S, 11 * S, ("a", "k6"))
        self.assertFalse(result["pasa"])
        self.assertEqual(result["faltan"], ["k6"])

    def test_throttling_is_reported(self):
        times = [t * S for t in range(0, 12)]
        result = run_checks.window_containers(self.containers(times, ("a",)), S, 11 * S, ("a",))
        self.assertEqual(result["estrangulamiento"]["a"]["nr_throttled"], 10)


class RawScanTest(unittest.TestCase):

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.path = os.path.join(self.dir.name, "k6.csv.gz")

    def write(self, truncate=False):
        lines = ["metric_name,timestamp,metric_value,error_code,status,extra_tags,metadata"]
        for i in range(2000):
            end_ns = (100 + i) * 10**9
            lines.append(f"http_reqs,{end_ns},1.000000,,200,,")
            lines.append(f"http_req_duration,{end_ns},1.500000,,200,,")
        data = gzip.compress(("\n".join(lines) + "\n").encode())
        with open(self.path, "wb") as f:
            f.write(data[:len(data) // 2] if truncate else data)

    def test_complete(self):
        self.write()
        scan = run_checks.tolerant_raw_scan(self.path)
        self.assertEqual(scan["solicitudes_enviadas"], 2000)
        self.assertEqual(scan["primera_solicitud_us"], 100 * S - 1500)
        self.assertIsNone(scan["error"])

    def test_truncated_counts_what_it_can(self):
        self.write(truncate=True)
        scan = run_checks.tolerant_raw_scan(self.path)
        self.assertGreater(scan["solicitudes_enviadas"], 0)
        self.assertLess(scan["solicitudes_enviadas"], 2000)
        self.assertIsNotNone(scan["error"])

    def test_missing(self):
        scan = run_checks.tolerant_raw_scan(self.path)
        self.assertEqual((scan["solicitudes_enviadas"], scan["primera_solicitud_us"]), (0, None))


class DeathTest(unittest.TestCase):

    def test_running(self):
        self.assertIsNone(run_checks.death_cause("pricing-service", {"State": {"Running": True}}))

    def test_stopped(self):
        cause = run_checks.death_cause("inventory-service", {"State": {
            "Running": False, "ExitCode": 143, "OOMKilled": False, "Error": "",
            "FinishedAt": "2026-10-19T22:27:52Z"}})
        self.assertIn("inventory-service: código de salida 143", cause)

    def test_oom(self):
        cause = run_checks.death_cause("catalog-service", {"State": {
            "Running": False, "ExitCode": 137, "OOMKilled": True, "FinishedAt": "x"}})
        self.assertIn("OOMKilled", cause)

    def test_jvm_out_of_memory(self):
        cause = run_checks.death_cause("catalog-service", {"State": {
            "Running": False, "ExitCode": 3, "OOMKilled": False, "FinishedAt": "x"}})
        self.assertIn("OutOfMemoryError", cause)

    def test_gone(self):
        self.assertIn("ya no existe", run_checks.death_cause("k6", None))


if __name__ == "__main__":
    unittest.main()
