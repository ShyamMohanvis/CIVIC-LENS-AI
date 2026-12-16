from worker import *
import mobileclip,open_clip
phrases=['broken streetlight with the glass lens dangling below an exposed light bulb','a street lamp with the hinged bottom of its housing hanging open','a streetlight with a detached transparent cover hanging straight down','a damaged outdoor light fixture with the bottom lens hanging loose','an intact streetlight with a sealed glass cover','a normal street lamp fixture with the bulb inside a closed housing','a clean unbroken street light seen from below','a single working street lamp on a pole at night']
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
  np.save('housing_'+name+'.npy',v)
 del m
