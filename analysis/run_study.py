"""Start the analysis with the selected Python in a private local environment."""

import hashlib
import os
from pathlib import Path
import platform
import subprocess
import sys
import venv

ROOT = Path(__file__).resolve().parent
REQUIREMENTS = ROOT / "requirements.txt"


def interpreter_path():
    """Reuse the local environment for this interpreter and dependency file."""
    identity = (sys.executable, sys.version, platform.machine(), str(ROOT))
    digest = hashlib.sha256(repr(identity).encode() + REQUIREMENTS.read_bytes())
    folder = ROOT / ".venv" / (platform.python_version() + "-" + digest.hexdigest()[:10])
    interpreter = folder / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not interpreter.exists():
        print("Creating the project environment...", flush=True)
        venv.EnvBuilder(with_pip=True).create(str(folder))
    ready = folder / ".ready"
    if not ready.exists():
        print("Installing compatible packages for this interpreter...", flush=True)
        subprocess.run(
            [str(interpreter), "-m", "pip", "install", "--disable-pip-version-check",
             "--only-binary=:all:", "-r", str(REQUIREMENTS)], check=True
        )
        subprocess.run([str(interpreter), "-m", "pip", "check"], check=True)
        ready.touch()
    return interpreter


def main():
    args = sys.argv[1:]
    print("Selected", platform.python_implementation(), platform.python_version(),
          "at", sys.executable, flush=True)
    if not any(arg in ("--input", "--help", "-h") or arg.startswith("--input=")
                               for arg in args) and not (ROOT / "data" / "paired.csv").is_file():
        print("Missing data/paired.csv. Use the bundled data or supply --input PATH.")
        return 2
    try:
        python = str(interpreter_path())
    except (OSError, subprocess.CalledProcessError) as error:
        print("Setup failed:", error, file=sys.stderr)
        print("Check write access, venv, package availability and network access. "
              "See README.md for manual setup.", file=sys.stderr)
        return 1
    return subprocess.call([python, str(ROOT / "run_analysis.py"), *args])


if __name__ == "__main__":
    sys.exit(main())
