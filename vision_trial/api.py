import csv,io,json,sys,time,requests,statistics,concurrent.futures
from pathlib import Path
from PIL import Image
root=Path(__file__).resolve().parent
data=list(csv.DictReader(open(root.parent/'classifier_v6/split.csv',encoding='utf8')))
mapping=dict(zip(json.load(open(root.parent/'classifier_v6/onnx.json'))['labels'],['pothole','garbage','electricity','water','open_manhole','infrastructure',None]))
pred=json.load(open(root/'combined.json'))['decisions']
cases={}
for i,r in enumerate(pred):
 if r['truth']==r['prediction'] and mapping[r['truth']] not in cases:
  p=root.parent/'classifier_v6'/data[i]['path']
  if p.stat().st_size<5*1024**2:cases[mapping[r['truth']]]=p
def upload(b,port=5074):
 t=time.perf_counter()
 r=requests.post(f'http://127.0.0.1:{port}/api/complaints/classify',files={'image':('fixture.jpg',b,'image/jpeg')},timeout=18)
 return [r.status_code,round((time.perf_counter()-t)*1000,1),r.json()]
if __name__=='__main__':
 for _ in range(90):
  if requests.get('http://127.0.0.1:5074/health',timeout=3).json().get('visionTrial')=='ready':break
  time.sleep(1)
 else:raise RuntimeError('worker unavailable')
 results=[]
 for k,p in cases.items():
  status,ms,r=upload(p.read_bytes())
  print(k,status,ms,r.get('suggested_category'),r.get('error_code'),flush=True)
  results.append([k,status,ms,r])
 assert len(cases)==7
 assert all(r['suggested_category']==k and status==200 for k,status,ms,r in results)
 b=cases['pothole'].read_bytes()
 assert upload(b,5000)[2]['suggested_category'] is None
 assert upload(b'bad')[0]==422
 for color in ['black','gray']:
  f=io.BytesIO();Image.new('RGB',(320,320),color).save(f,'JPEG')
  assert upload(f.getvalue())[2]['suggested_category'] is None
 with concurrent.futures.ThreadPoolExecutor(5) as pool:burst=list(pool.map(upload,[b]*5))
 assert all(r[2]['suggested_category']=='pothole' for r in burst)
 print('PASS manual isolation, invalid image, blank, dark, concurrent', [r[1] for r in burst])
 (root/'api.json').write_text(json.dumps(dict(selected_examples=results,burst=burst),indent=2))
