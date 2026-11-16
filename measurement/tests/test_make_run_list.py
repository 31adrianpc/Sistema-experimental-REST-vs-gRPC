"""Pruebas del generador de listas de corridas (tareas 5.3.1 y 6.1.1)."""

import contextlib
import io
import random
import tempfile
import unittest
from collections import Counter
from pathlib import Path

import make_run_list as mk
import run_record

ARGS = dict(versions=["rest", "grpc"], concurrencies=[1, 50],
            payloads=["pequeno", "mediano", "grande"], replicas_per_block=3, blocks=1,
            first_replica=1, seed=20261110, first_position=1)


def cells(rows):
    return Counter((r["version"], r["concurrencia"], r["payload"]) for r in rows)


class BuildTest(unittest.TestCase):

    def test_one_block_of_the_verification_session(self):
        rows = mk.build_runs(**ARGS)
        self.assertEqual(len(rows), 36)
        self.assertEqual([r["posicion"] for r in rows], [str(p) for p in range(1, 37)])
        self.assertEqual(set(cells(rows).values()), {3})
        self.assertEqual(len(cells(rows)), 12)
        for row in rows:
            self.assertEqual((row["calentamiento_s"], row["medicion_s"], row["cierre_s"],
                              row["captura"]), ("140", "60", "10", "si"))
        self.assertEqual({r["replica"] for r in rows}, {"1", "2", "3"})

    def test_shuffle_of_the_ordered_list_with_the_seed(self):
        """El orden es exactamente random.Random(semilla).shuffle de la lista ordenada."""
        ordered = [(v, n, p, r) for v in ARGS["versions"] for n in ARGS["concurrencies"]
                   for p in ARGS["payloads"] for r in (1, 2, 3)]
        expected = list(ordered)
        random.Random(ARGS["seed"]).shuffle(expected)
        rows = mk.build_runs(**ARGS)
        self.assertEqual([(r["version"], int(r["concurrencia"]), r["payload"], int(r["replica"]))
                          for r in rows], expected)
        self.assertNotEqual(expected, ordered)

    def test_same_arguments_same_list_other_seed_other_order(self):
        self.assertEqual(mk.build_runs(**ARGS), mk.build_runs(**ARGS))
        other = mk.build_runs(**{**ARGS, "seed": 1})
        self.assertNotEqual(mk.build_runs(**ARGS), other)
        self.assertEqual(cells(other), cells(mk.build_runs(**ARGS)))

    def test_blocks(self):
        """k réplicas de todas las combinaciones por bloque, barajadas dentro del bloque, con las
        réplicas y las posiciones continuando entre bloques; un solo generador para todos."""
        args = {**ARGS, "replicas_per_block": 2, "blocks": 3, "first_replica": 5,
                "first_position": 101}
        rows = mk.build_runs(**args)
        self.assertEqual(len(rows), 72)
        self.assertEqual([int(r["posicion"]) for r in rows], list(range(101, 173)))
        rng = random.Random(args["seed"])
        for block in range(3):
            chunk = rows[block * 24:(block + 1) * 24]
            replicas = (5 + 2 * block, 6 + 2 * block)
            self.assertEqual({int(r["replica"]) for r in chunk}, set(replicas))
            self.assertEqual(set(cells(chunk).values()), {2})
            ordered = [(v, n, p, r) for v in args["versions"] for n in args["concurrencies"]
                       for p in args["payloads"] for r in replicas]
            rng.shuffle(ordered)
            self.assertEqual([(r["version"], int(r["concurrencia"]), r["payload"],
                               int(r["replica"])) for r in chunk], ordered)

    def test_a_later_block_in_its_own_list(self):
        """El segundo bloque de la campaña de R6 en una lista propia, con su semilla: las réplicas
        4 a 6 y las posiciones 55 a 108, barajadas con un generador nuevo con esa semilla."""
        args = {**ARGS, "concurrencies": [1, 10, 50], "first_replica": 4, "seed": 2026111602,
                "first_position": 55}
        rows = mk.build_runs(**args)
        self.assertEqual(len(rows), 54)
        self.assertEqual([int(r["posicion"]) for r in rows], list(range(55, 109)))
        self.assertEqual({int(r["replica"]) for r in rows}, {4, 5, 6})
        self.assertEqual(len(cells(rows)), 18)
        self.assertEqual(set(cells(rows).values()), {3})
        ordered = [(v, n, p, r) for v in args["versions"] for n in args["concurrencies"]
                   for p in args["payloads"] for r in (4, 5, 6)]
        random.Random(args["seed"]).shuffle(ordered)
        self.assertEqual([(r["version"], int(r["concurrencia"]), r["payload"],
                           int(r["replica"])) for r in rows], ordered)


