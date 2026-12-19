import sys
import json,hashlib,io,urllib.request,time
from pathlib import Path
from PIL import Image,ImageOps

root=Path(__file__).resolve().parents[1]
dest=root/'.local'/'unseen'
dest.mkdir(parents=True,exist_ok=True)
suites = {'--screen11': 'screen11.json', '--screen9': 'screen9.json', '--screen8': 'screen8.json', '--screen7': 'screen7.json', '--screen6': 'screen6.json', '--screen5': 'screen5.json', '--screen4': 'screen4.json',
          '--fresh': 'fresh-screen.json', '--original': 'photo-screen.json'}
manifest = suites[sys.argv[1] if len(sys.argv) > 1 else '--original']
rows=json.loads((root/'tests'/manifest).read_text(encoding='utf8'))
for row in rows:
    file=dest/row['file']
    if file.exists():
        if hashlib.sha256(file.read_bytes()).hexdigest()!=row['sha256']:
            raise ValueError(f'Unexpected file {file}. Move it aside before retrying.')
        continue
    for url in row['downloads']:
        request=urllib.request.Request(url,headers={'User-Agent':'CivicLensAI/1.0 (https://github.com/ShyamMohanvis/CIVIC-LENS-AI)'})
        time.sleep(1)
        try:
            with urllib.request.urlopen(request,timeout=30) as response:
                raw=response.read(14_000_001)
        except urllib.error.HTTPError as exc:
            if exc.code==429: raise
            continue
        if len(raw)>14_000_000:continue
        with Image.open(io.BytesIO(raw)) as photo:
            im=ImageOps.exif_transpose(photo).convert('RGB')
            im.thumbnail((960,960))
            buf=io.BytesIO()
            im.save(buf,'JPEG',quality=92)
        if hashlib.sha256(buf.getvalue()).hexdigest()==row['sha256']:
            file.write_bytes(buf.getvalue())
            break
    else:
        raise RuntimeError(f"Cannot reproduce {row['source']}. Check source availability and Pillow version.")
print(f'{len(rows)} screened images verified')
