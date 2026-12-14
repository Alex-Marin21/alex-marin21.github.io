// node stego.test.js
const assert = require('node:assert');
require('node:vm').runInThisContext(require('node:fs').readFileSync(`${__dirname}/stego.js`, 'utf8'));

const width = 200, height = 200;
const data = new Uint8ClampedArray(width * height * 4).map((_, i) => (i * 7919 + (i >> 5) * 104729) % 256);
const image = { data, width, height };
const before = data.slice();
const edges = findEdges(image);
const max = capacity(edges);

for (const text of ['a', 'Salut, ăâîșț 👋', 'x'.repeat(max)]) {
  hide(image, edges, text);
  assert.deepStrictEqual(findEdges(image), edges, 'edges must not move');
  assert.strictEqual(read(image, edges).text, text);
}
assert.ok(data.every((v, i) => Math.abs(v - before[i]) <= 1), 'a pixel changes by at most 1');
assert.throws(() => hide(image, edges, 'x'.repeat(max + 1)), RangeError);
assert.throws(() => hide(image, edges, ''), RangeError);
console.log('ok,', max, 'characters fit');
