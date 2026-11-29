#!/usr/bin/env python3
"""Minimal Linux launcher for the Adventure workbench (no Windows setup needed).

Usage:
    python3 linux_run.py              -> open the graphical workbench (needs Tk + Pillow)
    python3 linux_run.py check        -> any CLI command, e.g. check / generate / solve / diagnose / ...
"""
import importlib.util
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)


def _missing_deps():
    missing = []
    try:
        import tkinter  # noqa: F401
        tkinter.Tk().destroy()
    except Exception:
        missing.append("tkinter (Tk 8.6)")
    if importlib.util.find_spec("PIL") is None:
        missing.append("Pillow")
    return missing


def _gui_usable():
    try:
        import tkinter
        root = tkinter.Tk()
        root.destroy()
        import PIL  # noqa: F401
        return True
    except Exception:
        return False


def _run_cli(argv):
    from src.workbench.__main__ import main as cli
    return cli(argv)


def main():
    if sys.argv[1:]:  # explicit CLI command
        return _run_cli(sys.argv[1:])

    if _gui_usable():
        from src.workbench.gui import main as gui
        return gui(ROOT)

    print("Adventure workbench (GUI) cannot open yet.")
    print("Missing: " + ", ".join(_missing_deps()))
    print()
    print("Run the Linux installer once (it installs Tk + Pillow and verifies them):")
    print("    bash setup_linux.sh")
    print("Then reopen:  python3 linux_run.py   (or: python3 main.py)")
    print()
    print("Meanwhile the headless CLI works right now, e.g.:")
    print("    python3 linux_run.py doctor")
    print("    python3 linux_run.py check")
    print("    python3 linux_run.py generate --challenge ADV-037-PATH-ARTIFACT-DEV --seed 11 --output practice/test.json")
    print("    python3 linux_run.py solve --level practice/test.json --output practice/run")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
