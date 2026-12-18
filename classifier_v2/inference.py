"""Drop-in Python inference boundary; fail closed into manual category selection."""
import json,hashlib,pathlib,io
import numpy as np
from PIL import Image,ImageOps
LABELS=['pothole','garbage_accumulation','broken_streetlight','water_leakage','open_manhole','damaged_infrastructure','unknown']
def preprocess(blob):
    if len(blob)>40*1024**2:raise ValueError('oversized')
    with Image.open(io.BytesIO(blob)) as original:
        if original.width*original.height>35_000_000:raise ValueError('too many pixels')
        im=ImageOps.exif_transpose(original).convert('RGB')
    im.thumbnail((224,224),Image.Resampling.BILINEAR)
    if max(im.size)<224:
        ratio=224/max(im.size);im=im.resize(tuple(max(1,round(x*ratio)) for x in im.size),Image.Resampling.BILINEAR)
    canvas=Image.new('RGB',(224,224),(124,116,104));canvas.paste(im,((224-im.width)//2,(224-im.height)//2))
    return (((np.asarray(canvas,dtype=np.float32)/255-np.array([.485,.456,.406],np.float32))/np.array([.229,.224,.225],np.float32)).transpose(2,0,1)[None]).copy()
def manual(reason):return {'category':None,'confidence':None,'review_required':True,'status':'manual_required','reason':reason}
class Classifier:
    def __init__(self,run):
        self.session=None;self.reason='model_unavailable'
        try:
            import onnxruntime as ort
            path=pathlib.Path(run);self.meta=json.loads((path/'evaluation.json').read_text())
            if self.meta['labels']!=LABELS or not self.meta['numeric_gates_passed'] or self.meta['human_release_approval'] is not True:raise ValueError('release_not_approved')
            if hashlib.sha256((path/'candidate.onnx').read_bytes()).hexdigest()!=self.meta['onnx_sha256']:raise ValueError('model_hash_mismatch')
            self.session=ort.InferenceSession(str(path/'candidate.onnx'),providers=['CPUExecutionProvider'])
        except Exception as e:self.reason=type(e).__name__
    def predict(self,blob):
        if self.session is None:return manual(self.reason)
        try:
            z=self.session.run(None,{'image':preprocess(blob)})[0][0].astype(np.float64)/float(self.meta['temperature'])
            if z.shape!=(7,) or not np.isfinite(z).all():return manual('invalid_model_output')
            p=np.exp(z-z.max());p/=p.sum();i=int(p.argmax())
            if i==6 or p[i]<self.meta['threshold']:return manual('uncertain_or_unknown')
            return {'category':LABELS[i],'confidence':float(p[i]),'model_version':'civic-six-v1','review_required':True,'status':'prediction_available'}
        except Exception:return manual('inference_failed')
