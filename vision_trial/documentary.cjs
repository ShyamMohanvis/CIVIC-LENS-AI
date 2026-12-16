const fs=require('fs'),sharp=require('../server/node_modules/sharp');
const {signature,compare,palette}=require('../server/services/incidentReview');
const {calculateDistance}=require('../server/services/duplicateDetectionService');
(async()=>{
 const rows=JSON.parse(fs.readFileSync(__dirname+'/../product_qa/events.json'));
 for(const r of rows) {
   const bytes=await sharp(r.path).rotate().resize(960,960,{fit:'inside'}).jpeg().toBuffer();
   if(process.argv[2]!=="original")r.colors=await palette('data:image/jpeg;base64,'+bytes.toString('base64'));
   r.hash=await signature('data:image/jpeg;base64,'+bytes.toString('base64'));
 }
 for(const split of ['dev','audit']){
  let pairs=[];
  for(const a of rows)for(const b of rows){
   if(a.id>=b.id||a.split!==split||b.split!==split||a.category!==b.category)continue;
   const truth=a.group===b.group,meters=calculateDistance(a,b);
   pairs.push({a:a.id,b:b.id,truth,meters,visual:[...a.hash].filter((v,i)=>v===b.hash[i]).length/256,
      captionEqual:a.text===b.text,minutes:Math.abs(a.time-b.time)/60000,review:!!compare(a,b)});
  }
  console.log(split,pairs.length,pairs.filter(p=>p.truth).length,pairs.filter(p=>p.review).length,
    pairs.filter(p=>p.truth && p.meters<=60).length,pairs.filter(p=>p.captionEqual).length);
  fs.writeFileSync(__dirname+'/documentary-'+split+'.json',JSON.stringify(pairs,null,2));
 }
})().catch(e=>{console.error(e);process.exitCode=1});
