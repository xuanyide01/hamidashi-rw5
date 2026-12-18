const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');

const ROOT = path.resolve(__dirname, '..');

function loadModule(rel) {
  return import(pathToFileURL(path.join(ROOT, rel)).href);
}

test('manifest, safe zones, chunk sizes <= 28 KiB, and chunk codec decoding', async () => {
  const manifest = JSON.parse(fs.readFileSync(path.join(ROOT, 'src/manifest.json'), 'utf8'));
  assert.equal(manifest.package, 'com.antigravity.hamidashi.rw5');
  assert.equal(manifest.name, '常轨脱离Creative');
  assert.equal(manifest.config.designWidth, 432);

  const ux = fs.readFileSync(path.join(ROOT, 'src/pages/index/index.ux'), 'utf8');
  assert.ok(ux.includes('left: 38px;'));
  assert.ok(ux.includes('padding: 0px 42px;'));
  assert.ok(ux.includes('26px 32px 24px 32px'));
  assert.ok(ux.includes('/common/ui/title/title_default.png'));
  assert.ok(ux.includes('faceSrc'));
  assert.ok(!ux.includes('title-bg-bar'));
  assert.ok(!ux.includes('{{chapterLabel}}'));
  assert.ok(ux.includes('/common/ui/btn/start.png'));
  assert.ok(ux.includes('/common/ui/btn/cont.png'));
  assert.ok(ux.includes('/common/ui/btn/extra.png'));
  assert.ok(ux.includes('/common/ui/btn/config.png'));
  assert.ok(ux.includes('/common/ui/choice-bar.png'));
  assert.ok(ux.includes('color: #3a241b;'));
  assert.ok(ux.includes("':' + text.length"));
  assert.ok(ux.includes('width: 108px;'));
  assert.ok(ux.includes('height: 42px;'));
  assert.ok(!ux.includes('cg-mode-pill'));
  assert.ok(!ux.includes('toggleGalleryUnlockMode'));
  assert.ok(ux.includes("selectMemoryTab('hiy')"));
  for (const icon of ['start.png', 'cont.png', 'extra.png', 'config.png']) {
    assert.ok(fs.existsSync(path.join(ROOT, 'src/common/ui/btn', icon)), `Missing title btn ${icon}`);
  }
  for (const uiFile of ['choice-bar.png', 'choice-bar-active.png']) {
    assert.ok(fs.existsSync(path.join(ROOT, 'src/common/ui', uiFile)), `Missing choice asset ${uiFile}`);
  }

  const { graph } = await loadModule('src/common/graph.js');
  const { decodeChunk } = await loadModule('src/common/chunk-codec.js');

  let maxBytes = 0;
  let checkedChunks = 0;
  for (const [nid, node] of Object.entries(graph.nodes)) {
    let totalCount = 0;
    for (const c of node.chunks || []) {
      const fp = path.join(ROOT, 'src/common/story', c.file);
      assert.ok(fs.existsSync(fp), `Missing chunk ${c.file}`);
      const raw = fs.readFileSync(fp);
      assert.ok(raw.length <= 28 * 1024, `Chunk ${c.file} exceeds 28 KiB: ${raw.length}`);
      if (raw.length > maxBytes) maxBytes = raw.length;
      const decoded = decodeChunk(JSON.parse(raw.toString('utf8')));
      assert.equal(decoded.length, c.count);
      if (nid === 'hiy_h06') {
        const targetFr = decoded.find((f) => f.text.includes('要用撒娇的方式说话才行'));
        if (targetFr) {
          assert.equal(targetFr.art.background, '/common/images/ev/z_ev_hiy_h09i_0_350.jpg');
          assert.ok(!targetFr.text.startsWith('「') && !targetFr.text.endsWith('」'));
        }
      }
      if (nid === 'com_23_b2_2' && c.file.endsWith('_00.txt')) {
        assert.notEqual(decoded[0].art.background, '/common/images/bg_black.jpg');
      }
      for (const fr of decoded) {
        if (fr.art.background) {
          assert.ok(fs.existsSync(path.join(ROOT, 'src', fr.art.background)), `Missing bg ${fr.art.background}`);
        }
        for (const sp of fr.art.sprites || []) {
          assert.ok(fs.existsSync(path.join(ROOT, 'src', sp.src)), `Missing body ${sp.src}`);
          if (sp.faceSrc) {
            assert.ok(fs.existsSync(path.join(ROOT, 'src', sp.faceSrc)), `Missing face ${sp.faceSrc}`);
          }
        }
      }
      totalCount += c.count;
      checkedChunks++;
    }
    assert.equal(totalCount, node.count, `Frame count mismatch in ${nid}`);
  }
  assert.ok(checkedChunks > 300);
  assert.ok(maxBytes <= 28 * 1024);
});
