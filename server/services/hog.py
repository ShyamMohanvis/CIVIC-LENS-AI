from pathlib import Path
import sys, json, os
root = Path(__file__).resolve().parents[3]
sys.path.insert(0,str(root/'LeanKit913/03_MODEL_INTEGRATION'))
from vision_adapter import VisionAdapter, MODEL
raw = Path(sys.argv[1]).read_bytes()
print(json.dumps(VisionAdapter(os.getenv('CIVIC_MODEL',MODEL)).classify(raw)))
