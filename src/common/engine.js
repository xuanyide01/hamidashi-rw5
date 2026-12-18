// Bounded Hamidashi Creative reader state machine: graph nodes, chunk offsets, flags, 6-stage title bg unlocks & migrations.
export const TITLE_BACKGROUNDS = [
  {
    id: 'default',
    label: '主视觉',
    src: '/common/ui/title/title_default.png',
    unlockExpr: 'true',
    unlockHint: '初始主视觉',
    accentColor: '#e85d88',
    buttonTint: '#fff4f8',
  },
];

function isTitleBgUnlocked(bg, progress) {
  const p = progress || {};
  if (bg.id === 'default') return true;
  if (bg.id === 'hiy') return Boolean(p.hiyClear);
  if (bg.id === 'kan') return Boolean(p.kanClear);
  if (bg.id === 'asu') return Boolean(p.asuClear);
  if (bg.id === 'shi') return Boolean(p.shiClear);
  if (bg.id === 'allclear') return Boolean(p.hiyClear && p.kanClear && p.asuClear && p.shiClear);
  return false;
}

function getUnlockedTitleBgs(progress) {
  return TITLE_BACKGROUNDS.filter((bg) => isTitleBgUnlocked(bg, progress));
}

function resolveTitleBg(progress, preferredId) {
  const unlocked = getUnlockedTitleBgs(progress);
  const want = preferredId || (progress && progress.selectedTitleBg) || '';
  const match = unlocked.find((b) => b.id === want);
  if (match) return match;
  return unlocked[unlocked.length - 1] || TITLE_BACKGROUNDS[0];
}

function nextTitleBg(progress, currentId) {
  const unlocked = getUnlockedTitleBgs(progress);
  if (!unlocked.length) return TITLE_BACKGROUNDS[0];
  const idx = unlocked.findIndex((b) => b.id === currentId);
  return unlocked[(idx + 1) % unlocked.length];
}

function hasAnyHeroineClear(progress) {
  const p = progress || {};
  return Boolean(p.hiyClear || p.kanClear || p.asuClear || p.shiClear);
}

function hasAllHeroinesClear(progress) {
  const p = progress || {};
  return Boolean(p.hiyClear && p.kanClear && p.asuClear && p.shiClear);
}

function normalizeProgress(progress) {
  const out = Object.assign({}, progress || {});
  out.clearFlag = hasAnyHeroineClear(out);
  out.allClear = hasAllHeroinesClear(out);
  if (!out.selectedTitleBg) out.selectedTitleBg = 'default';
  const resolved = resolveTitleBg(out, out.selectedTitleBg);
  out.selectedTitleBg = resolved.id;
  return out;
}

function mergeProgress(base, incoming) {
  const a = base || {};
  const b = incoming || {};
  const merged = Object.assign({}, a, b);
  for (const k of ['hiyClear', 'kanClear', 'asuClear', 'shiClear', 'normalClear']) {
    if (a[k] || b[k]) merged[k] = true;
  }
  merged.selectedTitleBg = b.selectedTitleBg || a.selectedTitleBg || 'default';
  return normalizeProgress(merged);
}

function copyState(s) {
  const out = {
    format: s.format,
    node: s.node,
    index: s.index,
    flag: Object.assign({}, s.flag),
    progress: normalizeProgress(s.progress),
  };
  if (s.progression !== undefined) out.progression = s.progression;
  if (s.preview !== undefined) out.preview = s.preview;
  return out;
}

function create(graph, progress) {
  return {
    format: 1,
    node: graph.initial,
    index: 0,
    flag: {},
    progress: normalizeProgress(progress),
    history: [],
    appliedNodeSets: '',
  };
}

function checkpoint(state) {
  return copyState(state);
}

function migrateSaved(graph, saved) {
  if (!saved || typeof saved !== 'object') return null;
  const s = Object.assign({}, saved);
  const migs = graph.migrations || {};
  let guard = 0;
  while (s.format !== graph.version && migs[String(s.format)] && guard++ < 8) {
    const m = migs[String(s.format)];
    if (m.nodeMap && m.nodeMap[s.node]) s.node = m.nodeMap[s.node];
    s.format = m.targetVersion;
  }
  return s;
}

function restore(graph, saved) {
  const migrated = migrateSaved(graph, saved);
  if (!migrated || migrated.format !== 1 || !migrated.flag || typeof migrated.flag !== 'object') {
    throw Error('存档数据不匹配');
  }
  const node = migrated.node;
  if (!graph.nodes[node] || !Number.isInteger(migrated.index) || migrated.index < 0 || migrated.index > graph.nodes[node].count) {
    throw Error('存档数据不匹配');
  }
  const out = copyState(migrated);
  out.history = [];
  out.appliedNodeSets = '';
  return out;
}

function remember(state) {
  state.history.push(checkpoint(state));
  if (state.history.length > 24) state.history.shift();
}

