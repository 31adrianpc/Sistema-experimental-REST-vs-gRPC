"""Pruebas de host_config sobre un sysfs falso y un systemctl falso, sin privilegios."""

import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest

import host_config

PROGRAM = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "host_config.py")
CPUS = 20


class FakeHost(unittest.TestCase):
    """Un árbol con los archivos que lee y escribe host_config, en su estado inicial del equipo:
    powersave, turbo activo, user.slice sin confinar y writeback en todas las CPU."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = self.dir.name
        for cpu in range(CPUS):
            self.put(f"{host_config.CPU_DIR}/cpu{cpu}/{host_config.GOVERNOR_FILE}", "powersave")
            self.put(f"{host_config.CPU_DIR}/cpu{cpu}/{host_config.EPP_FILE}",
                     "balance_performance")
        self.put(f"{host_config.CPU_DIR}/cpufreq/policy0/x", "")
        self.put(host_config.PSTATE_STATUS, "active")
        self.put(host_config.NO_TURBO, "0")
        self.put(f"{host_config.USER_SLICE}/cpuset.cpus", "")
        self.put(f"{host_config.USER_SLICE}/cpuset.cpus.effective", "0-19")
        self.put(host_config.WRITEBACK_CPUMASK, "fffff")
        self.put("allowed", "")
        # systemctl falso: show devuelve AllowedCPUs; set-property lo guarda y actualiza el
        # cgroup de user.slice como lo haría systemd.
        self.systemctl = os.path.join(self.root, "systemctl")
        cg = os.path.join(self.root, host_config.USER_SLICE)
        with open(self.systemctl, "w") as f:
            f.write(f"""#!/bin/sh
case "$1" in
  show) cat "{self.root}/allowed" ;;
  set-property)
    value="${{4#AllowedCPUs=}}"
    printf '%s' "$value" > "{self.root}/allowed"
    printf '%s' "$value" > "{cg}/cpuset.cpus"
    [ -n "$value" ] || value=0-19
    printf '%s' "$value" > "{cg}/cpuset.cpus.effective" ;;
  *) exit 1 ;;
