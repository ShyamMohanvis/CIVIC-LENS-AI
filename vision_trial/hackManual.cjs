const crypto=require('crypto')
process.chdir(require('path').resolve(__dirname,'../server'))
Object.assign(process.env,{NODE_ENV:'test',HOST:'127.0.0.1',PORT:'5000',CORS_ORIGIN:'http://localhost:5173',JWT_SECRET:crypto.randomBytes(48).toString('hex'),MONGODB_URI:'mongodb://127.0.0.1:27017/civic_hack_manual',GEMINI_API_KEY:'',GROQ_API_KEY:'',CIVIC_VISION_TRIAL:'0'})
require('../server/index')
