"""Prepare the publisher-labelled lighting candidate without altering live weights."""
import argparse
import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--archive', type=Path, help='Original skeditz/streetlight Kaggle ZIP')
    parser.add_argument('--screen11', action='store_true', help='Include the additional lamp and hydrant training split')
    args = parser.parse_args()
    folder = ROOT / '.local/unseen'
    folder.mkdir(parents=True, exist_ok=True)
    records = json.loads((ROOT / 'tests/lighting10.json').read_text(encoding='utf8'))
    if args.archive:
        with zipfile.ZipFile(args.archive) as archive:
            prefix = 'Damages detection.v3-damages-detetcted.coco/train/'
            coco = json.loads(archive.read(prefix + '_annotations.coco.json'))
            labels = {c['id']: c['name'] for c in coco['categories']}
            ids = {a['image_id'] for a in coco['annotations']
                   if labels[a['category_id']] == 'street light broken'}
            allowed = {i['file_name'] for i in coco['images'] if i['id'] in ids}
            for row in records:
                if row['original'] not in allowed:
                    raise ValueError('Missing publisher annotation')
                with Image.open(io.BytesIO(archive.read(prefix + row['original']))) as image:
                    image.thumbnail((960, 960))
                    buf = io.BytesIO()
                    image.convert('RGB').save(buf, 'JPEG', quality=92)
                data = buf.getvalue()
                if hashlib.sha256(data).hexdigest() != row['sha256']:
                    raise ValueError('Different image or encoder version')
                dest = folder / row['file']
                if not dest.exists():
                    dest.write_bytes(data)
    sys.path.insert(0, str(ROOT / 'vision_trial'))
    from train_damage import fit
    sources = [f'screen{i}.json' for i in range(5, 10)] + ['lighting10.json']
    if args.screen11:
        sources.append('screen11.json')
    fit(sources,
        ['electricity', 'water', 'pothole', 'background'], 'street11.npz' if args.screen11 else 'street10.npz')


if __name__ == '__main__':
    main()
