"""Pruebas de la consolidación del dataset final (tarea 6.2.3), sobre datos sintéticos."""

import contextlib
import csv
import hashlib
import io
import tempfile
import unittest
from pathlib import Path

import analyze_series
import consolidate_dataset as cd
import screen_outliers

HEADER = analyze_series.dataset_header()
VARIABLES = screen_outliers.RESPONSE_VARIABLES
SCREEN_HEADER = screen_outliers.OUTPUT_HEADER


def dataset_row(run_id, version="rest", concurrency="10", payload="pequeno", valid="si"):
    """Fila del dataset. Cada columna no fijada lleva un texto distinto que una conversión a
    número cambiaría, para comprobar que se copia como texto."""
    fixed = {"id_corrida": run_id, "version": version, "concurrencia": concurrency,
             "payload": payload, "valida": valid}
    return [fixed.get(name, f"{i}.10") for i, name in enumerate(HEADER)]


def screening_rows(run_id, marked=(), version="rest", concurrency="10", payload="pequeno",
                   variables=VARIABLES):
    return [[run_id, version, concurrency, payload, v, "1", "1", "1", "0", "mediana",
             "si" if v in marked else "no"] for v in variables]


def to_bytes(header, rows):
    text = io.StringIO()
    csv.writer(text, lineterminator="\n").writerows([header] + rows)
    return text.getvalue().encode("utf-8")


def sha(data):
    return hashlib.sha256(data).hexdigest()


class ConsolidateTest(unittest.TestCase):

    def setUp(self):
        self.dataset = [dataset_row("p1"), dataset_row("p2", version="grpc"),
                        dataset_row("p3", valid="no")]
        self.screening = (screening_rows("p1", marked=("fanout_media_ms", "x_200_por_s"))
                          + screening_rows("p2", version="grpc"))

    def consolidate(self):
        return cd.consolidate(to_bytes(HEADER, self.dataset),
                              to_bytes(SCREEN_HEADER, self.screening))

    def assert_rejected(self, *fragments):
        with self.assertRaises(cd.ConsolidationError) as ctx:
            self.consolidate()
        for fragment in fragments:
            self.assertIn(fragment, str(ctx.exception))

    def test_union(self):
        output = self.consolidate()
        self.assertEqual(output[0], HEADER + ["cribado_marcada", "cribado_variables"])
        self.assertEqual(len(output), 4)
        for row, original in zip(output[1:], self.dataset):
            self.assertEqual(row[:len(HEADER)], original)
        self.assertEqual(output[1][-2:], ["si", "x_200_por_s;fanout_media_ms"])

    def test_variables_in_dataset_column_order(self):
        self.screening = screening_rows("p1", marked=VARIABLES[::-1]) + screening_rows(
            "p2", version="grpc")
        self.assertEqual(self.consolidate()[1][-1], ";".join(VARIABLES))

    def test_none_marked(self):
        self.assertEqual(self.consolidate()[2][-2:], ["no", "ninguna"])

    def test_invalid_run_gets_na(self):
        self.assertEqual(self.consolidate()[3][-2:], ["NA", "NA"])

    def test_screening_id_not_in_dataset(self):
        self.screening += screening_rows("p9")
        self.assert_rejected("p9: no está en el dataset")

    def test_screening_id_of_invalid_run(self):
        self.screening += screening_rows("p3")
        self.assert_rejected("p3: no es una corrida válida del dataset")

    def test_valid_run_missing_from_screening(self):
        self.screening = screening_rows("p1")
        self.assert_rejected("p2: faltan filas de " + ", ".join(VARIABLES))

    def test_run_with_five_rows(self):
        self.screening = screening_rows("p1", variables=VARIABLES[:-1]) + screening_rows(
            "p2", version="grpc")
        self.assert_rejected(f"p1: faltan filas de {VARIABLES[-1]}")

    def test_repeated_screening_row(self):
        self.screening += screening_rows("p2", version="grpc", variables=VARIABLES[:1])
        self.assert_rejected(f"p2, {VARIABLES[0]}: fila repetida")

    def test_unknown_variable(self):
        self.screening.append(screening_rows("p1", variables=("r_media_ms",))[0])
        self.assert_rejected("p1: variable desconocida: 'r_media_ms'")

    def test_repeated_dataset_id(self):
        self.dataset.append(dataset_row("p1"))
        self.assert_rejected("p1: id_corrida repetido")

    def test_valid_not_si_or_no(self):
        self.dataset[2] = dataset_row("p3", valid="NA")
        self.assert_rejected("p3: valida no es si ni no")

    def test_scenario_mismatch(self):
        self.screening = screening_rows("p1") + screening_rows("p2")
        self.assert_rejected("p2, x_200_por_s: version 'rest' distinto del dataset 'grpc'")

    def test_mark_not_si_or_no(self):
        self.screening[0][-1] = "NA"
        self.assert_rejected("marcada no es si ni no")

    def test_wrong_headers(self):
        with self.assertRaises(cd.ConsolidationError) as ctx:
            cd.consolidate(to_bytes(HEADER[:-1], []), to_bytes(SCREEN_HEADER[1:], []))
        self.assertIn("dataset_corridas.csv: la cabecera no es la esperada", str(ctx.exception))
        self.assertIn("cribado.csv: la cabecera no es la esperada", str(ctx.exception))

    def test_wrong_field_count(self):
        self.dataset[0] = self.dataset[0] + ["extra"]
        self.assert_rejected("dataset_corridas.csv, línea 2: 58 campos en lugar de 57")

    def test_all_problems_listed(self):
        self.dataset.append(dataset_row("p1"))
        self.screening += screening_rows("p9")
        self.assert_rejected("p1: id_corrida repetido", "p9: no está en el dataset")


