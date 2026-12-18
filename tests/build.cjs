const {execFileSync}=require('node:child_process');
const path=require('node:path');
const temp = path.resolve(__dirname, '../.local/dashboard-temp');
require('node:fs').mkdirSync(temp, {recursive:true});
process.env.TEMP = process.env.TMP = temp;
process.argv.push('--dashboards');
execFileSync(process.execPath,['node_modules/vite/bin/vite.js','build','--outDir','../.local/dashboard-ui','--emptyOutDir'],{
  cwd:path.resolve(__dirname,'../client'),windowsHide:true,
  env:{...process.env,VITE_API_URL:'http://127.0.0.1:5097',VITE_CIVIC_TRIAL:'true'}
});
require('./workflow.cjs');
