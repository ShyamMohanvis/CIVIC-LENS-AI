const {execFile} = require('node:child_process');
const path = require('node:path');
const python = process.env.CIVIC_PYTHON || path.resolve(__dirname, '../../../CivicLensAI_913_ULTIMATE_FINAL/.venv-cuda/Scripts/python.exe');
let active = 0;
module.exports = async file => {
  const manual = {status:'unavailable',raw_score:null,suggested_category:null,review_required:true};
  if (!file || active >= 2) return manual;
  active++;
  try {
    const {stdout} = await require('node:util').promisify(execFile)(python,
      ['-B',path.join(__dirname,'hog.py'),path.resolve(file)],
      {windowsHide:true,timeout:30000,env:{...process.env,OPENBLAS_NUM_THREADS:'1'}});
    return JSON.parse(stdout);
  } catch {return manual;}
  finally {active--;}
};
