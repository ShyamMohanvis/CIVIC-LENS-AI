const m=require('../server/node_modules/mongoose');
const Complaint=require('../server/models/Complaint');
const crypto=require('node:crypto');
const items=[
['pothole','Public Works Department','Road cavity by the bus stop','pending'],
['garbage','Waste Management','Overflowing bins beside the market','in_progress'],
['electricity','Electricity Board','Street lamp hanging from a bent bracket','pending'],
['water','Water Board','Pipe spraying water across a footpath','in_progress'],
['open_manhole','Municipal Corporation','Missing cover at a pedestrian crossing','pending'],
['infrastructure','Urban Development','Collapsed stair tread at the park entrance','pending']];
(async()=>{
 await m.connect('mongodb://127.0.0.1:27017/civic_clip_trial',{serverSelectionTimeoutMS:5000});
 for(const [i,[category,department,text,status]] of items.entries()){
  const _id=crypto.createHash('sha256').update('civic-hack-demo-1-'+category).digest('hex').slice(0,24);
  await Complaint.updateOne({_id},{$setOnInsert:{category,department,status,description:'[Hackathon sample] '+text,location:{type:'Point',coordinates:[80.91+i*.006,26.84+i*.003]},jurisdiction:{ulbCode:'UP-LKO-001',city:'Lucknow',state:'Uttar Pradesh'}}},{upsert:true,runValidators:true});
  console.log(category,'CL-'+_id.slice(-8).toUpperCase())
 }
})().catch(e=>{console.error(e.message);process.exitCode=1}).finally(()=>m.disconnect())
