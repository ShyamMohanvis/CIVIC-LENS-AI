const sharp = require('sharp');
const { calculateDistance } = require('./duplicateDetectionService');
const Complaint = require('../models/Complaint');

// Review hints only. Matching an asset cannot establish incident identity.
const concepts = new Map();
for (const group of [
    ['light','streetlight','streetlamp','lighting','lamp','lamppost','बत्ती'],
    ['damage','faulty','malfunctioning','broken','damaged','collapsed','cracked','टूटा'],
    ['leak','leaking','leakage','burst','leaks','ruptured','रिसाव'],
    ['trash','litter','refuse','rubbish','garbage','waste','कचरा'],
    ['manhole','sewer','मैनहोल'], ['water','पानी'], ['pothole','गड्ढा'],
    ['railing','railings','guardrail'], ['open','uncovered','missing']
]) for (const word of group) concepts.set(word,group[0]);

function terms(text) {
    const words=String(text||'').normalize('NFC').toLowerCase().replace(/street[ -]+light/g,'streetlight')
        .match(/[\p{L}\p{M}\p{N}]+/gu)||[];
    // Interpret outages only in a lighting context. Never infer an incident
    // from a shared asset number or a matching address alone.
    if(words.some(t=>concepts.get(t)==='light') && words.includes('out')) {
        words[words.indexOf('out')]='faulty';
    }
    return new Set(words.filter(t=>!['the','is','a','at','on','of','and','near'].includes(t))
        .map(t=>concepts.get(t)||t));
}
async function signature(uri) {
    if (!uri?.startsWith('data:image/')) return null;
    const pixels=await sharp(Buffer.from(uri.slice(uri.indexOf(',')+1),'base64'),{limitInputPixels:50000000})
        .rotate().resize(17,16,{fit:'fill'}).greyscale().raw().toBuffer();
    if (Math.max(...pixels)-Math.min(...pixels)<20) return null;
    let bits='';
    for(let i=0;i<pixels.length;i++) if(i%17!==16) bits+=pixels[i]>pixels[i+1]?'1':'0';
    return bits;
}
// Coarse RGB distributions complement edge hashes when the viewpoint changes.
async function palette(uri) {
    if (!uri?.startsWith('data:image/')) return null;
    const rgb = await sharp(Buffer.from(uri.slice(uri.indexOf(',')+1),'base64'),{limitInputPixels:50000000})
        .resize(64,64,{fit:'fill'}).removeAlpha().toColourspace('srgb').raw().toBuffer();
    const bins = Array(64).fill(0);
    for (let i=0;i<rgb.length;i+=3) bins[(rgb[i]>>6)*16+(rgb[i+1]>>6)*4+(rgb[i+2]>>6)]++;
    return bins.map(n=>Math.sqrt(n/4096));
}
function compare(a,b) {
    const meters=calculateDistance(a,b);
    const hours=Math.abs(a.time-b.time)/3600000;
    const left=terms(a.text),right=terms(b.text);
    const conflict=[...left,...right].some(x=>['no','not','never','fixed','repaired','restored','resolved','different','another','again','recurring','दुबारा','नहीं'].includes(x));
    const numbers=set=>[...set].filter(x=>/\p{N}/u.test(x)).sort().join(',');
    const common=[...left].filter(x=>right.has(x));
    const shared=common.length;
    if (shared<4 && !common.some(x=>['damage','trash','leak','open','pothole'].includes(x))) return null;
    const semantic=2*shared/Math.max(1,left.size+right.size);
    if(!a.hash || !b.hash || conflict || numbers(left)!==numbers(right) ||
       !(meters<=60 && hours<=168) || shared<2) return null;
    const visual=[...a.hash].filter((x,i)=>x===b.hash[i]).length/256;
    const score=.4*visual+.3*semantic+.2*Math.exp(-meters/30)+.1*Math.exp(-hours/48);
    if(visual<.78 || semantic<.5 || score<.72) {
        // Do not force radically different views through the near-copy rule.
        // Require substantial caption agreement and context for secondary review.
        if (!a.colors || !b.colors || shared<6 || semantic<.85 || hours>6 || meters>60) return null;
        const color=a.colors.reduce((v,x,i)=>v+x*b.colors[i],0);
        const context=.25*color+.15*visual+.35*semantic+.15*Math.exp(-meters/60)+.1*Math.exp(-hours/6);
        if (!(color>=.65 && context>=.80)) return null;
        return {visual,color,semantic,meters,hours,score:context,decision:'review',basis:'context'};
    }
    return {visual,semantic,meters,hours,score,decision:'review'};
}
async function suggest(imageUrl,text,lat,lng,category) {
    const hash=await signature(imageUrl);
    const a={lat:Number(lat),lng:Number(lng),text,hash,time:Date.now()};
    if(!hash || !text) return {hash,hints:[]};
    a.colors=await palette(imageUrl);
    const candidates=Complaint.find({category,status:{$ne:'resolved'},createdAt:{$gte:new Date(a.time-604800000)},
        location:{$near:{$geometry:{type:'Point',coordinates:[a.lng,a.lat]},$maxDistance:60}}})
        .select('location description createdAt imageUrl +reviewHash').limit(20).lean().cursor({batchSize:2});
    const hints=[];
    for await(const row of candidates) {
        const [x,y]=row.location.coordinates;
        const b={lat:y,lng:x,time:+row.createdAt,text:row.description,
            hash:row.reviewHash || await signature(row.imageUrl).catch(()=>null)};
        if (terms(a.text).size>=6 && terms(b.text).size>=6)
            b.colors=await palette(row.imageUrl).catch(()=>null);
        const evidence=compare(a,b);
        if(evidence) hints.push({candidate:row._id,...evidence});
    }
    return {hash,hints:hints.sort((x,y)=>y.score-x.score).slice(0,3)};
}
module.exports={compare,signature,suggest,palette};
