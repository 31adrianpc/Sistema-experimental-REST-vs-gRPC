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

    def attempt(self, reading):
        released = []
        attempt = harness.Attempt.__new__(harness.Attempt)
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
                                 "rest,10,base,1,1,10,30,5\ngrpc,10,base,1,2,10,30,5\n")

    def session(self, series):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = session.main([series, str(self.run_list)])
        return code, out.getvalue()

    def harness(self, series):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            code = harness.main(["--series", series, "--version", "rest", "--concurrency", "10",
                                 "--payload", "base", "--replica", "1", "--position", "1",
                                 "--warmup-s", "10", "--measurement-s", "30",
                                 "--cooldown-s", "5"])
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
