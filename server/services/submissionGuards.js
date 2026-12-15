const mongoose = require('mongoose');
const { randomUUID } = require('node:crypto');
const { setTimeout: sleep } = require('node:timers/promises');

const collection = () => mongoose.connection.db.collection('submission_guards');
async function initializeGuards() {
    await require('../models/Complaint').collection.createIndex({requestDigest:1}, {
        unique:true, partialFilterExpression:{requestDigest:{$type:'string'}}
    });
    await collection().createIndex({ expiresAt: 1 }, { expireAfterSeconds: 0 });
}

// Atomic _id reservation shared by Node processes. Expiry recovers crashed writers.
async function reserve(id, fields = {}, waitMs = 0) {
    const owner = randomUUID();
    const deadline = Date.now() + waitMs;
    do {
        try {
            await collection().updateOne(
                { _id: id, expiresAt: { $lte: new Date() } },
                { $set: { owner, expiresAt: new Date(Date.now() + 120000), ...fields } },
                { upsert: true }
            );
            const filter = { _id: id, owner };
            return {
                release: () => collection().deleteOne(filter),
                complete: (result) => collection().updateOne(filter, {
                    $set: { result, expiresAt: new Date(Date.now() + 86400000) }
                })
            };
        } catch (err) {
            if (err.code !== 11000) throw err;
            if (Date.now() >= deadline) return null;
            await sleep(60 + Math.floor(Math.random() * 60));
        }
    } while (true);
}

module.exports = { initializeGuards, reserve, lookup: id => collection().findOne({ _id: id }) };
