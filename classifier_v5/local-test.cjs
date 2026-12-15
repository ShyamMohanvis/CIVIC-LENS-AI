const assert = require('node:assert/strict');
const {verifySemanticDuplicate: verify} = require('../server/services/duplicateDetectionService');
const cases = [
 ['exact','Damaged lamp','Damaged lamp',0,true],
 ['punctuation','Damaged lamp.',' damaged   LAMP ',0,true],
 ['Hindi','सड़क टूटी','सड़क टूटी',0,true],
 ['small GPS shift','Open drain','Open drain',.00010,true],
 ['15m boundary outside','Open drain','Open drain',.00014,false],
 ['distant','Open drain','Open drain',.00080,false],
 ['different number','lamp 1','lamp 2',0,false],
 ['negation','water leaking','water not leaking',0,false],
 ['different','tree down','broken lamp',0,false],
 ['additional location','lamp down','lamp down near library',0,false],
 ['missing','sign broken',undefined,0,false],
 ['empty','   ','  ',0,false],
 ['missing coordinates','lamp','lamp',NaN,false],
 ['emoji only','💧','💧',0,false]
];
(async()=>{
 for(const [title,a,b,delta,expected] of cases){
  const result=await verify(a,26,80,b,26+delta,80);
  assert.equal(result.isDuplicate,expected,title);
  console.log('pass',title);
 }
})().catch(e=>{console.error(e);process.exitCode=1});
