from make_supervised import *
import shutil
s=read('supervised_expanded')
norm=rows('../classifier_v2/normalized.csv')
old=list(archive())+s+read('pending17')+read('screen17')+read('publisher_cases')
old.extend(x for f in ('extended24','accept24') for r in read(f) for x in r['inputs'])
refs=[dh(content(r)) for r in old]+[int(r['dhash'],16) for r in norm if r['split']=='test' and r['dhash']]
used={x['sha256'] for x in old+read('fresh_road')+rows('../classifier_v3/review.csv')}
rdd={x['image_sha256']:x for x in rows('../classifier_v2/manifests/rdd_manifest.csv')}
random.Random(913).shuffle(norm)
out=[];counts=Counter();z=zipfile.ZipFile('../../CivicLensAI_Fresh_Research_913/work/data/India.zip')
for r in norm:
 if r['split']!='train' or r['status']!='pending' or r['sha256'] in used:continue
 k=r['source']
 if k not in ['QR4Change','RDD2022'] or not r['proposed_label'] or counts[k]>=500:continue
 if k=='RDD2022' and not r['id'].startswith('rdd:India'):continue
 h=int(r['dhash'],16)
 if any((h^v).bit_count()<=8 for v in refs):continue
 raw=content(r);h=dh(raw)
 if any((h^v).bit_count()<=8 for v in refs):continue
 assert shutil.disk_usage('.').free>11200000000
 im=decode(raw)
 if k=='RDD2022':
  bb=boxes(z,rdd[r['sha256']])
  a,b,c,d=max(bb,key=lambda x:(x[2]-x[0])*(x[3]-x[1]))
  if min(c-a,d-b)<15:continue
  u=max(c-a,d-b)*2
  im=im.crop((max(0,(a+c-u)//2),max(0,(b+d-u)//2),min(im.width,(a+c+u)//2),min(im.height,(b+d+u)//2)))
  r['crop_boxes']=bb
 im.thumbnail((384,384))
 p=Path('hack')/(r['sha256']+'.jpg');im.save(p,quality=90)
 r.update(event=r['id'],label=mapping[r['proposed_label']],review='publisher only',cache=str(p))
 out.append(r);refs.append(h);counts[k]+=1
 if len(out)%100==0:print(counts,flush=True)
Path('hack/publisher.json').write_text(json.dumps(out))
print(counts)
