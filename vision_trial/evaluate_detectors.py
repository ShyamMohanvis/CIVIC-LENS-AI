from detector_bench import *
from roadset import fresh
from tiled import tiles
def evaluate(name):
 tile=name.endswith('_tile')
 core=name.removesuffix('_tile')
 assert digest(weights[core])==read('boxes_'+name)['summary']['weight_sha']
 gc.collect();torch.cuda.empty_cache()
 f=load(core)
 if tile:f=tiles(f)
 results={}
 with torch.inference_mode():
  for n,raw in fresh():
   im=ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert('RGB')
   results[n]=dict(boxes=f(im))
 Path('independent_'+name+'.json').write_text(json.dumps(results))
 print(name,len(results),flush=True)
for n in sys.argv[1:]:evaluate(n)
