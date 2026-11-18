"""Pruebas del cribado de corridas atípicas (tarea 6.2.2), sobre datos sintéticos."""

import contextlib
import csv
import io
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

import screen_outliers as so

F = Fraction
VARIABLES = so.RESPONSE_VARIABLES
# Columnas del dataset que el cribado no usa: las ignora.
HEADER = ["id_corrida", "version", "concurrencia", "payload", "replica", "valida", *VARIABLES,
          "r_media_ms"]
# Nueve réplicas con mediana 0 y MAD 1: la última, a 3 MAD escaladas exactas, 3 · 1,4826.
BASE = ["-1", "-1", "0", "0", "0", "1", "1", "1"]
AT_LIMIT = "4.4478"


def dataset_row(run_id, values, version="rest", concurrency="10", payload="pequeno",
                valid="si"):
    """Fila del dataset con el mismo texto en las seis variables, o un diccionario por
    variable."""
    if isinstance(values, str):
        values = {v: values for v in VARIABLES}
    return {"id_corrida": run_id, "version": version, "concurrencia": concurrency,
            "payload": payload, "replica": "1", "valida": valid, **values, "r_media_ms": "NA"}


def scenario(texts, prefix="p", **kwargs):
    return [dataset_row(f"{prefix}{i}", t, **kwargs) for i, t in enumerate(texts, 1)]


def marks(results):
    return {(r[0]["id_corrida"], r[1]) for r in results if r[6]}


class StatisticsTest(unittest.TestCase):

    def test_median_odd(self):
        self.assertEqual(so.median([F(5), F(1), F(3)]), 3)
        self.assertEqual(so.median([F(7)]), 7)

    def test_median_even(self):
        self.assertEqual(so.median([F(4), F(1), F(3), F(2)]), F(5, 2))
        self.assertEqual(so.median([F("0.1"), F("0.2")]), F("0.15"))

    def test_median_empty(self):
        with self.assertRaises(ValueError):
            so.median([])

    def test_mad_odd(self):
        # Mediana 3; desviaciones 2, 1, 0, 1, 6: MAD 1.
        self.assertEqual(so.mad([F(1), F(2), F(3), F(4), F(9)]), 1)

    def test_mad_even(self):
        # Mediana 2,5; desviaciones 1,5, 0,5, 0,5, 7,5: MAD 1.
        self.assertEqual(so.mad([F(1), F(2), F(3), F(10)]), 1)

    def test_scale_factor(self):
        self.assertEqual(so.MAD_SCALE, F(14826, 10000))
        stats = so.scenario_statistics(so.valid_runs(scenario(BASE + ["2"])))
        center, scaled = stats[(("rest", "10", "pequeno"), VARIABLES[0])]
        self.assertEqual(center, 0)
        self.assertEqual(scaled, F("1.4826"))


class LimitTest(unittest.TestCase):
    """El intervalo es cerrado: a exactamente 3 MAD escaladas no se marca."""

    def test_exact_limit_does_not_mark(self):
        results = so.screen(scenario(BASE + [AT_LIMIT]))
        last = [r for r in results if r[0]["id_corrida"] == "p9"]
        self.assertEqual(len(last), len(VARIABLES))
        for _, _, _, _, _, distance, mark in last:
            self.assertEqual(distance, 3)
            self.assertFalse(mark)
        self.assertEqual(marks(results), set())

    def test_just_beyond_limit_marks(self):
        results = so.screen(scenario(BASE + ["4.4479"]))
        self.assertEqual(marks(results), {("p9", v) for v in VARIABLES})

    def test_just_inside_limit_does_not_mark(self):
        self.assertEqual(marks(so.screen(scenario(BASE + ["4.4477"]))), set())

    def test_below_side(self):
        # Simétrico: mediana 0, MAD 1, la novena por debajo.
        base = ["1", "1", "0", "0", "0", "-1", "-1", "-1"]
        self.assertEqual(marks(so.screen(scenario(base + ["-4.4478"]))), set())
        results = so.screen(scenario(base + ["-4.4479"]))
        self.assertEqual(marks(results), {("p9", v) for v in VARIABLES})
        self.assertEqual({so.side_of(r[5]) for r in results if r[6]}, {"debajo"})

    def test_flagged(self):
        self.assertFalse(so.flagged(F(3), F(0), F(1)))
        self.assertFalse(so.flagged(F(-3), F(0), F(1)))
        self.assertTrue(so.flagged(F(3) + F(1, 10**30), F(0), F(1)))
        self.assertTrue(so.flagged(F(-3) - F(1, 10**30), F(0), F(1)))

    def test_one_variable_marks_the_run(self):
        values = {v: "4.4478" for v in VARIABLES}
        values["r_p99_ms"] = "100"
        results = so.screen(scenario(BASE) + [dataset_row("p9", values)])
        self.assertEqual(marks(results), {("p9", "r_p99_ms")})


