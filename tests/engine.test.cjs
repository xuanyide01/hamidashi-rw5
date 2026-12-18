const test = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const { pathToFileURL } = require('node:url');

function loadModule(rel) {
  return import(pathToFileURL(path.resolve(__dirname, '..', rel)).href);
}

test('graph integrity: zero dangling links and all 5 routes/endings reachable from com_01', async () => {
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

  // 1. 和泉妃爱线 (f_hiy == 3)
  const hiyRes = runRoute((nid) => {
    if (nid === 'com_12') return 0; // 喜欢 -> f_hiy+1 (1)
    if (nid === 'com_25') return 0; // 先去说服常磐
    if (nid === 'com_29') return 0; // 雅典娜式 -> f_hiy+1 (2)
    if (nid === 'com_38') return 0; // 和常磐一起走
    if (nid === 'com_42') return 0; // 养我一辈子 -> f_hiy+1 (3)
    return 0;
  });
  assert.equal(hiyRes.progress.hiyClear, true);

  // 2. 锦亚澄线 (f_asu >= 2)
  const asuRes = runRoute((nid) => {
    if (nid === 'com_12') return 0;
    if (nid === 'com_14') return 1; // 和锦一起 -> f_asu+1 (1)
    if (nid === 'com_25') return 1; // 先去挽留锦 -> f_asu+1 (2), select_kyotu_25=2
    if (nid === 'com_29') return 1; // 斯巴达式
    if (nid === 'com_38') return 1; // 和诗樱学姐一起走
    if (nid === 'com_38b') return 1; // 不去
    if (nid === 'com_42') return 1; // 我总有一天要独立
    if (nid === 'com_44') return 0; // 去买西瓜 -> f_asu+1 (3)
    return 0;
  });
  assert.equal(asuRes.progress.asuClear, true);

  // 3. 常磐华乃线 (f_kan >= 2 && f_select_kyotu_25 == 1)
  const kanRes = runRoute((nid) => {
    if (nid === 'com_12') return 0;
    if (nid === 'com_14') return 0; // 拜托常磐 -> f_kan+1 (1)
    if (nid === 'com_25') return 0; // 先去说服常磐 -> f_kan+1 (2), select_kyotu_25=1
    if (nid === 'com_29') return 0; // 雅典娜式
    if (nid === 'com_38') return 0; // 和常磐一起走 -> f_kan+1 (3)
    if (nid === 'com_42') return 1; // 我总有一天要独立
    if (nid === 'com_44') return 1; // 去钓鱼
    return 0;
  });
  assert.equal(kanRes.progress.kanClear, true);

  // 4. 镰仓诗樱线 (f_select_kyotu_38_b == 1)
  const shiRes = runRoute((nid) => {
    if (nid === 'com_12') return 1;
    if (nid === 'com_14') return 0;
    if (nid === 'com_25') return 1; // 先去挽留锦 (select_kyotu_25=2)
    if (nid === 'com_29') return 1; // 斯巴达式
    if (nid === 'com_38') return 1; // 和诗樱学姐一起走
    if (nid === 'com_38b') return 0; // 去 -> f_select_kyotu_38_b=1
    if (nid === 'com_42') return 1;
    if (nid === 'com_44') return 1; // 去钓鱼
    return 0;
  });
  assert.equal(shiRes.progress.shiClear, true);

  // 5. 普通结局 · 广梦线
  const normRes = runRoute((nid) => {
    if (nid === 'com_12') return 1;
    if (nid === 'com_14') return 0;
    if (nid === 'com_25') return 1; // f_asu=1, select_kyotu_25=2
    if (nid === 'com_29') return 1;
    if (nid === 'com_38') return 1;
    if (nid === 'com_38b') return 1; // 不去
    if (nid === 'com_42') return 1;
    if (nid === 'com_44') return 1; // 去钓鱼
    return 0;
  });
  assert.equal(normRes.progress.normalClear, true);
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

  let p = {};
  assert.deepEqual(
    getUnlockedTitleBgs(p).map((x) => x.id),
    ['default'],
  );
  assert.equal(resolveTitleBg(p, 'hiy').id, 'default');

  p = { hiyClear: true, kanClear: true, asuClear: true, shiClear: true };
  assert.equal(getUnlockedTitleBgs(p).length, 1);
  assert.equal(nextTitleBg(p, 'default').id, 'default');
  assert.equal(resolveTitleBg(p, 'allclear').id, 'default');

  const s = create(graph, p);
  const saved = checkpoint(s);
  const loaded = restore(graph, saved);
  assert.equal(loaded.progress.hiyClear, true);
  assert.equal(loaded.progress.allClear, true);
  assert.equal(loaded.progress.selectedTitleBg, 'default');

  const merged = mergeProgress({ kanClear: true }, loaded.progress);
  assert.equal(merged.allClear, true);
  assert.equal(merged.selectedTitleBg, 'default');
});

test('directory concrete chapters across all 5 routes & per-character memories grouping', async () => {
  const { graph } = await loadModule('src/common/graph.js');
  const { create, locate } = await loadModule('src/common/engine.js');
  assert.equal(graph.directory.length, 5);
  assert.deepEqual(
    graph.directory.map((g) => g.items.length),
    [46, 21, 20, 22, 20],
  );
  for (const grp of graph.directory) {
    assert.ok(grp.title.includes(`${grp.items.length}章`), `Missing chapter count in ${grp.title}`);
    for (const ch of grp.items) {
      assert.ok(graph.nodes[ch.node], `Missing directory node ${ch.node}`);
      assert.ok(!/^\s/.test(ch.title), `Leading whitespace in directory title: ${JSON.stringify(ch.title)}`);
      const s = create(graph, {});
      s.node = ch.node;
      s.progression = 'chapter';
      const loc = locate(graph, s);
      assert.ok(loc.type === 'text' || loc.type === 'op', `Directory node ${ch.node} failed locate: ${loc.type}`);
    }
  }
  const counts = {};
  for (const m of graph.memories) {
    assert.ok(['hiy', 'kan', 'asu', 'shi'].includes(m.charId));
    assert.ok(!m.title.startsWith(m.char + ' '));
    counts[m.charId] = (counts[m.charId] || 0) + 1;
  }
  assert.deepEqual(counts, { hiy: 6, kan: 5, asu: 5, shi: 5 });
});
