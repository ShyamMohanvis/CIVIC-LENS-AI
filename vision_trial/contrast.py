from worker import *
from photos24 import payload
import open_clip
groups=[
['a street lamp with the glass cover hanging open underneath the glowing light','a streetlight luminaire with a loose cover dangling from the lamp','a broken street lamp lens hanging from a hinge'],
['a normal streetlight shining in the dark','a decorative hanging lantern in working order','a street light with an intact lens and housing'],
['a fallen lamp post lying on the ground along the sidewalk','a street light ripped out of the ground with its metal pole lying flat','a knocked down lamp post on the side of a city street'],
['a utility pole with power lines','a broken electrical distribution pole leaning into the road','a leaning telephone pole carrying overhead wires','a wooden electric pole with multiple cables and a transformer'],
['a hydrant spraying a stream of water onto grass','a leaking outdoor pipe with water pouring out','a burst water main with water gushing through the asphalt','a water pipe joint dripping onto the ground'],
['a garden sprinkler watering grass','a dry pipe fitting','a normal closed hydrant by a path','a fountain in a park','a wet road with rain puddles'],
['an open manhole with its round lid removed and lying next to the opening','a circular open manhole and a heavy cast iron cover lying beside it','a dark open hole beside a round sewer lid'],
['a round metal manhole cover in the pavement','a decorative manhole cover','a closed road drain','a round shadow on the pavement'],
['a partially collapsed brick building with a destroyed wall','a masonry building with a large part of the facade missing','a partially demolished building with exposed brick walls and rubble','a ruined building with a collapsed roof and walls'],
['an intact brick building on a street','the unbroken wall of a building','a construction site with scaffolding','a normal street scene with houses']]
if __name__=='__main__':
 assert digest(v3/'clip.pt')==weights['clip']
 m=open_clip.load_openai_model(str(v3/'clip.pt'),device='cpu',precision='fp32').eval()
 with torch.inference_mode():
  tokens=open_clip.get_tokenizer('ViT-B-32')(['a photograph of '+p for g in groups for p in g])
  np.save('contrast.npy',torch.cat([torch.nn.functional.normalize(m.encode_text(t).float()) for t in tokens.split(8)]).numpy())
 del m
