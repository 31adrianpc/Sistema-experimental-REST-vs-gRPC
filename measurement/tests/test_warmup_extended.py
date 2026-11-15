"""Pruebas del diagnóstico extendido del calentamiento (tarea 5.3.1)."""

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import analyze_series as an

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "diagnostics"))
import warmup_extended as we  # noqa: E402

V531 = an.DEFAULT_RUNS_DIR / "v531" / "corridas.csv"


class ExtendedKneeTest(unittest.TestCase):

    def test_step_transient_of_120_s_in_235_s(self):
        """Escalón de 110 durante 120 s y después 100, en una trayectoria de 235 s: el codo
        extendido, con l_max = 175, queda entre 115 y 125 s."""
        trajectory = [110.0] * 120 + [100.0] * 115
        self.assertEqual(len(we.extended_curve(trajectory)) - 1, 175)
        knee = we.extended_knee(trajectory)
        self.assertIsNotNone(knee)
        self.assertGreaterEqual(knee, 115)
        self.assertLessEqual(knee, 125)

    def test_same_thresholds_as_the_official_rule(self):
        """Sin transitorio, codo 0, como en la regla oficial."""
        self.assertEqual(we.extended_knee([100.0] * 235), 0)


@unittest.skipUnless(V531.exists(), "sin la serie v531 en runs/, que no se versiona")
class OfficialRuleOnV531Test(unittest.TestCase):
    """Sobre v531, la regla oficial aplicada a los primeros 115 s da el mismo codo que el análisis
    de la serie en todas las trayectorias."""

    def test_first_115_s_match_the_official_knee(self):
        # data_received no interviene en el calentamiento: se omite su lectura, que es lenta.
        with mock.patch.object(an, "read_k6_bytes", lambda *args: None):
            runs = an.load_series(an.DEFAULT_RUNS_DIR, "v531")
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            knees, _, _ = an.warmup(runs, Path(d))
        official = {key: k for key, k in knees}
        rows = we.diagnose(runs)
        self.assertEqual(len(rows), len(official))
        self.assertEqual(len(rows), 12 * len(an.TRAJECTORIES))
        for row in rows:
            key = (row["version"], row["concurrencia"], row["payload"], row["trayectoria"])
            with self.subTest(key=key):
                self.assertEqual(row["segundos"], 115)
                self.assertEqual(row["codo_oficial_115"], official[key])


if __name__ == "__main__":
    unittest.main()
