#!/usr/bin/env bash
# Adventure workbench — Linux installer (the Linux counterpart of SETUP.cmd).
#
# Installs the two system dependencies the GUI needs (Tk 8.6 runtime + Pillow),
# then verifies them. Run once:
#     bash setup_linux.sh
set -euo pipefail
cd "$(dirname "$0")"

echo "== Adventure workbench: Linux setup =="

command -v python3 >/dev/null || { echo "ERROR: python3 not found."; exit 1; }

install_system_packages() {
    if command -v pacman >/dev/null; then
        echo "[pacman] installing tk + python-pillow (sudo)..."
        sudo pacman -S --needed --noconfirm tk python-pillow
    elif command -v apt-get >/dev/null; then
        echo "[apt] installing python3-tk + python3-pil (sudo)..."
        sudo apt-get update -qq
        sudo apt-get install -y python3-tk python3-pil
    elif command -v dnf >/dev/null; then
        echo "[dnf] installing python3-tkinter + python3-pillow (sudo)..."
        sudo dnf install -y python3-tkinter python3-pillow
    else
        echo "ERROR: no supported package manager found."
        echo "       Install Tk 8.6 and Pillow for your distribution, then rerun this script."
        return 1
    fi
}

install_system_packages

echo "[check] verifying Python..."
python3 - <<'PY'
import sys
print("  python:", sys.version.split()[0])
PY

echo "[check] verifying Tk window..."
python3 - <<'PY'
import sys
import tkinter
try:
    root = tkinter.Tk()
except Exception as exc:
    print("  Tk FAILED:", exc)
    sys.exit(1)
root.title("Adventure setup check")
root.geometry("420x120")
tkinter.Label(root, text="Adventure can open its workbench.", padx=20, pady=28).pack()
root.update()
root.after(350, root.destroy)
root.mainloop()
print("  Tk OK (window opened)")
PY

echo "[check] verifying Pillow..."
python3 - <<'PY'
import sys
from importlib import metadata
try:
    print("  Pillow", metadata.version("Pillow"))
except Exception:
    print("  Pillow MISSING")
    sys.exit(1)
PY

echo
echo "Setup complete."
echo "Launch the workbench with:  python3 main.py"
