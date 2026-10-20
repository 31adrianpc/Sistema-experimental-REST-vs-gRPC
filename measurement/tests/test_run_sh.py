"""Pruebas de la retención de measurement/k6/run.sh, con /bin/sh y un k6 falso.

El contenedor de k6 usa el sh de BusyBox; aquí se usa el del equipo. La corrida de prueba con el
contenedor real lo comprueba con el suyo.
"""

import os
import signal
import subprocess
import tempfile
import time
import unittest

RUN_SH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                      "k6", "run.sh")
RUN_ID = "prueba-p0001-rest-c1-base-r1"

# k6 falso: escribe el archivo de --out y termina con FAKE_RC tras FAKE_SLEEP segundos. Ante
# SIGTERM anota la señal y termina con 0, como k6 cuando para de forma ordenada.
FAKE_K6 = """#!/bin/sh
for arg in "$@"; do
  case "$arg" in csv=fileName=*) out="${arg#csv=fileName=}"; out="${out%%,*}" ;; esac
done
trap 'echo TERM > "$out.signal"; exit 0' TERM
echo datos > "$out"
sleep "${FAKE_SLEEP:-0}" &
wait $!
exit "${FAKE_RC:-0}"
"""


def close(process):
    if process.poll() is None:
        process.kill()
    process.wait()
    for stream in (process.stdin, process.stdout, process.stderr):
        if stream is not None and not stream.closed:
            stream.close()


class RunShTest(unittest.TestCase):

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.runs = os.path.join(self.dir.name, "runs")
        os.makedirs(os.path.join(self.runs, RUN_ID))
        bin_dir = os.path.join(self.dir.name, "bin")
        os.makedirs(bin_dir)
        with open(os.path.join(bin_dir, "k6"), "w") as f:
            f.write(FAKE_K6)
        os.chmod(os.path.join(bin_dir, "k6"), 0o755)
        # La misma lógica, con el directorio de corridas del contenedor cambiado por el temporal.
        with open(RUN_SH) as f:
            script = f.read().replace('dir="/runs/', f'dir="{self.runs}/')
        self.script = os.path.join(self.dir.name, "run.sh")
        with open(self.script, "w") as f:
            f.write(script)
        self.env = dict(os.environ, PATH=bin_dir + os.pathsep + os.environ["PATH"],
                        RUN_ID=RUN_ID, VUS="2", DURATION_S="5")
        self.raw = os.path.join(self.runs, RUN_ID, f"k6_{RUN_ID}.csv.gz")

    def start(self, **env):
        process = subprocess.Popen(["/bin/sh", self.script], stdin=subprocess.PIPE,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                   env=dict(self.env, **env))
        self.addCleanup(close, process)
        return process

    def test_waits_for_the_order_and_for_eof(self):
        process = self.start(FAKE_RC="0")
        self.assertEqual(process.stdout.readline().strip(), "k6/run.sh: preparado")
        time.sleep(0.3)
        self.assertIsNone(process.poll())
        self.assertFalse(os.path.exists(self.raw), "k6 arrancó sin la orden")
        process.stdin.write("carga\n")
        process.stdin.flush()
        self.assertEqual(process.stdout.readline().strip(), "k6/run.sh: fin rc=0")
        time.sleep(0.3)
        self.assertIsNone(process.poll(), "terminó sin esperar el cierre de la entrada")
        self.assertTrue(os.path.exists(self.raw))
        process.stdin.close()
        self.assertEqual(process.wait(timeout=5), 0)

    def test_k6_exit_code_is_kept(self):
        process = self.start(FAKE_RC="5")
        process.stdout.readline()
        process.stdin.write("carga\n")
        process.stdin.close()
        self.assertEqual(process.stdout.readline().strip(), "k6/run.sh: fin rc=5")
        self.assertEqual(process.wait(timeout=5), 5)

    def test_eof_without_order_sends_nothing(self):
        process = self.start()
        process.stdout.readline()
        process.stdin.close()
        self.assertEqual(process.wait(timeout=5), 3)
        self.assertFalse(os.path.exists(self.raw))

    def test_other_text_is_not_the_order(self):
        process = self.start()
        process.stdout.readline()
        process.stdin.write("go\n")
        process.stdin.flush()
        self.assertEqual(process.wait(timeout=5), 3)
        self.assertFalse(os.path.exists(self.raw))

    def test_sigterm_during_load_is_forwarded(self):
        process = self.start(FAKE_SLEEP="30")
        process.stdout.readline()
        process.stdin.write("carga\n")
        process.stdin.flush()
        for _ in range(50):
            if os.path.exists(self.raw):
                break
            time.sleep(0.05)
        time.sleep(0.2)
        process.send_signal(signal.SIGTERM)
        self.assertEqual(process.stdout.readline().strip(), "k6/run.sh: fin rc=0")
        process.stdin.close()
        self.assertEqual(process.wait(timeout=5), 0)
        self.assertTrue(os.path.exists(self.raw + ".signal"))

    def test_sigterm_while_waiting_for_the_order(self):
        process = self.start()
        process.stdout.readline()
        process.send_signal(signal.SIGTERM)
        self.assertEqual(process.wait(timeout=5), 143)
        self.assertFalse(os.path.exists(self.raw))

    def test_refuses_existing_output(self):
        open(self.raw, "w").close()
        process = self.start()
        self.assertEqual(process.wait(timeout=5), 2)
        self.assertIn("ya existe", process.stderr.read())

    def test_refuses_missing_run_directory(self):
        process = self.start(RUN_ID="otra-p0001-rest-c1-base-r1")
        self.assertEqual(process.wait(timeout=5), 2)
        self.assertIn("no existe el directorio", process.stderr.read())


if __name__ == "__main__":
    unittest.main()
