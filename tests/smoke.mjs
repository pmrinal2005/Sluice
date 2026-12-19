import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
const base = process.argv[2];
async function get(path, options) {
  const response = await fetch(base+path, {signal:AbortSignal.timeout(45000), ...options});
  assert.equal(response.status, 200, path);
  return response;
}
assert.equal((await (await get('/api/health')).json()).ok,true);
assert.ok(Object.values(await (await get('/readyz')).json()).every(Boolean));
assert.deepEqual(await (await get('/.well-known/architecture.json')).json(),JSON.parse(await readFile('architecture.lock.json','utf8')));
assert.equal((await (await get('/v1/policies/packs')).json()).length,6);
const {id}=await (await get('/simulate/replay',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({n:500,seed:42})})).json();
const stream=await get(`/simulate/runs/${id}/stream`);
assert.match(stream.headers.get('content-type'),/^text\/event-stream/);
const records=(await stream.text()).trim().split('\n\n').map(frame=>JSON.parse(frame.slice(5)));
assert.ok(records.length>1 && records.at(-1).done && !records.at(-1).failed);
assert.equal(records.at(-1).t,500);
assert.equal(records.at(-1).errors,0);
console.log('Next HTTP + SSE:',records.length,'frames, 500/500');
