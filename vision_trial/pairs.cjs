const {signature,compare,suggest}=require('../server/services/incidentReview');
const sharp=require('../server/node_modules/sharp');
const mongoose=require('../server/node_modules/mongoose');
const Complaint=require('../server/models/Complaint');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const root=__dirname+'/../reliability/';
const photos=fs.readdirSync(root).filter(x=>/^[a-f0-9]{16}\.jpg$/.test(x)).sort();
const uri=b=>'data:image/jpeg;base64,'+b.toString('base64');
(async()=>{
 await mongoose.connect('mongodb://127.0.0.1:27017/civic_pairs_'+require('crypto').randomBytes(6).toString('hex'));
 await Complaint.init();
 const results=[];
 const raw=fs.readFileSync(root+photos[0]);
 const imageUrl=uri(raw);
 await Complaint.collection.insertOne({imageUrl,category:'water',description:'Water pipe leak',location:{type:'Point',coordinates:[80,25]},createdAt:new Date(),status:'pending'});
 const data=await suggest(imageUrl,'Leaking water pipe',25,80,'water');
 assert.equal(data.hints.length,1);
 assert.equal(data.hints[0].decision,'review');
 assert.equal((await suggest(imageUrl,'Leaking water pipe',25,80,'road')).hints.length,0);
 for(let i=0;i<photos.length;i++){
  const bytes=fs.readFileSync(root+photos[i]);
  const original=await signature(uri(bytes));
  const scaled=await signature(uri(await sharp(bytes).resize(360).jpeg({quality:55}).toBuffer()));
  const different=await signature(uri(fs.readFileSync(root+photos[(i+1)%photos.length])));
  const base={lat:25,lng:80,text:'Broken streetlight 11',hash:original,time:0};
  const cases=[
   ['repeat',1,original,'Broken streetlight 11',0,1],
   ['recompression and synonym',1,scaled,'Damaged lamp 11',15,2],
   ['paraphrase',1,scaled,'11 lighting out',10,10],
   ['GPS drift',1,original,'Broken streetlight 11',42,3],
   ['other view proxy',1,different,'Broken streetlight 11',4,6],
   ['different component',0,original,'Broken streetlight 12',1,1],
   ['negation',0,original,'Lamp 11 not broken',0,1],
   ['unrelated',0,different,'Garbage 11',4,6],
   ['old',0,original,'Broken streetlight 11',4,200],
   ['separate recurrence with reused evidence',0,original,'Broken streetlight 11',0,1]
  ];
  for(const [scenario,truth,hash,text,m,h] of cases){
   const hint=compare(base,{hash,text,lat:25+m/111195,lng:80,time:h*36e5});
   assert(!hint || hint.decision==='review');
   results.push({photo:photos[i],scenario,truth,hint:!!hint});
  }
 }
 const tp=results.filter(r=>r.truth&&r.hint).length,fp=results.filter(r=>!r.truth&&r.hint).length;
 const positive=results.filter(r=>r.truth).length;
 const summary={tp,fp,fn:positive-tp,tn:results.length-positive-fp,precision:tp/(tp+fp),recall:tp/positive};
 fs.writeFileSync(__dirname+'/synthetic.json',JSON.stringify({summary,results},null,2));console.log(summary);
})().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>mongoose.disconnect());
