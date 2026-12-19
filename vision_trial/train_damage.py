"""Train a separate local confirmation head. Never encode evaluation rows."""
import hashlib
import json
from pathlib import Path
import numpy as np
from sklearn.linear_model import LogisticRegression
from PIL import Image, ImageOps
from vision import Vision

ROOT = Path(__file__).resolve().parents[1]
LABELS = ['electricity', 'water', 'infrastructure', 'background']


def fit(manifests, labels_order, output):
    rows = [row for name in manifests
            for row in json.loads((ROOT / 'tests' / name).read_text(encoding='utf8'))]
    if len({r['sha256'] for r in rows}) != len(rows):
        raise ValueError('Duplicate content across review manifest')
    model = Vision('clip')
    features, labels = [], []
    for row in rows:
        if row['split'] != 'train' or row['expected'] not in labels_order:
            continue
        path = ROOT / '.local/unseen' / row['file']
        if hashlib.sha256(path.read_bytes()).hexdigest() != row['sha256']:
            raise ValueError('Training image checksum mismatch')
        with Image.open(path) as photo:
            image = photo.convert('RGB')
        padded = ImageOps.pad(image, (336,336), color=image.resize((1,1)).getpixel((0,0)))
        features.extend(model.encode([image, padded, ImageOps.mirror(image), ImageOps.mirror(padded)]))
        labels.extend([labels_order.index(row['expected'])] * 4)
    print(dict(zip(labels_order, np.bincount(labels)//4)))
    clf = LogisticRegression(C=10, class_weight='balanced', max_iter=500).fit(features, labels)
    np.savez(ROOT / '.local' / output, weight=clf.coef_.astype('f'),
             bias=clf.intercept_.astype('f'), labels=labels_order)


if __name__ == '__main__':
    fit(['screen5.json'], LABELS, 'damage.npz')