class MainTest(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        analysis = self.root / "runs" / "s1" / "analisis"
        analysis.mkdir(parents=True)
        self.dataset = to_bytes(HEADER, [dataset_row("p1"), dataset_row("p2")])
        self.screening = to_bytes(SCREEN_HEADER, screening_rows("p1", marked=("r_p99_ms",))
                                  + screening_rows("p2"))
        (analysis / "dataset_corridas.csv").write_bytes(self.dataset)
        (analysis / "cribado.csv").write_bytes(self.screening)
        self.out = self.root / "final.csv"

    def tearDown(self):
        self.tmp.cleanup()

    def run_main(self, dataset_sha=None, screening_sha=None):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = cd.main(["s1", "--sha256-dataset", dataset_sha or sha(self.dataset),
                            "--sha256-cribado", screening_sha or sha(self.screening),
                            "--salida", str(self.out),
                            "--runs-dir", str(self.root / "runs")])
        return code, stdout.getvalue(), stderr.getvalue()

    def test_writes_final_dataset(self):
        code, stdout, _ = self.run_main()
        self.assertEqual(code, 0)
        lines = self.out.read_text(encoding="utf-8").split("\n")
        source = self.dataset.decode("utf-8").split("\n")
        self.assertEqual(len(lines), len(source))
        self.assertEqual(lines[1], source[1] + ",si,r_p99_ms")
        self.assertEqual(lines[2], source[2] + ",no,ninguna")
        self.assertEqual(lines[-1], "")
        self.assertIn("2 corridas; 1 marcadas, 1 sin marcas y 0 no válidas (NA)", stdout)
        self.assertIn(sha(self.out.read_bytes()), stdout)

    def test_dataset_sha_mismatch(self):
        code, _, stderr = self.run_main(dataset_sha="0" * 64)
        self.assertEqual(code, 2)
        self.assertIn("dataset_corridas.csv: SHA-256", stderr)
        self.assertFalse(self.out.exists())

    def test_screening_sha_mismatch(self):
        code, _, stderr = self.run_main(screening_sha="0" * 64)
        self.assertEqual(code, 2)
        self.assertIn("cribado.csv: SHA-256", stderr)
        self.assertFalse(self.out.exists())

    def test_sha_upper_case_accepted(self):
        self.assertEqual(self.run_main(dataset_sha=sha(self.dataset).upper())[0], 0)

    def test_inconsistent_inputs_write_nothing(self):
        self.screening = to_bytes(SCREEN_HEADER, screening_rows("p1"))
        (self.root / "runs" / "s1" / "analisis" / "cribado.csv").write_bytes(self.screening)
        code, _, stderr = self.run_main()
        self.assertEqual(code, 2)
        self.assertIn("p2: faltan filas", stderr)
        self.assertFalse(self.out.exists())

    def test_does_not_overwrite(self):
        self.out.write_text("previo")
        code, _, stderr = self.run_main()
        self.assertEqual(code, 2)
        self.assertIn("ya existe", stderr)
        self.assertEqual(self.out.read_text(), "previo")

    def test_missing_input(self):
        (self.root / "runs" / "s1" / "analisis" / "cribado.csv").unlink()
        self.assertEqual(self.run_main()[0], 2)
        self.assertFalse(self.out.exists())

    def test_invalid_series(self):
        with contextlib.redirect_stderr(io.StringIO()):
            code = cd.main(["S-1", "--sha256-dataset", "0", "--sha256-cribado", "0",
                            "--salida", str(self.out)])
        self.assertEqual(code, 2)

    def test_sha256_and_output_required(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            cd.main(["s1", "--salida", str(self.out)])
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            cd.main(["s1", "--sha256-dataset", "0", "--sha256-cribado", "0"])


if __name__ == "__main__":
    unittest.main()
