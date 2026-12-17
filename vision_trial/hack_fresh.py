from make_supervised import *
from suite24 import sync_playwright,labels
import json
photos=read('hack/photos')
assert len(photos)==6
old=list(archive())+read('pending17')+read('screen17')+read('hack/training/data')+read('publisher_cases')+read('fresh_road')
old.extend(a for f in ('extended24','accept24') for r in read(f) for a in r['inputs'])
assert not {x['sha256'] for x in photos}&{x['sha256'] for x in old}
out=[]
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome')
 p=b.new_page(viewport=dict(width=375,height=740),has_touch=True,is_mobile=True)
 for r,k in zip(photos,['pothole','garbage','electricity','water','open_manhole','infrastructure']):
  im=decode(content(r));im.thumbnail((1200,1200))
  buf=io.BytesIO();im.save(buf,'JPEG',quality=92)
  p.goto('http://localhost:5174/register')
  with p.expect_response(lambda res:res.request.method=='POST' and res.url.endswith('/classify')) as call:
   p.locator('input[type=file]').set_input_files(dict(name='photo.jpg',mimeType='image/jpeg',buffer=buf.getvalue()))
  a=call.value.json();h=a['suggested_category']
  assert a['review_required']
  p.locator('.detection-issue').get_by_text(labels[h],exact=False).first.wait_for(timeout=5000)
  print(k,h,flush=True)
  out.append(dict(sha256=r['sha256'],expected=k,response=a))
 b.close()
Path('hack/fresh_results.json').write_text(json.dumps(out,indent=1))
