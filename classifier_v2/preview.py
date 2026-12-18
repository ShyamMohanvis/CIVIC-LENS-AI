from kit import *
import requests,time
ex=json.load(open('examples.json'));out=[]
for l,i in zip(LABELS,[1,6,17,23,27,34]):
 b=read_ref(ex[i]);t=time.perf_counter()
 try:
  r=requests.post('http://127.0.0.1:5000/api/complaints/classify',files={'image':('review.jpg',b,'image/jpeg')},timeout=55)
  a=r.json();out.append(dict(candidate=l,index=i,sha256=digest(b),bytes=len(b),http=r.status_code,status=a.get('status'),hog_score=a.get('raw_score'),suggested=a.get('suggested_category'),seconds=round(time.perf_counter()-t,3)))
  write('preview.csv',out)
 except Exception as e:print(i,str(e)[:90])
