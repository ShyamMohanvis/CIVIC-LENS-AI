"""Train a separate local confirmation head. Never encode evaluation rows."""
import hashlib
import json
from pathlib import Path
import numpy as np
from sklearn.linear_model import LogisticRegression
from PIL import Image, ImageOps
from vision import Vision

ROOT = Path(__file__).resolve().parents[1]
LABELS = ['electricity', 'water', 'open_manhole', 'background']


def train():
    rows = [r for manifest in ('screen5.json', 'screen6.json')
            for r in json.loads((ROOT / 'tests' / manifest).read_text(encoding='utf8'))]
    if len({r['sha256'] for r in rows}) != len(rows):
        raise ValueError('Duplicate content across review manifest')
    model = Vision('clip')
    features, labels = [], []
    for row in rows:
        if row['split'] != 'train' or row['expected'] not in LABELS:
            continue
        path = ROOT / '.local/unseen' / row['file']
        if hashlib.sha256(path.read_bytes()).hexdigest() != row['sha256']:
            raise ValueError('Training image checksum mismatch')
        with Image.open(path) as photo:
            image = photo.convert('RGB')
        padded = ImageOps.pad(image, (336,336), color=image.resize((1,1)).getpixel((0,0)))
        features.extend(model.encode([image, padded, ImageOps.mirror(image), ImageOps.mirror(padded)]))
        labels.extend([LABELS.index(row['expected'])] * 4)
    print('Reviewed photos', dict(zip(LABELS, (np.bincount(labels)//4).tolist())))
    # Add publisher-labelled openings from the original training partition only.
    folder = ROOT / '.local/training'
    split = json.loads((ROOT / 'vision_trial/mvp5/split.json').read_text())
    manifest = (folder / 'dataset_manifest.jsonl').read_text(encoding='utf8')
    from train_scene import embeddings
    original = [r for r in map(json.loads, manifest.splitlines())
                if r['category'] == 'open_manhole' and split[r['sha256']] == 'train']
    if not original:
        raise ValueError('Missing original manhole training split')
    print('Original manholes', len(original))
    features.extend(embeddings(original, folder))
    labels.extend([LABELS.index('open_manhole')] * len(original))
    clf = LogisticRegression(C=10, class_weight='balanced', max_iter=500).fit(features, labels)
    np.savez(ROOT / '.local/incident.npz', weight=clf.coef_.astype('f'),
             bias=clf.intercept_.astype('f'), labels=LABELS)


if __name__ == '__main__':
    train()
