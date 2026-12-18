// Self-contained interactive REDMI Watch 5 (432x514) web preview server for Hamidashi Creative RW5 v0.1.0.
// Listens on http://127.0.0.1:43151/ (auto-increments port if occupied); zero writes outside workspace.
const http = require('http');
const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..');
const SRC = path.join(ROOT, 'src');
const START_PORT = Number(process.env.HAMIDASHI_PREVIEW_PORT || 43151);

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.txt': 'application/json; charset=utf-8',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.otf': 'font/otf',
  '.ttf': 'font/ttf',
  '.opus': 'audio/ogg; codecs=opus',
};

const HTML = `<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<title>常轨脱离Creative凸 · REDMI Watch 5 预览</title>
<style>
  @font-face { font-family: hamidashifont; src: url('/common/hamidashi-text.otf'); }
  * { box-sizing: border-box; user-select: none; }
  body {
    margin: 0; min-height: 100vh; background: #0e1620; color: #ffeaf2;
    font-family: hamidashifont, system-ui, sans-serif;
    display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 12px; padding: 18px;
  }
  .header { font-size: 14px; color: #9ed9f7; display: flex; gap: 12px; align-items: center; flex-wrap: wrap; justify-content: center; }
  .demo-bar { display: flex; gap: 8px; flex-wrap: wrap; justify-content: center; font-size: 12px; }
  .demo-btn { padding: 4px 10px; border-radius: 999px; border: 1px solid #1296db; background: #132436; color: #c7ebfc; cursor: pointer; font-family: hamidashifont, sans-serif; }
  .demo-btn.on { background: #1296db; color: #fff; }
  .bezel {
    width: 472px; height: 554px; padding: 20px; border-radius: 46px;
    background: linear-gradient(145deg, #172638, #0d1520);
    box-shadow: 0 24px 60px rgba(0,0,0,0.65), inset 0 0 0 2px rgba(232,93,136,0.28);
  }
  .watch {
    width: 432px; height: 514px; border-radius: 34px; overflow: hidden;
    position: relative; background: #f4faff; color: #2b2228;
    font-family: hamidashifont, sans-serif;
  }
  .art { position: absolute; left: 0; top: 0; width: 432px; height: 243px; background: #000; overflow: hidden; cursor: pointer; }
  .art img.bg { position: absolute; left: 0; top: 0; width: 432px; height: 243px; object-fit: contain; }
  .art img.sp { position: absolute; pointer-events: none; }
  .dlg { position: absolute; left: 0; top: 243px; width: 432px; height: 271px; background: url('/common/ui/dialogue-bg.png') no-repeat center/432px 271px; }
  .sp-row { height: 32px; padding: 0 38px; display: flex; align-items: center; justify-content: flex-start; }
  .sp-name { font-size: 18px; font-weight: bold; color: #0e7ab3; }
  .dlg-scroll {
    width: 356px; height: 152px; margin: 2px 38px 0; overflow-y: auto; cursor: pointer;
    scrollbar-width: none; -ms-overflow-style: none; touch-action: pan-y;
  }
  .dlg-scroll::-webkit-scrollbar { display: none; }
  .dlg-scroll.dragging { cursor: grabbing; }
  .dlg-text { color: #2b2228; }
  .dlg-line {
    display: block; box-sizing: border-box; width: 356px; white-space: nowrap; overflow: hidden;
    border-bottom: 1px solid #d4eaf6; padding-top: 3px;
  }
  .auto-slot { width: 432px; height: 16px; display: flex; justify-content: center; align-items: center; }
  .auto-badge { width: 64px; height: 16px; line-height: 16px; text-align: center; font-size: 11px; font-weight: bold; color: #fff; background: #1296db; border-radius: 8px; cursor: pointer; }
  .toolbar { width: 432px; height: 46px; padding: 0 42px; margin-top: 0; display: flex; justify-content: space-between; align-items: center; }
  .btn-sm {
    width: 108px; height: 42px; padding: 0; display: inline-flex; align-items: center; justify-content: center;
    font-size: 18px; font-weight: bold; color: #0e7ab3; background: #fff; border: 2px solid #56b8e8;
    border-radius: 12px; cursor: pointer; font-family: hamidashifont, sans-serif;
  }
  .title-lower { position: absolute; left: 0; top: 243px; width: 432px; height: 271px; background: url('/common/ui/title-lower-bg.jpg') no-repeat center/432px 271px; padding: 16px 32px 24px; display: flex; align-items: center; justify-content: center; }
  .title-grid { width: 368px; height: 212px; display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
  .title-cell { height: 98px; border: 2px solid #1296db; border-radius: 14px; display: flex; align-items: center; justify-content: center; cursor: pointer; }
  .title-cell img { width: 140px; height: 44px; pointer-events: none; display: block; }
  .panel { position: absolute; inset: 0; background: url('/common/ui/panel-bg.jpg') no-repeat center/432px 514px; padding: 26px 32px 24px; display: flex; flex-direction: column; align-items: center; }
  .ptitle { font-size: 20px; font-weight: bold; color: #0d6fa3; margin-bottom: 6px; }
  .divider { width: 368px; height: 1px; background: #c8e4f4; margin-bottom: 8px; }
  .psub { font-size: 13px; color: #7d5869; margin-bottom: 8px; }
  .list { width: 360px; flex: 1; overflow-y: auto; display: flex; flex-direction: column; gap: 8px; align-items: center; }
  .mbtn { width: 344px; min-height: 36px; display: flex; align-items: center; justify-content: center; background: #fff; border: 2px solid #56b8e8; border-radius: 10px; font-size: 15px; color: #255570; cursor: pointer; padding: 5px 12px; text-align: center; }
  .mbtn.pri { background: #1296db; border-color: #0e7ab3; color: #fff; font-weight: bold; }
  .mbtn.mut { background: #fcf3f7; border-color: #dcc2cd; color: #6f505e; }
  .pager { width: 360px; height: 42px; display: flex; justify-content: space-between; align-items: center; margin-top: 6px; }
  .pbtn { padding: 7px 14px; font-size: 14px; color: #0e7ab3; background: #edf8ff; border: 1px solid #56b8e8; border-radius: 8px; cursor: pointer; font-family: hamidashifont, sans-serif; }
  .tabs { width: 368px; height: 44px; display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }
  .tab { width: 70px; height: 42px; display: flex; align-items: center; justify-content: center; font-size: 17px; font-weight: bold; border-radius: 10px; cursor: pointer; background: #fdf0f5; color: #6c4254; }
  .tab.act { background: #1296db; color: #fff; }
  .ggrid { width: 364px; flex: 1; display: grid; grid-template-columns: 1fr 1fr; gap: 8px; align-content: start; }
  .gcard { height: 120px; background: #f5fbff; border: 2px solid #56b8e8; border-radius: 8px; padding: 4px; display: flex; flex-direction: column; align-items: center; cursor: pointer; }
  .gcard img { width: 162px; height: 90px; object-fit: cover; border-radius: 4px; }
  .gcard span { font-size: 12px; color: #6b4355; margin-top: 4px; }
  .choice-bar {
    width: 360px; height: 48px; flex-shrink: 0;
    background: url('/common/ui/choice-bar.png') no-repeat center/360px 48px;
    display: flex; align-items: center; justify-content: center;
    color: #3a241b; font-size: 17px; font-weight: bold; cursor: pointer; padding: 0 22px;
  }
  .choice-bar:hover, .choice-bar:active { background-image: url('/common/ui/choice-bar-active.png'); }
  .op-screen { position: absolute; inset: 0; background: #000; display: flex; flex-direction: column; align-items: center; justify-content: center; cursor: pointer; }
  .op-viewport { width: 432px; height: 243px; position: relative; overflow: hidden; background: #000; }
  .op-viewport img { width: 432px; height: 243px; position: absolute; left: 0; top: 0; display: block; }
  .status-bar { font-size: 12px; color: #e2a4bc; }
  .mem-tabs { width: 356px; display: flex; justify-content: space-between; margin-bottom: 6px; }
  .mem-tab { width: 68px; height: 34px; display: inline-flex; align-items: center; justify-content: center; font-size: 14px; border-radius: 6px; cursor: pointer; font-weight: bold; }
  .mbtn.sm { min-height: 40px; height: 42px; font-size: 14px; padding: 4px 10px; }
  .mbtn.dir { min-height: 50px; height: 52px; font-size: 16px; }
  .mbtn.ch { min-height: 42px; height: 44px; font-size: 14px; padding: 4px 10px; width: 356px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
</style>
</head>
<body>
  <div class="header">
    <span>《常轨脱离Creative凸》REDMI Watch 5 移植版 (432×514 · v0.1.0)</span>
    <span id="audioBadge">screenState=TITLE | BGM=title-bgm.opus</span>
  </div>
  <div class="demo-bar" id="demoBar"></div>
  <div class="bezel"><div class="watch" id="app"></div></div>
  <div class="status-bar" id="infoBar">支持 2 层立绘 / 30 槽位存档 / 5 线剧情 · 22 段记忆回想 / 抽帧同步 OP / 点击对话框可直接显示全文</div>
<script type="module">
import { graph } from '/common/graph.js';
import {
  create,
  restore,
  locate,
  advance,
  choose,
  skipChapter,
  previous,
  checkpoint,
  normalizeProgress,
  mergeProgress,
  getUnlockedTitleBgs,
  resolveTitleBg,
  nextTitleBg,
} from '/common/engine.js';
import { decodeChunk } from '/common/chunk-codec.js';
import { SCREEN_STATE, resolveScreenState } from '/common/title-music.js';
import { makeOpeningClock } from '/common/opening.js';
import { autoSpeeds, autoWait } from '/common/auto-reader.js';

const PREFIX = 'hamidashi_totsu_rw5_preview_';
const TEXT_SPEEDS = [0, 18, 35, 60];
const TEXT_SPEED_NAMES = { 0: '即时显示', 18: '快速逐字', 35: '标准逐字', 60: '慢速逐字' };

let progress = normalizeProgress(JSON.parse(localStorage.getItem(PREFIX + 'progress') || '{}'));
let settings = Object.assign(
  { sound: true, fontSize: 24, textSpeed: 35, autoSpeed: 1 },
  JSON.parse(localStorage.getItem(PREFIX + 'settings') || '{}')
);
let session = create(graph, progress);
let mode = 'title';
let subOrigin = 'title';
let resumeMode = 'play';
let dirGroup = '';
let dirPage = 0;
let memPage = 0;
let slotRole = 'load';
let slotReturn = 'title';
let slotPage = 0;
let galleryData = null;
let galleryTab = 'ame';
let galleryShowAll = false;
let galleryPage = 0;
let cgIndex = 0;
let cgVariant = 0;
let chunkCache = {};
let curFrames = [];
let curFrame = null;
let fullText = '';
let shownText = '';
let typing = false;
let autoEnabled = false;
let typeTimer = null;
let autoTimer = null;
let opClock = null;
let opFromExtra = true;
let opReturnMode = 'title';
let suppressAdvClick = false;
const MEM_ORDER = ['ame', 'hiy', 'kan', 'asu', 'shi'];
const MEM_META = [
  { id: 'ame', label: '天梨', bg: '#1296db', idleBg: '#edf8ff', idleFg: '#255570' },
  { id: 'hiy', label: '妃爱', bg: '#e85d88', idleBg: '#fdf0f5', idleFg: '#6c4254' },
  { id: 'kan', label: '华乃', bg: '#4f8ed8', idleBg: '#eef5fd', idleFg: '#3c5778' },
  { id: 'asu', label: '亚澄', bg: '#d97736', idleBg: '#fff4eb', idleFg: '#6e492e' },
  { id: 'shi', label: '诗樱', bg: '#7c5cbf', idleBg: '#f4effc', idleFg: '#4b3b6e' },
];
const KINSOKU_NO_START = '。，、！？：；」』”）…—·～.,!?:;)';
const KINSOKU_NO_END = '「『（“';

function escHtml(s) {
  return String(s || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

let curLayout = [];

function wrapDialogueLayout(text, fontSize) {
  const src = String(text || '');
  const chars = [];
  for (let i = 0; i < src.length; ) {
    const cp = src.codePointAt(i);
    const c = String.fromCodePoint(cp);
    const cw = c === '\\n' ? 0 : cp >= 128 ? 1 : /[A-ZMW@%&]/.test(c) ? 0.70 : /[a-z0-9]/.test(c) ? 0.58 : 0.42;
    chars.push({ c, cw, start: i, end: i + c.length });
    i += c.length;
  }
  const out = [];
  const max = 340 / fontSize;
  let idx = 0;
  while (idx < chars.length) {
    if (chars[idx].c === '\\n') {
      out.push({ start: chars[idx].start, end: chars[idx].start, text: '' });
      idx++;
      continue;
    }
    let line = '';
    let width = 0;
    const lStart = chars[idx].start;
    let lEnd = chars[idx].start;
    let count = 0;
    while (idx < chars.length && chars[idx].c !== '\\n') {
      const it = chars[idx];
      if (count > 0 && width + it.cw > max) {
        break;
      }
      line += it.c;
      width += it.cw;
      lEnd = it.end;
      idx++;
      count++;
    }
    if (idx < chars.length && chars[idx].c !== '\\n' && count > 1) {
      const isAlnum = (ch) => /^[A-Za-z0-9\\uFF10-\\uFF19\\uFF21-\\uFF3A\\uFF41-\\uFF5A]$/.test(ch);
      if (isAlnum(chars[idx].c) && isAlnum(chars[idx - 1].c)) {
        let back = 0;
        while (back < count - 1 && back < 10 && isAlnum(chars[idx - 1 - back].c)) back++;
        if (back > 0 && back < count - 1) {
          idx -= back;
          const cutPos = chars[idx].start;
          line = src.slice(lStart, cutPos);
          lEnd = cutPos;
          count -= back;
        }
      }
      if (count > 1 && idx < chars.length && chars[idx].c !== '\\n') {
        const prev = chars[idx - 1];
        if (KINSOKU_NO_END.indexOf(prev.c) >= 0) {
          idx--;
          line = line.slice(0, line.length - prev.c.length);
          lEnd = prev.start;
        } else if (KINSOKU_NO_START.indexOf(chars[idx].c) >= 0 && count > 2) {
          idx--;
          line = line.slice(0, line.length - prev.c.length);
          lEnd = prev.start;
        }
      }
    }
    out.push({ start: lStart, end: lEnd, text: line });
    if (idx < chars.length && chars[idx].c === '\\n') idx++;
  }
  while (out.length < 4) out.push({ start: src.length, end: src.length, text: '' });
  return out;
}

const bgm = new Audio();
bgm.loop = true;
let curAudioTrack = '';

function saveProgress() {
  progress = normalizeProgress(progress);
  localStorage.setItem(PREFIX + 'progress', JSON.stringify(progress));
  renderDemoBar();
}
function saveSettings() {
  localStorage.setItem(PREFIX + 'settings', JSON.stringify(settings));
}
function clearReadingTimers() {
  if (typeTimer) { clearTimeout(typeTimer); typeTimer = null; }
  if (autoTimer) { clearTimeout(autoTimer); autoTimer = null; }
}
function renderDemoBar() {
  const flags = [
    ['ameClear', '天梨通关'],
    ['hiyClear', '妃爱通关'],
    ['kanClear', '华乃通关'],
    ['asuClear', '亚澄通关'],
    ['shiClear', '诗樱通关'],
  ];
  const bar = document.getElementById('demoBar');
  bar.innerHTML = '<span style="color:#caa0b2;">验收快捷解锁:</span>' + flags.map(([k, lbl]) =>
    '<button class="demo-btn ' + (progress[k] ? 'on' : '') + '" data-demo="' + k + '">' + lbl + (progress[k] ? ' ✓' : '') + '</button>'
  ).join('') + '<button class="demo-btn" data-demo="reset">重置进度</button>';
}
renderDemoBar();
document.getElementById('demoBar').addEventListener('click', (e) => {
  const b = e.target.closest('[data-demo]');
  if (!b) return;
  const k = b.dataset.demo;
  if (k === 'reset') {
    progress = normalizeProgress({});
  } else {
    progress[k] = !progress[k];
  }
  saveProgress();
  if (mode === 'title' || mode === 'config' || mode === 'galleryMenu' || mode === 'gallery') draw();
});

function syncAudio() {
  const st = resolveScreenState(mode, subOrigin);
  const badge = document.getElementById('audioBadge');
  let target = '';
  if (st === SCREEN_STATE.OP) {
    target = '/common/opening-bgm.opus';
  } else if (settings.sound && (st === SCREEN_STATE.TITLE || st === SCREEN_STATE.TITLE_SUB)) {
    target = '/common/title-bgm.opus';
  }
  badge.textContent = 'screenState=' + st + ' | BGM=' + (target ? target.split('/').pop() : '(empty/silent)');
  if (!target) {
    if (!bgm.paused) bgm.pause();
    bgm.removeAttribute('src');
    curAudioTrack = '';
    return;
  }
  if (curAudioTrack !== target) {
    curAudioTrack = target;
    bgm.src = target;
    bgm.loop = st !== SCREEN_STATE.OP;
    bgm.currentTime = 0;
    bgm.play().catch(() => {});
  }
}

async function getChunk(file) {
  if (chunkCache[file]) return chunkCache[file];
  const r = await fetch('/common/story/' + file);
  const decoded = decodeChunk(await r.json());
  chunkCache[file] = decoded;
  return decoded;
}

function stopOp() {
  if (opClock) { opClock.stop(); opClock = null; }
}

function finishOpening() {
  stopOp();
  if (!opFromExtra) {
    subOrigin = 'game';
    advance(graph, session);
    renderLocation();
  } else {
    mode = opReturnMode || 'title';
    subOrigin = 'title';
    draw();
  }
}

function startOpening(fromExtra) {
  clearReadingTimers();
  autoEnabled = false;
  opFromExtra = !!fromExtra;
  opReturnMode = mode === 'galleryMenu' ? 'galleryMenu' : 'title';
  mode = 'op';
  draw();
  const im = document.getElementById('opImg');
  stopOp();
  const opStartedAt = Date.now();
  opClock = makeOpeningClock(
    (fn, ms) => setTimeout(fn, ms),
    (id) => clearTimeout(id),
    () => (curAudioTrack === '/common/opening-bgm.opus' && !bgm.paused && bgm.currentTime > 0 ? bgm.currentTime * 1000 : Date.now() - opStartedAt),
    (src) => { if (im) im.src = src; },
    () => finishOpening()
  );
  opClock.reset();
  opClock.resume();
}

function scheduleAutoAdvance() {
  if (autoTimer) { clearTimeout(autoTimer); autoTimer = null; }
  if (!autoEnabled || mode !== 'play' || typing) return;
  autoTimer = setTimeout(async () => {
    autoTimer = null;
    if (!autoEnabled || mode !== 'play') return;
    advance(graph, session);
    await renderLocation();
  }, autoWait(settings.autoSpeed, fullText.length));
}

function mountDialogueRows() {
  const el = document.getElementById('dlgText');
  const sc = document.getElementById('dlgScroll');
  if (!el) return;
  curLayout = wrapDialogueLayout(fullText, settings.fontSize);
  const lh = settings.fontSize === 28 ? 40 : settings.fontSize === 26 ? 39 : 38;
  el.innerHTML = curLayout
    .map((_, i) => '<div class="dlg-line" data-row="' + i + '" style="height:' + lh + 'px;line-height:' + (lh - 6) + 'px;font-size:' + settings.fontSize + 'px;"></div>')
    .join('');
  if (sc) sc.scrollTop = 0;
  syncDialogueRows();
}

function syncDialogueRows() {
  const el = document.getElementById('dlgText');
  if (!el) return;
  if (!curLayout.length || el.children.length !== curLayout.length) {
    mountDialogueRows();
    return;
  }
  for (let i = 0; i < curLayout.length; i++) {
    const r = curLayout[i];
    const t = shownText.length >= r.end ? r.text : shownText.length > r.start ? shownText.slice(r.start) : '';
    const rowEl = el.children[i];
    if (rowEl) rowEl.textContent = t || '\\u00a0';
  }
}

function startTextReveal(text) {
  clearReadingTimers();
  fullText = String(text || '');
  mountDialogueRows();
  if (!settings.textSpeed || fullText.length === 0) {
    typing = false;
    shownText = fullText;
    syncDialogueRows();
    scheduleAutoAdvance();
    return;
  }
  typing = true;
  let idx = 0;
  shownText = '';
  syncDialogueRows();
  const step = () => {
    if (mode !== 'play' || !typing) return;
    const cp = fullText.codePointAt(idx);
    idx = Math.min(fullText.length, idx + (cp > 65535 ? 2 : 1));
    shownText = fullText.slice(0, idx);
    syncDialogueRows();
    if (idx < fullText.length) {
      typeTimer = setTimeout(step, settings.textSpeed);
    } else {
      typing = false;
      typeTimer = null;
      scheduleAutoAdvance();
    }
  };
  step();
}

function updateDialogueText() {
  syncDialogueRows();
}

async function renderLocation() {
  clearReadingTimers();
  const loc = locate(graph, session);
  progress = mergeProgress(progress, session.progress || {});
  saveProgress();
  if (loc.type === 'op') {
    startOpening(false);
    return;
  }
  if (loc.type === 'choice') {
    autoEnabled = false;
    mode = 'choice';
    curFrame = { options: loc.items };
    draw();
    return;
  }
  if (loc.type === 'end') {
    autoEnabled = false;
    mode = 'end';
    draw();
    return;
  }
  curFrames = await getChunk(loc.file);
  curFrame = Object.assign({ title: loc.title, route: loc.route }, curFrames[loc.index]);
  session.preview = (curFrame.text || '').slice(0, 80);
  if (curFrame.art && curFrame.art.background) {
    const bg = curFrame.art.background;
    if (bg.startsWith('/common/images/ev/') || bg.startsWith('/common/images/sd/')) {
      progress.viewedCgs = progress.viewedCgs || {};
      progress.viewedCgs[bg] = 1;
      const zm = bg.match(/^\\/common\\/images\\/ev\\/z_(ev_[a-z0-9_]+?)_-?\\d+_-?\\d+.*\\.jpg$/);
      if (zm) progress.viewedCgs['/common/images/ev/' + zm[1] + '.jpg'] = 1;
      saveProgress();
    }
  }
  mode = 'play';
  draw();
  startTextReveal(curFrame.text || '');
}

function draw() {
  syncAudio();
  const root = document.getElementById('app');
  const unlockedBgs = getUnlockedTitleBgs(progress);
  const activeBg = resolveTitleBg(progress, progress.selectedTitleBg);
  const activeIdx = Math.max(0, unlockedBgs.findIndex(b => b.id === activeBg.id));
  const bgCounter = (activeIdx + 1) + '/' + unlockedBgs.length + (unlockedBgs.length > 1 ? ' 切换' : '');

  if (mode === 'title') {
    const cellStyle = 'border-color:' + activeBg.accentColor + ';background:' + activeBg.buttonTint + ';';
    root.innerHTML =
      '<div class="art" style="cursor:default;"><img class="bg" src="' + activeBg.src + '"/></div>' +
      '<div class="title-lower">' +
        '<div class="title-grid">' +
          '<div class="title-cell" style="' + cellStyle + '" data-act="new"><img src="/common/ui/btn/start.png"/></div>' +
          '<div class="title-cell" style="' + cellStyle + '" data-act="cont"><img src="/common/ui/btn/cont.png"/></div>' +
          '<div class="title-cell" style="' + cellStyle + '" data-act="galmenu"><img src="/common/ui/btn/extra.png"/></div>' +
          '<div class="title-cell" style="' + cellStyle + '" data-act="cfg"><img src="/common/ui/btn/config.png"/></div>' +
        '</div>' +
      '</div>';
    return;
  }
  if (mode === 'play' && curFrame) {
    const spHtml = (curFrame.art.sprites || []).map(sp => {
      let html = '<img class="sp" src="' + sp.src + '" style="width:' + sp.width + 'px;height:' + sp.height + 'px;left:' + sp.left + 'px;top:' + sp.top + 'px;"/>';
      if (sp.faceSrc) {
        html += '<img class="sp" src="' + sp.faceSrc + '" style="width:' + sp.faceWidth + 'px;height:' + sp.faceHeight + 'px;left:' + sp.faceLeft + 'px;top:' + sp.faceTop + 'px;"/>';
      }
      return html;
    }).join('');
    root.innerHTML =
      '<div class="art" data-act="adv"><img class="bg" src="' + curFrame.art.background + '"/>' + spHtml + '</div>' +
      '<div class="dlg">' +
        '<div class="sp-row"><span class="sp-name">' + escHtml(curFrame.speaker || '') + '</span></div>' +
        '<div class="dlg-scroll" id="dlgScroll"><div class="dlg-text" id="dlgText"></div></div>' +
        '<div class="auto-slot">' + (autoEnabled ? '<div class="auto-badge" data-act="auto">AUTO</div>' : '') + '</div>' +
        '<div class="toolbar">' +
          '<button class="btn-sm" data-act="prev">上一句</button>' +
          '<button class="btn-sm" data-act="menu">菜单</button>' +
          '<button class="btn-sm" data-act="adv">下一句</button>' +
        '</div>' +
      '</div>';
    attachDialogueDrag();
    return;
  }
  if (mode === 'choice' && curFrame) {
    const btns = curFrame.options.map((o, i) => '<div class="choice-bar" data-pick="' + i + '">' + o.text + '</div>').join('');
    root.innerHTML = '<div class="panel"><div class="ptitle">选择下一步</div><div class="divider"></div><div class="list">' + btns + '</div><div class="pbtn" data-act="menu">打开菜单</div></div>';
    return;
  }
  if (mode === 'menu') {
    root.innerHTML = '<div class="panel"><div class="ptitle">阅读菜单</div><div class="divider"></div><div class="list">' +
      '<div class="mbtn" data-act="save">保存进度</div><div class="mbtn" data-act="load">读取进度</div>' +
      '<div class="mbtn" data-act="skip">下一章 &gt;</div>' +
      '<div class="mbtn" data-act="auto">自动播放：' + (autoEnabled ? '开启' : '关闭') + '</div>' +
      '<div class="mbtn" data-act="aspeed">自动速度：' + autoSpeeds[settings.autoSpeed] + '</div>' +
      '<div class="mbtn" data-act="tspeed">显示方式：' + (TEXT_SPEED_NAMES[settings.textSpeed] || '标准逐字') + '</div>' +
      '<div class="mbtn" data-act="font">字号：' + settings.fontSize + '</div>' +
      '<div class="mbtn pri" data-act="resume">返回游戏</div><div class="mbtn mut" data-act="title">返回标题</div></div></div>';
    return;
  }
  if (mode === 'routeSelect') {
    const routes = graph.routeEntries || [];
    root.innerHTML = '<div class="panel"><div class="ptitle">选择游玩路线</div><div class="divider"></div>' +
      '<div class="list" style="justify-content:flex-start;margin-top:6px;">' + routes.map((r, idx) => '<div class="mbtn dir" data-route="' + idx + '">' + escHtml(r.title) + '</div>').join('') + '</div>' +
      '<div class="pager" style="justify-content:center;"><button class="pbtn" data-act="title">返回</button></div></div>';
    return;
  }
  if (mode === 'directory') {
    const groups = graph.directory || [];
    if (!dirGroup) {
      root.innerHTML = '<div class="panel"><div class="ptitle">篇章目录</div><div class="divider"></div>' +
        '<div class="list" style="justify-content:flex-start;margin-top:6px;">' + groups.map((g, idx) => '<div class="mbtn dir" data-dir="' + idx + '">' + escHtml(g.title) + '</div>').join('') + '</div>' +
        '<div class="pager" style="justify-content:center;"><button class="pbtn" data-act="dback">返回</button></div></div>';
      return;
    }
    const grp = groups.find(g => g.id === dirGroup) || groups[0];
    const all = (grp ? grp.items : []).map(x => ({ label: x.title, node: x.node }));
    const pages = Math.max(1, Math.ceil(all.length / 6));
    dirPage = Math.max(0, Math.min(pages - 1, dirPage));
    const slice = all.slice(dirPage * 6, dirPage * 6 + 6);
    root.innerHTML = '<div class="panel"><div class="ptitle">' + escHtml(grp.title) + '</div><div class="divider"></div><div class="psub">第 ' + (dirPage+1) + '/' + pages + ' 页</div>' +
      '<div class="list" style="gap:6px;">' + slice.map((it, idx) => '<div class="mbtn ch" data-dir="' + (dirPage*6+idx) + '">' + escHtml(it.label) + '</div>').join('') + '</div>' +
      '<div class="pager"><button class="pbtn" data-act="dprev">&lt; 上一页</button><button class="pbtn" data-act="dback">返回</button><button class="pbtn" data-act="dnext">下一页 &gt;</button></div></div>';
    return;
  }
  if (mode === 'memories') {
    const all = graph.memories || [];
    memPage = ((memPage % MEM_ORDER.length) + MEM_ORDER.length) % MEM_ORDER.length;
    const cid = MEM_ORDER[memPage];
    const items = all.map((m, idx) => Object.assign({ origIdx: idx }, m)).filter(m => m.charId === cid);
    const tabs = MEM_META.map((tm, i) => '<span class="mem-tab" data-mtab="' + i + '" style="background:' + (i === memPage ? tm.bg : tm.idleBg) + ';color:' + (i === memPage ? '#fff' : tm.idleFg) + ';">' + tm.label + '</span>').join('');
    root.innerHTML = '<div class="panel"><div class="ptitle">记忆回想</div><div class="divider"></div><div class="mem-tabs">' + tabs + '</div>' +
      '<div class="list" style="gap:6px;margin-top:4px;">' + items.map((it) => '<div class="mbtn sm" data-mem="' + it.origIdx + '">' + escHtml(it.title) + '</div>').join('') + '</div>' +
      '<div class="pager"><button class="pbtn" data-act="mprev">&lt; 上一位</button><button class="pbtn" data-act="galmenu">返回</button><button class="pbtn" data-act="mnext">下一位 &gt;</button></div></div>';
    return;
  }
  if (mode === 'slots') {
    const start = slotPage * 5;
    let rows = '';
    for (let i = 0; i < 5; i++) {
      const idx = start + i;
      const d = JSON.parse(localStorage.getItem(PREFIX + 'slot_' + (idx + 1)) || 'null');
      rows += '<div class="mbtn" style="flex-direction:column;align-items:flex-start;height:54px;" data-slot="' + idx + '">' +
        '<div style="font-size:14px;font-weight:bold;">槽位 ' + (idx+1) + (d ? ' · ' + (d.title || '') : ' · 空') + '</div>' +
        '<div style="font-size:11px;color:#8c6b7a;">' + (d ? (d.preview || '').slice(0,22) : '空') + '</div></div>';
    }
    root.innerHTML = '<div class="panel"><div class="ptitle">' + (slotRole==='save'?'保存进度':'读取进度') + '</div><div class="divider"></div><div class="psub">第 ' + (slotPage+1) + '/6 页</div>' +
      '<div class="list">' + rows + '</div><div class="pager"><button class="pbtn" data-act="sprev">&lt; 上页</button><button class="pbtn" data-act="sback">返回</button><button class="pbtn" data-act="snext">下页 &gt;</button></div></div>';
    return;
  }
  if (mode === 'galleryMenu') {
    root.innerHTML = '<div class="panel"><div class="ptitle">CG与特典</div><div class="divider"></div><div class="list" style="margin-top:8px;">' +
      '<div class="mbtn" data-act="gal">CG 鉴赏</div>' +
      '<div class="mbtn" data-act="memories">记忆回想 (H / After)</div>' +
      '<div class="mbtn" data-act="dir">篇章目录</div>' +
      '<div class="mbtn" data-act="op">OP 动画</div>' +
      '<div class="mbtn mut" data-act="title">返回标题</div></div></div>';
    return;
  }
  if (mode === 'gallery' && galleryData) {
    const tab = galleryData.tabs.find(t => t.id === galleryTab) || galleryData.tabs[0];
    const groups = tab.groups || [];
    const pages = Math.max(1, Math.ceil(groups.length / 4));
    galleryPage = Math.max(0, Math.min(pages - 1, galleryPage));
    const slice = groups.slice(galleryPage*4, galleryPage*4+4);
    const tabsHtml = galleryData.tabs.map(t => '<span class="tab ' + (t.id===galleryTab?'act':'') + '" data-gtab="' + t.id + '">' + t.label + '</span>').join('');
    root.innerHTML = '<div class="panel"><div class="ptitle">CG 鉴赏</div><div class="divider"></div><div class="tabs">' + tabsHtml + '</div><div class="psub">第 ' + (galleryPage+1) + '/' + pages + ' 页</div>' +
      '<div class="ggrid">' + slice.map((g, i) => {
        return '<div class="gcard" data-cg="' + (galleryPage*4+i) + '"><img src="' + g.items[0].src + '"/><span>' + escHtml(g.label + ' (' + g.items.length + ')') + '</span></div>';
      }).join('') + '</div>' +
      '<div class="pager"><button class="pbtn" data-act="gprev">&lt; 上页</button><button class="pbtn" data-act="galmenu">返回</button><button class="pbtn" data-act="gnext">下页 &gt;</button></div></div>';
    return;
  }
  if (mode === 'cg' && galleryData) {
    const tab = galleryData.tabs.find(t => t.id === galleryTab);
    const g = tab.groups[cgIndex];
    const items = g.items || [];
    const src = items[cgVariant % items.length].src;
    root.innerHTML = '<div class="panel" style="background:#161018;justify-content:center;"><img src="' + src + '" style="width:432px;height:286px;object-fit:contain;cursor:pointer;" data-act="cgnextv"/>' +
      '<div style="color:#ffd8e6;margin:16px 0;font-size:14px;">' + g.label + ' (' + ((cgVariant % items.length)+1) + '/' + items.length + ')</div>' +
      '<div class="pager"><button class="pbtn" data-act="cgp">&lt; 上一组</button><button class="pbtn" data-act="gal">返回</button><button class="pbtn" data-act="cgn">下一组 &gt;</button></div></div>';
    return;
  }
  if (mode === 'config') {
    root.innerHTML = '<div class="panel"><div class="ptitle">系统设置</div><div class="divider"></div><div class="list">' +
      '<div class="mbtn" data-act="sound">标题音乐：' + (settings.sound?'开启':'关闭') + '</div>' +
      '<div class="mbtn" data-act="font">字号：' + settings.fontSize + ' (24/26/28)</div>' +
      '<div class="mbtn" data-act="tspeed">显示方式：' + (TEXT_SPEED_NAMES[settings.textSpeed] || '标准逐字') + '</div>' +
      '<div class="mbtn" data-act="auto">自动播放：' + (autoEnabled ? '开启' : '关闭') + '</div>' +
      '<div class="mbtn" data-act="aspeed">自动速度：' + autoSpeeds[settings.autoSpeed] + '</div>' +
      '<div class="mbtn mut" data-act="title">返回标题</div></div></div>';
    return;
  }
  if (mode === 'op') {
    root.innerHTML = '<div class="op-screen" data-act="opstop"><div class="op-viewport"><img id="opImg" src="/common/opening/00/00.jpg"/></div><div style="color:#ffbfd5;margin-top:24px;font-size:15px;">点击跳过 OP</div></div>';
    return;
  }
  if (mode === 'end') {
    root.innerHTML = '<div class="panel" style="justify-content:center;"><div class="ptitle">篇章完结</div><div class="divider"></div><div class="mbtn pri" data-act="title">返回标题</div></div>';
  }
}

async function handleAdvance() {
  if (mode !== 'play') return;
  if (typing) {
    clearReadingTimers();
    typing = false;
    shownText = fullText;
    syncDialogueRows();
    scheduleAutoAdvance();
    return;
  }
  advance(graph, session);
  await renderLocation();
}

function attachDialogueDrag() {
  const sc = document.getElementById('dlgScroll');
  if (!sc) return;
  let down = false;
  let startY = 0;
  let startTop = 0;
  let moved = false;
  sc.addEventListener('pointerdown', (e) => {
    down = true;
    moved = false;
    startY = e.clientY;
    startTop = sc.scrollTop;
    sc.classList.add('dragging');
    try { sc.setPointerCapture(e.pointerId); } catch (_) {}
  });
  sc.addEventListener('pointermove', (e) => {
    if (!down) return;
    const dy = e.clientY - startY;
    if (Math.abs(dy) > 6) moved = true;
    if (moved) sc.scrollTop = startTop - dy;
  });
  const endDrag = async (isCancel) => {
    if (!down) return;
    down = false;
    sc.classList.remove('dragging');
    if (!isCancel && !moved) {
      await handleAdvance();
    }
  };
  sc.addEventListener('pointerup', () => endDrag(false));
  sc.addEventListener('pointercancel', () => endDrag(true));
}

document.getElementById('app').addEventListener('click', async (e) => {
  const el = e.target.closest('[data-act],[data-route],[data-pick],[data-dir],[data-mem],[data-mtab],[data-slot],[data-gtab],[data-cg]');
  if (!el) return;
  if (el.dataset.route !== undefined) { const r = (graph.routeEntries || [])[Number(el.dataset.route)]; if (r) { session = create(graph, progress, r.node); subOrigin = 'game'; await renderLocation(); } return; }
  if (el.dataset.pick !== undefined) { choose(graph, session, Number(el.dataset.pick)); await renderLocation(); return; }
  if (el.dataset.dir !== undefined) {
    const i = Number(el.dataset.dir);
    if (!dirGroup) {
      dirGroup = graph.directory[i].id;
      dirPage = 0;
      draw();
    } else {
      const grp = graph.directory.find(g => g.id === dirGroup);
      const ch = grp.items[i];
      session = create(graph, progress); session.node = ch.node; session.progression = 'chapter'; subOrigin = 'game'; await renderLocation();
    }
    return;
  }
  if (el.dataset.mem !== undefined) {
    const m = graph.memories[Number(el.dataset.mem)];
    session = create(graph, progress); session.node = m.node; session.flag.is_scene = 1; session.progression = 'chapter'; subOrigin = 'game'; await renderLocation();
    return;
  }
  if (el.dataset.mtab !== undefined) {
    memPage = Number(el.dataset.mtab) || 0;
    draw();
    return;
  }
  if (el.dataset.slot !== undefined) {
    const idx = Number(el.dataset.slot);
    if (slotRole === 'save') {
      session.progress = mergeProgress(progress, session.progress);
      const payload = Object.assign(checkpoint(session), { title: curFrame ? curFrame.title : '', savedAt: Date.now() });
      localStorage.setItem(PREFIX + 'slot_' + (idx+1), JSON.stringify(payload));
      draw();
    } else {
      const saved = JSON.parse(localStorage.getItem(PREFIX + 'slot_' + (idx+1)) || 'null');
      if (!saved) return;
      session = restore(graph, saved);
      progress = mergeProgress(progress, session.progress);
      session.progress = progress;
      saveProgress();
      subOrigin = 'game';
      await renderLocation();
    }
    return;
  }
  if (el.dataset.gtab) { galleryTab = el.dataset.gtab; galleryPage = 0; draw(); return; }
  if (el.dataset.cg !== undefined) {
    cgIndex = Number(el.dataset.cg); cgVariant = 0; mode = 'cg'; draw(); return;
  }
  const act = el.dataset.act;
  if (act === 'cyclebg') {
    const unlocked = getUnlockedTitleBgs(progress);
    if (unlocked.length <= 1) {
      document.getElementById('infoBar').textContent = '当前仅解锁默认背景；通关任一女主线（或使用上方快捷解锁）即可切换更多背景';
      return;
    }
    const nxt = nextTitleBg(progress, progress.selectedTitleBg);
    progress.selectedTitleBg = nxt.id;
    saveProgress();
    draw();
  }
  else if (act === 'new') { const routes = graph.routeEntries || []; if (routes.length > 1) { subOrigin = 'title'; mode = 'routeSelect'; draw(); } else { session = create(graph, progress); subOrigin = 'game'; await renderLocation(); } }
  else if (act === 'cont') { slotRole = 'load'; slotReturn = 'title'; subOrigin = 'title'; mode = 'slots'; draw(); }
  else if (act === 'dir') { dirGroup = ''; dirPage = 0; subOrigin = 'title'; mode = 'directory'; draw(); }
  else if (act === 'memories') { memPage = 0; subOrigin = 'title'; mode = 'memories'; draw(); }
  else if (act === 'galmenu') { subOrigin = 'title'; mode = 'galleryMenu'; draw(); }
  else if (act === 'gal') {
    if (!galleryData) galleryData = await (await fetch('/common/gallery.txt')).json();
    subOrigin = 'title'; mode = 'gallery'; draw();
  }
  else if (act === 'op') { startOpening(true); }
  else if (act === 'opstop') { finishOpening(); }
  else if (act === 'cfg') { subOrigin = 'title'; mode = 'config'; draw(); }
  else if (act === 'title') { clearReadingTimers(); autoEnabled = false; stopOp(); subOrigin = 'title'; mode = 'title'; draw(); }
  else if (act === 'adv') { await handleAdvance(); }
  else if (act === 'prev') { clearReadingTimers(); autoEnabled = false; previous(graph, session); await renderLocation(); }
  else if (act === 'menu') { clearReadingTimers(); resumeMode = mode; subOrigin = 'game'; mode = 'menu'; draw(); }
  else if (act === 'resume') { subOrigin = 'game'; mode = resumeMode; draw(); scheduleAutoAdvance(); }
  else if (act === 'skip') { skipChapter(graph, session); await renderLocation(); }
  else if (act === 'auto') { autoEnabled = !autoEnabled; if (mode === 'play') { draw(); scheduleAutoAdvance(); } else draw(); }
  else if (act === 'aspeed') { settings.autoSpeed = (settings.autoSpeed + 1) % 3; saveSettings(); draw(); }
  else if (act === 'tspeed') { settings.textSpeed = TEXT_SPEEDS[(TEXT_SPEEDS.indexOf(settings.textSpeed) + 1) % TEXT_SPEEDS.length]; saveSettings(); draw(); }
  else if (act === 'save') { slotRole = 'save'; slotReturn = 'menu'; subOrigin = 'game'; mode = 'slots'; draw(); }
  else if (act === 'load') { slotRole = 'load'; slotReturn = 'menu'; subOrigin = 'game'; mode = 'slots'; draw(); }
  else if (act === 'dprev') { if (dirPage > 0) dirPage--; draw(); }
  else if (act === 'dnext') { dirPage++; draw(); }
  else if (act === 'dback') { if (dirGroup) { dirGroup = ''; dirPage = 0; draw(); } else { mode = 'galleryMenu'; draw(); } }
  else if (act === 'mprev') { memPage = (memPage - 1 + MEM_ORDER.length) % MEM_ORDER.length; draw(); }
  else if (act === 'mnext') { memPage = (memPage + 1) % MEM_ORDER.length; draw(); }
  else if (act === 'sprev') { if (slotPage > 0) slotPage--; draw(); }
  else if (act === 'snext') { if (slotPage < 5) slotPage++; draw(); }
  else if (act === 'sback') { mode = slotReturn; subOrigin = mode === 'title' ? 'title' : 'game'; draw(); }
  else if (act === 'gprev') { if (galleryPage > 0) galleryPage--; draw(); }
  else if (act === 'gnext') { galleryPage++; draw(); }
  else if (act === 'cgnextv') { cgVariant++; draw(); }
  else if (act === 'cgp') { if (cgIndex > 0) { cgIndex--; cgVariant = 0; } draw(); }
  else if (act === 'cgn') { cgIndex++; cgVariant = 0; draw(); }
  else if (act === 'sound') { settings.sound = !settings.sound; saveSettings(); draw(); }
  else if (act === 'font') { settings.fontSize = settings.fontSize === 24 ? 26 : settings.fontSize === 26 ? 28 : 24; saveSettings(); draw(); }
});

draw();
</script>
</body>
</html>`;

const server = http.createServer((req, res) => {
  const urlPath = decodeURIComponent((req.url || '/').split('?')[0]);
  if (urlPath === '/' || urlPath === '/index.html') {
    res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
    res.end(HTML);
    return;
  }
  const rel = urlPath.replace(/^\/+/, '');
  const full = path.resolve(SRC, rel);
  if (!full.startsWith(SRC + path.sep) || !fs.existsSync(full) || fs.statSync(full).isDirectory()) {
    res.writeHead(404);
    res.end('Not found');
    return;
  }
  const ext = path.extname(full).toLowerCase();
  res.writeHead(200, { 'Content-Type': MIME[ext] || 'application/octet-stream' });
  fs.createReadStream(full).pipe(res);
});

function tryListen(port) {
  server.once('error', (err) => {
    if (err.code === 'EADDRINUSE' && port < START_PORT + 20) {
      tryListen(port + 1);
    } else {
      console.error('PREVIEW_SERVER_ERROR', err);
      process.exit(1);
    }
  });
  server.listen(port, '127.0.0.1', () => {
    console.log('PREVIEW_SERVER_READY http://127.0.0.1:' + port + '/');
  });
}

tryListen(START_PORT);
