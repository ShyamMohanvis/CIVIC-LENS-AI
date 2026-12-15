const { createHash } = require('node:crypto');
const fs = require('node:fs/promises');
const guards = require('../services/submissionGuards');
const digest = value => createHash('sha256').update(value).digest('hex');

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
    const guard = await guards.reserve(id, { fingerprint, result: null });
    if (!guard) {
        const existing = await guards.lookup(id);
        if (existing?.fingerprint !== fingerprint || !existing.result) {
            return res.status(409).json({ success: false, error: 'Key in use or request changed.' });
        }
        const { status, body } = existing.result;
        return res.status(status).json({ ...body, _idempotent: true, _cached: true });
    }
    const json = res.json.bind(res);
    res.json = async body => {
        const status = res.statusCode;
        try {
            if (status >= 200 && status < 300) await guard.complete({ status, body: JSON.parse(JSON.stringify(body)) });
            else await guard.release();
        } catch {
            console.error('Submission receipt write failed');
        }
        return json(body);
    };
    next();
};

const optionalIdempotencyKey = (req, res, next) => next();
module.exports = { requireIdempotencyKey, optionalIdempotencyKey };
