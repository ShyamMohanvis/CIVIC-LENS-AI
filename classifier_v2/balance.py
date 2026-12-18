"""Select a strictly balanced, reviewed, independent dataset. No pixels copied.
All partitions assigned by reviewer; never randomly repartition archived holdouts.
"""
import argparse, json, pathlib, hashlib, random
from collections import Counter, defaultdict
from kit import LABELS, ROOT, rows, write, validate, read_ref, decode, digest
from PIL import Image
PROFILES={'full':{'train':1050,'val':225,'test':225},
          'balanced':{'train':525,'val':113,'test':112}}
def dhash(im):
    p=list(im.convert('L').resize((9,8),Image.Resampling.BILINEAR).getdata())
    return sum((p[y*9+x]>p[y*9+x+1])<<(y*8+x) for y in range(8) for x in range(8))
class Tree:
    def __init__(self):self.root=None
    def add(self,key,r):
        if self.root is None:self.root=[key,[r],{}];return
        n=self.root
        while True:
            d=(key^n[0]).bit_count()
            if d==0:n[1].append(r);return
            if d not in n[2]:n[2][d]=[key,[r],{}];return
            n=n[2][d]
    def search(self,key,radius):
        todo=[self.root] if self.root else [];out=[]
        while todo:
            n=todo.pop();d=(key^n[0]).bit_count()
            if d<=radius:out.extend(n[1])
            todo.extend(v for k,v in n[2].items() if d-radius<=k<=d+radius)
        return out
def screen(rr,radius=4):
    # Conservative: all perceptually similar cross-partition or cross-label rows
    # are quarantined; same-label, same-partition copies only count once.
    tree=Tree(); rejected=set(); conflicts=[]; kept=[]
    for r in sorted(rr,key=lambda x:(x['split']!='test',x['split']!='val',x['id'])):
        key=dhash(decode(read_ref(r['path'])))
        close=tree.search(key,radius)
        bad=[a for a in close if a['split']!=r['split'] or a['label']!=r['label']]
        if bad:
            rejected.add(r['id']);rejected.update(a['id'] for a in bad)
            conflicts.append({'id':r['id'],'similar_conflicts':[a['id'] for a in bad][:20]})
        elif close:
            rejected.add(r['id'])
        tree.add(key,r);kept.append(r)
    return [r for r in kept if r['id'] not in rejected],conflicts,sorted(rejected)
def select(rr,profiles=PROFILES,requested='auto',cap=1):
    # Cap by incident family per class, never duplicate to reach quotas.
    rng=random.Random(913); buckets=defaultdict(list); groups=Counter()
    ordered=sorted(rr,key=lambda r:r['id']);rng.shuffle(ordered)
    for r in ordered:
        k=(r['split'],r['label'],r['group'])
        if groups[k]>=cap:continue
        groups[k]+=1;buckets[k[:2]].append(r)
    counts={s:{c:len(buckets[s,c]) for c in LABELS} for s in ('train','val','test')}
    gaps={name:{s:{c:max(0,n-counts[s][c]) for c in LABELS} for s,n in q.items()} for name,q in profiles.items()}
    possible=[name for name in profiles if all(x==0 for d in gaps[name].values() for x in d.values())]
    chosen=next((n for n in possible if requested=='auto' or requested==n),None)
    result=[]
    if chosen:
        for s,n in profiles[chosen].items():
            for c in LABELS:
                # Round-robin source diversity without inventing data.
                by=defaultdict(list)
                for r in buckets[s,c]:by[r['source']].append(r)
                picked=[]
                while len(picked)<n:
                    for source in sorted(by):
                        if by[source] and len(picked)<n:picked.append(by[source].pop())
                result.extend(picked)
    return result,{'profile':chosen,'available_after_group_cap':counts,'shortages':gaps,'possible':possible,'group_cap':cap}
def prepare(manifest,out,requested='auto'):
    out=pathlib.Path(out)
    if out.exists() and any(out.iterdir()):raise ValueError('Use a new empty output directory')
    out.mkdir(parents=True,exist_ok=True)
    rr=validate(manifest,0) # row integrity + exact duplicates + historic lock
    screened,conflicts,rejected=screen(rr)
    selected,report=select(screened,requested=requested)
    report.update({'approved_input':len(rr),'after_perceptual_screen':len(screened),
        'perceptual_quarantined':len(rejected),'conflicts':conflicts,
        'input_sha256':digest(pathlib.Path(manifest).read_bytes()),
        'status':'ready_for_training' if selected else 'blocked_insufficient_verified_data',
        'selected_rows':len(selected),'manual_review_required':True,
        'note':'dHash is conservative and imperfect; human incident/source audit remains required.'})
    if rejected:(out/'quarantined_ids.txt').write_text('\n'.join(rejected),encoding='utf-8')
    if selected:
        write(out/'balanced_manifest.csv',selected)
        report['manifest_sha256']=digest((out/'balanced_manifest.csv').read_bytes())
        report['selected_by_source']={s:dict(Counter(r['source'] for r in selected if r['split']==s)) for s in ('train','val','test')}
    (out/'balance_receipt.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))
    return bool(selected)
def verify_receipt(manifest,receipt):
    report=json.loads(pathlib.Path(receipt).read_text(encoding='utf-8'))
    name=report.get('profile')
    if name not in PROFILES or report.get('status')!='ready_for_training':raise ValueError('Dataset has not passed full or balanced gate')
    if digest(pathlib.Path(manifest).read_bytes())!=report.get('manifest_sha256'):raise ValueError('Manifest changed after balancing')
    rr=validate(manifest,0)
    counts=Counter((r['split'],r['label']) for r in rr)
    if any(counts[s,c]!=n for s,n in PROFILES[name].items() for c in LABELS):raise ValueError('Incorrect exact per-class split quota')
    if any(v>1 for v in Counter((r['split'],r['label'],r['group']) for r in rr).values()):raise ValueError('Incident quota violated')
    return rr
def main():
    p=argparse.ArgumentParser();p.add_argument('--manifest',required=True);p.add_argument('--out',required=True);p.add_argument('--profile',choices=['auto','full','balanced'],default='auto')
    a=p.parse_args();raise SystemExit(0 if prepare(a.manifest,a.out,a.profile) else 2)
if __name__=='__main__':main()
