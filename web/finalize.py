"""Command-line entry for the postprocessor tracked by the production contract."""
import runpy
import sys
from pathlib import Path

tools = Path(__file__).resolve().parents[1] / "garden" / "tools"
sys.path.insert(0, str(tools))
runpy.run_path(str(tools / "finalize_web.py"), run_name="__main__")
