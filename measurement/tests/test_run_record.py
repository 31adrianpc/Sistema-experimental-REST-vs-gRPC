"""Pruebas de run_record: parámetros, id, lista de la sesión, marcas y corridas.csv."""

import csv
import itertools
import os
import tempfile
import unittest
from pathlib import Path

import run_record
from run_record import CORRIDAS_HEADER, RunParams, measurement_marks

S = 1_000_000


def params(**overrides):
    values = dict(series="v4112", version="rest", concurrency=10, payload="pequeno", replica=1,
                  position=1, warmup_s=10, measurement_s=30, cooldown_s=5, capture="si")
    values.update(overrides)
    return RunParams(**values)


def row_values(**overrides):
    values = dict(t_start_us=1_000 * S, t_measure_start_us=1_011 * S,
                  t_measure_end_us=1_041 * S, t_end_us=1_050 * S, revision="a" * 40,
                  domain_sum="b" * 64, image="sha256:" + "c" * 64, kernel="7.0.0-38-generic",
                  cpu_limits="orchestrator-service=8-11;catalog-service=0-1;"
                             "inventory-service=2-3;pricing-service=4-5",
                  memory_limits="orchestrator-service=1073741824;catalog-service=1073741824;"
                                "inventory-service=1073741824;pricing-service=1073741824",
                  requests_sent=1234, valid=True, causes=[])
    values.update(overrides)
    return values


