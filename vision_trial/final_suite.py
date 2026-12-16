import suite24 as suite
from photos24 import *
suite.cfg=hashlib.sha256(Path('trial.json').read_bytes()).hexdigest()
assert requests.get('http://127.0.0.1:5074/health',timeout=5).json()['visionTrial']=='ready'
extra=json.load(open('accept24.json'))
for n in ('n90','v6-10'):
 extra.append(record(0,n,'-',[photo(n)]))
base=json.load(open('extended24.json'))
assert len(base)==51
out=Path(sys.argv[1]+'.json')
assert not out.exists()
sys.exit(bool(suite.run(extra+base,out)))
