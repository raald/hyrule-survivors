"""Run one generator with the bundled AINB and both project tool directories."""
import runpy
import sys

# Embeddable Python uses a ._pth file and ignores PYTHONPATH.
sys.path[:0] = sys.argv[1:4]
sys.argv = sys.argv[4:]
runpy.run_path(sys.argv[0], run_name='__main__')
