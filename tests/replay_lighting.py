"""Replay the offline lighting candidate against the existing photo manifest."""
import argparse
import csv
import hashlib
import json
import os
import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--screen11', action='store_true')
    args = parser.parse_args()
    version = 11 if args.screen11 else 10
    os.chdir(ROOT / 'vision_trial')
    sys.path.insert(0, str(Path.cwd()))
    import local_advisor
    from worker import load, predict

    cfg, models = load(local=True)
    with np.load(ROOT / f'.local/street{version}.npz', allow_pickle=False) as data:
        if list(data['labels']) != ['electricity', 'water', 'pothole', 'background']:
            raise ValueError('Unexpected label order')
        params = data['weight'], data['bias']
    original = local_advisor.verification_head

    def head(name):
        return params if name == 'street9' else original(name)

    correct = 0
    with (ROOT / 'tests/screen9-results.csv').open() as stream:
        cases = list(csv.DictReader(stream))
    manifests = {}
    if args.screen11:
        batch = json.loads((ROOT / 'tests/screen11.json').read_text(encoding='utf8'))
        cases = [dict(r, manifest='screen11') for r in batch if r['split'] == 'test']
    with patch.object(local_advisor, 'verification_head', head), (
        ROOT / ('.local/lighting-eval11.csv' if args.screen11 else '.local/run10.csv')
    ).open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['file', 'expected', 'previous', 'candidate'])
        for case in cases:
            name = case['manifest']
            if name not in manifests:
                rows = json.loads((ROOT / 'tests' / (name + '.json')).read_text(encoding='utf8'))
                manifests[name] = {r['file']: r for r in rows if r['split'] != 'train'}
            row = manifests[name][case['file']]
            raw = (ROOT / '.local/unseen' / case['file']).read_bytes()
            if hashlib.sha256(raw).hexdigest() != row['sha256'] or case['expected'] != row['expected']:
                raise ValueError(case['file'])
            if args.screen11:
                with patch.object(local_advisor, 'verification_head', original):
                    baseline = predict(raw, cfg, models)
                if baseline['status'] != 'ok':
                    raise RuntimeError(baseline)
                case['updated'] = baseline['suggested_category'] or 'background'
            result = predict(raw, cfg, models)
            if result['status'] != 'ok':
                raise RuntimeError(result)
            suggestion = result['suggested_category'] or 'background'
            writer.writerow([case['file'], case['expected'], case['updated'], suggestion])
            correct += suggestion == case['expected']
    print(correct, 'correct out of', len(cases))


if __name__ == '__main__':
    main()
