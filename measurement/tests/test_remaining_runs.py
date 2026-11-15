"""Pruebas de la lista de las corridas restantes de una sesión detenida (tarea 5.3.1)."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

import remaining_runs as rr
import run_record
from run_record import RunParams

S = 1_000_000

HEADER = ",".join(run_record.RUN_LIST_HEADER) + "\n"
# Seis corridas en un orden no correlativo, como las deja una lista barajada.
ORIGIN = ("# generador: measurement/make_run_list.py\n# semilla: 20261110\n" + HEADER
          + "grpc,50,grande,1,1,55,60,10,si\n"
          + "rest,1,pequeno,1,2,55,60,10,si\n"
          + "rest,50,mediano,1,3,55,60,10,si\n"
          + "grpc,1,pequeno,1,4,55,60,10,si\n"
          + "rest,1,grande,1,5,55,60,10,si\n"
          + "grpc,50,mediano,1,6,55,60,10,si\n")


def register(runs_dir, series, line, valid, cause=""):
    """Escribe en el registro de la serie la fila de la corrida de la línea dada de ORIGIN."""
    version, n, payload, replica, position, *_ = line.split(",")
    params = RunParams(series=series, version=version, concurrency=int(n), payload=payload,
                       replica=int(replica), position=int(position), warmup_s=55,
                       measurement_s=60, cooldown_s=10, capture="si")
    row = run_record.make_row(
        params, t_start_us=1_000 * S, t_measure_start_us=1_056 * S, t_measure_end_us=1_116 * S,
        t_end_us=1_130 * S, revision="a" * 40, domain_sum="b" * 64, image="sha256:c", kernel="k",
        cpu_limits="x", memory_limits="y", requests_sent=10, valid=valid,
        causes=[] if valid else [cause])
    run_record.append_row(Path(runs_dir) / series / run_record.REGISTRY_NAME, row)
    (Path(runs_dir) / params.run_id).mkdir()
    return params.run_id


class RemainingRunsTest(unittest.TestCase):

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name)
        self.runs = self.root / "runs"
        self.runs.mkdir()
        self.origin = self.root / "v531.csv"
        self.origin.write_text(ORIGIN)
        self.out = self.root / "v531-restantes.csv"
        self.lines = ORIGIN.splitlines()[3:]

    def run_main(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            code = rr.main(["v531", str(self.origin), str(self.out), "--runs-dir",
                            str(self.runs)])
        return code, err.getvalue()

    def test_after_an_abort_keeps_positions_and_order(self):
        """Dos corridas válidas y una abortada: quedan las otras tres, con su posición y en el
        orden de origen, y la abortada se señala para la lista final de repeticiones."""
        register(self.runs, "v531", self.lines[0], True)
        register(self.runs, "v531", self.lines[1], True)
        aborted = register(self.runs, "v531", self.lines[2], False, "abortada: prueba")
        code, err = self.run_main()
        self.assertEqual(code, 0)
        left = run_record.parse_run_list(self.out, "v531")
        self.assertEqual([p.position for p in left], [4, 5, 6])
        self.assertEqual([(p.version, p.concurrency, p.payload) for p in left],
                         [("grpc", 1, "pequeno"), ("rest", 1, "grande"), ("grpc", 50, "mediano")])
        self.assertIn(f"NO válida, para la lista final de repeticiones: {aborted}", err)
        meta = run_record.list_metadata(self.out)
        self.assertEqual(meta["origen"], str(self.origin))
        self.assertEqual(meta["origen_sha256"], rr.file_sha256(self.origin))
        self.assertEqual((meta["excluidas"], meta["restantes"]), ("3", "3"))
        self.assertEqual(meta["origen.semilla"], "20261110")

    def test_non_consecutive_registered_runs(self):
        """No se supone que lo registrado sea un prefijo de la lista."""
        register(self.runs, "v531", self.lines[1], True)
        register(self.runs, "v531", self.lines[4], False, "abortada: prueba")
        self.assertEqual(self.run_main()[0], 0)
        self.assertEqual([p.position for p in run_record.parse_run_list(self.out, "v531")],
                         [1, 3, 4, 6])

    def test_unregistered_run_with_a_folder_stops(self):
        register(self.runs, "v531", self.lines[0], True)
        stray = RunParams(series="v531", version="rest", concurrency=1, payload="pequeno",
                          replica=1, position=2, warmup_s=55, measurement_s=60, cooldown_s=10,
                          capture="si").run_id
        (self.runs / stray).mkdir()
        code, err = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn(stray, err)
        self.assertFalse(self.out.exists())

    def test_nothing_left(self):
        for line in self.lines:
            register(self.runs, "v531", line, True)
        self.assertEqual(self.run_main()[0], 1)
        self.assertFalse(self.out.exists())

    def test_session_without_registry_keeps_everything(self):
        self.assertEqual(self.run_main()[0], 0)
        self.assertEqual(len(run_record.parse_run_list(self.out, "v531")), 6)

    def test_does_not_overwrite(self):
        self.out.write_text("no tocar\n")
        self.assertEqual(self.run_main()[0], 2)
        self.assertEqual(self.out.read_text(), "no tocar\n")


if __name__ == "__main__":
    unittest.main()
