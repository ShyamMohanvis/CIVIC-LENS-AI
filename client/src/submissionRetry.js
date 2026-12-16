const prefix = 'civic.pending.v1.';
const lifetime = 24*60*60*1000;
const hex = bytes => Array.from(new Uint8Array(bytes), b => b.toString(16).padStart(2,'0')).join('');
const hash = bytes => crypto.subtle.digest('SHA-256', bytes).then(hex);

// Persist only an opaque key and a payload digest. Never retain photo bytes,
// GPS coordinates, complaint text or bearer credentials in this ledger.
export async function pendingSubmission(file,fields,owner) {
    const key = hex(crypto.getRandomValues(new Uint8Array(24)));
    if (!crypto.subtle) return {key};
    const fingerprint = await hash(new TextEncoder().encode(JSON.stringify([
        owner,fields,await hash(await file.arrayBuffer())
    ])));
    const slot=prefix+fingerprint;
    const reserve = () => {
        try {
            for(const name of Object.keys(localStorage).filter(n=>n.startsWith(prefix))) {
                const old=JSON.parse(localStorage.getItem(name));
                if(!old || old.expires<=Date.now()) localStorage.removeItem(name);
            }
            const previous=JSON.parse(localStorage.getItem(slot));
            if(previous?.expires>Date.now()) return previous;
            const row={slot,key,expires:Date.now()+lifetime};
            localStorage.setItem(slot,JSON.stringify(row));
            return row;
        } catch {return {key};}
    };
    return navigator.locks ? navigator.locks.request(slot,reserve) : reserve();
}

export function completeSubmission(row) {
    try {
        if(row.slot && JSON.parse(localStorage.getItem(row.slot))?.key===row.key) localStorage.removeItem(row.slot);
    } catch { /* Storage unavailable. The server remains authoritative. */ }
}
