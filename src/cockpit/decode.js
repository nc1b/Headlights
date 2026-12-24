// Pictures as plain numbers, in a thread or on the page.
const sheet = (w, h) => (typeof OffscreenCanvas === 'function' ? new OffscreenCanvas(w, h) : typeof document === 'object' ? Object.assign(document.createElement('canvas'), { width: w, height: h }) : null);
/** Can this thread take pictures apart by itself? */
export const canDecode = () => { try { return typeof createImageBitmap === 'function' && !!sheet(4, 4)?.getContext('2d'); } catch { return false; } };
export async function rgba(b) { const p = await createImageBitmap(new Blob([b], { type: 'image/webp' }), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }), c = sheet(p.width, p.height), g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(p, 0, 0); const d = g.getImageData(0, 0, p.width, p.height).data; p.close?.(); return { d, w: c.width, h: c.height }; }
