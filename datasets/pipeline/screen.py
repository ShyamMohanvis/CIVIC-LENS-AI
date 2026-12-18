from prepare import *
import vision
def features(rows):
 ids=[x['sha256'] for x in rows];cfg=read(V/'trial.json')
 refs=sorted(set(x['sha256'] for x in read(V/'hack/replay.json')['cases']+read(V/'screen17.json')))
 results=[]
 for name in ['clip','mobile']:
  cache=P('features')/(name+'.npz')
  prev={}
  if cache.exists():
   with np.load(cache) as a:prev=dict(zip(a['keys'],a['vec']))
  def get(h):
   if h not in prev:prev[h]=np.load(P('features')/name/(h+'.npy'),allow_pickle=False)
   return prev[h]
  with cf.ThreadPoolExecutor(5) as ex:vec=np.stack(list(ex.map(get,refs+ids)))
  tmp=cache.with_suffix('.tmp.npz');np.savez(tmp,keys=list(prev),vec=np.stack(list(prev.values())));tmp.replace(cache)

  assert np.isfinite(vec).all()
  results.append(vec[len(refs):]@vec.T)
  args=cfg[name];s=vision.scores(vec[len(refs):],np.load(V/(name+'_text.npy')),args['expanded'],args['alpha'])-args['offset']
  for x,v in zip(rows,s):
   j=int(v.argmax());x[name]=C[j];x[name+'_margin']=round(float(v[j]-np.sort(v)[-2]),5)
   x[name+'_clear']=bool(v[j]>=args['floor'] and x[name+'_margin']>=args['margin'])
 return len(refs),results
def reject(x,reason):
 x.update(reason=reason,annotation_status='rejected',split='hold')
def screen():
 a=read('stage.json')
 a.sort(key=lambda r:(r['annotation_status']!='publisher',r['source'],r['sha256']))
 offset,(c,m)=features(a)
 kept=[];hashes=[];out=[];bad=read('reject.json')
 for i,x in enumerate(a):
  h=int(x['perceptual_hash'],16)
  if any((h^j).bit_count()<=8 for j in hashes):
   reject(x,'near duplicate dHash');bad.append(x);continue
  j=np.flatnonzero(((c[i]>.951)&(m[i]>.937)) | (c[i]>.986) | (m[i]>.989))
  if any(z<offset or z in kept for z in j):
   reject(x,'embedding duplicate screen');bad.append(x);continue
  k=x['category'];u=x['clip'];v=x['mobile']
  if not k:x['category']=u if u==v else 'uncertain'
  x['review_reason']=''
  if x['source']=='RDD-negative' and x['annotation_status']=='publisher-negative+visual':
   if any(x[t]!='background' and x[t+'_clear'] for t in ('clip','mobile')):x['review_reason']='Conflict on screened road negative'
   else:x['split']='train'
  elif x['annotation_status']=='publisher':
   if x['source']=='UAVVaste':x['review_reason']='Object-level litter only. No complaint label.'
   elif x['source']=='Hatch' or (x['source']=='Rahman' and x.get('member','').startswith('Broken_')):x['split']='train'
   elif k in ('garbage','open_manhole') and k not in (u,v):x['review_reason']='publisher disagreement'
   elif k=='infrastructure' and x.get('severity')=='low':x['review_reason']='verify minor damage'
   elif x['source']=='RDD2022' and max(b[3]*b[4] for b in x['boxes'])<.0003:x['review_reason']='verify tiny box'
   else:x['split']='train'
  else:
   x['review_reason']='needs visual confirmation'
   if x['source']=='Openverse' and u==v=='background' and not (x['clip_clear'] or x['mobile_clear']):x['category']='uncertain'
  out.append(x);hashes.append(h);kept.append(i+offset)
 save('screened.json',out);save('excluded.json',bad)
 print(collections.Counter((x['category'],x['split']) for x in out))
 print(collections.Counter(x['reason'] for x in bad))
def sheets():
 from PIL import ImageDraw
 a=read('screened.json')
 for k in C+['uncertain']:
  items=[r for r in a if r['category']==k]
  items.sort(key=lambda r:(r['split']!='train',r['source']!='Openverse',-r['clip_margin']))
  for idx in range(0,min(90,len(items)),45):
   sheet=Image.new('RGB',(990,620),'white')
   for j,x in enumerate(items[idx:idx+45]):
    im=Image.open(x['path']);im.draft('RGB',(110,110));im.thumbnail((109,105))
    xx=j%9*110;yy=j//9*124;sheet.paste(im,(xx,yy));ImageDraw.Draw(sheet).text((xx,yy+105),x['sha256'][:7],fill='black')
   sheet.save(k+str(idx)+'.jpg',quality=88)
if __name__=='__main__':screen();sheets()
