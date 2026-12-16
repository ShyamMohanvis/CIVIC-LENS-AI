from worker import *
import mobileclip,open_clip
phrases=['water pouring out of a leaking fire hydrant','a jet of water spraying from a broken hydrant outlet','water gushing from a leaking outdoor water valve','a burst irrigation pipe flooding the ground','a dry fire hydrant in a field','a working garden sprinkler watering the lawn','a natural stream running through grass','a garden hose spraying water',
 'a utility pole carrying a bundle of wires across the street','overhead electrical wires sagging from a damaged power pole','a leaning utility pole supported by overhead wires','telephone wires hanging from a wooden pole','a streetlight pole with a street lamp attached','a damaged street lighting pole','a broken streetlamp arm with a hanging lantern','a fallen metal lamp post on the sidewalk']
for name in ['clip','mobile']:
 assert digest(v3/(name+'.pt'))==weights[name]
 if name=='clip':
  m=open_clip.load_openai_model(str(v3/'clip.pt'),device='cpu',precision='fp32').eval()
  tok=open_clip.get_tokenizer('ViT-B-32')
 else:
  m,_,_=mobileclip.create_model_and_transforms('mobileclip_s0',pretrained=str(v3/'mobile.pt'))
  m.eval()
  tok=mobileclip.get_tokenizer('mobileclip_s0')
 with torch.inference_mode():
  v=torch.nn.functional.normalize(m.encode_text(tok(['a photograph of '+s for s in phrases])).float()).numpy()
  np.save('outdoor_'+name+'.npy',v)
 del m
