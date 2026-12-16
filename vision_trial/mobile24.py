from contrast import *
import mobileclip
assert digest(v3/'mobile.pt')==weights['mobile']
m,_,_=mobileclip.create_model_and_transforms('mobileclip_s0',pretrained=str(v3/'mobile.pt'))
m.eval()
with torch.inference_mode():
 tokens=mobileclip.get_tokenizer('mobileclip_s0')(['a photograph of '+p for g in groups for p in g])
 np.save('contrast_mobile.npy',torch.cat([torch.nn.functional.normalize(m.encode_text(t).float()) for t in tokens.split(8)]).numpy())
del m
