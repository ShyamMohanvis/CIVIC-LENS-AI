from prepare import *
t=read('taco.json');counts=collections.Counter(x['image_id']for x in t['annotations'])
jobs=sorted([x for x in t['images']if x['license']=='CC' and counts[x['id']]>=4],key=lambda x:-counts[x['id']])
def check(x):
 photo=P(x['flickr_url']).stem
 r=requests.get('https://www.flickr.com/photo.gne',params={'id':photo},timeout=10)
 s=html.unescape(r.text.replace('\\/','/'))
 print(r.status_code,r.url,len(s),re.findall(r'"license"\s*:\s*"([^"]+)"',s)[:1],re.findall(r'<meta property="og:image" content="([^"]+)"',s)[:1])
if __name__=='__main__':print(len(jobs));check(jobs[0])
