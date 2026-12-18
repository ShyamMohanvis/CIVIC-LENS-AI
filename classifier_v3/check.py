import sys,torch
sys.path.insert(0,'lib/ml-mobileclip-main')
import mobileclip
torch.set_num_threads(4)
m,_,p=mobileclip.create_model_and_transforms('mobileclip_s0',pretrained='mobile.pt')
from PIL import Image
with torch.inference_mode():print(m.encode_image(p(Image.open('../classifier_v2/sample.jpg')).unsqueeze(0)).shape)
