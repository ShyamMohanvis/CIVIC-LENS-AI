const {spawn} = require('node:child_process');
const path = require('node:path');
const readline = require('node:readline');
const python = process.env.CIVIC_PYTHON || path.resolve(__dirname, '../../../CivicLensAI_913_ULTIMATE_FINAL/.venv-cuda/Scripts/python.exe');
const pool = new Set();
const manual = () => ({status:'unavailable',raw_score:null,suggested_category:null,review_required:true});

function worker() {
  const child = spawn(python, ['-B','-u',path.join(__dirname,'hog.py'),'--worker'], {
    windowsHide:true, stdio:['pipe','pipe','ignore'], env:{...process.env,OPENBLAS_NUM_THREADS:'1'}
  });
  const slot = {child};
  pool.add(slot);
  function stop() {
    if (!pool.delete(slot)) return;
    clearTimeout(slot.timer);
    if (slot.resolve) slot.resolve(manual());
    slot.resolve = null;
    child.kill();
  }
  slot.stop = stop;
  child.once('error',stop);
  child.once('exit',stop);
  child.stdin.on('error',stop);
  readline.createInterface({input:child.stdout}).on('line',line => {
    if (!slot.resolve) return stop();
    try {
      const result = JSON.parse(line);
      clearTimeout(slot.timer);
      slot.resolve(result);
      slot.resolve = null;
      if (result.status === 'unavailable') return stop();
      slot.timer = setTimeout(stop,120000);
    } catch { stop(); }
  });
  return slot;
}

async function classify(file) {
  if (!file) return manual();
  try {
    const slot = [...pool].find(s => !s.resolve) || (pool.size < 2 && worker());
    if (!slot) return manual();
    clearTimeout(slot.timer);
    return await new Promise(resolve => {
      slot.resolve = resolve;
      slot.timer = setTimeout(slot.stop,30000);
      slot.child.stdin.write(JSON.stringify(path.resolve(file))+'\n');
    });
  } catch { return manual(); }
};

// Bound both worker count and queue lifetime. Keep the manual path under overload.
let running = 0;
const waiting = [];
function dispatch() {
  while (running < 2 && waiting.length) {
    const job = waiting.shift();
    clearTimeout(job.timer);
    running++;
    classify(job.file).then(job.resolve, () => job.resolve(manual())).finally(() => {
      running--;
      dispatch();
    });
  }
}
// Retain the historical binary adapter for isolated evaluation only.
async function validateManual(file) {
  if (!file) return manual();
  try {
    const {size} = await require('node:fs/promises').stat(file);
    if (size > 5*1024*1024) throw Error('size');
    const image = require('sharp')(file,{limitInputPixels:35000000,failOn:'error'});
    const meta = await image.metadata();
    if (!['jpeg','png','webp'].includes(meta.format) || meta.pages>1) throw Error('format');
    await image.resize(32,32,{fit:'inside'}).raw().toBuffer();
    return {...manual(),error_code:'manual_selection'};
  } catch {
    return {...manual(),status:'invalid_input',error_code:'invalid_photo'};
  }
}
const trialVision = require('./visionTrial');
module.exports = file => {
  if (trialVision.trial && file) return validateManual(file).then(result =>
    result.status==='invalid_input' ? result : trialVision.predict(file));
  if (process.env.NODE_ENV!=='test' || process.env.HOG_DIAGNOSTIC!=='true') return validateManual(file);
  if (!file || waiting.length >= 8) return Promise.resolve(manual());
  return new Promise(resolve => {
    const job = {file, resolve};
    job.timer = setTimeout(() => {
      const index = waiting.indexOf(job);
      if (index >= 0) waiting.splice(index, 1);
      resolve(manual());
    }, 5000);
    waiting.push(job);
    dispatch();
  });
};
