"""Import local original (not augmented) COCO or classification-folder exports.
Produces unapproved candidate records; never claims object labels are image-level truth.
Use a separate source/partition import for each original dataset partition.
"""
import argparse,json,pathlib
from collections import defaultdict
from kit import LABELS,rows,write,read_ref,decode,digest
FIELDS=['id','source','member','sha256','label','split','group','license','path','approved','url','original_labels','review_note']
EXT={'.jpg','.jpeg','.png','.webp','.bmp'}
def safe_path(root,name):
    p=(root/name).resolve()
    if not p.is_relative_to(root):raise ValueError('Path escapes image root')
    return p
def candidates(root,mode,mapping,annotations=None):
    if mode=='coco':
        data=json.loads(pathlib.Path(annotations).read_text(encoding='utf-8'))
        cats={x['id']:x['name'] for x in data['categories']};by=defaultdict(set)
        for a in data['annotations']:
            if not a.get('iscrowd',0):by[a['image_id']].add(cats[a['category_id']])
        for im in data['images']:yield safe_path(root,im['file_name']),sorted(by[im['id']])
    else:
        for f in sorted(root.rglob('*')):
            if f.is_file() and not f.is_symlink() and f.suffix.lower() in EXT:
                yield f,[f.relative_to(root).parts[0]] if f.parent!=root else []
def run(root,mode,mapping,source,license_text,split,url,annotations=None,max_files=25000):
    root=pathlib.Path(root).resolve();out=[];errors=[]
    if not root.is_dir():raise ValueError('image directory missing')
    if any(v not in LABELS for v in mapping.values()):raise ValueError('Invalid canonical mapping')
    for i,(f,names) in enumerate(candidates(root,mode,mapping,annotations)):
        if i>=max_files:raise ValueError('Image scan exceeds explicit file limit; split acquisition')
        labels={mapping[n] for n in names if n in mapping}
        if not labels:continue
        try:
            b=read_ref(str(f));decode(b);h=digest(b)
            # No implicit background for unmatched labels or multi-issue images.
            label=next(iter(labels)) if len(labels)==1 else ''
            out.append(dict(id=source+':'+h,source=source,member=str(f.relative_to(root)),sha256=h,label=label,split=split,group='',license=license_text,path=str(f),approved='no',url=url,original_labels=';'.join(names),review_note='Verify original/unique image, primary category, rights and incident group; never approve unknown automatically.'))
        except Exception as e:errors.append({'file':str(f),'error':str(e)})
    return out,errors
def main():
    p=argparse.ArgumentParser()
    for name in ('root','source','license','url','map','output'):p.add_argument('--'+name,required=True)
    p.add_argument('--mode',choices=['coco','folder'],required=True);p.add_argument('--annotations');p.add_argument('--split',choices=['train','val','test'],required=True);p.add_argument('--max-files',type=int,default=25000)
    a=p.parse_args()
    if a.mode=='coco' and not a.annotations:p.error('--annotations required for COCO')
    out,errors=run(a.root,a.mode,json.loads(pathlib.Path(a.map).read_text(encoding='utf-8')),a.source,a.license,a.split,a.url,a.annotations,a.max_files)
    write(a.output,out,FIELDS);print(json.dumps({'unapproved_candidates':len(out),'errors':errors[:30]},indent=2))
if __name__=='__main__':main()
