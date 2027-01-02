"""Child processes of the worker. Killing the worker must stop its work, too."""

import ctypes
import os
import signal
import subprocess
import sys

PR_SET_PDEATHSIG = 1


def run(args, **options):
    """subprocess.run for the single-threaded worker. Don't use it in the GTK process."""
    if sys.platform != "linux":
        return subprocess.run(args, **options)
    libc = ctypes.CDLL(None)
    worker = os.getpid()

    def stop_with_worker():
        libc.prctl(PR_SET_PDEATHSIG, signal.SIGKILL)
        if os.getppid() != worker:
            os._exit(1)

    return subprocess.run(args, preexec_fn=stop_with_worker, **options)
