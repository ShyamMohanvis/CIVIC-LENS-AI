"""Optional YOLOv8 classifier validation benchmark.
Requires existing ultralytics and license review. Creates bounded staging from reviewed manifest.
Does not read test split or promote a model. Compare validation to MobileNet before choosing a final model."""
from balance import verify_receipt

import argparse,pathlib,shutil,os,json
from kit import LABELS,validate,read_ref,decode,ROOT
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--manifest',required=True);p.add_argument('--stage',required=True);p.add_argument('--out',required=True)
    p.add_argument('--weights',required=True,help='Existing trusted local YOLO classification .pt checkpoint; no download')
    p.add_argument('--max-mb',type=int,default=500);p.add_argument('--epochs',type=int,default=20);p.add_argument('--batch',type=int,default=8);p.add_argument('--min-per',type=int,default=20)
    p.add_argument('--dataset-receipt',required=True);a=p.parse_args()
    stage=pathlib.Path(a.stage).resolve();out=pathlib.Path(a.out).resolve();weights=pathlib.Path(a.weights).resolve()
    if not weights.is_file():raise ValueError('Local trusted checkpoint required')
    if stage.exists():raise ValueError('New empty staging directory required')
    if out.exists():raise ValueError('New output directory required')
    rr=verify_receipt(a.manifest,a.dataset_receipt);stage.mkdir(parents=True)
    if shutil.disk_usage(stage).free<10*1024**3+a.max_mb*1024**2:raise ValueError('Insufficient free space')
    # Alphabetical folder labels are Ultralytics convention; preserve model's own names, not our list order.
    total=0
    for r in rr:
        if r['split']=='test':continue
        target=stage/r['split']/r['label']/(r['sha256']+'.jpg');target.parent.mkdir(parents=True,exist_ok=True)
        # Bounded resized derivative for development only, avoids full source duplication.
        im=decode(read_ref(r['path']));im.thumbnail((320,320));im.save(target,quality=90)
        total+=target.stat().st_size
        if total>a.max_mb*1024**2:raise RuntimeError('Staging budget exceeded; remove only this stage directory after inspecting')
    from ultralytics import YOLO
    model=YOLO(str(weights),task='classify')
    model.train(data=str(stage),epochs=a.epochs,imgsz=224,batch=a.batch,device='cpu',workers=0,seed=913,project=str(out.parent),name=out.name,exist_ok=False,patience=5)
    print('Validation benchmark only. Do not deploy or claim final test performance. Record the actual label order and preprocessing before adapting inference.')
if __name__=='__main__':main()