class FileTest(unittest.TestCase):

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.out = Path(self.dir.name) / "v531.csv"

    def run_main(self, *extra):
        argv = ["--versions", "rest,grpc", "--concurrencies", "1,50",
                "--payloads", "pequeno,mediano,grande", "--replicas-per-block", "3",
                "--blocks", "1", "--first-replica", "1", "--seed", "20261110",
                "--first-position", "1", "--output", str(self.out), *extra]
        with contextlib.redirect_stderr(io.StringIO()):
            return mk.main(argv)

    def test_writes_a_list_the_session_accepts_with_the_seed(self):
        self.assertEqual(self.run_main(), 0)
        runs = run_record.parse_run_list(self.out, "v531")
        self.assertEqual(len(runs), 36)
        meta = run_record.list_metadata(self.out)
        self.assertEqual(meta["semilla"], "20261110")
        self.assertEqual(meta["generador"], "measurement/make_run_list.py")
        self.assertEqual((meta["versiones"], meta["concurrencias"], meta["payloads"],
                          meta["replicas_por_bloque"], meta["bloques"], meta["primera_replica"],
                          meta["primera_posicion"]),
                         ("rest,grpc", "1,50", "pequeno,mediano,grande", "3", "1", "1", "1"))
        first = mk.build_runs(**ARGS)[0]
        self.assertEqual(runs[0].run_id, f"v531-p0001-{first['version']}-c{first['concurrencia']}-"
                                         f"{first['payload']}-r{first['replica']}")

    def test_does_not_overwrite(self):
        self.out.write_text("no tocar\n")
        self.assertEqual(self.run_main(), 2)
        self.assertEqual(self.out.read_text(), "no tocar\n")

    def test_first_position_and_first_replica_are_required(self):
        common = ["--versions", "rest", "--concurrencies", "1", "--payloads", "pequeno",
                  "--replicas-per-block", "1", "--blocks", "1", "--seed", "1",
                  "--output", str(self.out)]
        for missing, present in (("--first-position", ["--first-replica", "1"]),
                                 ("--first-replica", ["--first-position", "1"])):
            with self.subTest(missing=missing):
                with contextlib.redirect_stderr(io.StringIO()) as err:
                    self.assertEqual(mk.main(common + present), 2)
                self.assertIn(missing, err.getvalue())
                self.assertFalse(self.out.exists())

    def test_invalid_arguments(self):
        for extra in (["--payloads", "base"], ["--versions", "rest,soap"],
                      ["--concurrencies", "0"], ["--concurrencies", "1,1"],
                      ["--seed", "-1"], ["--blocks", "0"], ["--first-position", "0"],
                      ["--first-replica", "0"]):
            with self.subTest(extra=extra):
                self.assertEqual(self.run_main(*extra), 2)
                self.assertFalse(self.out.exists())


class VerificationListTest(unittest.TestCase):
    """Las listas versionadas de las sesiones de verificación de R5, measurement/listas/v531.csv a
    v534.csv, las sigue aceptando la sesión. Este generador ya no reproduce v531 ni v532, que
    generó con 55 s de calentamiento y sin --first-replica: su reproducibilidad queda ligada a
    f51cabd (tarea 6.1.1). v533 y v534 se escribieron a mano, con 175 s."""

    DIR = Path(__file__).resolve().parent.parent / "listas"

    def test_the_session_still_accepts_them(self):
        for name, count in (("v531", 36), ("v532", 36), ("v533", 6), ("v534", 6)):
            with self.subTest(lista=name):
                runs = run_record.parse_run_list(self.DIR / f"{name}.csv", name)
                self.assertEqual(len(runs), count)
                self.assertEqual({r.warmup_s for r in runs} - {55, 175}, set())


if __name__ == "__main__":
    unittest.main()
