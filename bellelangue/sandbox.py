"""Create the offline interpreter in the sandbox without system ensurepip."""

import shutil
import sys
from pathlib import Path


def prepare_python(python):
    # GNOME Platform supplies Python but may omit venv and ensurepip. Use
    # the standard pyvenv.cfg layout and the pinned pip bundled by the SDK.
    base = python.parents[1]
    executable = Path(sys.executable).resolve()
    python.parent.mkdir(parents=True, exist_ok=True)
    (base / "pyvenv.cfg").write_text(
        f"home = {executable.parent}\ninclude-system-site-packages = false\n",
        encoding="utf-8",
    )
    if not python.is_symlink() or python.resolve() != executable:
        if python.is_symlink():
            python.unlink()
        python.symlink_to(executable)
    site = base / "lib" / f"python{sys.version_info.major}.{sys.version_info.minor}" / "site-packages"
    shutil.copytree(Path(__file__).resolve().parents[1] / "pip", site / "pip", dirs_exist_ok=True)
