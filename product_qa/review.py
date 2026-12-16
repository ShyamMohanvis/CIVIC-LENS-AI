from pathlib import Path
import csv,random,hashlib,json
from PIL import Image,ImageOps
root=Path(__file__).resolve().parent
rows=list(csv.DictReader(open(root/'balanced.csv',encoding='utf8')))
random.Random(913).shuffle(rows)
with (root/'blind.csv').open('w',encoding='utf8',newline='') as f:
 w=csv.writer(f);w.writerow(['photo','label','uncertain','reviewer'])
 for r in rows:
  p=root/r['path']
  assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
  name=r['sha256'][:16]+'.jpg'
  im=ImageOps.exif_transpose(Image.open(p)).convert('RGB');im.thumbnail((1200,1200));im.save(root/name,quality=93,exif=b'')
  w.writerow([name,'','',''])
text=(root.parent/'reliability/label.py').read_text().replace('==35','==14').replace("root/'benchmark.json'","root.parent/'classifier_v6/onnx.json'")
exec(compile(text,'label.py','exec'))
