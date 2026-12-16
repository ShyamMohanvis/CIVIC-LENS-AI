"""Blind exports plus source and incident adjudication. No inference during review."""
import argparse,csv,json,hashlib
from pathlib import Path
from make_supervised import archive, content, dh, read, rows
ROOT=Path(__file__).resolve().parent
FOLDER=ROOT/'supervised'/'review'
LABELS=('pothole','garbage','electricity','water','open_manhole','infrastructure','background')
FIELDS='code source source_reference provisional_group event_id event_evidence rights_evidence disjoint_evidence coordinator disposition adjudication reason'.split()
def check(ok,msg):
    if not ok:raise ValueError(msg)
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def source():
    check(digest(ROOT/'pending17.json')=='d8c59ddb203d29f6b5870fb06ad2e3d062c4fee103f45987b4aa0530569205d0','candidate list changed')
    pool=read('pending17')
    by_id={r['sha256'][:20]:r for r in pool}
    check(len(by_id)==len(pool)==40,'duplicate candidates')
    return by_id
def prepare():
    FOLDER.mkdir(parents=True,exist_ok=True)
    with (FOLDER/'coordinator.csv').open('x',newline='',encoding='utf-8-sig') as f:
        out=csv.DictWriter(f,fieldnames=FIELDS)
        out.writeheader()
        for key,r in source().items():
            out.writerow(dict(code=key,source=r['source'],source_reference=r['url'] or r['id'],provisional_group=r['group']))
def unique(pairs):
    check(len(pairs)==len(dict(pairs)),'duplicate JSON keys')
    return dict(pairs)
def load(name):
    path=FOLDER/name
    check(path.is_file(),'missing '+name)
    return json.loads(path.read_text(encoding='utf-8-sig'),object_pairs_hook=unique)
def answers(obj,codes):
    ident=obj['reviewer'].strip().casefold()
    a=obj['answers']
    check(ident and set(a)==set(codes),'missing reviewer or inconsistent coverage')
    check(all(x in (*LABELS,'uncertain') for x in a.values()),'invalid label')
    return ident,a
def check_events():
    pool=source()
    who,a=answers(load('A.json'),pool)
    other,b=answers(load('B.json'),pool)
    check(who!=other,'same reviewer')
    co=rows(FOLDER/'coordinator.csv')
    check(len(co)==len(pool) and {x['code'] for x in co}==set(pool),'coordinator coverage mismatch')
    dev=read('supervised_expanded')
    prev=list(archive())+dev+read('screen17')+read('publisher_cases')
    prev.extend(z for f in ('extended24','accept24') for row in read(f) for z in row['inputs'])
    lookup={r['sha256']:r for r in rows('../classifier_v2/normalized.csv')}
    prev.extend(lookup[x['sha256']] for x in read('fresh_road'))
    prev.extend({'sha256':digest(Path(x['path'])),'path':x['path']} for x in read('../product_qa/events'))
    old={r['sha256'] for r in prev}
    prior_events={str(r.get('event') or r.get('group') or '').strip().casefold() for r in prev}
    refs=[dh(content(r)) for r in prev]
    blocked=[];accepted=[]
    for row in co:
        key=row['code'];r=pool[key]
        coord=row['coordinator'].strip().casefold()
        check(coord and coord not in (who,other),'separate coordinator required')
        if row['disposition']=='exclude':
            check(row['reason'].strip(),key+' missing exclusion reason')
            blocked.append([key,row['reason']]);continue
        check(row['disposition']=='include' and all(row[k].strip() for k in ('event_id','event_evidence','rights_evidence','disjoint_evidence')),key+' missing event, independence or rights review')
        label=a[key]
        if label!=b[key] or label=='uncertain':
            label=row['adjudication']
            check(label in LABELS and row['reason'].strip(),key+' unresolved label')
        else:check(not row['adjudication'] or row['adjudication']==label,key+' silent override')
        event=row['event_id'].strip().casefold()
        check(event not in prior_events and event!=key and event!=r['sha256'],key+' event collision or photo used as incident')
        check(r['sha256'] not in old,key+' exact overlap')
        h=dh(content(r))
        check(min((h^x).bit_count() for x in refs)>8,key+' perceptual overlap')
        refs.append(h);prior_events.add(event);old.add(r['sha256'])
        accepted.append(dict(code=key,sha256=r['sha256'],event=event,label=label))
    check(set(x['label'] for x in accepted)==set(LABELS),'missing category or background')
    files=[FOLDER/f for f in ('A.json','B.json','coordinator.csv')]+[ROOT/'supervised_lock.json',ROOT/'pending17.json']
    return dict(accepted=accepted,excluded=blocked,inputs={f.name:digest(f) for f in files})
def freeze():
    checked=check_events()
    with (FOLDER/'frozen.json').open('x') as f:json.dump(checked,f,indent=2)
def score():
    frozen=load('frozen.json')
    check(frozen==check_events(),'review or model changed')
    check(not (FOLDER/'acceptance.json').exists(),'already evaluated')
    from supervised_model import metrics
    from supervised_shadow import Shadow
    from worker import load as load_worker,predict
    cfg,models=load_worker()
    shadow=Shadow(models['clip'])
    pool=source()
    output=[];true=[];pred=[]
    for x in frozen['accepted']:
        resp=predict(content(pool[x['code']]),cfg,models,shadow=shadow)
        result=resp.get('shadow',{})
        check((result and 'error' not in result) or resp.get('error_code')=='image_quality','inference failure')
        true.append(LABELS.index(x['label']))
        pred.append(LABELS.index(result.get('decision') or 'background'))
        output.append(dict(code=x['code'],result=result,quality_rejected=not result))
    m=metrics(true,pred)
    passed=m['accuracy']>=.9 and m['macro_f1']>=.85 and min(m['f1'][k] for k in LABELS[:6])>=.8 and m['background_false_accept']<=.05
    with (FOLDER/'acceptance.json').open('x') as f:
        json.dump(dict(metrics=m,point_targets_met=passed,approved=False,rows=output,frozen=digest(FOLDER/'frozen.json')),f,indent=2)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['prepare','freeze','score'])
    action=parser.parse_args().action
    try:dict(prepare=prepare,freeze=freeze,score=score)[action]()
    except ValueError as e:raise SystemExit(str(e))
