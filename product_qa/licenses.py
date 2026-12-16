import csv,hashlib,re,json,requests,datetime,time,html
from pathlib import Path
report=[]
for r in csv.DictReader(open('balanced.csv',encoding='utf8')):
 assert r['source'].startswith('https://www.flickr.com/photos/')
 response=requests.get(r['source'],timeout=12);response.raise_for_status()
 s=html.unescape(response.text.replace('\\/','/'))
 urls=re.findall(r'"license"\s*:\s*"([^"]+)"',s)
 match=bool(urls and urls[0].rstrip('/')==r['license'].rstrip('/') and r['creator'] in s and r['url'].split('/')[-1].split('_')[0] in s)
 record={k:r[k] for k in ['id','source','title','creator','license','sha256']}
 record.update(matched=match,checked=datetime.datetime.now(datetime.timezone.utc).isoformat(),publisher_license=urls[:1],page_digest=hashlib.sha256(response.content).hexdigest())
 report.append(record)
 print(r['id'],match,urls[:1],flush=True)
 Path('licenses.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
 time.sleep(.4)
assert len(report)==14 and all(r['matched'] for r in report)