function applyPair(flagMap, key, val) {
  if (typeof val === 'string' && val[0] === '+') {
    flagMap[key] = (flagMap[key] || 0) + (parseInt(val.slice(1), 10) || 0);
  } else if (typeof val === 'string' && val[0] === '@') {
    flagMap[key] = flagMap[val.slice(1)] || 0;
  } else {
    flagMap[key] = val;
  }
}

function applyNodeSets(n, state) {
  if (!n || !n.sets || !n.sets.length) return;
  const tag = state.node;
  if (state.appliedNodeSets === tag) return;
  state.appliedNodeSets = tag;
  for (let i = 0; i < n.sets.length; i++) {
    const pair = n.sets[i];
    applyPair(state.flag, pair[0], pair[1]);
  }
}

function flags(graph, state) {
  const out = Object.assign({}, state.flag);
  const p = state.progress || {};
  out.g_hiy = p.hiyClear ? 1 : 0;
  out.g_kan = p.kanClear ? 1 : 0;
  out.g_asu = p.asuClear ? 1 : 0;
  out.g_shi = p.shiClear ? 1 : 0;
  return out;
}

function matches(test, graph, state) {
  if (!test) return true;
  const f = flags(graph, state);
  const result = test[0].split('&&').every((part) => {
    part = part.trim();
    const m = /^(\w+)\s*(==|!=|>=|<=|>|<)\s*(-?\d+)$/.exec(part);
    if (!m) throw Error('未知分支条件: ' + part);
    const lhs = f[m[1]] || 0;
    const rhs = +m[3];
    const op = m[2];
    if (op === '==') return lhs === rhs;
    if (op === '!=') return lhs !== rhs;
    if (op === '>=') return lhs >= rhs;
    if (op === '<=') return lhs <= rhs;
    if (op === '>') return lhs > rhs;
    return lhs < rhs;
  });
  return test[1] ? !result : result;
}

function locate(graph, state) {
  for (let steps = 0; steps < 1000; steps++) {
    if (state.node === '@end') return { type: 'end' };
    const n = graph.nodes[state.node];
    if (!n) throw Error('剧情连接缺失: ' + state.node);
    applyNodeSets(n, state);
    if (state.index < n.count) {
      if (n.ops && n.ops.indexOf(state.index) >= 0) return { type: 'op' };
      let offset = state.index;
      const chunks = n.chunks || [];
      for (let i = 0; i < chunks.length; i++) {
        const c = chunks[i];
        if (offset < c.count) {
          return {
            type: 'text',
            file: c.file,
            index: offset,
            title: n.title,
            chapter: n.chapter,
            route: n.route,
          };
        }
        offset -= c.count;
      }
      throw Error('剧情块下标错误');
    }
    if (state.progression !== 'chapter' && n.complete) {
      for (let i = 0; i < n.complete.length; i++) state.progress[n.complete[i]] = true;
      state.progress = normalizeProgress(state.progress);
    }
    if (n.choices && n.choices.length) {
      const visible = n.choices.filter((c) => matches(c.when, graph, state));
      return { type: 'choice', items: visible };
    }
    const next = (n.next || []).find((x) => matches(x.when, graph, state));
    if (!next) throw Error('剧情意外中断');
    state.node = next.to;
    state.index = 0;
    state.appliedNodeSets = '';
  }
  throw Error('剧情连接超出范围');
}

function advance(graph, state) {
  const p = locate(graph, state);
  if (p.type !== 'text' && p.type !== 'op') return p;
  remember(state);
  state.index++;
  return locate(graph, state);
}

function choose(graph, state, index) {
  const p = locate(graph, state);
  if (p.type !== 'choice') throw Error('当前位置没有选项');
  const o = p.items[index];
  if (!o) throw Error('选项不存在');
  remember(state);
  if (o.effect && o.effect.length) {
    applyPair(state.flag, o.effect[0], o.effect[1]);
  }
  state.node = o.to;
  state.index = 0;
  state.appliedNodeSets = '';
  return locate(graph, state);
}

function skipChapter(graph, state) {
  const initial = locate(graph, state);
  if (initial.type !== 'text' && initial.type !== 'op') return initial;
  remember(state);
  for (let steps = 0; steps < 1000; steps++) {
    const n = graph.nodes[state.node];
    const stop = (n.ops || []).find((x) => x > state.index);
    state.index = stop === undefined ? n.count : stop;
    const p = locate(graph, state);
    if ((p.type !== 'text' && p.type !== 'op') || p.chapter !== initial.chapter) return p;
  }
  throw Error('章节跳转超出范围');
}

function previous(graph, state) {
  if (!state.history.length) return locate(graph, state);
  const h = state.history;
  const s = h.pop();
  Object.assign(state, s, { history: h, appliedNodeSets: '' });
  return locate(graph, state);
}

export {
  create,
  checkpoint,
  restore,
  migrateSaved,
  locate,
  advance,
  choose,
  skipChapter,
  previous,
  flags,
  matches,
  hasAnyHeroineClear,
  hasAllHeroinesClear,
  normalizeProgress,
  mergeProgress,
  isTitleBgUnlocked,
  getUnlockedTitleBgs,
  resolveTitleBg,
  nextTitleBg,
};