class RunParamsTest(unittest.TestCase):

    def test_id(self):
        self.assertEqual(params().run_id, "v4112-p0001-rest-c10-pequeno-r1")
        self.assertEqual(params(position=12345, version="grpc").run_id,
                         "v4112-p12345-grpc-c10-pequeno-r1")

    def test_duration(self):
        self.assertEqual(params().duration_s, 45)
        self.assertEqual(params(warmup_s=0, cooldown_s=0).duration_s, 30)

    def test_rejects_invalid(self):
        for bad in (dict(series="V4"), dict(series="v-4"), dict(version="http"),
                    dict(payload="Base"), dict(payload=""), dict(concurrency=0),
                    dict(replica=-1), dict(position=0), dict(measurement_s=0),
                    dict(warmup_s=-1), dict(cooldown_s=-1), dict(concurrency=True),
                    dict(concurrency="10"), dict(capture="sí"), dict(capture=""),
                    dict(capture=True)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                params(**bad)


class RunListTest(unittest.TestCase):

    def write(self, text):
        f = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False)
        f.write(text)
        f.close()
        self.addCleanup(os.unlink, f.name)
        return f.name

    OLD_HEADER = ("version,concurrencia,payload,replica,posicion,calentamiento_s,medicion_s,"
                  "cierre_s\n")
    HEADER = OLD_HEADER[:-1] + ",captura\n"

    def test_valid_list_keeps_order(self):
        path = self.write(self.HEADER + "grpc,10,pequeno,1,2,10,30,5,no\n"
                                        "rest,10,pequeno,1,1,10,30,5,si\n")
        runs = run_record.parse_run_list(path, "v4112")
        self.assertEqual([r.run_id for r in runs],
                         ["v4112-p0002-grpc-c10-pequeno-r1", "v4112-p0001-rest-c10-pequeno-r1"])
        self.assertEqual([r.capture for r in runs], ["no", "si"])
        self.assertEqual(runs[0].as_metadata()["captura"], "no")

    def test_old_header_rejected_whole(self):
        """Una lista sin la columna captura se rechaza entera, sin valor por defecto."""
        path = self.write(self.OLD_HEADER + "rest,10,pequeno,1,1,10,30,5\n")
        with self.assertRaisesRegex(ValueError, "le falta la columna captura"):
            run_record.parse_run_list(path, "v4112")
        path = self.write(self.OLD_HEADER + "rest,10,pequeno,1,1,10,30,5,si\n")
        with self.assertRaisesRegex(ValueError, "le falta la columna captura"):
            run_record.parse_run_list(path, "v4112")

    def test_capture_must_be_si_or_no(self):
        path = self.write(self.HEADER + "rest,10,pequeno,1,1,10,30,5,si\n"
                                        "rest,10,pequeno,1,2,10,30,5,sí\n"
                                        "rest,10,pequeno,1,3,10,30,5,SI\n"
                                        "rest,10,pequeno,1,4,10,30,5,\n"
                                        "rest,10,pequeno,1,5,10,30,5,true\n"
                                        "rest,10,pequeno,1,6,10,30,5\n")
        with self.assertRaises(ValueError) as caught:
            run_record.parse_run_list(path, "v4112")
        message = str(caught.exception)
        for line in (3, 4, 5, 6):
            self.assertIn(f"línea {line}: captura no válida (si o no)", message)
        self.assertIn("línea 7: 8 campos, se esperaban 9", message)
        self.assertNotIn("línea 2", message)

    def test_payload_must_be_a_level(self):
        path = self.write(self.HEADER + "rest,10,pequeno,1,1,10,30,5,si\n"
                                        "rest,10,mediano,1,2,10,30,5,si\n"
                                        "rest,10,grande,1,3,10,30,5,si\n"
                                        "rest,10,base,1,4,10,30,5,si\n"
                                        "rest,10,pequeño,1,5,10,30,5,si\n")
        with self.assertRaises(ValueError) as caught:
            run_record.parse_run_list(path, "v531")
        message = str(caught.exception)
        self.assertIn("línea 5: payload no válido", message)
        self.assertIn("línea 6: payload no válido", message)
        self.assertNotIn("línea 4", message)

    def test_metadata_lines_before_the_header(self):
        """Las líneas «# clave: valor» iniciales no son corridas, y los errores llevan la línea
        del archivo."""
        path = self.write("# semilla: 20261110\n# origen: runs/listas/a.csv\n" + self.HEADER
                          + "rest,10,pequeno,1,1,10,30,5,si\nrest,10,pequeno,1,2,10,30,5,quizá\n")
        with self.assertRaisesRegex(ValueError, "línea 5: captura no válida"):
            run_record.parse_run_list(path, "v531")
        path = self.write("# semilla: 20261110\n# origen: runs/listas/a.csv\n" + self.HEADER
                          + "rest,10,pequeno,1,1,10,30,5,si\n")
        self.assertEqual([r.run_id for r in run_record.parse_run_list(path, "v531")],
                         ["v531-p0001-rest-c10-pequeno-r1"])
        self.assertEqual(run_record.list_metadata(path),
                         {"semilla": "20261110", "origen": "runs/listas/a.csv"})

    def test_bad_metadata_lines(self):
        for text in ("#sin dos puntos\n", "# semilla: 1\n# semilla: 2\n"):
            path = self.write(text + self.HEADER + "rest,10,pequeno,1,1,10,30,5,si\n")
            with self.subTest(text=text), self.assertRaises(ValueError):
                run_record.parse_run_list(path, "v531")
        # Un «#» después de la cabecera no es un metadato: es una fila con un campo.
        path = self.write(self.HEADER + "# semilla: 1\n")
        with self.assertRaisesRegex(ValueError, "línea 2"):
            run_record.parse_run_list(path, "v531")

    def test_format_metadata_round_trip(self):
        meta = {"semilla": 7, "orden": "a > b: c"}
        text = run_record.format_list_metadata(meta)
        self.assertEqual(run_record.split_list_metadata(text + "x\n"),
                         ({"semilla": "7", "orden": "a > b: c"}, 2, "x\n"))
        with self.assertRaises(ValueError):
            run_record.format_list_metadata({"a:b": 1})

    def test_wrong_header(self):
        path = self.write("version,concurrencia\nrest,10\n")
        with self.assertRaisesRegex(ValueError, "cabecera"):
            run_record.parse_run_list(path, "v4112")

    def test_reports_every_error_with_its_line(self):
        path = self.write(self.HEADER + "rest,10,pequeno,1,1,10,30,5,si\n"
                                        "rest,diez,pequeno,1,2,10,30,5,si\n"
                                        "soap,10,pequeno,1,3,10,30,5,si\n"
                                        "rest,10,pequeno,1,1,10,30,5,no\n"
                                        "rest,10,pequeno,1\n")
        with self.assertRaises(ValueError) as caught:
            run_record.parse_run_list(path, "v4112")
        message = str(caught.exception)
        for expected in ("línea 3", "línea 4", "línea 5: posición 1 repetida", "línea 6"):
            self.assertIn(expected, message)

    def test_no_defaults(self):
        path = self.write(self.HEADER + "rest,10,pequeno,1,1,,30,5,si\n")
        with self.assertRaisesRegex(ValueError, "calentamiento_s"):
            run_record.parse_run_list(path, "v4112")

    def test_empty_list(self):
        path = self.write(self.HEADER)
        with self.assertRaisesRegex(ValueError, "ninguna corrida"):
            run_record.parse_run_list(path, "v4112")


