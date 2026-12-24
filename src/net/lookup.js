// How two computers that only know six digits find each other. They need somebody who introduces them; after that they talk directly.
// 1. Windows on the same computer find each other by themselves. 2. Everybody else through PeerJS's free public service (0.peerjs.com): it passes on where the computers are, nothing of the game goes through it.
// 3. Without any service: an invitation as a piece of text that one hands over by oneself (see pack / unpack below).
// The service only passes on what looks exactly like PeerJS's own messages, and hangs up on everything else.
const LINE = 'dc_headlights', HOST = 'wss://0.peerjs.com/peerjs', rnd = (n) => [...crypto.getRandomValues(new Uint8Array(n))].map((x) => (x % 36).toString(36)).join('');
export const ICE = { iceServers: [{ urls: 'stun:stun.l.google.com:19302' }, { urls: ['turn:eu-0.turn.peerjs.com:3478', 'turn:us-0.turn.peerjs.com:3478'], username: 'peerjs', credential: 'peerjsp' }] };

/** One's own address at the introducers. onWord(from, kind, data) */
export class Lookup {
  constructor(id, onWord, onGone) {
    this.id = id; this.onWord = onWord; this.onGone = onGone; this.closed = false; this.online = false; this.beat = 0;
    try { this.bc = new BroadcastChannel('headlights-lookup'); this.bc.onmessage = (e) => { const m = e.data; if (!m || typeof m !== 'object' || m.to !== this.id || typeof m.from !== 'string') return; if (m.kind === 'who') { this.bc.postMessage({ to: m.from, from: this.id, kind: 'here' }); return; } this.onWord(m.from, m.kind, m.data); }; } catch { this.bc = null; }
  }
  /** Is somebody with this address on this very computer? */
  near(id) { return new Promise((ok) => { if (!this.bc) return ok(false); const old = this.onWord, end = (v) => { this.onWord = old; clearTimeout(t); ok(v); }, t = setTimeout(() => end(false), 350); this.onWord = (from, kind, data) => { if (from === id && kind === 'here') end(true); else old(from, kind, data); }; this.bc.postMessage({ to: id, from: this.id, kind: 'who' }); }); }
  /** 'ok', 'taken' or 'unreachable' */
  open(wait = 9000) {
    return new Promise((ok) => {
      let over = false; const end = (v) => { if (!over) { over = true; clearTimeout(t); this.online = v === 'ok'; ok(v); } }, t = setTimeout(() => { end('unreachable'); this.ws?.close(); }, wait);
      try { this.ws = new WebSocket(`${HOST}?key=peerjs&id=${encodeURIComponent(this.id)}&token=${rnd(10)}&version=1.5.4`); } catch { return end('unreachable'); }
      this.ws.onmessage = (e) => { let m; try { m = JSON.parse(e.data); } catch { return; } if (m.type === 'OPEN') { clearInterval(this.beat); this.beat = setInterval(() => { if (this.ws?.readyState === 1) this.ws.send('{"type":"HEARTBEAT"}'); }, 5000); end('ok'); } else if (m.type === 'ID-TAKEN') end('taken'); else if (m.type === 'ERROR') end('unreachable'); else if (m.type === 'EXPIRE') this.onWord(String(m.src ?? ''), 'nobody'); else if (typeof m.src === 'string' && m.payload?.connectionId === LINE) { if (m.type === 'OFFER' || m.type === 'ANSWER') this.onWord(m.src, m.type.toLowerCase(), { sdp: m.payload.sdp?.sdp }); else if (m.type === 'CANDIDATE') this.onWord(m.src, 'way', m.payload.candidate); } };
      this.ws.onerror = () => end('unreachable'); this.ws.onclose = () => { const was = this.online; this.online = false; clearInterval(this.beat); end('unreachable'); if (was && !this.closed) this.onGone?.(); };
    });
  }
  say(to, kind, data, local) { if (local) this.bc?.postMessage({ to, from: this.id, kind, data }); else if (this.ws?.readyState === 1) this.ws.send(JSON.stringify({ type: { offer: 'OFFER', answer: 'ANSWER', way: 'CANDIDATE' }[kind], dst: to, payload: { type: 'data', connectionId: LINE, ...(kind === 'way' ? { candidate: data } : { sdp: { type: kind, sdp: data.sdp } }), ...(kind === 'offer' ? { label: LINE, reliable: true, serialization: 'raw' } : {}) } })); }
  close() { this.closed = true; clearInterval(this.beat); try { this.ws?.close(); } catch { /* closed already */ } try { this.bc?.close(); } catch { /* same */ } this.ws = this.bc = null; }
}
export const guestId = () => 'headlights-g-' + rnd(16), roomId = (code) => 'headlights-r-' + code;

