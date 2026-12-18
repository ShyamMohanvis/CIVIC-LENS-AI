from prepare import *
import secrets
KEYS=['source_url','license','attribution','category','annotation_status','event_id','sha256','perceptual_hash','split','path','source','export_sha256','boxes','reason','review_reason','clip','mobile','clip_margin','mobile_margin','orientation','severity','reviewer','suggestion','member','object_id','image_label']
TARGET=dict(zip(C,[500,500,300,300,300,400,700]))
def reject(x,reason):
 x.update(reason=reason,annotation_status='rejected',split='hold')
def table(path,records):
 p=P(path);t=p.with_suffix('.writing')
 with t.open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,KEYS,extrasaction='ignore');w.writeheader()
  for r in records:
   x=dict(r);x['boxes']=json.dumps(x.get('boxes',[]))
   for k,v in list(x.items()):
    if isinstance(v,str) and v.startswith(('=','@','+','-')):x[k]="'"+v
   w.writerow(x)
 t.replace(p)
ROAD_IDS={r['image_sha256']for r in read('road_negative.json')}
NEGATIVE_IDS={x['image_sha256'] for x in rows(M/'qr4change_manifest.csv') if x['label']=='0' and x['split']=='train'}
def valid(a,ids,groups):
 used=set();events={};hashes=[]
 for r in a:
  h=r['sha256'];e=r['event_id'];s=r['split']
  if h in ids or e in groups:raise ValueError('protected overlap')
  if not r['license'] or not r['attribution'] or not r['source_url'].startswith('https://'):raise ValueError('rights')
  if h in used:raise ValueError('duplicate')
  used.add(h)
  ph=int(r['perceptual_hash'],16)
  if any((ph^v).bit_count()<=8 for v in hashes):raise ValueError('near duplicate')
  hashes.append(ph)
  if s=='hold':continue
  if s not in ('train','val','test') or r['category'] not in C:raise ValueError('class/split')
  if e in events and events[e]!=s:raise ValueError('event leakage')
  events[e]=s
  if s!='train' and r['annotation_status']!='human-verified':raise ValueError('unverified evaluation')
  if r['annotation_status']=='publisher-negative+visual' and (s!='train' or r['category']!='background' or r['sha256'] not in {'QR4Change':NEGATIVE_IDS,'RDD-negative':ROAD_IDS}.get(r['source'],set())):raise ValueError('unverified negative')
  if r['annotation_status'] not in ('publisher','human-verified','publisher-negative+visual'):raise ValueError('unverified')
  for k,*coords in r['boxes']:
   if k!=C.index(r['category']):raise ValueError('mapping')
   box(*coords)
 return events
def reviews(a,bad):
 if not P('reviewed.json').exists():return a
 manual=read('reviewed.json');out=[];groups={}
 keys={r['sha256'] for r in a}
 if not set(manual)<=keys:raise ValueError('review outside frozen cohort')
 for x in a:
  h=x['sha256']
  if h in manual:
   r=manual[h]
   if x['split']!='hold':raise ValueError('review only held cases')
   if r['category']=='reject':
    reject(x,'human rejection');bad.append(x);continue
   if r['category'] not in C or not all(r.get(k,'').strip() for k in ('reviewer','event','evidence')):raise ValueError('incomplete review')
   if r['category']!=x['category']:x['boxes']=[];x.pop('object_regions',None)
   x.update(annotation_status='human-verified',category=r['category'],reviewer=r['reviewer'],review_reason='',event_id=r['event'].strip().casefold())
   # Previously screened and publisher training photos stay training only.
   x['split']='train'
   if r.get('independent') is True and x['source']=='Openverse' and r.get('independence_evidence') and r.get('second_reviewer','').strip() and r['second_reviewer'].strip().casefold()!=r['reviewer'].strip().casefold() and r.get('confirmed_label')==x['category']:
    n=int(hashb(('event:v1:'+x['event_id']).encode())[:8],16)%100
    x['split']='train' if n<70 else ('val' if n<85 else 'test')
  out.append(x)
 return out
def link(p,q):
 q.parent.mkdir(exist_ok=True,parents=True)
 if q.exists() and os.path.samefile(p,q):return
 if q.exists():raise ValueError('unexpected destination '+str(q))
 os.link(p,q)
