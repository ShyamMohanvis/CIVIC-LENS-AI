from pathlib import Path
import csv,requests,re,concurrent.futures,time
a=list(csv.DictReader(open('new24.csv',encoding='utf8')))
def check(i):
 r=a[i];url=r['source']
 try:
  s=requests.get(url,timeout=9);text=s.text.replace('\\/','/')
  lic=re.findall(r'creativecommons.org/(?:licenses|publicdomain)/[a-z0-9.-]+/[0-9.]+/',text)
  print(i,s.status_code,len(text),lic[:1],flush=True)
  return ('x'+str(i),url,s.status_code,lic[0] if lic else '',r['creator'] in text,r['url'].split('/')[-1].split('_')[0] in text)
 except Exception:return ('x'+str(i),url,'unavailable','','','')
def current():
 return list(csv.DictReader(open('new24.csv',encoding='utf8')))
with open('new24-rights.csv' ,'w',encoding='utf8',newline='') as f:
 w=csv.writer(f);w.writerow(['id','source','status','license_element','creator_seen','photo_id_seen'])
 with concurrent.futures.ThreadPoolExecutor(3) as t:
  j=0
  while True:
   a=current()
   for rr in t.map(check,range(j,len(a))):w.writerow(rr);f.flush()
   j=len(a)
   if len(current())==j and Path('new24-done').exists():break
   time.sleep(3)
