// A small PNG writer with a colour table. The receipts use a handful of flat colours, so this makes files about a third of the usual size.
import { deflateSync, crc32 } from 'node:zlib';
const chunk = (type: string, data: Buffer) => { const b = Buffer.alloc(12 + data.length); b.writeUInt32BE(data.length, 0); b.write(type, 4, 'latin1'); data.copy(b, 8); b.writeUInt32BE(crc32(b.subarray(4, 8 + data.length)), 8 + data.length); return b; };
export function png(rgba: Uint8Array, w: number, h: number, max = 32): Buffer {
  const px = new Uint32Array(rgba.buffer, rgba.byteOffset, w * h), count = new Map<number, number>(); let last = -1, run = 0;
  for (let i = 0; i < px.length; i++) { if (px[i] === last) run++; else { if (run) count.set(last, (count.get(last) ?? 0) + run); last = px[i]; run = 1; } } count.set(last, (count.get(last) ?? 0) + run);
  const rgb = (c: number) => [c & 255, (c >> 8) & 255, (c >> 16) & 255], far = (a: number[], b: number[]) => (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2;
  const byUse = [...count].sort((a, b) => b[1] - a[1]).map(([c]) => c), table: number[][] = []; // common colours first, skipping near-duplicates
  for (const gap of [900, 300, 60, 0]) for (const c of byUse) { if (table.length >= max) break; const v = rgb(c); if (table.every((t) => far(t, v) > gap)) table.push(v); }
  const to = new Map<number, number>(); for (const c of byUse) { const v = rgb(c); let best = 0, d = 1e9; table.forEach((t, i) => { const q = far(t, v); if (q < d) [best, d] = [i, q]; }); to.set(c, best); }
  const raw = Buffer.alloc((w + 1) * h); let o = 0, i = 0; last = -1; let idx = 0;
  for (let y = 0; y < h; y++) { raw[o++] = 0; for (let x = 0; x < w; x++, i++) { if (px[i] !== last) { last = px[i]; idx = to.get(last)!; } raw[o++] = idx; } }
  const head = Buffer.alloc(13); head.writeUInt32BE(w, 0); head.writeUInt32BE(h, 4); head[8] = 8; head[9] = 3;
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', head), chunk('PLTE', Buffer.from(table.flat())), chunk('IDAT', deflateSync(raw, { level: 9 })), chunk('IEND', Buffer.alloc(0))]);
}
