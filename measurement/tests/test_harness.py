"""Pruebas de las piezas del arnés que no necesitan Docker."""

import contextlib
import io
import os
import signal
import tempfile
import unittest
from pathlib import Path

import harness
import run_record
import session

# Líneas reales del arranque de los servicios (bloque 1 de la tarea 4.1.12).
REST_STARTED = ("2026-10-19T22:26:01.654Z  INFO 1 --- [orchestrator-service] [           main] "
                "p.e.p.s.r.o.OrchestratorRestApplication  : Started OrchestratorRestApplication "
                "in 1.433 seconds (process running for 1.771)")
GRPC_STARTED = ("2026-10-19T22:26:22.420Z  INFO 1 --- [catalog-service] [           main] "
                "p.e.p.s.g.c.CatalogGrpcApplication       : Started CatalogGrpcApplication in "
                "1.418 seconds (process running for 1.943)")
GRPC_SERVER = ("o.s.g.s.lifecycle.GrpcServerLifecycle    : gRPC Server started, listening on "
               "address: [/[0:0:0:0:0:0:0:0]:8081], port: 8081")

# /proc/<pid>/net/tcp6 con el puerto 8081 en escucha (0A) y una conexión establecida (01) al
# 8082; /proc/<pid>/net/tcp con el DNS de Docker en escucha.
TCP6 = """  sl  local_address                         remote_address                        st
   0: 00000000000000000000000000000000:1F91 00000000000000000000000000000000:0000 0A 0
   1: 0000000000000000FFFF00000200130A:A1B2 0000000000000000FFFF00000300130A:1F92 01 0
"""
TCP = """  sl  local_address rem_address   st
   0: 0B00007F:9877 00000000:0000 0A 0
"""


class ReadinessTest(unittest.TestCase):

    def test_started_line(self):
        self.assertTrue(harness.STARTED_LINE.search(REST_STARTED))
        self.assertTrue(harness.STARTED_LINE.search(GRPC_STARTED))
        self.assertFalse(harness.STARTED_LINE.search(GRPC_SERVER))

    def test_listening_ports(self):
        with tempfile.TemporaryDirectory() as proc:
            os.makedirs(f"{proc}/42/net")
            with open(f"{proc}/42/net/tcp6", "w") as f:
                f.write(TCP6)
            with open(f"{proc}/42/net/tcp", "w") as f:
                f.write(TCP)
            self.assertEqual(harness.listening_ports(42, proc), {8081, 0x9877})
            self.assertEqual(harness.listening_ports(43, proc), set())


class ForeignContainersTest(unittest.TestCase):

    def test_only_system_projects_allowed(self):
        listing = ("scattergather-rest-orchestrator-service-1\tscattergather-rest\n"
                   "scattergather-grpc-k6-x\tscattergather-grpc\n"
                   "tasfb2b-backend\tpdds\n"
                   "upbeat_goldberg\t\n")
        self.assertEqual(harness.foreign_running(listing),
                         ["tasfb2b-backend (proyecto pdds)", "upbeat_goldberg"])

    def test_nothing_running(self):
        self.assertEqual(harness.foreign_running(""), [])


class K6MarkersTest(unittest.TestCase):

    def test_end_marker(self):
        self.assertEqual(harness.K6_END.fullmatch("k6/run.sh: fin rc=0").group(1), "0")
        self.assertEqual(harness.K6_END.fullmatch("k6/run.sh: fin rc=107").group(1), "107")
        self.assertIsNone(harness.K6_END.fullmatch("time=... fin rc=0"))

    def test_markers_match_run_sh(self):
        with open(os.path.join(os.path.dirname(harness.__file__), "k6", "run.sh")) as f:
            script = f.read()
        self.assertIn(f'echo "{harness.K6_READY}"', script)
        self.assertIn(f'"$order" != "{harness.K6_GO}"', script)
        self.assertIn('echo "k6/run.sh: fin rc=${rc}"', script)


class Stub:
    def __init__(self, **attributes):
        self.__dict__.update(attributes)


