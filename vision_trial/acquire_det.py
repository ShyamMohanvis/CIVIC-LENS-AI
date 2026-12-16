"""Explicit recovery only. Normal scoring and replay work offline."""
import requests,hashlib,shutil,json
from pathlib import Path
def restore():
 if Path.cwd().drive.upper()!='D:':raise RuntimeError('D: only')
 for name,record in json.loads(Path('detector_hashes.json').read_text()).items():
  path=Path(name)
  if path.exists():
   with path.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
   if digest!=record['sha256']:raise ValueError('Unexpected existing file')
   continue
  if shutil.disk_usage('.').free-record['bytes']<11*1024**3:raise RuntimeError('disk reserve')
  if name.endswith('.pt'):url='https://github.com/ultralytics/assets/releases/download/v8.3.0/yolov8s-worldv2.pt'
  elif name.endswith('.onnx'):url='https://huggingface.co/subhodeepmoitra/pothole-detection-yolov8/resolve/f829c25ade58a613e4a54ccc3c9759fc82b9e292/best.onnx'
  else:url='https://huggingface.co/google/owlvit-base-patch32/resolve/cbc355fb364588351c5d51c7f74465e8e7ec6f72/'+path.name
  path.parent.mkdir(parents=True,exist_ok=True)
  tmp=path.with_suffix('.part')
  h=hashlib.sha256()
  with requests.get(url,stream=True,timeout=60) as resp,tmp.open('wb') as f:
   resp.raise_for_status()
   for part in resp.iter_content(1024**2):
    if f.tell()+len(part)>record['bytes']:raise ValueError('unexpected size')
    h.update(part);f.write(part)
  if h.hexdigest()!=record['sha256']:raise ValueError('download checksum mismatch')
  tmp.rename(path)
if __name__=='__main__':restore()
