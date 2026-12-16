const crypto=require('node:crypto');
const key=()=>crypto.createHmac('sha256',process.env.JWT_SECRET).update('sos:code:v1').digest();
function seal(id,code) {
    const iv=crypto.randomBytes(12);
    const cipher=crypto.createCipheriv('aes-256-gcm',key(),iv);
    cipher.setAAD(Buffer.from(String(id)));
    const ciphertext=Buffer.concat([cipher.update(code,'utf8'),cipher.final()]);
    return 'v1.'+Buffer.concat([iv,cipher.getAuthTag(),ciphertext]).toString('base64url');
}
function open(id,value) {
    // Existing, still active codes expire under the same five-minute rule.
    if (/^\d{4}$/.test(value)) return value;
    if (!value?.startsWith('v1.')) return null;
    try {
        const data=Buffer.from(value.slice(3),'base64url');
        const decipher=crypto.createDecipheriv('aes-256-gcm',key(),data.subarray(0,12));
        decipher.setAAD(Buffer.from(String(id)));
        decipher.setAuthTag(data.subarray(12,28));
        return Buffer.concat([decipher.update(data.subarray(28)),decipher.final()]).toString();
    } catch {return null;}
}
module.exports={seal,open};
