import { App } from './ui/app.js';
const app = new App(document.getElementById('ui'));
if (/(^#|&)dev\b/.test(location.hash)) window.HL = app; // a handle for the tests
app.start().catch((e) => { console.error(e); const d = document.createElement('div'); d.className = 'load'; d.textContent = `The game could not start here: ${e.message}`; document.getElementById('ui').replaceChildren(d); });
try { if (location.protocol.startsWith('http') && isSecureContext) navigator.serviceWorker?.register('sw.js').catch(() => {}); } catch { /* not in a preview window */ } // on a web page: stays on this computer after the first visit
