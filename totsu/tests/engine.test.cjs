const test = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const { pathToFileURL } = require('node:url');

function loadModule(rel) {
  return import(pathToFileURL(path.resolve(__dirname, '..', rel)).href);
}

test('graph integrity: zero dangling links and all 5 Fandisc routes terminate & set clear flags', async () => {
  const { graph } = await loadModule('src/common/graph.js');
  const { create, locate, choose } = await loadModule('src/common/engine.js');

  const nodes = graph.nodes;
  for (const [nid, n] of Object.entries(nodes)) {
    for (const c of n.choices || []) {
      assert.ok(c.to === '@end' || nodes[c.to], `Dangling choice target ${c.to} from ${nid}`);
    }
    for (const nx of n.next || []) {
      assert.ok(nx.to === '@end' || nodes[nx.to], `Dangling next target ${nx.to} from ${nid}`);
    }
  }

  function runFrom(startNode, pickChoice) {
    const s = create(graph, {}, startNode);
    for (let guard = 0; guard < 1500; guard++) {
      if (s.node === '@end') {
        return { node: s.node, progress: s.progress, flag: s.flag };
      }
      const n = nodes[s.node];
      if (!n) break;
      s.index = n.count;
      const res = locate(graph, s);
      if (res.type === 'end') {
        return { node: s.node, progress: s.progress, flag: s.flag };
      }
      if (res.type === 'choice') {
        const idx = pickChoice(s.node, res.items, s);
        choose(graph, s, idx);
      }
    }
    throw Error(`Route from ${startNode} did not terminate`);
  }

  assert.equal(graph.routeEntries.length, 5);

  // 1. 天梨线（主线）
  const ameRes = runFrom('ame_com38e', () => 0);
  assert.equal(ameRes.progress.ameClear, true);

  // 2. 妃爱线（After）
  const hiyRes = runFrom('hiy_01_1', () => 0);
  assert.equal(hiyRes.progress.hiyClear, true);

  // 3. 华乃线（After）
  const kanRes = runFrom('kan_01', () => 0);
  assert.equal(kanRes.progress.kanClear, true);

  // 4. 亚澄线（After）
  const asuRes = runFrom('asu_01_1', () => 0);
  assert.equal(asuRes.progress.asuClear, true);

  // 5. 诗樱线（After）
  const shiRes = runFrom('shi_01', () => 0);
  assert.equal(shiRes.progress.shiClear, true);
});

test('single main-visual title background and progress/save/restore persistence', async () => {
  const { graph } = await loadModule('src/common/graph.js');
  const {
    TITLE_BACKGROUNDS,
    create,
    checkpoint,
    restore,
    getUnlockedTitleBgs,
    resolveTitleBg,
    nextTitleBg,
    mergeProgress,
  } = await loadModule('src/common/engine.js');

  assert.equal(TITLE_BACKGROUNDS.length, 1);
  assert.equal(TITLE_BACKGROUNDS[0].id, 'default');
  assert.equal(TITLE_BACKGROUNDS[0].src, '/common/ui/title/title_default.png');

  const p = { ameClear: true, hiyClear: true, kanClear: true, asuClear: true, shiClear: true };
  assert.equal(getUnlockedTitleBgs(p).length, 1);
  assert.equal(nextTitleBg(p, 'default').id, 'default');
  assert.equal(resolveTitleBg(p, 'ame').id, 'default');

  const s = create(graph, p);
  const saved = checkpoint(s);
  const loaded = restore(graph, saved);
  assert.equal(loaded.progress.ameClear, true);
  assert.equal(loaded.progress.allClear, true);

  const merged = mergeProgress({ shiClear: true }, loaded.progress);
  assert.equal(merged.allClear, true);
});

test('concrete chapters across all 5 routes & 22 per-character memories', async () => {
  const { graph } = await loadModule('src/common/graph.js');
  const { create, locate } = await loadModule('src/common/engine.js');
  assert.equal(graph.directory.length, 5);
  for (const grp of graph.directory) {
    assert.ok(grp.items.length >= 10, `Too few chapters in ${grp.title}`);
    for (const ch of grp.items) {
      assert.ok(graph.nodes[ch.node], `Missing chapter node ${ch.node}`);
      assert.ok(ch.title.includes(' · '), `Expected concrete chapter format in ${ch.title}`);
    }
  }
  assert.equal(graph.memories.length, 22);
  for (const cid of ['ame', 'hiy', 'kan', 'asu', 'shi']) {
    const items = graph.memories.filter((m) => m.charId === cid);
    assert.ok(items.length >= 4, `Expected >=4 memories for ${cid}`);
    const s = create(graph, {});
    s.node = items[0].node;
    s.flag.is_scene = 1;
    s.progression = 'chapter';
    const loc = locate(graph, s);
    assert.equal(loc.type, 'text');
  }
});

test('strict screenState gating keeps routeSelect & title sub-menus in TITLE_SUB', async () => {
  const { resolveScreenState, makeTitleMusic, SCREEN_STATE } = await loadModule('src/common/title-music.js');
  assert.equal(resolveScreenState('title', 'title'), SCREEN_STATE.TITLE);
  assert.equal(resolveScreenState('routeSelect', 'title'), SCREEN_STATE.TITLE_SUB);
  assert.equal(resolveScreenState('config', 'title'), SCREEN_STATE.TITLE_SUB);
  assert.equal(resolveScreenState('galleryMenu', 'title'), SCREEN_STATE.TITLE_SUB);
  assert.equal(resolveScreenState('gallery', 'title'), SCREEN_STATE.TITLE_SUB);
  assert.equal(resolveScreenState('memories', 'title'), SCREEN_STATE.TITLE_SUB);
  assert.equal(resolveScreenState('directory', 'title'), SCREEN_STATE.TITLE_SUB);
  assert.equal(resolveScreenState('play', 'game'), SCREEN_STATE.GAME);
  assert.equal(resolveScreenState('menu', 'game'), SCREEN_STATE.GAME);
  assert.equal(resolveScreenState('op', 'game'), SCREEN_STATE.OP);

  const events = [];
  const fakeAudio = {
    play() { events.push('play:' + this.src); },
    stop() { events.push('stop'); },
  };
  const m = makeTitleMusic(fakeAudio);
  m.setScreenState(SCREEN_STATE.TITLE, true);
  m.setScreenState(SCREEN_STATE.TITLE_SUB, true);
  m.setScreenState(SCREEN_STATE.GAME, true);
  assert.deepEqual(events, ['play:/common/title-bgm.opus', 'stop']);
});