class PreLoadReadingTest(unittest.TestCase):
    """Paso 7: sin la lectura de Prometheus previa a la carga, no hay carga y la corrida se aborta."""

    def attempt(self, reading, capture=True):
        released = []
        attempt = harness.Attempt.__new__(harness.Attempt)
        attempt.capture = capture
        attempt.marks = {}
        attempt.causes = []
        attempt.step_number = 7
        attempt.t_start_us = 1_000_000
        attempt.stop_reason = None
        attempt.log = Stub(event=lambda text: None)
        attempt.prometheus = Stub(wait_reading_after=lambda after, timeout: reading)
        attempt.k6 = Stub(release=lambda: released.append(True))
        return attempt, released

    def test_without_reading_no_load_and_aborted(self):
        attempt, released = self.attempt(None)
        with self.assertRaises(harness.SetupFailure) as caught:
            attempt.release_load()
        self.assertEqual(released, [])
        harness.abort(attempt, caught.exception)
        self.assertEqual(attempt.outcome, "abortada")
        self.assertEqual(len(attempt.causes), 1)
        self.assertTrue(attempt.causes[0].startswith(
            "abortada: sin lectura de Prometheus posterior al inicio de la ventana"))
        self.assertIn("(paso 7, lectura previa a la carga)", attempt.causes[0])
        self.assertIsNotNone(attempt.stop_reason)
        self.assertEqual(attempt.t_end_us, attempt.marks["aborto"])

    def test_with_reading_the_load_is_released(self):
        attempt, released = self.attempt(1_500_000)
        attempt.release_load()
        self.assertEqual(released, [True])
        self.assertEqual(attempt.marks["lectura_previa"], 1_500_000)
        self.assertIn("orden_de_carga", attempt.marks)

    def test_without_capture_the_load_is_released_without_reading(self):
        """Sin captura no hay Prometheus: la orden se da sin lectura previa (tarea 4.2.1)."""
        attempt, released = self.attempt(None, capture=False)
        attempt.prometheus = Stub()   # cualquier consulta a Prometheus fallaría
        attempt.release_load()
        self.assertEqual(released, [True])
        self.assertNotIn("lectura_previa", attempt.marks)
        self.assertIn("orden_de_carga", attempt.marks)


S = 1_000_000


