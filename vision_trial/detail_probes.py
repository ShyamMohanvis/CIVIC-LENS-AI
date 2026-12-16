from worker import *
phrases=['a streetlight with the top of the lamp broken off','a damaged lamp post with sharp jagged edges where the glass globe broke off','broken pieces of glass sticking up out of a metal light fixture','a lamp post missing its round glass globe','a shattered frosted glass lamp cover with large chunks missing','a broken outdoor lamp shade with only fragments left',
'a round frosted glass ball mounted on a lamp post','a decorative street lamp with an intact globe','a normal enclosed lantern on a lamp post','a working outdoor light fixture with a smooth cover','a light bulb in an intact housing','a regular street lamp against the sky',
'a pothole crudely filled with rocks and chunks of broken paving','a crumbling pothole in the asphalt around a manhole cover','a road surface falling apart around a closed manhole','a large irregular hole in asphalt partially filled with broken stones',
'a round hole with the manhole cover off','an open sewer shaft next to a manhole cover','a normal manhole cover in flat asphalt','a neat repair patch in asphalt',
'a dark empty shaft in a circular manhole','a black hole in the ground with a metal rim','a deep uncovered sewer opening in the road']
import open_clip,mobileclip
for name in weights:
 assert digest(v3/(name+'.pt'))==weights[name]
 if name=='clip':
  m=open_clip.load_openai_model(str(v3/'clip.pt'),device='cpu',precision='fp32').eval()
  tok=open_clip.get_tokenizer('ViT-B-32')
 else:
  m,_,_=mobileclip.create_model_and_transforms('mobileclip_s0',pretrained=str(v3/'mobile.pt'))
  m.eval();tok=mobileclip.get_tokenizer('mobileclip_s0')
 with torch.inference_mode():
  tokens=tok(['a photograph of '+s for s in phrases])
  np.save('detail_'+name+'.npy',torch.cat([torch.nn.functional.normalize(m.encode_text(t).float()) for t in tokens.split(8)]).numpy())
 del m
