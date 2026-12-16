from roadset import *
with zipfile.ZipFile(archive) as z:
 rec=records();gt={x['id']:boxes(z,rec[x['id']]) for x in read('screen17') if x['source']=='RDD2022'}
for p in Path().glob('boxes_*.json'):
 model=read(p.stem);s=model['summary']
 print(s['model'],round(s['median_ms'],1),round(s['p95_ms'],1),round(s['peak_reserved']/2**20),measure(model['results'],gt))
