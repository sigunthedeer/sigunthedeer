export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, t) => a + (b - a) * t;
export const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
export const ease = t => { t = clamp(t); return t * t * t * (t * (t * 6 - 15) + 10); };
export const easeOut = (t, p = 3) => 1 - Math.pow(1 - clamp(t), p);
export const easeIn = (t, p = 3) => Math.pow(clamp(t), p);
export const easeIO = (t, p = 3) => { t = clamp(t); return t < .5 ? .5 * Math.pow(2 * t, p) : 1 - .5 * Math.pow(2 - 2 * t, p); };
export const prog = (a, b, x) => clamp((x - a) / (b - a));
export const rng = (s = 1) => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
const H = (x, y, z) => { let h = Math.imul(x, 374761393) + Math.imul(y, 668265263) + Math.imul(z, 2147483647 ^ 1274126177) | 0; h = Math.imul(h ^ h >>> 13, 1274126177); return ((h ^ h >>> 16) >>> 0) / 4294967296; };
const q = t => t * t * t * (t * (t * 6 - 15) + 10);
export const noise = (x, y = 0, z = 0) => {
  const X = Math.floor(x), Y = Math.floor(y), Z = Math.floor(z), u = q(x - X), v = q(y - Y), w = q(z - Z);
  const a = lerp(lerp(H(X, Y, Z), H(X + 1, Y, Z), u), lerp(H(X, Y + 1, Z), H(X + 1, Y + 1, Z), u), v);
  if (w === 0) return a;
  return lerp(a, lerp(lerp(H(X, Y, Z + 1), H(X + 1, Y, Z + 1), u), lerp(H(X, Y + 1, Z + 1), H(X + 1, Y + 1, Z + 1), u), v), w);
};
export const fbm = (x, y, o = 5, z = 0) => { let a = .5, s = 0; for (let i = 0; i < o; i++) { s += a * noise(x, y, z); [x, y] = [1.6 * x + 1.2 * y + 17.3, -1.2 * x + 1.6 * y + 9.1]; z = z * 2 + 3.7; a *= .5; } return s; };
// Ağır hesapları (heykel, gökyüzü) diske bir kez yazar
export async function cached(key, make) {
  const r = await fetch('/cache/' + key); if (r.ok) return unpack(await r.arrayBuffer());
  const o = await make(); await fetch('/cache/' + key, { method: 'POST', body: pack(o) }); return o;
}
const T = { Float32Array, Uint32Array, Uint16Array, Uint8Array };
function pack(o) {
  const meta = {}, bufs = []; let off = 0;
  for (const k in o) { const b = new Uint8Array(o[k].buffer, o[k].byteOffset, o[k].byteLength); meta[k] = [o[k].constructor.name, off, o[k].length]; bufs.push(b); off += b.length + (8 - b.length % 8) % 8; }
  const j = new TextEncoder().encode(JSON.stringify(meta)), hl = Math.ceil((4 + j.length) / 8) * 8, out = new Uint8Array(hl + off);
  new DataView(out.buffer).setUint32(0, j.length, true); out.set(j, 4); let i = 0; for (const k in meta) out.set(bufs[i++], hl + meta[k][1]); return out;
}
function unpack(b) { const n = new DataView(b).getUint32(0, true), meta = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, n))), hl = Math.ceil((4 + n) / 8) * 8, o = {}; for (const k in meta) o[k] = new T[meta[k][0]](b, hl + meta[k][1], meta[k][2]); return o; }
