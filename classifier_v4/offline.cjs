const path=require('node:path');
process.chdir(path.resolve(__dirname,'../server'));
process.env.GEMINI_API_KEY='';
process.env.GROQ_API_KEY='';
require('../server/index.js');
