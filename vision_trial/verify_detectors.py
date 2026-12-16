from roadset import *
def score_det(result,truth,cut):
 assert result.keys()==truth.keys()
 boxes=sorted([(q[1],k,q[2:]) for k,r in result.items() for q in r['boxes'] if q[0] in ['D40','pothole'] and q[1]>=cut],reverse=True)
 total=sum(map(len,truth.values()));used=set();flags=[];negative_frames=set()
 for p,k,b in boxes:
  if not truth[k]:negative_frames.add(k)
  score,j=max([(iou(b,t),i) for i,t in enumerate(truth[k]) if (k,i) not in used]+[(0,-1)])
  flags.append(score>=.5)
  if score>=.5:used.add((k,j))
 t=len(used)
 tp=np.cumsum(flags);precision=tp/np.arange(1,len(flags)+1);recall=tp/total
 ap=np.mean([max(precision[recall>=a],default=0) for a in np.linspace(0,1,101)])
 return dict(true_positive=t,proposals=len(flags),ground_truth=total,false_positive=len(flags)-t,negative_frames=len(negative_frames),precision=t/len(flags) if flags else None,recall=t/total,ap50=float(ap))
def screen(a):
 classes=['pothole','garbage','electricity','water','open_manhole','infrastructure',None]
 cm=np.zeros((7,7),int)
 for x,y in zip(a,read('screen17')):
  assert x['id']==y['id']
  cm[classes.index(y['expected']),classes.index(x['result'])]+=1
 f1=2*np.diag(cm)/(cm.sum(0)+cm.sum(1))
 return dict(accuracy=cm.trace()/cm.sum(),macro_f1=f1[:6].mean(),f1=f1.tolist(),confusion=cm.tolist(),false_accept=1-cm[-1,-1]/cm[-1].sum())
if __name__=='__main__':
 truth={x['id']:x['boxes'] for x in read('fresh_road')}
 assert len(truth)==50 and sum(bool(g) for g in truth.values())==25
 classes=['road','nano','small','world','pothole','pothole_tile','owl','owl_tile']
 reports={}
 for k in classes:
  data=read('independent_'+k)
  r=read('boxes_'+k)['summary']
  assert r['n']==98
  proposals=score_det(data,truth,.01);operating=score_det(data,truth,.25)
  reports[k]=dict(performance=r,proposals=proposals,operating=operating)
  print(k,round(r['median_ms'],1),round(r['p95_ms'],1),round(r['peak_allocated']/2**20),round(r['max_sampled_rss']/2**20),proposals['true_positive'],proposals['proposals'],round(proposals['ap50'],4),operating['true_positive'],operating['proposals'])
 suite=read('detector_regression')
 assert len(suite)==60 and all(r['api'] and r['browser'] for r in suite)
 replay=read('hybrid_archive')['rows']
 assert len(replay)==207
 for r,b in zip(replay,read('audit_final')):
  assert r['id']==b['id'] and r['base']==b['now'] and r['reason']!='error'
  assert r['result']==b['now'] or r['result']==b['expected'],r
 development=read('hybrid_development')['rows']
 assert len(development)==54
 # Two additional sign and lamp controls were already scored in the 207-entry replay.
 by_id={r['id']:r for r in development}
 for n in ('n90','v6-10'):
  by_id['0-'+n]=dict(next(x for x in replay if x['id']==n),id='0-'+n)
 assert len(by_id)==56
 for b in suite:
  if b['case'] in (20,23):continue
  r=by_id[str(b['case'])+'-'+b['id']]
  assert r['id']==str(b['case'])+'-'+b['id'] and r['reason']!='error' and r['result']==b['observed'],r
 road=read('hybrid_road')['rows']
 assert len(road)==50 and all(r['reason']!='error' for r in road)
 binary=collections.Counter(('D40' if truth[x['id']] else 'noD40',str(x['result'])) for x in road)
 dev=read('hybrid_screen')['rows'][:80]
 assert len(dev)==80 and all(r['reason']!='error' for r in dev)
 print(binary,screen(dev))
 reports['hybrid']=dict(road={str(k):v for k,v in binary.items()},development=screen(dev),archive=207,live=60,offline_visual=56,release=False)
 oracle=read('oracle_diagnostic')
 assert len(oracle)==37 and all(x['evidence'] for x in oracle)
 assert len(read('publisher_cases'))==40
 assert [x['id'] for x in read('publisher_cases')]==[x['id'] for x in read('publisher_diagnostic')]
 reports['hybrid']['publisher']=dict(collections.Counter(x['expected']+' -> '+str(x['result']) for x in read('publisher_diagnostic')))
 reports['hybrid']['oracle_potholes']=sum(bool(x['found']) for x in oracle)
 for group in ('archive','screen','road','development'):
  block=read('hybrid_'+group)
  reports['hybrid'][group+'_runtime']=dict(**block['stats'],median_ms=float(np.median([x['ms'] for x in block['rows']])),region_checks=sum(bool(x['regions']) for x in block['rows']),changed=sum(x['base']!=x['result'] for x in block['rows']))
 Path('detector_results.json').write_text(json.dumps(reports,indent=2))
