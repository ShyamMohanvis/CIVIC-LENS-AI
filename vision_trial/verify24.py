from pathlib import Path
import json,hashlib
read=lambda n:json.loads(Path(n+'.json').read_text())
dev=read('extended24')
final=read('final24')
cfg=hashlib.sha256(Path('trial.json').read_bytes()).hexdigest()
assert len(dev)==len(final)==51
assert sorted(set(r['case'] for r in dev))==list(range(1,25))
assert len(read('recovery24'))==6
for a in read('recovery24')[:2]:
 assert a['primed']==next(q['recovered'] for q in read('recovery24')[4:] if q['id']==a['id'])
for r in read('recovery24')[2:4]:
 assert r['body']['status']=='unavailable' and 'manually' in r['display']
for m,r in zip(dev+read('accept24'),final+read('acceptance24')):
 assert (m['id'],m['case'],m['expect'])==(r['id'],r['case'],r['expected'])
 assert r['status']==r['browser_status']
 assert r['ui_consistent']
 if m['case'] not in (20,23):assert r['response']['checkpoint_sha256']==cfg
 if m['case']==24:assert r['saved']==201
for k,h in read('trial')['probes'].items():assert hashlib.sha256(Path(k+'.npy').read_bytes()).hexdigest()==h
def count(rows,key):
 return f"{sum(r[key] for r in rows)}/{len(rows)}"
lines=['# Civic Lens AI trial results','', 'Local Chrome at 375 × 740, direct API requests and real browser multipart uploads. A pass requires both the expected response and the browser controls. A manual fallback on a positive example counts as a miss.','', '| ID | Case | API | Browser |','|---:|---|---:|---:|']
for i in range(1,25):
 a=[r for r in final if r['case']==i]
 assert len(a)>=2
 n=next(r['name'] for r in dev if r['case']==i)
 lines.append(f"|{i}|{n}|{count(a,'api')}|{count(a,'browser')}|")
lines+=['','## First-use acceptance screen','','| Expected | Observed | API | Browser |','|---|---|---:|---:|']
hold=read('acceptance24')
assert len(hold)==7
for r in hold:
 lines.append(f"|{r['expected'].replace('-','unknown')}|{r['observed'] or 'manual'}|{count([r],'api')}|{count([r],'browser')}|")
lines+=['','## Development history','','| Run | API | Browser | Failed inputs |','|---|---:|---:|---|']
for f in ['round1','round2','round3','final24','acceptance24']:
 a=read(f)
 failures=[r['id'] for r in a if not (r['api'] and r['browser'])]
 print(f,count(a,'api'),count(a,'browser'),failures)
 lines.append(f"|{f}|{count(a,'api')}|{count(a,'browser')}|{', '.join(failures) or 'None'}|")
a=read('audit3')
assert len(a)==207
assert not any(r['was']==r['expected'] and r['now']!=r['expected'] for r in a)
lines+=['',Path('notes24.md').read_text().strip(),'','Frozen trial manifest SHA-256 '+cfg]
Path('RESULTS24.md').write_text('\n'.join(lines)+'\n')