class CriteriaWithoutCaptureTest(unittest.TestCase):
    """Validez de una corrida sin captura: solo los criterios que no dependen de Prometheus ni del
    lector (tarea 4.2.1)."""

    T0 = 1_000 * S

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.run_dir = Path(self.dir.name)

    def attempt(self, capture, rows, k6_code=0, converter_code=0):
        params = run_record.RunParams(series="t", version="rest", concurrency=1, payload="pequeno",
                                      replica=1, position=1, warmup_s=1, measurement_s=2,
                                      cooldown_s=1, capture="si" if capture else "no")
        attempt = harness.Attempt.__new__(harness.Attempt)
        attempt.params, attempt.capture = params, capture
        attempt.run_id, attempt.run_dir = "t", self.run_dir
        attempt.t_start_us, attempt.t_end_us = self.T0, self.T0 + 10 * S
        attempt.marks, attempt.causes, attempt.validity, attempt.validators = {}, [], {}, {}
        attempt.exit_codes = {"k6": k6_code, "conversor": converter_code}
        attempt.log = Stub(event=lambda text: None)
        files = attempt.files()
        files["k6"].write_bytes(b"")
        with open(files["solicitudes"], "w") as f:
            f.write("id_corrida,t_inicio_us,duracion_ms,estado_http\n")
            for start_s, status in rows:
                f.write(f"t,{self.T0 + int(start_s * S)},1.000000,{status}\n")
        return attempt, files

    # Una solicitud cada 0,1 s entre +0,5 y +4,4 s: L0 = +0,5 s y la medición, [+1,5, +3,5) s.
    ROWS = [(0.5 + i / 10, 200) for i in range(40)]

    def test_without_capture_valid_and_capture_checks_skipped(self):
        attempt, files = self.attempt(False, self.ROWS)
        sent, load_start = attempt.criteria(files, len(self.ROWS))
        self.assertEqual(attempt.causes, [])
        self.assertEqual((sent, load_start), (40, self.T0 + S // 2))
        self.assertTrue(attempt.validity["captura"]["pasa"])
        self.assertTrue(attempt.validity["solicitudes"]["pasa"])
        self.assertEqual(attempt.validity["tasa_error"]["solicitudes_medicion"], 20)
        for skipped in ("series_contenedores", "series_orquestador", "up", "vencimientos",
                        "balance_de_flujo", "incidencias_lector"):
            self.assertNotIn(skipped, attempt.validity)

    def test_same_files_with_capture_miss_the_observers(self):
        """Los mismos archivos en una corrida con captura no bastan: faltan el lector y
        Prometheus. Comprueba que el subconjunto es el del modo sin captura."""
        attempt, files = self.attempt(True, self.ROWS)
        attempt.criteria(files, len(self.ROWS))
        problems = attempt.validity["captura"]["problemas"]
        self.assertIn("lector terminó con código None", problems)
        self.assertIn("exportador terminó con código None", problems)
        self.assertIn(f"falta contenedores_t.csv", problems)
        self.assertIn(f"falta orquestador_t.csv", problems)

    def test_without_capture_rows_must_match_http_reqs(self):
        attempt, files = self.attempt(False, self.ROWS)
        attempt.criteria(files, len(self.ROWS) + 1)
        self.assertEqual(attempt.causes, ["captura: 40 filas de solicitudes frente a 41 enviadas"])

    def test_without_capture_exit_codes_of_k6_and_converter(self):
        attempt, files = self.attempt(False, self.ROWS, k6_code=99, converter_code=1)
        attempt.criteria(files, len(self.ROWS))
        self.assertEqual(attempt.causes, ["captura: k6 terminó con código 99, conversor terminó "
                                          "con código 1"])

    def test_without_capture_failing_validator(self):
        attempt, files = self.attempt(False, self.ROWS)
        attempt.validators["solicitudes"] = {"codigo": 1, "resultado": "falla: b)"}
        attempt.criteria(files, len(self.ROWS))
        self.assertEqual(attempt.causes, ["captura: validador de solicitudes: falla: b)"])

    def test_without_capture_error_rate(self):
        rows = [(start, 0 if 1.5 <= start + 0.001 < 2.0 else 200) for start, _ in self.ROWS]
        attempt, files = self.attempt(False, rows)
        attempt.criteria(files, len(rows))
        self.assertEqual(len(attempt.causes), 1)
        self.assertTrue(attempt.causes[0].startswith("tasa_error: 25.0000 % (5 de 20"))

    def test_not_evaluated_list(self):
        for name in ("vencimientos", "up", "balance_de_flujo", "series_contenedores",
                     "series_orquestador"):
            self.assertIn(name, harness.NOT_EVALUATED_WITHOUT_CAPTURE)
        for name in ("tasa_error", "muerte_contenedor", "equipo", "captura"):
            self.assertNotIn(name, harness.NOT_EVALUATED_WITHOUT_CAPTURE)


# Línea de arranque con el nivel de payload, con el prefijo de Spring Boot, tal como la escribe el
# worker de catálogo REST (tarea 5.2.2).
PAYLOAD_STARTED = ("2026-11-15T11:49:17.259-05:00  INFO 11297 --- [catalog-service] [           "
                   "main] p.e.p.s.r.c.config.WorkerConfiguration   : Nivel de payload: "
                   "etiqueta=mediano delta=10000")


class PayloadLevelTest(unittest.TestCase):
    """Paso 2: catalog e inventory declaran una sola vez el nivel de payload de la corrida, o la
    corrida se aborta; y la variable acompaña a toda la corrida (tarea 5.3.1)."""

    def attempt(self, logs, payload="mediano"):
        attempt = harness.Attempt.__new__(harness.Attempt)
        attempt.params = Stub(payload=payload)
        attempt.containers = {"catalog-service": "c", "inventory-service": "i",
                              "pricing-service": "p"}
        attempt.payload_declared = {}
        attempt.log = Stub(event=lambda text: None)
        self.logs = logs
        return attempt

    def fake_command(self, args, *rest, **kwargs):
        return Stub(stdout=self.logs[args[-1]], stderr="")

    def check(self, attempt):
        original = harness.command
        harness.command = self.fake_command
        try:
            attempt.check_payload_level()
        finally:
            harness.command = original

    def test_line_of_the_run_in_both_services(self):
        line = PAYLOAD_STARTED + "\n" + GRPC_STARTED + "\n"
        attempt = self.attempt({"c": line, "i": line, "p": ""})
        self.check(attempt)
        self.assertEqual(attempt.payload_declared,
                         {s: [{"etiqueta": "mediano", "delta": "10000"}]
                          for s in harness.PAYLOAD_SERVICES})

    def test_missing_repeated_or_other_level_aborts(self):
        line = PAYLOAD_STARTED + "\n"
        for logs, message in (
                ({"c": line, "i": GRPC_STARTED}, "inventory-service declaró el nivel de payload 0"),
                ({"c": line * 2, "i": line}, "catalog-service declaró el nivel de payload 2"),
                ({"c": line.replace("mediano", "grande"), "i": line}, "'grande'")):
            with self.subTest(message=message), \
                    self.assertRaisesRegex(harness.SetupFailure, message):
                self.check(self.attempt(logs))

    def test_pricing_is_not_checked(self):
        self.assertEqual(harness.PAYLOAD_SERVICES, ("catalog-service", "inventory-service"))

    def test_environment_during_the_run(self):
        saved = os.environ.pop(harness.PAYLOAD_VARIABLE, None)
        try:
            with harness.payload_environment("grande"):
                self.assertEqual(os.environ[harness.PAYLOAD_VARIABLE], "grande")
            self.assertNotIn(harness.PAYLOAD_VARIABLE, os.environ)
            os.environ[harness.PAYLOAD_VARIABLE] = "pequeno"
            with self.assertRaises(RuntimeError), harness.payload_environment("mediano"):
                self.assertEqual(os.environ[harness.PAYLOAD_VARIABLE], "mediano")
                raise RuntimeError
            self.assertEqual(os.environ[harness.PAYLOAD_VARIABLE], "pequeno")
        finally:
            os.environ.pop(harness.PAYLOAD_VARIABLE, None)
            if saved is not None:
                os.environ[harness.PAYLOAD_VARIABLE] = saved


class ThreadNamesTest(unittest.TestCase):
    """Hilos por nombre de /proc/<pid>/task/*/comm (bloque 2 de la tarea 4.2.1)."""

    def test_counts_by_name(self):
        with tempfile.TemporaryDirectory() as proc:
            for tid, name in ((1, "java"), (7, "GC Thread#0"), (8, "GC Thread#0"),
                              (9, "ForkJoinPool-1-")):
                os.makedirs(f"{proc}/1/task/{tid}")
                with open(f"{proc}/1/task/{tid}/comm", "w") as f:
                    f.write(name + "\n")
            os.makedirs(f"{proc}/1/task/10")   # terminó entre el listado y la lectura
            result = harness.thread_names(1, proc)
        self.assertEqual(result, {"pid": 1, "total": 4, "terminados_al_leer": 1,
                                  "por_nombre": {"ForkJoinPool-1-": 1, "GC Thread#0": 2,
                                                 "java": 1}})

    def test_failure_is_noted_not_raised_by_the_attempt(self):
        attempt = harness.Attempt.__new__(harness.Attempt)
        self.assertEqual(attempt.read_threads({"State": {"Pid": 0}})["error"],
                         "el contenedor no tiene proceso en marcha")
        self.assertIn("error", attempt.read_threads({"State": {"Pid": 2 ** 22 + 7}}))
        self.assertIsNone(attempt.read_threads(None)["pid"])


class SignalGuardTest(unittest.TestCase):

    def setUp(self):
        self.previous = {sig: signal.getsignal(sig)
                         for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)}
        self.addCleanup(lambda: [signal.signal(s, h) for s, h in self.previous.items()])
        self.guard = harness.SignalGuard()
        self.guard.install()

    def test_raises_outside_shield(self):
        with self.assertRaises(harness.Interrupted) as caught:
            os.kill(os.getpid(), signal.SIGTERM)
            signal.sigtimedwait([], 0)
        self.assertEqual(str(caught.exception), "SIGTERM")

    def test_defers_inside_shield(self):
        with self.guard.shield():
            os.kill(os.getpid(), signal.SIGHUP)
            signal.sigtimedwait([], 0)
        self.assertEqual(self.guard.deferred, "SIGHUP")


class RegistryRefusalTest(unittest.TestCase):
    """La sesión y el arnés se niegan en la comprobación previa, antes de pedir la contraseña
    y sin dejar carpeta ni fila (tarea 4.2.1)."""

    def setUp(self):
        signals = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)
        previous = {sig: signal.getsignal(sig) for sig in signals}
        self.addCleanup(lambda: [signal.signal(s, h) for s, h in previous.items()])
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.runs = Path(self.dir.name) / "runs"
        for name, value in (("RUNS_DIR", self.runs), ("LOCK_FILE", self.runs / ".lock"),
                            ("OWNER_UID", os.getuid())):
            self.addCleanup(setattr, harness, name, getattr(harness, name))
            setattr(harness, name, value)
        self.helpers = []
        self.addCleanup(setattr, session, "start_helper", session.start_helper)
        session.start_helper = lambda: self.helpers.append(True)
        self.run_list = Path(self.dir.name) / "v421-humo.csv"
        self.run_list.write_text(",".join(run_record.RUN_LIST_HEADER) + "\n"
                                 "rest,10,pequeno,1,1,10,30,5,si\ngrpc,10,pequeno,1,2,10,30,5,no\n")

    def session(self, series):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = session.main([series, str(self.run_list)])
        return code, out.getvalue()

    def harness(self, series):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            code = harness.main(["--series", series, "--version", "rest", "--concurrency", "10",
                                 "--payload", "pequeno", "--replica", "1", "--position", "1",
                                 "--warmup-s", "10", "--measurement-s", "30",
                                 "--cooldown-s", "5", "--capture", "si"])
        return code, err.getvalue()

    def contents(self):
        return sorted(p.relative_to(self.runs).as_posix() for p in self.runs.rglob("*"))

    def test_old_registry_present(self):
        self.runs.mkdir()
        (self.runs / "corridas.csv").write_text(",".join(run_record.CORRIDAS_HEADER) + "\n")
        for run in (self.session, self.harness):
            code, text = run("v421")
            self.assertEqual(code, 1)
            self.assertIn("registro antiguo", text)
            self.assertIn("migrarlo", text)
        self.assertEqual(self.helpers, [])
        self.assertEqual(self.contents(), [".lock", "corridas.csv"])

    def test_listas_directory_is_not_a_registry(self):
        (self.runs / "listas").mkdir(parents=True)
        (self.runs / "listas" / "v421-humo.csv").write_text("")
        for run in (self.session, self.harness):
            code, text = run("listas")
            self.assertEqual(code, 1)
            self.assertIn("runs/listas/ existe y no es el registro de una serie", text)
        self.assertEqual(self.helpers, [])
        self.assertEqual(self.contents(), [".lock", "listas", "listas/v421-humo.csv"])

    def test_invalid_series_rejected_before_any_path(self):
        for run in (self.session, self.harness):
            code, text = run("../x")
            self.assertEqual(code, 1)
            self.assertIn("serie no válida", text)
        self.assertEqual(self.helpers, [])
        self.assertFalse(self.runs.exists())


if __name__ == "__main__":
    unittest.main()