// ---- an invitation one can hand over: only the few facts out of the long description that a browser makes
const b64 = (s) => btoa(s).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, ''), un64 = (s) => atob(s.replace(/-/g, '+').replace(/_/g, '/'));
export function packInvite(desc, extra = {}) {
  const s = desc.sdp, one = (r) => r.exec(s)?.[1] ?? '', ways = [...s.matchAll(/^a=candidate:\S+ 1 (udp|UDP) (\d+) (\S+) (\d+) typ (\S+)(?: raddr \S+ rport \d+)?/gm)].map((m) => [m[3], +m[4], m[5] === 'host' ? 0 : m[5] === 'srflx' ? 1 : 2]).slice(0, 8), fp = one(/^a=fingerprint:sha-256 (\S+)/m).split(':').map((x) => String.fromCharCode(parseInt(x, 16))).join('');
  return 'HL' + (desc.type === 'offer' ? 'A' : 'B') + '.' + b64(JSON.stringify([one(/^a=ice-ufrag:(\S+)/m), one(/^a=ice-pwd:(\S+)/m), b64(fp), one(/^a=setup:(\S+)/m), ways, extra])) + '.'; // the last dot says where it ends: people write things after it
}
export function unpackInvite(text) {
  const t = String(text ?? '').replace(/\s+/g, ''), m = /HL([AB])\.([A-Za-z0-9_-]{40,4000})\./.exec(t); if (!m) return null; let a; try { a = JSON.parse(un64(m[2])); } catch { return null; } if (!Array.isArray(a) || a.length < 6) return null; const [uf, pw, fp, setup, ways, extra] = a, plain = (x, r) => typeof x === 'string' && r.test(x); if (!plain(uf, /^[\w+/]{3,64}$/) || !plain(pw, /^[\w+/]{20,128}$/) || !plain(fp, /^[\w-]{40,50}$/) || !plain(setup, /^(actpass|active|passive)$/) || !Array.isArray(ways)) return null;
  const hex = [...un64(fp)].map((c) => c.charCodeAt(0).toString(16).padStart(2, '0').toUpperCase()).join(':'), lines = ways.slice(0, 8).filter((w) => Array.isArray(w) && plain(w[0], /^[\w.:-]{2,80}$/) && Number.isInteger(w[1]) && w[1] > 0 && w[1] < 65536).map(([ip, port, k], i) => `a=candidate:${i + 1} 1 udp ${2113937151 - i * 256 - k * 400000000} ${ip} ${port} typ ${['host', 'srflx', 'relay'][k] ?? 'host'}${k ? ' raddr 0.0.0.0 rport 0' : ''}`);
  return { extra: extra && typeof extra === 'object' ? extra : {}, desc: { type: m[1] === 'A' ? 'offer' : 'answer', sdp: ['v=0', 'o=- 4611731400430051336 2 IN IP4 127.0.0.1', 's=-', 't=0 0', 'a=group:BUNDLE 0', 'a=msid-semantic: WMS', 'm=application 9 UDP/DTLS/SCTP webrtc-datachannel', 'c=IN IP4 0.0.0.0', `a=ice-ufrag:${uf}`, `a=ice-pwd:${pw}`, `a=fingerprint:sha-256 ${hex}`, `a=setup:${setup}`, 'a=mid:0', 'a=sctp-port:5000', 'a=max-message-size:262144', ...lines, ''].join('\r\n') } };
}
