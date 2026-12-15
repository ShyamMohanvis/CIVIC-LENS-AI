const { createHash } = require('node:crypto');
const fs = require('node:fs/promises');
const guards = require('../services/submissionGuards');
const digest = value => createHash('sha256').update(value).digest('hex');

// The receipt is inserted in the same BSON document as the ticket. Neither a
// second process nor a crash between save and response can create another row.
async function replay(req,res) {
    const doc=await require('../models/Complaint').findOne({requestDigest:req.requestDigest})
        .select('+payloadDigest +receipt').lean();
    if (!doc) return false;
    if (doc.payloadDigest !== req.payloadDigest) {
        res.status(409).json({success:false,error:'Request changed. Use a new key.'});
    } else {
        const {receipt,payloadDigest,...data}=doc;
        delete data.auditLog;
        res.status(201).json({...receipt,data,_idempotent:true,_cached:true});
    }
    return true;
}

const requireIdempotencyKey = async (req, res, next) => {
    const key = req.headers['idempotency-key'];
    if (!key || key.length < 8 || key.length > 128) {
        return res.status(422).json({ success:false, error:'Idempotency-Key must be between 8 and 128 characters.' });
    }
    const fingerprint = digest(JSON.stringify([
        Object.entries(req.body).sort(([a], [b]) => a.localeCompare(b)),
        req.file ? digest(await fs.readFile(req.file.path)) : null
    ]));
    const principal = req.user ? String(req.user._id) : 'guest:' + req.ip;
    const id = 'retry:' + digest(JSON.stringify([principal, req.method, req.originalUrl, key]));
    req.requestDigest=digest(JSON.stringify([principal,req.method,req.baseUrl,key]));
    req.payloadDigest=fingerprint;
    if (await replay(req,res)) return;
    // Honor unexpired V6 receipts across the upgrade.
    const old=await guards.lookup(id);
    if (old && old.expiresAt > new Date()) {
        if (old.fingerprint!==fingerprint || !old.result) return res.status(409).json({error:'Key in use or changed'});
        return res.status(old.result.status).json({...old.result.body,_idempotent:true,_cached:true});
    }
    next();
};

const optionalIdempotencyKey = (req, res, next) => next();
module.exports = { replay, requireIdempotencyKey, optionalIdempotencyKey };
