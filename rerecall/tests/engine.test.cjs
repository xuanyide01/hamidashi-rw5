const test = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const { pathToFileURL } = require('node:url');

function loadModule(rel) {
  return import(pathToFileURL(path.resolve(__dirname, '..', rel)).href);
}

test('graph integrity: zero dangling links, ending and side endings reachable from rir_00', async () => {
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

  function runRoute(pickChoice) {
    const s = create(graph, {});
    for (let guard = 0; guard < 1000; guard++) {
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
    throw Error('Route did not terminate');
  }

  // Main true ending (pick choice 0 throughout)
  const mainRes = runRoute(() => 0);
  assert.equal(mainRes.progress.rirClear, true);

  // Branch ending at rir_00 choice 1
  const bad0Res = runRoute((nid) => (nid === 'rir_00' ? 1 : 0));
  assert.ok(!bad0Res.progress.rirClear);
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

  const p = { rirClear: true };
  assert.equal(getUnlockedTitleBgs(p).length, 1);
  assert.equal(nextTitleBg(p, 'default').id, 'default');
  assert.equal(resolveTitleBg(p, 'rir').id, 'default');

  const s = create(graph, p);
  const saved = checkpoint(s);
  const loaded = restore(graph, saved);
  assert.equal(loaded.progress.rirClear, true);
  assert.equal(loaded.progress.allClear, true);
  assert.equal(loaded.progress.selectedTitleBg, 'default');

  const merged = mergeProgress({}, loaded.progress);
  assert.equal(merged.rirClear, true);
  assert.equal(merged.selectedTitleBg, 'default');
});

test('concrete chapters & memories load valid frames', async () => {
  const { graph } = await loadModule('src/common/graph.js');
  const { create, locate } = await loadModule('src/common/engine.js');
  assert.equal(graph.directory.length, 1);
  assert.ok(graph.directory[0].items.length >= 25);
  for (const ch of graph.directory[0].items) {
    assert.ok(graph.nodes[ch.node], `Missing chapter node ${ch.node}`);
    assert.ok(ch.title.includes(' · '), `Expected concrete chapter format in ${ch.title}`);
  }
  assert.equal(graph.memories.length, 4);
  for (const mem of graph.memories) {
    const s = create(graph, {});
    s.node = mem.node;
    s.flag.is_scene = 1;
    s.progression = 'chapter';
    const loc = locate(graph, s);
    assert.equal(loc.type, 'text');
  }
});

test('strict screenState gating keeps title BGM silent during GAME and PLAYING_OP', async () => {
  const { resolveScreenState, makeTitleMusic, SCREEN_STATE } = await loadModule('src/common/title-music.js');
  assert.equal(resolveScreenState('title', 'title'), SCREEN_STATE.TITLE);
  assert.equal(resolveScreenState('config', 'title'), SCREEN_STATE.TITLE_SUB);
  assert.equal(resolveScreenState('galleryMenu', 'title'), SCREEN_STATE.TITLE_SUB);
  assert.equal(resolveScreenState('gallery', 'title'), SCREEN_STATE.TITLE_SUB);
  assert.equal(resolveScreenState('memories', 'title'), SCREEN_STATE.TITLE_SUB);
  assert.equal(resolveScreenState('directory', 'title'), SCREEN_STATE.TITLE_SUB);
  assert.equal(resolveScreenState('play', 'game'), SCREEN_STATE.GAME);
  assert.equal(resolveScreenState('menu', 'game'), SCREEN_STATE.GAME);
  assert.equal(resolveScreenState('slots', 'game'), SCREEN_STATE.GAME);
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
