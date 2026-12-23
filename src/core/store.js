// What this computer remembers. Everything that is read is checked, somebody may have written anything there.
const KEY = 'headlights.';
export const keep = (k, v) => { try { localStorage.setItem(KEY + k, JSON.stringify(v)); return true; } catch { return false; } };
export const kept = (k, check = (x) => x) => { let v = null; try { v = JSON.parse(localStorage.getItem(KEY + k) ?? 'null'); } catch { /* not there, or not ours */ } return check(v); };
