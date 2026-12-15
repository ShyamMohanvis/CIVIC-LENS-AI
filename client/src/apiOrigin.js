const configured = import.meta.env.VITE_API_URL;
const fallback = import.meta.env.DEV ? 'http://localhost:5000' : window.location.origin;
const url = new URL(configured || fallback);
if (!['http:', 'https:'].includes(url.protocol) || url.username || url.password ||
    url.pathname !== '/' || url.search || url.hash ||
    (window.location.protocol === 'https:' && url.protocol !== 'https:')) {
    throw new Error('VITE_API_URL must be a valid API origin with no path or credentials.');
}
export const API_ORIGIN = url.origin;