class MeasurementMarksTest(unittest.TestCase):

    def test_completed_run(self):
        self.assertEqual(measurement_marks(100 * S, 200 * S, 110 * S, 10, 30),
                         (120 * S, 150 * S))

    def test_interrupted_during_warmup(self):
        self.assertEqual(measurement_marks(100 * S, 115 * S, 110 * S, 10, 30), (115 * S, 115 * S))

    def test_interrupted_during_measurement(self):
        self.assertEqual(measurement_marks(100 * S, 130 * S, 110 * S, 10, 30), (120 * S, 130 * S))

    def test_without_load_start(self):
        self.assertEqual(measurement_marks(100 * S, 130 * S, None, 10, 30), (130 * S, 130 * S))

    def test_invariant_holds_in_every_case(self):
        """t_inicio ≤ inicio de la medición ≤ fin de la medición ≤ t_fin, en todas las filas."""
        starts = (0, 7 * S, 100 * S)
        lengths = (0, 1, S // 2, 5 * S, 60 * S)
        load_offsets = (None, -3 * S, 0, 1, S, 9 * S, 70 * S)
        durations = ((0, 1), (10, 30), (60, 300), (0, 600))
        for start, length, offset, (warmup, measure) in itertools.product(
                starts, lengths, load_offsets, durations):
            end = start + length
            load = None if offset is None else start + offset
            m0, m1 = measurement_marks(start, end, load, warmup, measure)
            with self.subTest(start=start, end=end, load=load, warmup=warmup, measure=measure):
                self.assertLessEqual(start, m0)
                self.assertLessEqual(m0, m1)
                self.assertLessEqual(m1, end)


class RowTest(unittest.TestCase):

    def test_valid_row(self):
        row = run_record.make_row(params(), **row_values())
        self.assertEqual(tuple(row), CORRIDAS_HEADER)
        self.assertEqual(row["valida"], "true")
        self.assertEqual(row["causa_invalidez"], "")
        self.assertEqual(row["id_corrida"], "v4112-p0001-rest-c10-pequeno-r1")

    def test_invalid_row_joins_causes(self):
        row = run_record.make_row(params(), **row_values(
            valid=False, causes=["tasa_error: 2 %", "muerte_contenedor: inventory-service"]))
        self.assertEqual(row["valida"], "false")
        self.assertEqual(row["causa_invalidez"],
                         "tasa_error: 2 %; muerte_contenedor: inventory-service")

    def test_invalid_row_needs_a_cause(self):
        with self.assertRaisesRegex(ValueError, "causa"):
            run_record.make_row(params(), **row_values(valid=False, causes=[]))

    def test_no_empty_fields(self):
        with self.assertRaisesRegex(ValueError, "imagen vacío"):
            run_record.make_row(params(), **row_values(image=""))

    def test_marks_must_be_ordered(self):
        with self.assertRaisesRegex(ValueError, "marcas"):
            run_record.make_row(params(), **row_values(t_measure_end_us=1_060 * S))

    def test_negative_integer_rejected(self):
        with self.assertRaisesRegex(ValueError, "solicitudes_enviadas"):
            run_record.make_row(params(), **row_values(requests_sent=-1))


class RegistryTest(unittest.TestCase):

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.path = os.path.join(self.dir.name, "corridas.csv")

    def test_creates_with_header_and_appends(self):
        first = run_record.make_row(params(), **row_values())
        second = run_record.make_row(params(position=2), **row_values(
            valid=False, causes=["interrumpida: señal SIGINT en el paso 8 (carga)"]))
        run_record.append_row(self.path, first)
        run_record.append_row(self.path, second)
        with open(self.path, newline="") as f:
            rows = list(csv.reader(f))
        self.assertEqual(tuple(rows[0]), CORRIDAS_HEADER)
        self.assertEqual(len(rows), 3)
        self.assertEqual(run_record.recorded_ids(self.path),
                         {first["id_corrida"], second["id_corrida"]})

    def test_refuses_foreign_header(self):
        with open(self.path, "w") as f:
            f.write("id,otra\n")
        with self.assertRaisesRegex(ValueError, "cabecera"):
            run_record.append_row(self.path, run_record.make_row(params(), **row_values()))

    def test_no_registry_no_ids(self):
        self.assertEqual(run_record.recorded_ids(self.path), set())


class SeriesRegistryTest(unittest.TestCase):
    """Un registro por serie, runs/<serie>/corridas.csv (tarea 4.2.1)."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.runs = Path(self.dir.name) / "runs"
        self.runs.mkdir()

    def rows(self, path):
        with open(path, newline="") as f:
            return list(csv.reader(f))

    def test_path_of_the_series_and_nothing_created(self):
        path = run_record.series_registry(self.runs, "v421")
        self.assertEqual(path, self.runs / "v421" / "corridas.csv")
        self.assertEqual(os.listdir(self.runs), [])

    def test_two_runs_of_a_series_share_one_file_and_one_header(self):
        path = run_record.series_registry(self.runs, "v421")
        first = run_record.make_row(params(series="v421"), **row_values())
        run_record.append_row(path, first)
        path = run_record.series_registry(self.runs, "v421")
        second = run_record.make_row(params(series="v421", position=2, version="grpc"),
                                     **row_values())
        run_record.append_row(path, second)
        rows = self.rows(self.runs / "v421" / "corridas.csv")
        self.assertEqual([tuple(r) for r in rows].count(CORRIDAS_HEADER), 1)
        self.assertEqual(tuple(rows[0]), CORRIDAS_HEADER)
        self.assertEqual([r[0] for r in rows[1:]],
                         ["v421-p0001-rest-c10-pequeno-r1", "v421-p0002-grpc-c10-pequeno-r1"])
        self.assertFalse((self.runs / "corridas.csv").exists())

    def test_two_series_do_not_mix(self):
        for series in ("v421", "v422"):
            run_record.append_row(run_record.series_registry(self.runs, series),
                                  run_record.make_row(params(series=series), **row_values()))
        self.assertEqual(run_record.recorded_ids(self.runs / "v421" / "corridas.csv"),
                         {"v421-p0001-rest-c10-pequeno-r1"})
        self.assertEqual(run_record.recorded_ids(self.runs / "v422" / "corridas.csv"),
                         {"v422-p0001-rest-c10-pequeno-r1"})

    def test_refuses_with_the_old_registry(self):
        (self.runs / "corridas.csv").write_text(",".join(CORRIDAS_HEADER) + "\n")
        with self.assertRaisesRegex(ValueError, "registro antiguo.*migrarlo"):
            run_record.series_registry(self.runs, "v421")
        self.assertFalse((self.runs / "v421").exists())

    def test_refuses_a_directory_that_is_not_a_registry(self):
        (self.runs / "listas").mkdir()
        (self.runs / "listas" / "v421-humo.csv").write_text("")
        with self.assertRaisesRegex(ValueError,
                                    r"^runs/listas/ existe y no es el registro de una serie$"):
            run_record.series_registry(self.runs, "listas")
        (self.runs / "wp41").mkdir()
        with self.assertRaisesRegex(ValueError, "runs/wp41/ existe y no es el registro"):
            run_record.series_registry(self.runs, "wp41")

    def test_refuses_a_foreign_header(self):
        (self.runs / "v421").mkdir()
        (self.runs / "v421" / "corridas.csv").write_text("id,otra\n")
        with self.assertRaisesRegex(ValueError, "cabecera"):
            run_record.series_registry(self.runs, "v421")

    def test_invalid_series_rejected_before_any_path(self):
        for series in ("../x", "V421", "", "v4.2", "a/b", None):
            with self.assertRaisesRegex(ValueError, "serie no válida"):
                run_record.series_registry(Path("/no/existe"), series)


if __name__ == "__main__":
    unittest.main()
