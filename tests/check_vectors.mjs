// Independent cross-check of framing, key fields and examples in SPEC.md.
import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';

const load = name => readFileSync(new URL('../' + name, import.meta.url), 'utf8');
const spec = load('SPEC.md');
const {labels, orientation} = JSON.parse(load('vectors.json'));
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
console.log('Verified frame sizes, headers, CRCs, identity fields, names and printed examples.');
