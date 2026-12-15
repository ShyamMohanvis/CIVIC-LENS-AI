"""Make a local, blind annotation page. Require two separate returns for reconciliation."""
from pathlib import Path
import csv,json,sys,base64,hashlib
root=Path(__file__).resolve().parent
photos=[r['photo'] for r in csv.DictReader((root/'blind.csv').open())]
labels=json.loads((root/'benchmark.json').read_text())['labels']
assert len(photos)==len(set(photos))==35
if len(sys.argv)==1:
 page="""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
 <title>Civic Lens evidence review</title><style>
 body{max-width:700px;margin:auto;padding:18px;font:17px/1.5 system-ui;color:#153441;background:#f6fafa}
 select,button,input{font:inherit;max-width:100%;padding:9px}button{background:#165858;color:white;border:0;border-radius:8px}
 img{display:block;width:100%;height:45vh;object-fit:contain;background:#122534;margin:12px 0}
 </style><h2>Civic Lens · Independent image review</h2>
 <p>Use a reviewer code. Work alone, without model predictions. Choose the clearest visible fault. Use unknown for a clear background or intact asset. Choose uncertain for multiple issues, occlusion or weak evidence.</p>
 <details><summary>Label guide</summary>Only mark a streetlight if damage or malfunction is visible. Darkness alone is insufficient. A puddle does not establish a leak. An open manhole requires an exposed access opening. A road cavity needs a visible depression. Use damaged infrastructure for other clear structural faults. Garbage requires actual waste accumulation.</details>
 <label>Reviewer code <input id=who maxlength=40></label>
 <div id=progress></div><img id=photo alt="Unlabelled local image">
 <select id=category aria-label="Category"></select>
 <p><button id=prev>Previous</button> <button id=next>Next</button> <button id=save>Export ratings</button></p>
 <script>const images=IMAGES,options=OPTIONS,ids=Object.keys(images);
 const el=id=>document.getElementById(id);
 let index=0,answers={};
 for(const name of ['',...options,'uncertain'])el('category').add(new Option(name.replaceAll('_',' ')||'Choose category',name));
 function show(){el('photo').src=images[ids[index]];el('category').value=answers[ids[index]]||'';
 el('progress').textContent=(index+1)+' of '+ids.length+' · '+Object.values(answers).filter(Boolean).length+' rated'}
 el('prev').onclick=()=>{index=Math.max(0,index-1);show()};
 el('next').onclick=()=>{index=Math.min(ids.length-1,index+1);show()};
 el('category').onchange=()=>{answers[ids[index]]=el('category').value;show()};
 el('save').onclick=()=>{const reviewer=el('who').value.trim();if(!reviewer||ids.some(id=>!answers[id]))return alert('Provide reviewer code and rate all photos.');
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify({reviewer,answers})],{type:'application/json'}));a.download='review-'+reviewer+'.json';a.click();URL.revokeObjectURL(a.href)};show()</script>"""
 images={k:'data:image/jpeg;base64,'+base64.b64encode((root/k).read_bytes()).decode() for k in photos}
 (root/'review.html').write_text(page.replace('IMAGES',json.dumps(images)).replace('OPTIONS',json.dumps(labels)),encoding='utf8')
else:
 assert len(sys.argv)==3
 a,b=[json.loads(Path(f).read_text(encoding='utf8')) for f in sys.argv[1:]]
 assert a['reviewer'].strip().casefold()!=b['reviewer'].strip().casefold()
 for x in (a,b):
  assert x['reviewer'].strip() and set(x['answers'])==set(photos)
  assert set(x['answers'].values())<=set(labels+['uncertain'])
 result={}
 for k in photos:
  l,r=a['answers'][k],b['answers'][k]
  result[k]=dict(label=l if l==r and l!='uncertain' else None,requires_adjudication=l!=r or l=='uncertain')
 (root/'reconciled.json').write_text(json.dumps(result,indent=2))
