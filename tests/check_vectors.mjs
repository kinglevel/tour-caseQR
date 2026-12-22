// Independent cross-check of framing, key fields and examples in SPEC.md.
import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';

const load = name => readFileSync(new URL('../' + name, import.meta.url), 'utf8');
const spec = load('SPEC.md');
const {labels, orientation, v2} = JSON.parse(load('vectors.json'));
const spec2 = load('SPEC-v2.md');
const alphabet = spec.split('```text\n')[1].split('\n')[0];
assert.equal(alphabet.length, 63);

function check(hex, size, tag) {
  const b = Buffer.from(hex, 'hex');
  assert.equal(b.length, size);
  assert.equal(b.toString('hex'), hex);
  assert.equal(b.subarray(0,6).toString(), 'CASEQR');
  assert.equal(b[6], tag);
  let crc = 0xffffffff;
  for (const byte of b.subarray(0,-4)) {
    crc ^= byte;
    for (let i=0; i<8; i++) crc = (crc >>> 1) ^ ((crc & 1) ? 0xedb88320 : 0);
  }
  assert.equal((~crc) >>> 0, b.readUInt32BE(size-4));
  return b;
}

for (const {input, coarse, fine} of Object.values(labels)) {
  const a = check(coarse,40,1);
  const b = check(fine,160,65);
  assert.deepEqual(a.subarray(7,24), b.subarray(7,24));
  assert.equal(a.subarray(7,23).toString('hex'), input.uuid.replaceAll('-', ''));
  const bits = [...a.subarray(24,36)].map(n => n.toString(2).padStart(8,'0')).join('');
  const codes = bits.match(/.{6}/g).map(s => parseInt(s,2));
  assert.equal(codes.map(n => n ? alphabet[n-1] : '\0').join(''), input.name.padEnd(16,'\0'));
  if ((a[23] >> 4) === 15) assert.equal(b.toString('utf8',25,25+b[24]), input.department);
}
for (const [i,face] of ['FRONT','REAR','LEFT','RIGHT','TOP','BOTTOM'].entries()) {
  const b = check(orientation[face],12,129);
  assert.equal(b[7],i+1);
  assert(spec.includes(orientation[face].match(/../g).join(' ').toUpperCase()));
}
const worked = spec.split('### Worked coarse example')[1].split('```text')[1].split('```')[0];
assert.equal(worked.replace(/\s/g,''), labels.trunk.coarse);

// Version 2: the same records in three frames with chained checksums.
function crc32(...parts) {
  let crc = 0xffffffff;
  for (const part of parts)
    for (const byte of part) {
      crc ^= byte;
      for (let i=0; i<8; i++) crc = (crc >>> 1) ^ ((crc & 1) ? 0xedb88320 : 0);
    }
  return (~crc) >>> 0;
}
assert.deepEqual(Object.keys(v2), Object.keys(labels));
for (const [key, {identity, middle, near}] of Object.entries(v2)) {
  const {input, coarse, fine} = labels[key];
  const [a, m, n] = [identity, middle, near].map(hex => Buffer.from(hex, 'hex'));
  assert.deepEqual([a.length, m.length, n.length], [28, 35, 132]);
  assert.equal(a.subarray(0,7).toString('latin1'), 'CASEQR\x02');
  assert.equal(crc32(a.subarray(0,24)), a.readUInt32BE(24));
  assert.equal(crc32(a.subarray(0,24), m.subarray(0,31)), m.readUInt32BE(31));
  assert.equal(crc32(a.subarray(0,24), m.subarray(0,31), n.subarray(0,128)), n.readUInt32BE(128));
  // Identity, name and dimensions carry the version 1 bytes unchanged.
  const c = Buffer.from(coarse, 'hex'), f = Buffer.from(fine, 'hex');
  assert.deepEqual(a.subarray(7,24), c.subarray(7,24));
  assert.equal(a.subarray(7,23).toString('hex'), input.uuid.replaceAll('-', ''));
  assert.deepEqual(m.subarray(0,12), c.subarray(24,36));
  const custom = (a[23] >> 4) === 15 ? 1 + f[24] : 0;
  const box = 7 + 4 * [2,4,8].filter(bit => f[24+custom] & bit).length;
  assert.deepEqual(m.subarray(12,12+box), f.subarray(24+custom,24+custom+box));
  assert(m.subarray(12+box,31).every(byte => byte === 0));
  // The near frame is the rest of the fine frame, with the custom department first.
  const rest = Buffer.concat([f.subarray(24,24+custom), f.subarray(24+custom+box,156)]);
  assert.deepEqual(n.subarray(0,rest.length), rest);
  assert(n.subarray(rest.length,128).every(byte => byte === 0));
}
const blocks = spec2.split('## Worked example')[1].split('```text').slice(1).map(t => t.split('```')[0].replace(/\s/g,''));
assert.deepEqual(blocks, [v2.trunk.identity, v2.trunk.middle]);
assert(spec2.includes(v2.trunk.near.slice(-8).match(/../g).join(' ')));
console.log('Verified frame sizes, headers, CRCs, identity fields, names and printed examples.');
console.log('Verified version 2 frames, chained CRCs and their agreement with the version 1 bytes.');
