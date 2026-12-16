from screen17 import *
assert hashlib.sha256(Path('screen17.json').read_bytes()).hexdigest()=='583787d6933a255c502a39e1a4281bb13cb07c648f4c67c94736950ce87a49a7'
assert not Path('predictions17.json').exists()
cfg=hashlib.sha256(Path('trial.json').read_bytes()).hexdigest()
out=[]
for r in json.load(open('screen17.json')):
 raw=content(r)
 if len(raw)>5*1024**2:
  im=ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert('RGB')
  im.thumbnail((1600,1600));buf=io.BytesIO();im.save(buf,'JPEG',quality=93);raw=buf.getvalue()
 for attempt in range(3):
  status,ms,obj=upload(raw)
  if status!=429:break
  print('rate pause',flush=True);time.sleep(62)
 assert status==200 and obj['status']=='ok' and obj['checkpoint_sha256']==cfg,(status,obj,r['id'])
 out.append(dict(id=r['id'],expected=r['expected'],observed=obj['suggested_category'],reason=obj.get('error_code'),ms=ms,config=cfg))
 Path('screen-progress.json').write_text(json.dumps(out,indent=2))
 if len(out)%10==0:print(len(out),flush=True)
Path('screen-progress.json').rename('predictions17.json')
