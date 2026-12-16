from roadset import *
exec(open('measure_dev.py').read().split('for p in')[0])
label={'pothole':'pothole','D40':'pothole','street lamp':'electricity','manhole':'open_manhole','garbage':'garbage','water leak':'water','broken sidewalk':'infrastructure','damaged wall':'infrastructure'}
def report():
 for p in sorted(Path().glob('boxes_*.json')):
  a=read(p.stem);res=a['results'];s=a['summary']
  stats=measure(res,gt)
  covered=collections.Counter()
  for r in read('screen17'):
   props={label.get(q[0]) for q in res[r['id']]['boxes'] if q[1]>=.1}
   if r['expected'] and r['expected'] in props:covered[r['expected']]+=1
   if not r['expected'] and props-{None}:covered['negative']+=1
  print(s['model'],round(s['median_ms']),round(s['p95_ms']),stats['hits50'],stats['hits25'],dict(covered))
if __name__=='__main__':report()
