from prepare import *
terms='fallen lamp post|damaged street lamp|street lamp knocked down|knocked over lamppost|knocked down lamppost|broken lamp post|farola rota|farola caída|Laterne umgefahren|lampadaire renversé|downed streetlight|broken light pole|collapsed lamp post|light pole down|broken lamppost|water main geyser|water main explosion|ruptured water main|burst watermain|water pipe rupture|hydrant geyser|water main gushing|fuga de agua calle|canalisation éclatée|Rohrbruch Straße|waterleiding gesprongen|burst mains street|aqueduct rupture|open sewer manhole|manhole uncovered|missing drain lid|stolen manhole cover|open sewer pit|bouche égout ouverte|alcantarilla sin tapa|pozo sin tapa|olho de visita sem tampa|offener Kanaldeckel|broken stairway public|collapsed sidewalk|broken pavement sidewalk|destroyed footpath|collapsed retaining wall street|rubbish dumped alley|illegal rubbish dumping|trash piled sidewalk|overflowing dumpster street|garbage bags sidewalk|fly tipping rubbish heap'.split('|')
stats=collections.Counter()
for i,t in enumerate(terms):
 p=P('queries')/('focus'+str(i)+'.json')
 try:
  guard(80000000)
  if not p.exists():
   r=session().get('https://api.openverse.org/v1/images/',params=dict(q=t,license='by,by-sa,cc0',source='flickr'),timeout=12)
   if r.status_code==429:print('rate limited');break
   r.raise_for_status();save(p,r.json()['results'])
  jobs=[x for x in read(p) if x.get('width') and x['width']>=320 and (not x.get('filesize') or x['filesize']<=6000000)]
  with cf.ThreadPoolExecutor(3) as ex:stats.update(ex.map(fetch,jobs[:10]))
 except Exception as e:stats[str(e)[:32]]+=1
 print(i,t,stats,flush=True);save('focus_stats.json',stats)
