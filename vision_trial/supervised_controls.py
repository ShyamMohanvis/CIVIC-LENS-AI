from make_supervised import *
p=read('supervised/pool')
def extra():
 # filter reserved hashes and near matches exactly as in the original review
 norm=rows('../classifier_v2/normalized.csv')
 protected=[r for r in norm if r['split']=='test']
 refs=[int(r['dhash'],16) for r in protected if r['dhash']]+[int(r['dh'],16) for r in p]
 old=list(archive())
 old.extend(a for f in ('extended24','accept24') for r in read(f) for a in r['inputs'])
 refs.extend(dh(content(r)) for r in old)
 rng=random.Random(408)
 rng.shuffle(norm)
 more=[];count=Counter();events={r['event'] for r in p}
 for r in norm:
  if r['split']!='train' or r['proposed_label'] or r['status']!='pending':continue
  k=r['source']
  if k not in ('QR4Change','RDD2022','IRDID') or count[k]>=24:continue
  if k=='RDD2022' and not r['id'].startswith('rdd:India'):continue
  key='India:'+str(int(r['id'].split('_')[-1])//130) if k=='RDD2022' else k+':'+Path(r['member']).stem
  if key in events:continue
  if not r['dhash'] or min((int(r['dhash'],16)^x).bit_count() for x in refs)<=8:continue
  raw=content(r);h=dh(raw)
  if min((h^x).bit_count() for x in refs)<=8:continue
  refs.append(h);events.add(key);count[k]+=1
  more.append(dict(sha256=r['sha256'],path=r['path'],source=k,url=r['url'],license=r['license'],event=key,author='',title=r['member'],dh=hex(h),bucket='candidate',id=r['id']))
 (D/'hard.json').write_text(json.dumps(more,indent=1))
 print(count)
 sheet=Image.new('RGB',(1120,9*122),'white');draw=ImageDraw.Draw(sheet)
 for i,r in enumerate(more):
  im=decode(content(r));im.thumbnail((139,106))
  x=i%8*140;y=i//8*122;sheet.paste(im,(x,y));draw.text((x,y+105),str(i),fill='black')
 sheet.save(D/'sheethard.jpg',quality=94)
extra()
