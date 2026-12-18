"""Optional missing-image fetch, only publisher URLs from archived manifest.
Network activity is opt-in and bounded; no training labels are auto-approved."""
import argparse, pathlib, urllib.request, urllib.parse, time, json, shutil
from kit import ROOT, rows, digest, decode, write
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--manifest',required=True);p.add_argument('--output-manifest',required=True)
    p.add_argument('--dest',required=True);p.add_argument('--contact',required=True,help='Contact email for Wikimedia User-Agent')
    p.add_argument('--max-files',type=int,default=30);p.add_argument('--max-mb',type=int,default=200)
    a=p.parse_args();dest=pathlib.Path(a.dest).resolve();dest.mkdir(parents=True,exist_ok=True)
    if not 1<=a.max_files<=423 or not 1<=a.max_mb<=2048:raise ValueError('invalid budget')
    if '@' not in a.contact:raise ValueError('Provide a real contact for the request User-Agent')
    if shutil.disk_usage(dest).free<10*1024**3+a.max_mb*1024**2:raise RuntimeError('Maintain 10 GB free disk reserve')
    rr=rows(a.manifest);total=0;attempts=0;errors=[];ok=0
    for r in rr:
        if r['source']!='Wikimedia' or r['path'] or not r['url']:continue
        if attempts>=a.max_files or total>=a.max_mb*1024**2:break
        url=r['url']
        if urllib.parse.urlparse(url).scheme!='https' or urllib.parse.urlparse(url).hostname!='upload.wikimedia.org':continue
        out=dest/(r['sha256']+'.img')
        if out.exists() and digest(out.read_bytes())==r['sha256']:
            r['path']=str(out);continue
        attempts+=1
        try:
            req=urllib.request.Request(url,headers={'User-Agent':'CivicLensAI-research-recovery/1.0 ('+a.contact+')'})
            cap=min(40*1024**2,a.max_mb*1024**2-total)
            with urllib.request.urlopen(req,timeout=25) as f:
                if urllib.parse.urlparse(f.geturl()).hostname!='upload.wikimedia.org':raise ValueError('redirect host changed')
                b=f.read(cap+1)
            total+=len(b)
            if len(b)>cap:raise ValueError('budget/size exceeded')
            if digest(b)!=r['sha256']:raise ValueError('publisher file hash changed; manual review required')
            decode(b);out.write_bytes(b);r['path']=str(out);ok+=1
        except Exception as e:errors.append({'id':r['id'],'reason':str(e)})
        time.sleep(2)
    write(a.output_manifest,rr)
    print(json.dumps({'attempts':attempts,'downloaded':ok,'bytes_received':total,'errors':errors},indent=2))
if __name__=='__main__':main()
