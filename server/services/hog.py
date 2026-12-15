from pathlib import Path
import sys, json, os
root = Path(__file__).resolve().parents[3]
sys.path.insert(0,str(root/'LeanKit913/03_MODEL_INTEGRATION'))
from vision_adapter import VisionAdapter, MODEL
adapter = VisionAdapter(os.getenv('CIVIC_MODEL', MODEL))

def predict(path):
    return adapter.classify(Path(path).read_bytes())

if sys.argv[1] == '--worker':
    for line in sys.stdin:
        try:
            print(json.dumps(predict(json.loads(line)), allow_nan=False), flush=True)
        except Exception:
            print(json.dumps(dict(status='unavailable', raw_score=None,
                                  suggested_category=None, review_required=True)), flush=True)
else:
    print(json.dumps(predict(sys.argv[1])))
