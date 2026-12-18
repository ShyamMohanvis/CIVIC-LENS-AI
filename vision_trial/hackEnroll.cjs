const m=require('../server/node_modules/mongoose');
const User=require('../server/models/User');
const crypto=require('node:crypto');
const otp=require('../server/node_modules/otplib');
(async()=>{
 if(!process.stdout.isTTY)throw Error('Run interactively in a private terminal');
 await m.connect('mongodb://127.0.0.1:27017/civic_clip_trial',{serverSelectionTimeoutMS:5000});
 const role=process.argv[2]||'MUNICIPAL_ADMIN';
 if(!['MUNICIPAL_OPERATOR','MUNICIPAL_ADMIN','STATE_ADMIN'].includes(role))throw Error('Invalid demo staff role');
 const employeeId='DEMO'+crypto.randomBytes(5).toString('hex').toUpperCase();
 const password=crypto.randomBytes(18).toString('base64url')+'7!a';
 const mfaSecret=otp.generateSecret();
 await User.create({employeeId,name:'Lucknow Demo '+role,role,email:employeeId+'@demo.gov.in',createdBy:new m.Types.ObjectId(),isVerified:true,password,mfaEnabled:true,mfaSecret,jurisdiction:{ulbCode:'UP-LKO-001',city:'Lucknow',state:'Uttar Pradesh'}});
 console.log('Local demo only. Save privately and enter this TOTP key in your authenticator before presenting.');
 console.log(role,'Employee ID',employeeId,'\nPassword',password,'\nAuthenticator setup key',mfaSecret);
})().catch(e=>{console.error('Enrollment failed',e.name);process.exitCode=1}).finally(()=>m.disconnect())
