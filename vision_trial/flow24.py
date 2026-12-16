from worker import *
import mobileclip,open_clip
phrases=['a strong stream of water spraying horizontally from a broken pipe','a visible jet of water gushing sideways from a valve','running water pouring out of a broken water supply pipe','water spraying in a white plume from a leaking fitting','a dry fire hydrant and closed valves','a paved road with cracks or wet patches','a puddle or reflection on the ground','an intact water supply pipe']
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
  np.save('flow_'+name+'.npy',v)
