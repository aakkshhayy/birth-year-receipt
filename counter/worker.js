// The visitor total shown at the bottom of the site. A Cloudflare Worker with one stored number: no cookies, no IDs, no addresses, nothing about who visited.
//   GET  /  -> {"total": 123}            read it
//   POST /  -> {"total": 124}            add one (only from the site itself)
import { DurableObject } from 'cloudflare:workers';
export class Total extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    ctx.storage.sql.exec('CREATE TABLE IF NOT EXISTS total (id INTEGER PRIMARY KEY CHECK (id = 1), n INTEGER NOT NULL)');
    ctx.storage.sql.exec('INSERT OR IGNORE INTO total (id, n) VALUES (1, 0)');
  }
  read() { return this.ctx.storage.sql.exec('SELECT n FROM total').one().n; }
  add() { return this.ctx.storage.sql.exec('UPDATE total SET n = n + 1 RETURNING n').one().n; }
}
export default {
  async fetch(request, env) {
    const headers = { 'Access-Control-Allow-Origin': env.SITE, 'Access-Control-Allow-Methods': 'GET, POST', 'Cache-Control': 'no-store' };
    if (new URL(request.url).pathname !== '/') return new Response('Not found', { status: 404 });
    if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers });
    if (request.method !== 'GET' && request.method !== 'POST') return new Response('Use GET or POST', { status: 405, headers });
    if (request.method === 'POST' && request.headers.get('Origin') !== env.SITE) return new Response('Only the site can add to the total', { status: 403, headers });
    const all = env.TOTAL.get(env.TOTAL.idFromName('all'));
    return Response.json({ total: request.method === 'POST' ? await all.add() : await all.read() }, { headers });
  },
};
