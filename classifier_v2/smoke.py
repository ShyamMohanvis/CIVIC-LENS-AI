import torch,onnxruntime as ort,onnx,io,numpy as np
from train import transform
from inference import preprocess
from kit import decode
from PIL import Image
b=io.BytesIO();Image.new('RGB',(118,92),(96,111,232)).save(b,'PNG')
x=transform()(decode(b.getvalue())).unsqueeze(0)
np.testing.assert_allclose(x.numpy(),preprocess(b.getvalue()),atol=1e-6)
m=torch.nn.AdaptiveAvgPool2d((1,1)).eval()
stream=io.BytesIO()
torch.onnx.export(m,x,stream,input_names=['image'],output_names=['means'],opset_version=17,dynamo=False)
onnx.checker.check_model(stream.getvalue())
out=ort.InferenceSession(stream.getvalue(),providers=['CPUExecutionProvider']).run(None,{'image':x.numpy()})[0]
print('pooling_max_abs',float(np.abs(m(x).numpy()-out).max()))
np.testing.assert_allclose(m(x).numpy(),out,atol=1e-3) # kit export tolerance
print('PASS synthetic preprocessing and in-memory average pooling ONNX export only')

