process.env.GEMINI_API_KEY='';
if (!/^mongodb:\/\/127\.0\.0\.1:27017\/civic_v5_qa_[a-f0-9]+$/.test(process.env.MONGODB_URI)) throw Error('isolated database required');
const svc=require('../server/services/duplicateDetectionService');
const real=svc.verifySemanticDuplicate;
svc.verifySemanticDuplicate=async (...args)=>{
 console.log('stage2 texts',JSON.stringify([args[0],args[3]]));
 return real(...args);
};
require('../server/index');