def export():
 guard()
 bad=read('excluded.json');a=read('screened.json')
 corroborated=read('publisher_check.json')
 for x in a:
  if x['sha256'] in corroborated:
   proof=corroborated[x['sha256']]
   if x['source']=='QR4Change' and proof.get('screen')=='QR-negative' and x['sha256'] in NEGATIVE_IDS:
    x.update(category='background',split='train',annotation_status='publisher-negative+visual',review_reason=proof['basis'])
   elif proof.get('screen') in ('positive','foot-check') and x['annotation_status']=='publisher' and x['category']==proof['category']:
    x.update(split='train',review_reason=proof['basis'])
   elif x['source']=='Rahman' and proof['category']=='background':
    x.update(category=proof['category'],split='train',annotation_status='publisher',review_reason=proof['basis'])
   else:
    x.update(category=proof['category'],split='hold',annotation_status='AI-provisional',review_reason=proof['basis'])
 if P('decisions.json').exists():
  fix=read('decisions.json');out=[]
  for x in a:
   action=fix.get(x['sha256'])
   if action=='reject':reject(x,'visual screen rejected');bad.append(x);continue
   if action=='hold' and x['annotation_status']!='human-verified':x.update(split='hold',review_reason='ambiguous scene')
   out.append(x)
  a=out
 original_groups={r['sha256']:r['event_id'] for r in a}
 # Block known same-author views in evaluation even when two reviewers supply distinct IDs.

 # Only imported decisions on the displayed hold queue are eligible.
 a=reviews(a,bad)
 partitions={}
 for r in a:
  if r['split']=='hold':continue
  key=original_groups[r['sha256']]
  if partitions.setdefault(key,r['split'])!=r['split']:raise ValueError('cross-split publisher group')

 ids,_,groups=reserved();events=valid(a,ids,groups)
 ready=[r for r in a if r['split']!='hold']
 provisional=[r for r in a if r['split']=='hold' and r['sha256'] in corroborated]
 table('priority_review.csv',provisional)
 for x in a:
  if x['split']=='hold' and x['annotation_status']=='AI-provisional' and x['sha256'] not in corroborated:
   x['suggestion']=x['category']
   x['category']='uncertain'
  p=P(x['path'])
  if hashb(p.read_bytes())!=x['export_sha256']:raise ValueError('changed bytes')
 for f in ['classification','yolo']:
  for sub in ['train','val','test']:
   if f=='classification':
    for k in C:(P(f)/sub/k).mkdir(exist_ok=True,parents=True)
   else:
    for k in ['images','labels']:(P(f)/k/sub).mkdir(exist_ok=True,parents=True)
 expected=set();n=0
 for x in ready:
  h=x['sha256'];sp=x['split'];p=P(x['path']);q=P('classification')/sp/x['category']/(h+'.jpg')
  link(p,q);expected.add(q)
  if x['boxes']:
   q=P('yolo/images')/sp/(h+'.jpg');link(p,q);expected.add(q)
   label=P('yolo/labels')/sp/(h+'.txt')
   body=''.join(' '.join(map(str,b))+'\n' for b in x['boxes'])
   assert yolo(body,{i:k for i,k in enumerate(C)})==x['boxes']
   label.write_text(body);expected.add(label);n+=1
 for folder in ('classification','yolo'):
  for p in P(folder).rglob('*'):
   if p.is_file() and p.suffix in ('.jpg','.txt') and re.fullmatch('[0-9a-f]{64}',p.stem) and p not in expected:
    if p.suffix=='.jpg' and not os.path.samefile(p,P('images')/p.name):raise ValueError('foreign file')
    p.unlink()
 P('yolo/data.yaml').write_text('path: '+(D/'yolo').as_posix()+'\ntrain: images/train\nval: images/val\ntest: images/test\nnames: '+json.dumps(C)+'\n')
 table('dataset_manifest.csv',a);table('licensing_manifest.csv',a);table('rejected_images.csv',bad)
 P('dataset_manifest.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in a),encoding='utf8')
 counts=collections.Counter(x['category'] for x in ready)
 # Keep machine guesses as review hints only, never target counts.
 save('category_distribution.json',{k:dict(target=t,accepted=counts[k],shortfall=max(0,t-counts[k]),pending=sum(x['category']==k and x['split']=='hold' for x in a)) for k,t in TARGET.items()})
 save('split_integrity_report.json',dict(protected_hashes=len(ids),historical_entries=207,screen=80,untouched_pool=40,known_overlap=0,group_count=len(events),target=[.7,.15,.15],actual=collections.Counter(x['split'] for x in a),independent_evaluation_ready=False,limitations='No assertion of independence for incomplete incident IDs. Publisher and provisional labels excluded from evaluation.'))
 report=dict(staged=len(a)+len(bad),accepted=len(ready),accepted_by_category=counts,classification_links=len(ready),yolo_images=n,boxes=sum(len(x['boxes']) for x in ready),held=len(a)-len(ready),status=collections.Counter(x['annotation_status'] for x in a),rejected=len(bad),reasons=collections.Counter(x['reason'] for x in bad),new_downloads={d:len(list(P(d).glob('*.json'))) for d in ['downloads','chambers','footpaths','objects']},free_bytes=shutil.disk_usage(D).free,met=all(counts[k]>=v for k,v in TARGET.items()))
 report['new_photo_files_at_export']=report['new_downloads']['objects']+len(list(P('downloads').glob('*.json')))+len(list(P('footpaths').glob('*.json')))+sum(len(x.name)==64 for x in P('chambers').iterdir())+int(P('0125c08e.jpeg').exists())
 report['human_verified']=report['status'].get('human-verified',0)
 report['publisher_accepted']=sum(x['annotation_status']=='publisher' for x in ready)
 report['held_publisher']=sum(x['split']=='hold' and x['annotation_status']=='publisher' for x in a)
 report['downloaded_source_rows']=sum(x['source'] in ['Footpaths','OpenImages','Openverse','Rahman'] for x in a+bad)
 report['sdnet_reviewed_parent_frames']=len(read('sd_verified.json'))
 report['downloads_in_pipeline']=len({(x['source'],x['sha256']) for x in a+bad if x['source'] in ['Footpaths','OpenImages','Openverse','Rahman']})
 report['new_downloads_accepted']=sum(x['source'] in ['Footpaths','OpenImages','Openverse','Rahman'] for x in ready)
 report['sources']=collections.Counter(x['source'] for x in a+bad)
 report['human_review_needed']=collections.Counter(x['category'] for x in provisional)
 report['accepted_unique_photo_hashes']=len(set(x['sha256'] for x in ready))
 report['all_category_minimums_met']=report['met']
 report['held_out_labels_available']=any(x['split']=='test' for x in a)
 report['classification_usage']='Partial training only. No validation or release claims.'
 
 report['new_downloads']['chambers']=sum(len(x.name)==64 for x in P('chambers').iterdir())
 report['distinct_download_sha256']=len({read(z)['sha256'] for d in ('objects','downloads') for z in P(d).glob('*.json')}|{z.name for z in P('chambers').iterdir() if len(z.name)==64}|{read(z)['original_sha'] for z in P('footpaths').glob('*.json')}|{hashb(P('0125c08e.jpeg').read_bytes())})
 report['additional_training_basis']=collections.Counter(r['source'] for r in ready)
 report['publisher_negative_visual_training']=sum(r['annotation_status']=='publisher-negative+visual' for r in ready)
 report['image_scope']='SDNET concrete detail tiles counted once per distinct parent. QR4Change and RDD negative scenes visually screened by AI.'
 save('quality_audit.json',report);print(report)
 if report['downloads_in_pipeline']>report['new_photo_files_at_export']:raise ValueError('invalid download ledger')
 save('transfer_status.json',dict(approved=False,usable_for_partial_training=True,unverified_evaluation_allowed=False,
  loader='loader.CivicImages',classes=C,missing_training_classes=[k for k in C if not counts[k]],missing_evaluation=[k for k in C if not any(r['category']==k and r['split']=='test' for r in a)]))
 ranks={'electricity':0,'water':1,'open_manhole':2,'infrastructure':3,'garbage':4,'background':5}
 review=sorted([dict(h=x['sha256'],p=x['path']) for x in a if x['split']=='hold'],key=lambda x:(ranks.get(corroborated.get(x['h'],{}).get('category'),6),x['h']))
 # Quarantine proposals until independently reviewed. Never feed to the loader.
 save('review_order.json',[z['h'] for z in review])
 P('annotation_review.html').write_text(P('template.html').read_text(encoding='utf8').replace('/*DATA*/',json.dumps(review)),encoding='utf8')
if __name__=='__main__':export()
