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

module.exports = async file => {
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
