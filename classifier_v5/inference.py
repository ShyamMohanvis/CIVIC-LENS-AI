"""Offline diagnostic use only. Never registered with Express."""
import time,psutil
proc=psutil.Process();before=proc.memory_info().rss;start=time.perf_counter()
import numpy as np,onnxruntime as ort,hashlib,json,threading,csv,io
from PIL import Image,ImageOps
from pathlib import Path
root=Path(__file__).resolve().parent
def preprocess(b):
 if len(b)>40*1024**2:raise ValueError()
 with Image.open(io.BytesIO(b)) as src:
  if src.width*src.height>35000000:raise ValueError()
  pic=ImageOps.exif_transpose(src).convert('RGB')
 w,h=pic.size
 wh=(256,int(h*256/w)) if w<=h else (int(w*256/h),256)
 if max(wh)>4096:raise ValueError()
 im=pic.resize(wh,Image.Resampling.BILINEAR)
 x,y=[round((i-224)/2) for i in wh]
 z=np.array(im.crop((x,y,x+224,y+224)),dtype=np.float32)/255
 return ((z-np.float32([.485,.456,.406]))/np.float32([.229,.224,.225])).transpose(2,0,1)[None].copy()
class Diagnostic:
 def __init__(self,name='mobile-experiment.onnx'):
  self.lock=threading.BoundedSemaphore(2);self.session=None
  try:
   self.cfg=json.loads((root/'onnx.json').read_text())
   b=(root/name).read_bytes()
   if hashlib.sha256(b).hexdigest()!=self.cfg['sha256']:return
   opt=ort.SessionOptions();opt.intra_op_num_threads=3
   self.session=ort.InferenceSession(b,opt,providers=['CPUExecutionProvider'])
  except Exception:return
 def predict(self,b):
  result=dict(category=None,confidence=None,review_required=True,experimental=True)
  if self.session is None or not self.lock.acquire(False):return result
  try:
   v=self.session.run(None,{'image':preprocess(b)})[0][0]
   if v.shape==(7,) and np.isfinite(v).all() and v.argmax()<6 and v.max()>=self.cfg['thresholds'][int(v.argmax())]:result['category']=self.cfg['labels'][int(v.argmax())]
  except Exception:pass
  finally:self.lock.release()
  return result
if __name__=='__main__':
 a=Diagnostic();assert a.session
 rr=[r for r in csv.DictReader(open('split.csv',encoding='utf8')) if r['split']=='val']
 timings=[];pred=[];cpu=time.process_time()
 for i,r in enumerate(rr):
  b=Path(r['path']).read_bytes();t=time.perf_counter();p=a.predict(b);pred.append(p['category'])
  if i:timings.append((time.perf_counter()-t)*1000)
  else:cold=time.perf_counter()-start;cpu=time.process_time()
 end=proc.memory_info();cpu=time.process_time()-cpu
 assert Diagnostic('missing.onnx').predict(b)['category'] is None and not a.predict(b'invalid')['category']
 from concurrent.futures import ThreadPoolExecutor
 with ThreadPoolExecutor(5) as pool:burst=list(pool.map(a.predict,[b]*5))
 report=dict(cold_s=cold,warm_n=len(timings),warm_p50_ms=np.percentile(timings,50),warm_p95_ms=np.percentile(timings,95),end_MB=end.rss/1e6,additional_MB=(end.rss-before)/1e6,peak_MB=end.peak_wset/1e6,cpu_seconds=cpu,burst_n=len(burst),predictions=pred)
 Path('cpu.json').write_text(json.dumps(report,indent=2));print(report)
