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
SERIES = ("v531", "v532", "v533")
_LOADED = {}


def load(series):
    """Corridas de una serie, cargadas una sola vez para todas las pruebas. data_received no
    interviene en el calentamiento: se omite su lectura, que es lenta."""
    if series not in _LOADED:
        with mock.patch.object(an, "read_k6_bytes", lambda *args: None):
            _LOADED[series] = an.load_series(an.DEFAULT_RUNS_DIR, series)
    return _LOADED[series]


def reference_knee(rc):
    """La regla del codo escrita de nuevo a partir de su enunciado, sin las funciones del análisis:
    0 si |rc| < 0,01 en todo l; si no, el menor l con |rc(l_max) − rc(l)| ≤
    máx(0,01 · |rc(l_max)|, 0,001), aceptado si l ≤ l_max − 5."""
    l_max = len(rc) - 1
    if all(abs(v) < 0.01 for v in rc):
        return 0
    tolerance = max(0.01 * abs(rc[l_max]), 0.001)
    first = min(l for l in range(l_max + 1) if abs(rc[l_max] - rc[l]) <= tolerance)
    return first if first <= l_max - 5 else None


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
        runs = load("v531")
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


class RecomputedKneesTest(unittest.TestCase):
    """Con el piso absoluto (tarea 5.3.1), los codos de v531, v532 y v533 son los de la regla
    escrita de nuevo a partir de su enunciado: con l_max = 60 sobre los primeros 115 s en las tres
    series, y con l_max = 175 sobre la trayectoria completa en v533."""

    def test_series(self):
        available = [s for s in SERIES
                     if (an.DEFAULT_RUNS_DIR / s / an.run_record.REGISTRY_NAME).exists()]
        if not available:
            self.skipTest("sin las series v531, v532 ni v533 en runs/, que no se versiona")
        for series in available:
            for (version, concurrency, payload), group in we.cells(load(series)).items():
                for name in an.TRAJECTORIES:
                    averaged = an.average_trajectories([an.run_trajectory(r, name) for r in group])
                    with self.subTest(series=series, cell=(version, concurrency, payload),
                                      trajectory=name):
                        rc = [v for _, _, v in an.deletion_curve(averaged[:115])]
                        self.assertEqual(len(rc) - 1, 60)
                        self.assertEqual(we.official_knee(averaged), reference_knee(rc))
                        if len(averaged) > 115:
                            rc = [v for _, _, v in we.extended_curve(averaged)]
                            self.assertEqual(we.extended_knee(averaged), reference_knee(rc))


if __name__ == "__main__":
    unittest.main()
