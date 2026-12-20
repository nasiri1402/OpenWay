const fs = require('node:fs'),
  vm = require('node:vm'),
  assert = require('node:assert/strict');
const sample = {
  id: 'OW-L-0037',
  type: 'Feature',
  properties: {
    number: 37,
    id: 'OW-L-0037',
    district: '01',
    kind: 'gate',
    address: 'Контрольный пример',
    observation: 'Проверка',
    status: 'unresolved',
    source_url: 'https://t.me/myunusabad/20',
  },
  geometry: { type: 'Point', coordinates: [69.3102, 41.3101] },
};
let tick,
  added = [],
  renders = 0;
const ctx = {
  selected: null,
  all: [{ id: 'OW-01-001', properties: { number: 1, district: '01' } }],
  counts: { '01': 1 },
  districts: { '01': {} },
  render: () => {
    renders++;
  },
  document: { hidden: false, addEventListener() {} },
  setInterval: (cb) => (tick = cb),
  console,
  fetch: async () => ({
    ok: true,
    json: async () => ({ type: 'FeatureCollection', features: added }),
  }),
};
vm.runInNewContext(fs.readFileSync(__dirname + '/../web/openway-monitor.js', 'utf8'), ctx);
setImmediate(async () => {
  assert.equal(renders, 0);
  added = [
    { ...sample, properties: { ...sample.properties, source_url: 'https://example.invalid' } },
    sample,
    sample,
  ];
  await tick();
  assert.equal(ctx.all.length, 2);
  assert.equal(ctx.counts['01'], 2);
  assert.equal(renders, 1);
  await tick();
  assert.equal(renders, 1);
  ctx.selected = 'OW-01-001';
  added = [];
  await tick();
  assert.equal(ctx.all.length, 2);
  ctx.selected = null;
  await tick();
  assert.equal(ctx.all.length, 1);
  console.log('OK: unchanged, unsafe link, new pin, deduplication, selection, retirement');
});
