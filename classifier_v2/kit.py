"""Resolve original data by SHA-256 and train on explicitly reviewed records."""
import argparse, csv, hashlib, io, json, os, pathlib, shutil, sys, zipfile
from collections import Counter, defaultdict
from PIL import Image, ImageOps
ROOT=pathlib.Path(__file__).resolve().parent
LABELS=['pothole','garbage_accumulation','broken_streetlight','water_leakage','open_manhole','damaged_infrastructure','unknown']
def digest(b): return hashlib.sha256(b).hexdigest()
def rows(path):
    with open(path,encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))
def write(path, rr, fields=None):
    path=pathlib.Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields or list(rr[0])); w.writeheader();w.writerows(rr)
def read_ref(ref):
    if '::' in ref:
        path, member=ref.split('::',1)
        with zipfile.ZipFile(path) as z:
            if z.getinfo(member).file_size>40*1024**2: raise ValueError('oversize image')
            return z.read(member)
    p=pathlib.Path(ref)
    if p.stat().st_size>40*1024**2: raise ValueError('oversize image')
    return p.read_bytes()
def decode(b):
    with Image.open(io.BytesIO(b)) as im:
        if im.width*im.height>35_000_000: raise ValueError('too many pixels')
        return ImageOps.exif_transpose(im).convert('RGB')
def recover(args):
    rr=rows(args.manifest); wanted=defaultdict(set)
    for r in rr: wanted[pathlib.PurePosixPath(r['member'].replace('\\','/')).name.lower()].add(r['sha256'])
    found={}; errors=[]
    def check(name,ref,reader):
        targets=wanted.get(name.lower(),set())-found.keys()
        if not targets: return
        try:
            h=digest(reader())
            if h in targets: found[h]=ref
        except Exception as e: errors.append(f'{ref}: {e}')
    for source in args.roots:
        p=pathlib.Path(source).resolve()
        if not p.exists(): raise FileNotFoundError(p)
        files=[p] if p.is_file() else (f for f in p.rglob('*') if f.is_file() and not f.is_symlink())
        for f in files:
            if f.suffix.lower()=='.zip':
                try:
                    with zipfile.ZipFile(f) as z:
                        for info in z.infolist():
                            if info.file_size<=40*1024**2:
                                check(pathlib.PurePosixPath(info.filename).name,str(f)+'::'+info.filename,lambda: z.read(info))
                except (OSError,zipfile.BadZipFile) as e: errors.append(f'{f}: {e}')
            elif f.suffix.lower() in ('.jpg','.jpeg','.png','.webp','.bmp'):
                check(f.name,str(f),f.read_bytes)
    for r in rr:
        if r['sha256'] in found:r['path']=found[r['sha256']]
    write(args.output,rr)
    print(json.dumps({'resolved':sum(bool(r['path']) for r in rr),'total':len(rr),'errors':errors[:20],'by_source':dict(Counter(r['source'] for r in rr if r['path']))},indent=2))
def validate(path,min_per=1):
    approved=[r for r in rows(path) if r['approved'].strip().lower()=='yes']
    if not approved: raise ValueError('No reviewed images. Resolve candidates, confirm labels and approve rows first.')
    ids=set(); hashes={}; groups={}; counts=Counter()
    locked={r['sha256'] for r in rows(ROOT/'manifests/candidates.csv') if r['split']=='test'}
    # Historical test rows stay outside fit/calibration even if copied under a new filename.
    
    for r in approved:
        if not all(r.get(k,'').strip() for k in ('id','source','group','license','path','sha256','label','split')):raise ValueError('incomplete approved row: '+r.get('id',''))
        if r['sha256'] in locked and r['split']!='test':raise ValueError('historical holdout cannot enter training or calibration: '+r['id'])
        if r['id'] in ids:raise ValueError('duplicate id '+r['id'])
        ids.add(r['id'])
        if r['label'] not in LABELS or r['split'] not in ('train','val','test'):raise ValueError('invalid label/split '+r['id'])
        b=read_ref(r['path'])
        if digest(b)!=r['sha256']:raise ValueError('hash mismatch '+r['id'])
        decode(b)
        if r['sha256'] in hashes:raise ValueError('duplicate image '+r['id'])
        hashes[r['sha256']]=r['split']
        if r['group'] in groups and groups[r['group']]!=r['split']:raise ValueError('group leakage '+r['group'])
        groups[r['group']]=r['split']
        counts[(r['split'],r['label'])]+=1
    missing=[f'{s}:{c}' for s in ('train','val','test') for c in LABELS if counts[s,c]<min_per]
    if missing:raise ValueError(f'Insufficient rows (minimum {min_per} each): '+', '.join(missing))
    print(json.dumps({s:{c:counts[s,c] for c in LABELS} for s in ('train','val','test')},indent=2))
    return approved
def main():
    p=argparse.ArgumentParser(); sub=p.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('recover');a.add_argument('--roots',nargs='+',required=True);a.add_argument('--manifest',default=str(ROOT/'manifests/candidates.csv'));a.add_argument('--output',required=True)
    a=sub.add_parser('validate');a.add_argument('manifest');a.add_argument('--min-per',type=int,default=20)
    args=p.parse_args()
    if args.cmd=='recover':recover(args)
    else:validate(args.manifest,args.min_per)
if __name__=='__main__':main()
