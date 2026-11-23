"""Run the xlsx skill's recalc.py (LibreOffice recalculation) on Python 3.9: TemporaryDirectory has no ignore_cleanup_errors before 3.10.
usage: python3 tools/recalc39.py <path to recalc.py> <file.xlsx> [timeout_s]"""
import runpy, sys, tempfile
_TD = tempfile.TemporaryDirectory
class TD(_TD):
    def __init__(self, *a, ignore_cleanup_errors=False, **k):
        super().__init__(*a, **k)
tempfile.TemporaryDirectory = TD
script = sys.argv[1]
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(script)))
sys.argv = sys.argv[1:]
runpy.run_path(script, run_name="__main__")
