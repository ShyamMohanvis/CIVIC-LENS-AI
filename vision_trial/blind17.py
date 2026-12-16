from screen17 import *
import base64
cases=json.load(open('pending17.json'))
assert len(cases)==40 and not {r['sha256'] for r in cases}.intersection(r['sha256'] for r in json.load(open('screen17.json')))
photos=[]
for r in cases:
 im=ImageOps.exif_transpose(Image.open(io.BytesIO(content(r)))).convert('RGB')
 im.thumbnail((1200,1200))
 buf=io.BytesIO();im.save(buf,'JPEG',quality=92,exif=b'')
 photos.append([r['sha256'][:20],base64.b64encode(buf.getvalue()).decode()])
html="""<!doctype html><meta charset=utf-8><title>Civic Lens · Independent review</title>
<style>body{font:17px system-ui;max-width:850px;margin:auto;background:#eef6f6;color:#143445}img{display:block;max-height:54vh;max-width:100%;margin:12px auto}button,input,select{font:inherit;padding:8px;margin:4px}button{background:#005b56;color:white;border:0}p{line-height:1.45}</style>
<h2>Independent photo review</h2>
<p>Review alone. Choose the main visible issue. Use uncertain if several defects are equally prominent or a fault cannot be verified. Use background for no visible issue. Do not infer a fault from an object alone. A coordinator must verify incident identity separately.</p>
<label>Reviewer code <input id=who></label><span id=count></span><img id=pic>
<button id=prev>Back</button><select id=label><option value="">Choose a label</option><option>pothole</option><option>garbage</option><option value=electricity>broken streetlight</option><option value=water>active water leakage</option><option>open_manhole</option><option value=infrastructure>damaged infrastructure</option><option>background</option><option>uncertain</option></select>
<button id=next>Next</button><button id=save>Export review</button><p>Local only. Keep the tab open until export. Save the JSON on D:. No uploads.</p>
<script>
const a=PHOTOS,answers={};let i=0;
function show(){pic.src='data:image/jpeg;base64,'+a[i][1];label.value=answers[a[i][0]]||'';count.textContent=(i+1)+' / '+a.length}
label.onchange=()=>answers[a[i][0]]=label.value;
prev.onclick=()=>{i=Math.max(i-1,0);show()};
next.onclick=()=>{if(label.value){i=Math.min(i+1,a.length-1);show()}};
save.onclick=()=>{if(!who.value.trim()||a.some(([k])=>!answers[k]))return alert('Complete all labels and reviewer code first.');
const link=document.createElement('a');link.href=URL.createObjectURL(new Blob([JSON.stringify({reviewer:who.value.trim(),answers})],{type:'application/json'}));link.download='review.json';link.click()};show()
</script>"""
Path('blind-review17.html').write_text(html.replace('PHOTOS',json.dumps(photos)),encoding='utf8')
