// Only loaded into the isolated QA process. Simulate a lost response after Mongo acknowledges.
if(!/^mongodb:\/\/127\.0\.0\.1:27017\/civic_recovery_[a-f0-9]+$/.test(process.env.MONGODB_URI)) throw Error('QA only');
const C=require('../server/models/Complaint');
const save=C.prototype.save;
C.prototype.save=async function(...args){
 const result=await save.apply(this,args);
 if(this.description==='Crash fixture') process.exit(77);
 return result;
};
