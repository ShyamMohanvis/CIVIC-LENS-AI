const path=require('node:path');
const {spawn}=require('node:child_process');
const readline=require('node:readline');
const trial=process.env.NODE_ENV==='test' && process.env.CIVIC_VISION_TRIAL==='1'
    && process.env.HOST==='127.0.0.1' && process.env.PORT==='5074'
    && process.env.MONGODB_URI==='mongodb://127.0.0.1:27017/civic_clip_trial';
const fallback=()=>({status:'unavailable',suggested_category:null,raw_score:null,review_required:true,experimental:true});
const allowed=new Set(['water','electricity','pothole','infrastructure','open_manhole','garbage']);
let instance=null,backoff=0;
const queue=[];
function pump(){
    const s=instance;
    if (!s?.ready || s.job || !queue.length) return;
    s.job=queue.shift();
    s.child.stdin.write(JSON.stringify(s.job.file)+'\n');
}
function start(){
    if(!trial || instance || Date.now()<backoff) return;
    const folder=path.resolve(__dirname,'../../vision_trial');
    const python=process.env.CIVIC_PYTHON || path.resolve(folder,'../.local/venv/Scripts/python.exe');
    const env={};
    for(const k of ['SystemRoot','PATH','WINDIR','PATHEXT','USERPROFILE','LOCALAPPDATA','CUDA_PATH']) if(process.env[k]) env[k]=process.env[k];
    const child=spawn(python,['-B','-u','worker.py'],{cwd:folder,windowsHide:true,stdio:['pipe','pipe','inherit'],
        env:{...env,CIVIC_LOCAL_MODE:process.env.CIVIC_LOCAL_MODE==='research'?'research':'run',TEMP:folder,TMP:folder,PYTHONUTF8:'1',HF_HUB_OFFLINE:'1',HF_HOME:path.resolve(folder,'../classifier_v3/hf'),
        TORCH_HOME:path.resolve(folder,'../../torch-cache'),CUDA_CACHE_PATH:path.join(folder,'cuda'),
        PYTHONPATH:[path.resolve(folder,'../classifier_v2/runtime'),path.resolve(folder,'../classifier_v3/lib')].join(path.delimiter)}});
    const s=instance={child,ready:false,job:null};
    function stop(){
        if(instance!==s)return;
        cache.clear();
        instance=null;backoff=Date.now()+15000;
        clearTimeout(s.startup);
        child.kill();
        if(s.job)s.job.done(fallback());
        for(const j of queue.splice(0))j.done(fallback());
    }
    s.stop=stop;
    s.startup=setTimeout(stop,90000);
    child.on('error',stop);child.on('exit',stop);child.stdin.on('error',stop);
    readline.createInterface({input:child.stdout}).on('line',line=>{
        try{
            const r=JSON.parse(line);
            if(!s.ready && r.ready){
                clearTimeout(s.startup);s.ready=true;
                console.log('Vision trial ready',r.devices);
            }else if(s.job && s.ready){
                if(r.suggested_category!==null && !allowed.has(r.suggested_category))return stop();
                s.job.done(r);s.job=null;
            }else return stop();
            pump();
        }catch{stop();}
    });
}
function predict(file){
    start();
    if(instance && !instance.ready)return Promise.resolve({...fallback(),error_code:'warming'});
    if(!instance?.ready || queue.length>=6)return Promise.resolve(fallback());
    return new Promise(resolve=>{
        const j={file:path.resolve(file),done:r=>{clearTimeout(timer);resolve(r)}};
        const timer=setTimeout(()=>{
            if(instance?.job===j)return instance.stop();
            const i=queue.indexOf(j);
            if(i>=0)queue.splice(i,1);
            resolve(fallback());
        },8000);
        queue.push(j);pump();
    });
}

// Keep only a process-local digest and the validated suggestion. Avoid retrying
// the same GPU pass at submission and coalesce concurrent identical uploads.
const cache = new Map();
if(trial)start();
async function cached(file) {
    const bytes=await require('node:fs/promises').readFile(file);
    const id=require('node:crypto').createHash('sha256').update(bytes).digest('hex');
    const now=Date.now();
    for (const [key,row] of cache) if(row.until<=now) cache.delete(key);
    if(!instance?.ready)return predict(file);
    if(cache.has(id))return cache.get(id).result;
    if(cache.size>=32)cache.delete(cache.keys().next().value);
    const result=predict(file).then(r=>{
        if(r.status!=='ok' && cache.get(id)?.result===result)cache.delete(id);
        return r;
    });
    cache.set(id,{until:now+120000,result});
    return result;
}
function status(){
    if (!trial) return 'disabled';
    if (!instance && Date.now()>=backoff) start();
    return instance?.ready?'ready':instance?'warming':'unavailable';
}
module.exports={trial,status,predict:file=>cached(file).catch(fallback)};
