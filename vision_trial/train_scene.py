"""Fit a five-class secondary check from the existing training split only."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from sklearn.linear_model import LogisticRegression

ROOT = Path(__file__).resolve().parent
CLASSES = ['pothole','garbage','open_manhole','infrastructure','background']


def embeddings(rows, folder):
    from vision import Vision
    from PIL import Image
    model = Vision('clip')
    for start in range(0, len(rows), 16):
        batch = []
        for row in rows[start:start+16]:
            path = folder / row['path']
            if hashlib.sha256(path.read_bytes()).hexdigest() != row['export_sha256']:
                raise ValueError('Training photo checksum mismatch')
            with Image.open(path) as im:
                batch.append(im.convert('RGB'))
        yield from model.encode(batch)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--cache', type=Path, help='Optional previously computed CLIP embeddings keyed by source SHA-256')
    parser.add_argument('--out', type=Path, default=ROOT.parent/'.local'/'scene-head.npz')
    args = parser.parse_args()
    folder = ROOT.parent/'.local'/'training'
    split = json.loads((ROOT/'mvp5/split.json').read_text())
    manifest = (folder/'dataset_manifest.jsonl').read_text(encoding='utf8').splitlines()
    rows = sorted((r for r in map(json.loads,manifest) if split[r['sha256']]=='train'), key=lambda r:r['sha256'])
    if {r['sha256'] for r in rows} != {k for k,v in split.items() if v=='train'}:
        raise ValueError('Incomplete training split')
    if args.cache:
        with np.load(args.cache,allow_pickle=False) as cache:
            by_hash = dict(zip(cache['keys'],cache['vec']))
        x = np.array([by_hash[r['sha256']] for r in rows])
    else:
        x = np.array(list(embeddings(rows,folder)))
    if x.shape != (len(rows),512) or not np.allclose(np.linalg.norm(x,axis=1),1,atol=.005):
        raise ValueError('Invalid CLIP features')
    y = [CLASSES.index(r['category']) for r in rows]
    model = LogisticRegression(C=10,class_weight='balanced',max_iter=500).fit(x.astype(float),y)
    print(dict(zip(CLASSES,np.bincount(y).tolist())))
    np.savez(args.out,weight=model.coef_.astype('f'),bias=model.intercept_.astype('f'),classes=CLASSES)


if __name__ == '__main__':
    main()
