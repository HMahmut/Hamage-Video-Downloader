"""Collect Tcl/Tk data, including Python's DLL-embedded zipfs libraries.

Build-time only. No interpreter/system installation is modified.
"""
from pathlib import Path
import sys
import tkinter
import shutil

def collect(destination):
    destination = Path(destination).resolve()
    destination.mkdir(parents=True, exist_ok=True)
    root = tkinter.Tk()
    root.withdraw()
    try:
        for variable, target in [('tcl_library', '_tcl_data'), ('tk_library', '_tk_data')]:
            folder = destination / target
            root.tk.call('file', 'copy', '-force', root.tk.getvar(variable), str(folder))
        # Tcl's test framework is a development package, unused by the helper GUI.
        tests = destination / '_tcl_data' / 'tcltest'
        if tests.is_dir():shutil.rmtree(tests)
    finally:
        root.destroy()

if __name__ == '__main__':
    collect(sys.argv[1])
