from acquire import *
import csv
def main():
 a=json.loads(P('7zzcmv2wz7.meta').read_bytes())
 held={r['sha256'] for r in csv.DictReader(open(V.parent/'classifier_v2/manifests/manhole_manifest.csv')) if r['split']!='train'}
 P('chambers').mkdir(exist_ok=True)
 def one(r):
  meta=r['content_details'];sha=meta['sha256_hash'];dest=P('chambers')/sha
  if sha in held or meta['size']>6000000:return 'held'
  if dest.exists() and hashlib.sha256(dest.read_bytes()).hexdigest()==sha:return 'cached'
  for _ in range(2):
   try:
    guard(meta['size'])
    with session().get(meta['download_url'],timeout=14,stream=True,allow_redirects=False) as res:
     url=res.headers.get('Location','')
     if not url.startswith('https://') or not urlparse(url).hostname.endswith('.amazonaws.com'):return 'redirect'
    download(url,dest)
    if dest.stat().st_size==meta['size'] and hashlib.sha256(dest.read_bytes()).hexdigest()==sha:return 'ok'
    dest.unlink()
   except Exception as e:err=str(e)[:40]
  return 'failed'
 from collections import Counter
 jobs=[r for kind,cap in [('Uncovered_',161),('Good_',185)] for r in [i for i in a['files'] if i['filename'].startswith(kind)][:cap]]
 stats=Counter()
 with cf.ThreadPoolExecutor(6) as ex:
  for x in ex.map(one,jobs):
   stats[x]+=1;save('chamber_progress.json',stats)
 print(stats)
if __name__=='__main__':main()
