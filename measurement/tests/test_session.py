"""Pruebas de la sesión: varias sesiones con listas distintas en una misma serie (tarea 5.3.1).

Se ejecuta session.main de verdad, con lo que toca el equipo sustituido: la configuración del
equipo, Docker y la procedencia de las imágenes, y harness.run, que en lugar de una corrida escribe
su fila en el registro de la serie. Lo que se prueba es la lógica de la sesión que decide qué
listas acepta en una serie que ya tiene corridas.
"""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import harness
import host_config
import provenance
import run_record
import session

S = 1_000_000
HEADER = ",".join(run_record.RUN_LIST_HEADER) + "\n"


def row_for(params, valid=True):
    return run_record.make_row(
        params, t_start_us=1_000 * S, t_measure_start_us=1_056 * S, t_measure_end_us=1_116 * S,
        t_end_us=1_130 * S, revision="a" * 40, domain_sum="b" * 64, image="sha256:c", kernel="k",
        cpu_limits="x", memory_limits="y", requests_sent=10, valid=valid,
        causes=[] if valid else ["abortada: prueba"])


class SeveralSessionsInOneSeriesTest(unittest.TestCase):

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name)
        self.runs = self.root / "runs"
        self.runs.mkdir()
        self.executed = []
        self.abort_at = None
        state = {"intel_pstate_status": host_config.PSTATE_MODE, "writeback_cpumask": "f0000"}
        helper = mock.Mock()
        helper.poll.return_value = None
        helper.wait.return_value = 0
        patches = [
            mock.patch.object(harness, "RUNS_DIR", self.runs),
            mock.patch.object(harness, "runs_lock", contextlib.nullcontext),
            mock.patch.object(harness, "check_no_foreign_containers", lambda: None),
            mock.patch.object(harness, "run", self.fake_run),
            mock.patch.object(provenance, "git_head", lambda repo: "a" * 40),
            mock.patch.object(provenance, "git_changes", lambda repo: []),
            mock.patch.object(provenance, "check_version", lambda *args: {}),
            mock.patch.object(host_config, "requested_state", lambda: {}),
            mock.patch.object(host_config, "read_state", lambda: dict(state)),
            mock.patch.object(host_config, "restore_state", lambda s: {}),
            mock.patch.object(host_config, "mismatches", lambda s, r: []),
            mock.patch.object(host_config, "differences", lambda s, i: []),
            mock.patch.object(session, "start_helper", lambda: helper),
            mock.patch.object(session, "stop_helper", lambda h: 0),
        ]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)

    def fake_run(self, params, ctx):
        """Registra la corrida como haría el arnés, abortada si toca."""
        aborted = params.position == self.abort_at
        (self.runs / params.run_id).mkdir()
        run_record.append_row(self.runs / params.series / run_record.REGISTRY_NAME,
                              row_for(params, valid=not aborted))
        self.executed.append((params.run_id, ctx.session["lista_metadatos"]))
        return harness.RunResult(run_id=params.run_id,
                                 outcome="abortada" if aborted else "completada",
                                 valid=not aborted, causes=[],
                                 stop_reason="corrida abortada: prueba" if aborted else None)

    def write_list(self, name, positions, meta=""):
        path = self.root / name
        path.write_text(meta + HEADER + "".join(
            f"rest,1,pequeno,1,{p},55,60,10,si\n" for p in positions))
        return path

    def run_session(self, path):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = session.main(["v531", str(path)])
        return code, out.getvalue()

    def registered(self):
        return run_record.recorded_ids(self.runs / "v531" / run_record.REGISTRY_NAME)

    def test_two_lists_with_distinct_positions(self):
        self.assertEqual(self.run_session(self.write_list("a.csv", [1, 2]))[0], 0)
        self.assertEqual(self.run_session(self.write_list("b.csv", [3, 4]))[0], 0)
        self.assertEqual(len(self.registered()), 4)
        self.assertEqual([run_id for run_id, _ in self.executed],
                         [f"v531-p000{p}-rest-c1-pequeno-r1" for p in (1, 2, 3, 4)])

    def test_a_list_with_a_registered_id_is_refused_whole(self):
        self.run_session(self.write_list("a.csv", [1, 2]))
        code, out = self.run_session(self.write_list("b.csv", [2, 3]))
        self.assertEqual(code, 1)
        self.assertIn("ya existen las corridas v531-p0002-rest-c1-pequeno-r1", out)
        self.assertEqual(len(self.registered()), 2)   # no corrió la 3

    def test_after_an_abort_the_remaining_list_continues_the_series(self):
        """Una sesión que se detiene en la corrida abortada, y la lista de las restantes, que la
        deja fuera, en la misma serie."""
        import remaining_runs
        origin = self.write_list("v531.csv", [1, 2, 3, 4], "# semilla: 20261110\n")
        self.abort_at = 2
        code, out = self.run_session(origin)
        self.assertEqual(code, 1)
        self.assertIn("detengo la sesión: corrida abortada", out)
        self.assertEqual(len(self.registered()), 2)
        rest = self.root / "v531-restantes.csv"
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(remaining_runs.main(["v531", str(origin), str(rest),
                                                  "--runs-dir", str(self.runs)]), 0)
        self.abort_at = None
        self.assertEqual(self.run_session(rest)[0], 0)
        self.assertEqual(len(self.registered()), 4)
        self.assertEqual(self.executed[-1][1]["origen.semilla"], "20261110")
        self.assertEqual(self.executed[0][1], {"semilla": "20261110"})


if __name__ == "__main__":
    unittest.main()
