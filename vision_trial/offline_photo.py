"""Local diagnostic for one D-drive photo. No uploads, persistence or automatic action."""
from pathlib import Path
import sys,json,shutil
def main():
 p=Path(sys.argv[1]).resolve(strict=True)
 if p.drive.upper()!='D:' or shutil.disk_usage('.').free<10*1024**3:raise ValueError('Drive or capacity')
 if not p.is_file() or p.stat().st_size>5*1024**2:raise ValueError('Invalid input')
 from hybrid_detector import Hybrid
 result=Hybrid().predict(p.read_bytes())
 print(json.dumps(dict(approved=False,manual_confirmation=True,**result)))
 return int(result['reason']=='error')
if __name__=='__main__':
 try:rc=main()
 except Exception as exc:
  print(json.dumps(dict(approved=False,manual_confirmation=True,result=None,reason=type(exc).__name__)))
  rc=1
 sys.exit(rc)
