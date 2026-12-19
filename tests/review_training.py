"""Generate a local, blinded second-review page for new training photos only."""
import argparse
import csv
import hashlib
import json
import zipfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--pack', action='store_true', help='Bundle the review page, training images and attribution locally')
parser.add_argument('--compare', type=Path, help='Compare a completed blind review CSV without changing training labels')
group = parser.add_mutually_exclusive_group()
for version in (7, 8, 9, 11):
    group.add_argument(f'--screen{version}', action='store_const', const=version, dest='screen')
args = parser.parse_args()
manifest = f'screen{args.screen or 6}.json'
output = f'review{args.screen or ""}.html'
rows = json.loads((root / 'tests' / manifest).read_text(encoding='utf8'))
folder = root / '.local/unseen'
photos = []
for row in sorted(rows, key=lambda r: r['sha256']):
    if row['split'] != 'train':
        continue
    image = folder / row['file']
    if image.parent != folder or not image.stem.isdecimal() or image.suffix != '.jpg':
        raise ValueError('Unexpected review filename')
    digest = hashlib.sha256(image.read_bytes()).hexdigest()
    if digest != row['sha256']:
        raise ValueError('Photo checksum mismatch')
    photos.append({'id': digest, 'file': image.name})

if args.compare:
    expected = {r['sha256']: r for r in rows if r['split'] == 'train'}
    with args.compare.open(encoding='utf-8-sig', newline='') as stream:
        reviews = list(csv.DictReader(stream))
    if len(reviews) != len(expected) or {r.get('sha256') for r in reviews} != set(expected):
        parser.error('Require one decision for each training photo and no other images')
    matches = 0
    for item in reviews:
        row = expected[item['sha256']]
        label = item.get('review')
        if label not in {'electricity', 'water', 'open_manhole', 'pothole', 'other_issue', 'background', 'uncertain'}:
            parser.error('Missing or invalid review decision')
        if label == row['expected']:
            matches += 1
        else:
            print('Needs adjudication', row['file'], row['expected'], label)
    print(matches, 'of', len(expected), 'agree. No labels changed.')
    raise SystemExit(0 if matches == len(expected) else 1)

page = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1">
<title>Civic Lens | Independent photo review</title>
<style>
body{max-width:1100px;margin:auto;padding:1rem;font:16px system-ui;color:#123038}
header{position:sticky;top:0;background:white;padding:.75rem 0;border-bottom:2px solid teal}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(310px,100%),1fr));gap:16px}
img{width:100%;height:245px;object-fit:contain;background:#eee}
button,select{font:inherit;padding:.5rem}button{background:teal;color:white}
</style>
<h1>Independent photo review</h1>
<p>Choose only what is visible. Require a damaged lamp or pole, active escaping water, an uncovered shaft or a visible cavity in the road.
Use uncertain for ambiguous scenes, multiple issues or unclear water sources. Open an image to inspect it.
Save the CSV before leaving this page. No labels are uploaded or applied automatically.</p>
<header><button disabled>Save review CSV</button> <output></output></header><main></main>
<script>
const photos=PHOTOS;
const labels=['','electricity','water','open_manhole','pothole','other_issue','background','uncertain'];
const names=['Select label','Damaged streetlight','Active water leak','Open manhole','Pothole','Other issue','Background','Uncertain'];
const button=document.querySelector('button');
const choices=photos.map(({file},i)=>{
 const container=document.createElement('section');
 const a=document.createElement('a');
 a.href=file;a.target='_blank';a.rel='noopener';
 const img=document.createElement('img');img.src=file;img.alt='Photo '+(i+1);
 a.append(img);
 const select=document.createElement('select');
 select.setAttribute('aria-label',img.alt);
 labels.forEach((value,j)=>select.add(new Option(names[j],value)));
 select.onchange=update;
 container.append(a,select);document.querySelector('main').append(container);
 return select;
});
function update(){
 const n=choices.filter(el=>el.value).length;
 document.querySelector('output').textContent=n+' / '+photos.length;
 button.disabled=n!==photos.length;
}
update();
button.onclick=()=>{
 const lines=['sha256,review',...photos.map((photo,i)=>photo.id+','+choices[i].value)];
 const a=document.createElement('a');
 a.href=URL.createObjectURL(new Blob([lines.join('\\n')],{type:'text/csv'}));
 a.download='independent-review.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
};
</script>"""
(folder / output).write_text(page.replace('PHOTOS', json.dumps(photos)), encoding='utf8')
print(len(photos), 'training photos ready for review')

if args.pack:
    # Keep expected categories, scores and test images out of the review pack.
    by_digest = {row['sha256']: row for row in rows if row['split'] == 'train'}
    credits = ['Photos resized and re-encoded as JPEG. Original sources and licences follow.']
    archive = folder / Path(output).with_suffix('.zip')
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED) as pack:
        pack.write(folder / output, 'index.html')
        for photo in photos:
            source = by_digest[photo['id']]
            pack.write(folder / photo['file'], photo['file'])
            credits.extend(['', photo['file'], source['title'], source['author'],
                            source['source'], source['license']])
        pack.writestr('ATTRIBUTION.txt', '\n'.join(credits))
    print('Extract the archive and open index.html', archive)
