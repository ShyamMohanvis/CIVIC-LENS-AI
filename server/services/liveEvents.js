const mongoose=require('mongoose');
const {randomUUID}=require('crypto');
const nodeId=randomUUID();
const events=()=>mongoose.connection.db.collection('socket_events');
const routes={
    NEW_COMPLAINT:['/'], COMPLAINT_UPDATED:['/'],
    STAFF_ALERT:['/','emergency_alerts','NEW_SOS_ALERT'],
    PUBLIC_ALERT:['/','public_emergencies','NEW_SOS_ALERT'],
    NEW_SOS:['/emergency'],
    EMERGENCY_STATUS_UPDATE:['/',['public_emergencies','emergency_alerts']],
    emergency_acknowledged:['/','emergency_alerts'],
    EMERGENCY_RESOLVED:['/','emergency_alerts'],
    START_SOS_TIMER:['/'], EMERGENCY_ESCALATED:['/','emergency_alerts']
};
let server;
const seen=new Map();
function deliver(event) {
    if(!Object.hasOwn(routes,event.name)) return;
    const [ns,rooms,wire=event.name]=routes[event.name];
    const channel=server.of(ns);
    if(ns==='/emergency' || rooms==='emergency_alerts' || Array.isArray(rooms)) {
        // Recheck approval, MFA and token expiry on delivery, including remote events.
        if(Array.isArray(rooms)) channel.to('public_emergencies').emit(wire,event.payload);
        for(const socket of channel.sockets.values()) {
            if(ns==='/' && (!socket.rooms.has('emergency_alerts') ||
                (Array.isArray(rooms)&&socket.rooms.has('public_emergencies')))) continue;
            const req={headers:{authorization:'Bearer '+socket.staffToken}};
            require('../middleware/authMiddleware').optionalAuth(req,null,()=>{
                if(['MUNICIPAL_OPERATOR','MUNICIPAL_ADMIN','STATE_ADMIN'].includes(req.user?.role)) {
                    socket.emit(wire,event.payload);
                } else {
                    socket.leave('emergency_alerts');
                    if (ns==='/emergency') socket.disconnect();
                }
            });
        }
        return;
    }
    (rooms?channel.to(rooms):channel).emit(wire,event.payload);
}
function publish(name,payload) {
    if(!server || !Object.hasOwn(routes,name)) return;
    // Only the listed application notifications cross workers. Reporter codes
    // use the separate receipt-bound path and never enter this collection.
    const row={_id:randomUUID(),nodeId,name,payload,expiresAt:new Date(Date.now()+60000)};
    deliver(row);
    events().insertOne(row).catch(()=>console.error('Remote socket notification unavailable'));
}
async function initialize(io) {
    server=io;
    const started=Date.now();
    await events().createIndex({expiresAt:1},{expireAfterSeconds:0});
    let pending=false;
    const timer=setInterval(async()=>{
        if(pending || mongoose.connection.readyState!==1) return;
        pending=true;
        try {
            const now=Date.now();
            for(const [id,until] of seen) if(until<=now) seen.delete(id);
            const rows=await events().find({nodeId:{$ne:nodeId},expiresAt:{$gt:new Date(Math.max(now,started+60000))}},
                {projection:{_id:1,expiresAt:1}}).toArray();
            const ids=rows.filter(r=>!seen.has(r._id)).map(r=>r._id);
            if(!ids.length) return;
            for await(const row of events().find({_id:{$in:ids}}).sort({$natural:1})) {
                seen.set(row._id,+row.expiresAt);
                deliver(row);
            }
        } catch { console.error('Remote socket synchronization deferred'); }
        finally {pending=false;}
    },750);
    timer.unref();
    io.httpServer.once('close',()=>clearInterval(timer));
}
module.exports={initialize,publish};