class ScenarioTest(unittest.TestCase):

    def test_scenarios_are_separate(self):
        # La misma lista en otro escenario, desplazada: cada uno con su mediana.
        rows = (scenario(BASE + ["10"], prefix="a")
                + scenario(["99", "99", "100", "100", "100", "101", "101", "101", "102"],
                           prefix="b", version="grpc"))
        self.assertEqual(marks(so.screen(rows)), {("a9", v) for v in VARIABLES})

    def test_invalid_runs_excluded(self):
        # Una no válida extrema: no entra en la mediana ni en la MAD ni tiene filas, aunque
        # tenga NA. Sin ella, las nueve válidas dan MAD 1 y la a 3 no se marca.
        rows = scenario(BASE + [AT_LIMIT])
        rows.insert(3, dataset_row("x1", "1000000", valid="no"))
        rows.insert(5, dataset_row("x2", "NA", valid="no"))
        results = so.screen(rows)
        self.assertEqual({r[0]["id_corrida"] for r in results}, {f"p{i}" for i in range(1, 10)})
        self.assertEqual(len(results), 9 * len(VARIABLES))
        self.assertEqual(marks(results), set())

    def test_valida_neither_si_nor_no(self):
        rows = scenario(BASE + ["2"])
        rows[0]["valida"] = "true"
        with self.assertRaisesRegex(so.ScreeningError, "p1: valida no es si ni no"):
            so.screen(rows)

    def test_na_in_valid_run(self):
        rows = scenario(BASE + ["2"])
        rows[2]["fanout_media_ms"] = "NA"
        with self.assertRaisesRegex(so.ScreeningError, "p3, fanout_media_ms"):
            so.screen(rows)

    def test_repeated_id(self):
        rows = scenario(BASE + ["2"])
        rows[1]["id_corrida"] = "p1"
        with self.assertRaisesRegex(so.ScreeningError, "p1: id_corrida repetido"):
            so.screen(rows)


class ZeroMadTest(unittest.TestCase):

    def test_zero_mad_lists_every_case(self):
        # Escenario a: MAD 0 en r_p99_ms (seis de nueve iguales). Escenario b: MAD 0 en todas.
        values = [{v: t for v in VARIABLES} for t in BASE + ["2"]]
        for i in range(6):
            values[i]["r_p99_ms"] = "5"
        rows = (scenario(values, prefix="a")
                + scenario(["7"] * 9, prefix="b", version="grpc", payload="grande"))
        with self.assertRaises(so.ScreeningError) as cm:
            so.screen(rows)
        message = str(cm.exception)
        self.assertIn("rest/10/pequeno, r_p99_ms (9 réplicas)", message)
        for v in VARIABLES:
            self.assertIn(f"grpc/10/grande, {v} (9 réplicas)", message)
        self.assertEqual(message.count("réplicas"), 1 + len(VARIABLES))


