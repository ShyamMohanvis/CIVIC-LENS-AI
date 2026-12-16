import csv,datetime,json,hashlib,itertools,math
from pathlib import Path
from collections import Counter
p=Path('../../Multi913/release/03_REPRODUCIBILITY/documentary_benchmark')
rows=list(csv.DictReader(open(p/'documentary_manifest_repaired.csv',encoding='utf8')))
eligible=[];seen=set()
for r in rows:
 if not r['group_provenance'].startswith('independently_') or not r['lat'] or not r['lon'] or not r['description']:continue
 try:dt=datetime.datetime.fromisoformat(r['capture_date'])
 except ValueError:continue
 if len(r['capture_date'])<16 or r['sha256'] in seen:continue
 b=Path(r['local_path']).read_bytes()
 assert hashlib.sha256(b).hexdigest()==r['sha256']
 seen.add(r['sha256'])
 group=r['repaired_incident_group']
 split='dev' if group.startswith(('nyc_','warsaw_')) else 'audit'
 eligible.append(dict(id=r['obs_id'],group=group,category=r['domain'],path=r['local_path'],text=r['description'],lat=float(r['lat']),lng=float(r['lon']),time=(dt-datetime.datetime(1970,1,1)).total_seconds()*1000,split=split))
print(Counter((r['group'],r['split']) for r in eligible))
Path('events.json').write_text(json.dumps(eligible))
for r in eligible:print(r['id'],r['time'],r['text'][:46])
