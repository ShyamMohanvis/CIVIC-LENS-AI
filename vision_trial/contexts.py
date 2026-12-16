from worker import *
prompts=[
['a broken street lamp with jagged pieces of shattered glass sticking out','a smashed globe on a lamp post with shards of white glass remaining','the shattered glass shade of a municipal streetlight'],
['two intact globe lights on a decorative streetlamp','an undamaged globe on a street lighting pole','a normal outdoor lamp with an intact frosted glass shade'],
['a road warning sign with a symbol of a pothole','a triangular traffic warning sign on a pole','a street sign with words on it'],
['a damaged asphalt road with a pothole filled with loose stones','a rough pothole with crumbling asphalt and gravel','a hole in the road filled with debris and loose rocks'],
['a round metal manhole lid fitted in the road','a sealed circular cast iron utility cover in asphalt','a closed iron sewer lid with a keyhole'],
['an open manhole exposing a dark shaft','a deep black circular opening in the street with the cover removed','a hole in the sidewalk where the manhole lid is missing'],
['a patched asphalt road with tar repairs','an intact asphalt surface or flat gravel road','a rain puddle on the street'],
['a wooden utility pole with overhead electrical power lines','an electricity distribution pole with wires on both sides','a telephone pole supporting wires'],
['a street lighting pole with a lamp head on an arm','a streetlight pole with a light fixture','a lamp post supporting a broken street lamp'],
['a pile of discarded rubbish and refuse bags','a trash can overflowing with garbage','litter dumped by a road'],
['a clean empty trash bin','a stack of ordinary building materials','a neatly organized recycling station'],
['water spraying in a jet from a damaged pipe','a broken hydrant leaking water','water gushing from a ruptured water main'],
['an intact dry pipe','a closed hydrant or water valve','a decorative water fountain'],
['a damaged public staircase with broken steps','a collapsed public wall with masonry rubble','a damaged public sidewalk with broken concrete slabs'],
['an intact public staircase','an intact masonry wall','a normal paved walkway']]
if __name__=='__main__':
 import open_clip,mobileclip
 for name in weights:
  assert digest(v3/(name+'.pt'))==weights[name]
  if name=='clip':
   m=open_clip.load_openai_model(str(v3/'clip.pt'),device='cpu',precision='fp32').eval()
   tok=open_clip.get_tokenizer('ViT-B-32')
  else:
   m,_,_=mobileclip.create_model_and_transforms('mobileclip_s0',pretrained=str(v3/'mobile.pt'))
   m.eval()
   tok=mobileclip.get_tokenizer('mobileclip_s0')
  with torch.inference_mode():
   tokens=tok(['a photograph of '+s for g in prompts for s in g])
   np.save('context24_'+name+'.npy',torch.cat([torch.nn.functional.normalize(m.encode_text(t).float()) for t in tokens.split(8)]).numpy())
  del m
