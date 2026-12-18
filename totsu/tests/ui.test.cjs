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
  assert.equal(manifest.package, 'com.antigravity.hamidashi.totsu.rw5');
  assert.equal(manifest.name, '常轨脱离Creative凸');
  assert.equal(manifest.config.designWidth, 432);

  const ux = fs.readFileSync(path.join(ROOT, 'src/pages/index/index.ux'), 'utf8');
  assert.ok(ux.includes('left: 38px;'));
  assert.ok(ux.includes('padding: 0px 42px;'));
  assert.ok(ux.includes('26px 32px 24px 32px'));
  assert.ok(ux.includes('/common/ui/title/title_default.png'));
  assert.ok(ux.includes('faceSrc'));
  assert.ok(!ux.includes('title-bg-bar'));
  assert.ok(!ux.includes('{{chapterLabel}}'));
  assert.ok(ux.includes("mode === 'routeSelect'"));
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
  assert.ok(ux.includes("selectMemoryTab('ame')"));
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
      for (const fr of decoded) {
        assert.ok(!fr.text.includes('rt2'), `Untrimmed rt2 tag in ${nid}: ${fr.text}`);
        assert.ok(!fr.text.includes('exfont'), `Untrimmed exfont tag in ${nid}: ${fr.text}`);
        if (fr.speaker && fr.speaker !== '制作人员名单') {
          assert.ok(!(fr.text.startsWith('「') && fr.text.endsWith('」')), `Bracket leak in ${nid}: ${fr.text}`);
        }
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
  assert.ok(checkedChunks > 200);
  assert.ok(maxBytes <= 28 * 1024);
});