class FormatTest(unittest.TestCase):

    def test_exact_text(self):
        self.assertEqual(so.exact_text(F("0.0000001") * F("1.4826")), "0.00000014826")
        self.assertEqual(so.exact_text(F(5, 2)), "2.5")
        self.assertEqual(so.exact_text(F(1234567890123456789, 10**24)),
                         "0.000001234567890123456789")
        with self.assertRaises(ValueError):
            so.exact_text(F(1, 3))

    def test_float_text(self):
        self.assertEqual(so.float_text(F(1, 3)), "0.3333333333333333")
        self.assertEqual(so.float_text(F(1, 10**7)), "0.0000001")
        # Como full de analyze_series: los dígitos de repr, «3.0» incluido.
        self.assertEqual(so.float_text(F(-3)), "-3.0")


class MainTest(unittest.TestCase):

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.runs = Path(self.dir.name)
        self.analysis = self.runs / "t" / so.ANALYSIS_DIR
        self.analysis.mkdir(parents=True)

    def tearDown(self):
        self.dir.cleanup()

    def write_dataset(self, rows):
        with open(self.analysis / so.DATASET_NAME, "w", newline="") as f:
            writer = csv.DictWriter(f, HEADER, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)

    def run_main(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = so.main(["t", "--runs-dir", str(self.runs)])
        return code, out.getvalue(), err.getvalue()

    def test_writes_screening(self):
        # Escala 1e-7: mediana 0,0000001 y MAD 0,0000001.
        texts = ["0", "0", "0.0000001", "0.0000001", "0.0000001", "0.0000002", "0.0000002",
                 "0.0000002", "0.0000006"]
        self.write_dataset(scenario(texts) + [dataset_row("x", "NA", valid="no")])
        code, out, _ = self.run_main()
        self.assertEqual(code, 0)
        with open(self.analysis / so.OUTPUT_NAME, newline="") as f:
            rows = list(csv.reader(f))
        self.assertEqual(rows[0], so.OUTPUT_HEADER)
        self.assertEqual(len(rows), 1 + 9 * len(VARIABLES))
        self.assertEqual([r[4] for r in rows[1:7]], list(VARIABLES))
        self.assertEqual(rows[1], ["p1", "rest", "10", "pequeno", "x_200_por_s", "0",
                                   "0.0000001", "0.00000014826", "-0.6744907594765952",
                                   "debajo", "no"])
        last = rows[-1]
        self.assertEqual(last[:5], ["p9", "rest", "10", "pequeno", "fanout_media_ms"])
        self.assertEqual(last[5:], ["0.0000006", "0.0000001", "0.00000014826",
                                    "3.372453797382976", "encima", "si"])
        self.assertTrue(all("e" not in c.lower() for r in rows[1:] for c in r[5:9]))
        self.assertIn("Marcas: 6, en 1 corridas", out)
        self.assertIn("p9 (rest/10/pequeno): fanout_media_ms, encima, 3.37 MAD escaladas", out)
        # El resumen no da valores de las variables.
        self.assertNotIn("0.0000006", out)

    def test_zero_mad_writes_nothing(self):
        self.write_dataset(scenario(["7"] * 9))
        code, _, err = self.run_main()
        self.assertEqual(code, 2)
        self.assertIn("MAD = 0", err)
        self.assertFalse((self.analysis / so.OUTPUT_NAME).exists())

    def test_missing_column(self):
        with open(self.analysis / so.DATASET_NAME, "w") as f:
            f.write("id_corrida,version,concurrencia,payload,valida\n")
        code, _, err = self.run_main()
        self.assertEqual(code, 2)
        self.assertIn("faltan columnas", err)
        self.assertFalse((self.analysis / so.OUTPUT_NAME).exists())

    def test_missing_dataset(self):
        code, _, err = self.run_main()
        self.assertEqual(code, 2)
        self.assertIn(so.DATASET_NAME, err)

    def test_invalid_series(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(so.main(["../t", "--runs-dir", str(self.runs)]), 2)


if __name__ == "__main__":
    unittest.main()
