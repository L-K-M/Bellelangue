import subprocess
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(sys.platform == "linux", "uses a Linux parent death signal")
class ProcessTests(unittest.TestCase):
    def test_killing_the_worker_stops_its_child(self):
        child = "import os, time; print(os.getpid(), flush=True); time.sleep(20)"
        code = (
            f"import sys; sys.path.insert(0, {str(ROOT)!r}); from bellelangue import process; "
            f"process.run([sys.executable, '-c', {child!r}])"
        )
        with subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, text=True) as worker:
            state = Path("/proc", worker.stdout.readline().strip(), "stat")
            self.assertTrue(state.exists())
            worker.kill()
            for _ in range(100):
                # A container may have no init process that collects the dead child.
                if not state.exists() or state.read_text().rpartition(")")[2].split()[0] == "Z":
                    return
                time.sleep(0.02)
        self.fail("The child is still running")
