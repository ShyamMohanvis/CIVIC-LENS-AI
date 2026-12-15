const m = require('../server/node_modules/mongoose');
const Complaint = require('../server/models/Complaint');
const {randomUUID} = require('node:crypto');
const {findDuplicates, calculateImageHash, verifySemanticDuplicate} = require('../server/services/duplicateDetectionService');
const assert = require('node:assert/strict');
const fs = require('node:fs');
(async () => {
  const db = 'civic_v6_bench_' + randomUUID().replaceAll('-', '');
  await m.connect('mongodb://127.0.0.1:27017/' + db);
  await Complaint.init();
  const category = 'infrastructure';
  const lat = 25, lng = 80;
  const samples = fs.readdirSync(__dirname+'/photos').sort().slice(0,12);
  const photo = i => 'data:image/jpeg;base64,' + fs.readFileSync(__dirname+'/photos/'+samples[i]).toString('base64');
  const docs = samples.map((_,i) => ({
    category, createdAt:new Date(), status:'pending', imageHash:calculateImageHash(photo(i)),
    location:{type:'Point',coordinates:[lng,lat]}, description:'Broken railing '+i
  }));
  await Complaint.collection.insertMany(docs);
  const cases = [
    ['repeat',true,0,'Broken railing 11',11],
    ['format',true,6,'  BROKEN   railing 11!',11],
    ['gps',true,14,'Broken railing 11',11],
    ['other image same incident',true,1,'Broken railing 11',10],
    ['paraphrase',true,0,'Railing 11 broken',11],
    ['drift',true,19,'Broken railing 11',11],
    ['distinct component',false,2,'Broken railing 12',11],
    ['nearby',false,16,'Broken railing 11',11],
    ['different photo and site',false,55,'Broken railing 11',9],
    ['negation',false,2,'Not broken railing 11',11],
    ['reused asset photo and caption for new event',false,3,'Broken railing 11',11]
  ];
  let tp=0,fp=0,fn=0,tn=0;
  for(const [name,truth,meters,text,index] of cases){
    const pos={lat:lat+meters/111195,lng};
    const result=await findDuplicates(photo(index),pos,category);
    const candidate=docs[index];
    const hit=result.confidence>.8 && result.duplicates.some(d=>d.id.equals(candidate._id)) &&
      (await verifySemanticDuplicate(text,pos.lat,lng,candidate.description,lat,lng)).isDuplicate;
    if(hit) truth?tp++:fp++; else truth?fn++:tn++;
    console.log(name,truth,hit);
    if(name==='repeat')assert(hit);
  }
  console.log({tp,fp,fn,tn,precision:tp/(tp+fp),recall:tp/(tp+fn)});
})().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>m.disconnect());
