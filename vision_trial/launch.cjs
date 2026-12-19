const path=require('node:path');
const crypto=require('node:crypto');
process.chdir(path.resolve(__dirname,'../server'));
Object.assign(process.env,{
  NODE_ENV:'test',HOST:'127.0.0.1',PORT:'5074',CIVIC_VISION_TRIAL:process.env.CIVIC_LOCAL_MODE==='manual'?'0':'1',
  JWT_SECRET:crypto.randomBytes(48).toString('hex'),
  MONGODB_URI:'mongodb://127.0.0.1:27017/civic_clip_trial',
  CORS_ORIGIN:'http://localhost:5174',GEMINI_API_KEY:'',GROQ_API_KEY:'',
  INCIDENT_REVIEW_ENABLED:'true',DUPLICATE_DETECTION_ENABLED:'true',HOG_DIAGNOSTIC:'false'
});
require('../server/index');
