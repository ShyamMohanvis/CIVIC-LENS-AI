import csv,requests,re,concurrent.futures,time
a=list(csv.DictReader(open('../classifier_v3/additional.csv',encoding='utf8')))
def check(i):
 r=a[i];url=r['source']
 try:
  s=requests.get(url,timeout=9);text=s.text.replace('\\/','/')
  lic=re.findall(r'creativecommons.org/(?:licenses|publicdomain)/[a-z0-9.-]+/[0-9.]+/',text)
  print(i,s.status_code,len(text),lic[:1],flush=True)
  return (r['id'],url,s.status_code,lic[0] if lic else '',r['creator'] in text,r['url'].split('/')[-1].split('_')[0] in text)
 except Exception:return (r['id'],url,'unavailable','','','')
with open('rights.csv','w',encoding='utf8',newline='') as f:
 w=csv.writer(f);w.writerow(['id','source','status','license_element','creator_seen','photo_id_seen'])
 with concurrent.futures.ThreadPoolExecutor(3) as t:
  ids=[0,4,22,34,96,113,117,122,134,140,53,74]
  rr=list(t.map(check,ids));w.writerows(rr);f.flush()
  if any(r[2]==200 for r in rr):w.writerows(t.map(check,[i for i in range(len(a)) if i not in ids]))