esac
""")
        os.chmod(self.systemctl, 0o755)

    def put(self, rel, value):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(value + "\n" if value else "")

    def get(self, rel):
        with open(os.path.join(self.root, rel)) as f:
            return f.read().strip()

    def state(self):
        return host_config.read_state(self.root, self.systemctl)


class CpuListTest(unittest.TestCase):

    def test_lists_and_masks(self):
        self.assertEqual(host_config.parse_cpu_list("16-19"), {16, 17, 18, 19})
        self.assertEqual(host_config.parse_cpu_list("0-1,4"), {0, 1, 4})
        self.assertEqual(host_config.parse_cpu_list(""), set())
        self.assertEqual(host_config.cpus_to_mask({16, 17, 18, 19}), "f0000")
        self.assertEqual(host_config.mask_to_cpus("fffff"), set(range(20)))
        self.assertEqual(host_config.mask_to_cpus("00000000,000f0000"), {16, 17, 18, 19})
        with self.assertRaises(ValueError):
            host_config.parse_cpu_list("16-")


class StateTest(FakeHost):

    def test_read(self):
        state = self.state()
        self.assertEqual(len(state["governors"]), CPUS)
        self.assertEqual(list(state["governors"])[:3], ["cpu0", "cpu1", "cpu2"])
        self.assertEqual(state["no_turbo"], "0")
        self.assertEqual(state["user_slice_allowed_cpus"], "")
        self.assertEqual(state["user_slice_cpuset_cpus_effective"], "0-19")
        self.assertEqual(state["writeback_cpumask"], "fffff")

    def test_mismatches(self):
        requested = host_config.requested_state()
        found = host_config.mismatches(self.state(), requested)
        self.assertEqual(len(found), 4)
        host_config.apply(requested, self.root, self.systemctl)
        self.assertEqual(host_config.mismatches(self.state(), requested), [])
        self.put(f"{host_config.CPU_DIR}/cpu8/{host_config.GOVERNOR_FILE}", "powersave")
        self.assertEqual(host_config.mismatches(self.state(), requested),
                         ["regulador distinto de performance: cpu8=powersave"])

    def test_writeback_always_requested(self):
        requested = host_config.requested_state()
        self.assertEqual(requested["writeback_cpus"], "16-19")
        host_config.apply(requested, self.root, self.systemctl)
        self.assertEqual(self.get(host_config.WRITEBACK_CPUMASK), "f0000")
        self.assertEqual(host_config.mismatches(self.state(), requested), [])
        self.put(host_config.WRITEBACK_CPUMASK, "fffff")
        self.assertEqual(host_config.mismatches(self.state(), requested),
                         ["writeback en la máscara 'fffff', no en las CPU '16-19'"])
        os.remove(os.path.join(self.root, host_config.WRITEBACK_CPUMASK))
        self.assertEqual(host_config.mismatches(self.state(), requested),
                         ["writeback en la máscara None, no en las CPU '16-19'"])

    def test_apply_and_revert(self):
        original = self.state()
        host_config.apply(host_config.requested_state(), self.root, self.systemctl)
        self.assertEqual(self.get(host_config.NO_TURBO), "1")
        self.assertEqual(self.get(f"{host_config.USER_SLICE}/cpuset.cpus.effective"), "16-19")
        self.assertEqual(self.get(host_config.WRITEBACK_CPUMASK), "f0000")
        self.assertNotEqual(host_config.differences(self.state(), original), [])
        errors = host_config.revert(original, self.root, self.systemctl)
        self.assertEqual(errors, [])
        self.assertEqual(host_config.differences(self.state(), original), [])
        self.assertEqual(self.get(host_config.WRITEBACK_CPUMASK), "fffff")


class HoldTest(FakeHost):
    """El programa entero, como lo lanza la sesión, pero sin sudo y sobre el árbol falso."""

    def hold(self, session_pid, *extra):
        process = subprocess.Popen(
            [sys.executable, PROGRAM, "--root", self.root, "--systemctl", self.systemctl,
             "hold", "--session-pid", str(session_pid), *extra],
            stderr=subprocess.PIPE, text=True)
        self.addCleanup(self.close, process)
        return process

    @staticmethod
    def close(process):
        if process.poll() is None:
            process.kill()
        process.wait()
        process.stderr.close()

    def wait_applied(self, process):
        requested = host_config.requested_state()
        for _ in range(100):
            if not host_config.mismatches(self.state(), requested):
                return
            self.assertIsNone(process.poll(), process.stderr.read() if process.poll() else "")
            time.sleep(0.05)
        self.fail("no se aplicó la configuración")

    def assert_reverted(self, process, original):
        self.assertEqual(process.wait(timeout=10), 0, process.stderr.read())
        self.assertEqual(host_config.differences(self.state(), original), [])
        self.assertEqual(self.get(host_config.WRITEBACK_CPUMASK), "fffff")

    def test_reverts_on_sigterm(self):
        original = self.state()
        process = self.hold(os.getpid())
        self.wait_applied(process)
        self.assertEqual(self.get(host_config.WRITEBACK_CPUMASK), "f0000")
        process.send_signal(signal.SIGTERM)
        self.assert_reverted(process, original)

    def test_reverts_on_sigint(self):
        original = self.state()
        process = self.hold(os.getpid())
        self.wait_applied(process)
        self.assertEqual(self.get(host_config.WRITEBACK_CPUMASK), "f0000")
        process.send_signal(signal.SIGINT)
        self.assert_reverted(process, original)

    def test_reverts_when_the_session_dies(self):
        original = self.state()
        session = subprocess.Popen(["sleep", "60"])
        process = self.hold(session.pid)
        self.wait_applied(process)
        self.assertEqual(self.get(host_config.WRITEBACK_CPUMASK), "f0000")
        session.kill()
        session.wait()
        self.assert_reverted(process, original)

    def test_nothing_applied_without_writeback_mask(self):
        os.remove(os.path.join(self.root, host_config.WRITEBACK_CPUMASK))
        before = self.state()
        process = self.hold(os.getpid())
        self.assertEqual(process.wait(timeout=10), 2)
        self.assertIn("writeback", process.stderr.read())
        self.assertEqual(self.state(), before)
        self.assertFalse(os.path.exists(os.path.join(self.root, host_config.WRITEBACK_CPUMASK)))

    def test_hold_has_no_writeback_option(self):
        process = self.hold(os.getpid(), "--writeback-cpus", "16-19")
        self.assertEqual(process.wait(timeout=10), 2)
        self.assertIn("unrecognized arguments", process.stderr.read())
        self.assertEqual(self.get(host_config.NO_TURBO), "0")

    def test_nothing_applied_without_session(self):
        session = subprocess.Popen(["true"])
        session.wait()
        process = self.hold(session.pid)
        self.assertEqual(process.wait(timeout=10), 2)
        self.assertEqual(self.get(host_config.NO_TURBO), "0")

    def test_restore(self):
        original = self.state()
        host_config.apply(host_config.requested_state(), self.root, self.systemctl)
        saved = json.dumps(host_config.restore_state(original))
        result = subprocess.run(
            [sys.executable, PROGRAM, "--root", self.root, "--systemctl", self.systemctl,
             "restore", "--state", saved], capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(host_config.differences(self.state(), original), [])

    def test_root_required_on_the_real_system(self):
        if os.geteuid() == 0:
            self.skipTest("se ejecuta como root")
        result = subprocess.run([sys.executable, PROGRAM, "hold", "--session-pid",
                                 str(os.getpid())], capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 2)
        self.assertIn("root", result.stderr)


if __name__ == "__main__":
    unittest.main()
