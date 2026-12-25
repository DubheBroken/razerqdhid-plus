"""Run with Python 3.12 from a venv with desktop/requirements.txt."""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
target = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else root / "dist-ssr"
if (target / "RazerQDHID").exists():
    raise SystemExit("Choose an empty output directory")
if not (root / "public/pyodide/pyodide.asm.wasm").exists():
    raise SystemExit("Prepare public/pyodide as in .github/workflows/build.yml")
with tempfile.TemporaryDirectory() as tmp:
    ui = Path(tmp) / "ui"
    subprocess.run([shutil.which("npm.cmd"), "run", "build", "--", "--mode", "desktop",
                    "--outDir", str(ui/"razerqdhid")], cwd=root, check=True)
    subprocess.run([sys.executable, "-m", "PyInstaller", "--windowed", "--onedir",
                    "--name", "RazerQDHID", "--distpath", str(target),
                    "--add-data", f"{ui}:ui", "--log-level", "WARN",
                    str(root/"desktop/app.py")], cwd=tmp, check=True)
    for name in ["LICENSE", "desktop/README.md"]:
        shutil.copy(root/name, target/"RazerQDHID")
