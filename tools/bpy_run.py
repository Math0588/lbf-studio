"""Lance blender/engine.py avec Blender en module Python (pip install bpy==5.3.0), sans exécutable Blender :
python tools/bpy_run.py <job.json>. Sert aux aperçus locaux (mêmes résultats que `blender -b -P engine.py`)."""
import runpy

import bpy  # noqa: F401  (charge Blender : bmesh, mathutils deviennent importables)
import sys
from pathlib import Path

job = sys.argv[1]
sys.argv = [sys.argv[0], "--", job]
runpy.run_path(str(Path(__file__).resolve().parents[1] / "blender" / "engine.py"), run_name="__main__")
