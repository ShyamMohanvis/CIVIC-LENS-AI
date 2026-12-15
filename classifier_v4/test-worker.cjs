const cp=require('node:child_process');
const spawn=cp.spawn;
const path=require('node:path');
const fixture=path.resolve('pothole.png');
if(process.argv[2]==='timeout')cp.spawn=(py,args,opts)=>spawn(py,['-c','import time;time.sleep(40)'],opts);
if(process.argv[2]==='missing')process.env.CIVIC_MODEL=path.resolve('absent.npz');
if(process.argv[2]==='checksum')process.env.CIVIC_MODEL=fixture;
const classify=require('../server/services/hog');
(async()=>{
 const start=Date.now();const r=await classify(fixture);
 console.log(process.argv[2],r.status,r.suggested_category,r.raw_score,Date.now()-start);
 if(r.status!=='unavailable'||r.suggested_category!==null||r.raw_score!==null)process.exitCode=1
})();
