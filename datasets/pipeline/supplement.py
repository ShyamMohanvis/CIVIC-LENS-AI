from export import *
guard()
a=[json.loads(s) for s in P('dataset_manifest.jsonl').read_text().splitlines()]
u=[x for x in a if x['source']=='UAVVaste' and x['split']=='hold']
assert not any(x['source']=='UAVVaste' and x['split']!='hold' and x['annotation_status']!='human-verified' for x in a)
root=P('aux_litter')/hashb(json.dumps(u,sort_keys=True).encode())[:16]
n=0
for x in u:
 h=x['sha256'];q=root/'images/train'/(h+'.jpg');link(x['path'],q)
 assert hashb(q.read_bytes())==x['export_sha256']
 lines=[]
 for k,*b in x['litter_boxes']:
  assert k==1
  lines.append('0 '+' '.join(map(str,box(*b))))
 t=root/'labels/train'/(h+'.txt');t.parent.mkdir(parents=True,exist_ok=True)
 t.write_text('\n'.join(lines)+'\n')
 assert lines and len(yolo(t.read_text(),{0:'garbage'}))==len(lines)
 n+=len(lines)
 x.update(path=str(q),category='rubbish_object',annotation_status='publisher-box-only',split='train',boxes=[[0,*b] for k,*b in x['litter_boxes']])
if u:
 table(root/'manifest.csv',u)
 (root/'data.yaml').write_text('path: '+root.resolve().as_posix()+'\ntrain: images/train\nval: null\nnames: [rubbish]\n')
 assert len(list(root.rglob('*.jpg')))==len(u)
audit=read('quality_audit.json')
base={read(z)['sha256'] for d in ('objects','downloads') for z in P(d).glob('*.json')}|{z.name for z in P('chambers').iterdir() if len(z.name)==64}|{read(z)['original_sha'] for z in P('footpaths').glob('*.json')}|{hashb(P('0125c08e.jpeg').read_bytes())}
extra={'SDNET2018_tiles':[hashb(z.read_bytes())for z in P('concrete').rglob('*.jpg')],'UAVVaste':[read(z)['sha256']for z in P('litter').glob('*.json')],'community_quarantine':[hashb(z.read_bytes())for z in P('community').glob('*.jpg')]}
extra.update({k:[hashb(z.read_bytes()) for z in P(k).glob('*.jpg')] for k in ('cubeai','deeppratap')})
extra['structures']=[read(z)['sha256'] for z in P('structures').glob('*.json')]
extra['TACO']=[hashb(p.read_bytes())for p in P('street_litter').glob('*.jpg')]
audit['all_cached_files']=audit['new_photo_files_at_export']+sum(map(len,extra.values()))
audit['distinct_cached_originals']=len(base.union(*extra.values()))
audit['supplementary_caches']={k:len(v)for k,v in extra.items()}
audit['auxiliary_litter']=dict(images=len(u),boxes=n,root=str(root),scope='Detection only. Also in classification hold. Never add to complaint totals.')
audit['training_excluding_tiles']=audit['accepted']-audit['additional_training_basis'].get('SDNET2018',0)
audit['per_category_gap']=sum(max(0,t-audit['accepted_by_category'].get(k,0))for k,t in TARGET.items())
audit['open_images_v7_files']=sum(read(p).get('version')==7 for p in P('objects').glob('*.json'))
save('quality_audit.json',audit)
reg=read('source_registry.json')
reg['additional_sources']={
 'SDNET2018':['https://digitalcommons.usu.edu/all_datasets/48/','CC BY 4.0','Kaggle mirror aniruddhsharma/structural-defects-network-concrete-crack-images. Pavement and wall detail tiles only.'],
 'UAVVaste':['https://zenodo.org/records/8214061','CC BY 4.0','Publisher train only. Original COCO rubbish ID 0 in auxiliary YOLO.'],
 'OpenImagesV7':['https://storage.googleapis.com/openimages/web/index.html','CC BY 2.0 per selected row','Object labels do not establish damage.'],
 'UrbanCommunity':['https://www.kaggle.com/datasets/rajeevpaudel1/urban-community-issues','Quarantined. Stock identifiers conflict with blanket CC0 listing.'],
 'UrbanVisualPollution':['https://www.kaggle.com/datasets/abhranta/urban-visual-pollution-dataset','One bad streetlight box outside frame. Excluded.'],
 'Openverse':['https://api.openverse.org/v1/images/','Additional Flickr results checked against individual source pages. See licensing_manifest.csv.']}
reg['additional_sources'].update({
'TACO':['https://github.com/pedropro/TACO','Flickr CC BY or CC BY-SA or CC0 checked individually. Object annotations require visual scene verification.'],
'Structure':['https://doi.org/10.17632/9t3y6hhddk.1','CC BY 4.0','XML damage class plus visual review. Structure detail, no proof of public ownership.'],
'Hatch':['https://www.kaggle.com/datasets/deeppratap/manhole-detection','Upstream school-kvcpg CC BY 4.0 per data.yaml. ID 1 only.'],
'CubeAI':['https://www.kaggle.com/datasets/cubeai/manhole-for-yolov8','Hold. Mixed stock imagery, illustrations and unclear original ownership.'],
'IRDID':['https://github.com/ahs695/Indian-Road-Damage-Infrastructure-Dataset','Metadata lists Getty and newspapers. No per-image reuse evidence.'],
'RoadIssues':['https://huggingface.co/datasets/Programmer-RD-AI/road-issues-detection-dataset','Aggregate CC0 conflicts with original author restrictions for domestic-trash-garbage-dataset.'],
'RahmanBroken':['https://doi.org/10.17632/7zzcmv2wz7.1','CC BY 4.0','Only visually exposed chamber candidates from Broken.']
})
save('source_registry.json',reg)
print(audit['supplementary_caches'],audit['auxiliary_litter'])
