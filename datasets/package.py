import json,hashlib,zipfile,csv,shutil,sys
from pathlib import Path
from PIL import Image
D=Path('D:/Model/CivicLensDataset')
O=Path('datasets')
def sha(b):return hashlib.sha256(b).hexdigest()
assert shutil.disk_usage(D).free>12*1024**3
a=[json.loads(line) for line in (D/'dataset_manifest.jsonl').read_text(encoding='utf8').splitlines()]
a=[x for x in a if x['split']=='train']
assert len(a)==len(set(x['sha256']for x in a))==2436
aux=D/json.loads((D/'quality_audit.json').read_text())['auxiliary_litter']['root']
u=list(csv.DictReader(open(aux/'manifest.csv',encoding='utf-8-sig')))
assert len(u)==36
keys='source_url license attribution category annotation_status event_id sha256 perceptual_hash split path source export_sha256 member'.split()
with zipfile.ZipFile(D/'CivicLens-training-2436.zip','w') as z:
 for group,rows in [('training',a),('aux-litter',u)]:
  for r in rows:
   assert r['license'] in ('CC BY 4.0','https://creativecommons.org/licenses/by/2.0/') and r['attribution'] and r['source_url'].startswith('https://')
   p=(D/r['path']).resolve();assert p.is_relative_to(D)
   raw=p.read_bytes();assert sha(raw)==r['export_sha256']
   with Image.open(p)as im:assert not im.getexif().get(34853)
   h=r['sha256'];r['path']=('images/' if group=='training' else 'aux-litter/images/train/')+h+'.jpg'
   z.writestr(r['path'],raw)
   if group=='aux-litter':z.write(aux/'labels/train'/(h+'.txt'),'aux-litter/labels/train/'+h+'.txt')
   elif r['boxes']:z.write(D/'yolo/labels/train'/(h+'.txt'),'pothole-labels/'+h+'.txt')
  with (O/(group+'.csv')).open('w',encoding='utf8',newline='')as f:
   w=csv.DictWriter(f,keys,extrasaction='ignore');w.writeheader();w.writerows(rows)
  z.write(O/(group+'.csv'),group+'.csv')
 for x in a:
  for k in ['clip','mobile','clip_clear','mobile_clear','clip_margin','mobile_margin']:x.pop(k,None)
 z.writestr('dataset_manifest.jsonl',''.join(json.dumps(x)+'\n'for x in a),compress_type=8)
 z.write('vision_trial/mvp5/split.json','development-split.json')
 z.write('datasets/README.md','README.md')
 z.writestr('aux-litter/data.yaml','train: images/train\nval: null\nnames: [rubbish]\n')
p=D/'CivicLens-training-2436.zip'
with zipfile.ZipFile(p)as z:
 assert z.testzip()is None
 assert len(set(z.namelist()))==len(z.namelist())
with p.open('rb')as f:check=hashlib.file_digest(f,'sha256').hexdigest()
(O/'SHA256SUMS').write_text(check+'  '+p.name+'\n')
print(check,p.stat().st_size)
