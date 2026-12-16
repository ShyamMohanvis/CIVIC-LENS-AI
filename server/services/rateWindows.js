const mongoose = require('mongoose');
const {createHmac} = require('node:crypto');
const counters = () => mongoose.connection.db.collection('api_rate_windows');

async function initialize() {
    await counters().createIndex({resetTime:1},{expireAfterSeconds:0});
}

// Atomic per-key sliding start, fixed-duration windows shared across workers.
// Mongo server time avoids resets from application clock skew. TTL is cleanup only.
function store(scope) {
    return {
        prefix:scope+':',
        init(options) { this.duration = options.windowMs; },
        async increment(key) {
            const digest = createHmac('sha256',process.env.JWT_SECRET).update(scope+'|'+key).digest('hex');
            const expired = {$lte:[{$ifNull:['$resetTime',new Date(0)]},'$$NOW']};
            const update = [{$set:{
                totalHits:{$cond:[expired,1,{$add:['$totalHits',1]}]},
                resetTime:{$cond:[expired,{$add:['$$NOW',this.duration]},'$resetTime']}
            }}];
            const options={upsert:true,returnDocument:'after',includeResultMetadata:false};
            try {
                return await counters().findOneAndUpdate({_id:digest},update,options);
            } catch(e) {
                if(e.code!==11000) throw e;
                return counters().findOneAndUpdate({_id:digest},update,options);
            }
        },
        async decrement(key) {
            const digest=createHmac('sha256',process.env.JWT_SECRET).update(scope+'|'+key).digest('hex');
            await counters().updateOne({_id:digest,totalHits:{$gt:0}},{$inc:{totalHits:-1}});
        },
        async resetKey(key) {
            const digest=createHmac('sha256',process.env.JWT_SECRET).update(scope+'|'+key).digest('hex');
            await counters().deleteOne({_id:digest});
        }
    };
}
module.exports={initialize,store};
