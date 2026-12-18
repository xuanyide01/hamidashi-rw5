const test = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const { pathToFileURL } = require('node:url');

function loadModule(rel) {
  return import(pathToFileURL(path.resolve(__dirname, '..', rel)).href);
}

test('screenState enforces title BGM only in TITLE and TITLE_SUB, silent in GAME and reading menu', async () => {
  const { makeTitleMusic, resolveScreenState, SCREEN_STATE } = await loadModule('src/common/title-music.js');

  assert.equal(resolveScreenState('title', 'title'), SCREEN_STATE.TITLE);
  assert.equal(resolveScreenState('directory', 'title'), SCREEN_STATE.TITLE_SUB);
  assert.equal(resolveScreenState('galleryMenu', 'title'), SCREEN_STATE.TITLE_SUB);
  assert.equal(resolveScreenState('gallery', 'title'), SCREEN_STATE.TITLE_SUB);
  assert.equal(resolveScreenState('memories', 'title'), SCREEN_STATE.TITLE_SUB);
  assert.equal(resolveScreenState('config', 'title'), SCREEN_STATE.TITLE_SUB);
  assert.equal(resolveScreenState('config', 'game'), SCREEN_STATE.GAME);
  assert.equal(resolveScreenState('menu', 'game'), SCREEN_STATE.GAME);
  assert.equal(resolveScreenState('play', 'game'), SCREEN_STATE.GAME);
  assert.equal(resolveScreenState('op', 'title'), SCREEN_STATE.OP);

  const events = [];
  const fakeAudio = {
    src: '',
    autoplay: false,
    loop: false,
    currentTime: 0,
    play() {
      events.push(['play', this.src]);
      if (this.onplay) this.onplay();
    },
    stop() {
      events.push(['stop', this.src]);
    },
  };

  const music = makeTitleMusic(fakeAudio);
  music.setScreenState(SCREEN_STATE.TITLE, true);
  assert.equal(music.getCurrentTrack(), 'title');
  assert.equal(fakeAudio.src, '/common/title-bgm.opus');

  music.setScreenState(SCREEN_STATE.TITLE_SUB, true);
  assert.equal(music.getCurrentTrack(), 'title');

  // Entering GAME must immediately stop BGM and clear track
  music.setScreenState(SCREEN_STATE.GAME, true);
  assert.equal(music.getCurrentTrack(), '');
  assert.equal(events.some(([op]) => op === 'stop'), true);

  // Playing OP switches to opening-bgm.opus
  music.playOpening(0);
  assert.equal(music.getCurrentTrack(), 'opening');
  assert.equal(fakeAudio.src, '/common/opening-bgm.opus');

  music.destroy();
});

test('OP cue timeline is strictly monotonic and clock synchronizes frame paths', async () => {
  const { OPENING_DURATION, OPENING_FRAMES, OPENING_CUES, framePath, cueIndexAt, makeOpeningClock } = await loadModule('src/common/opening.js');
  assert.ok(OPENING_DURATION > 80000);
  assert.equal(OPENING_FRAMES, OPENING_CUES.length);
  for (let i = 1; i < OPENING_CUES.length; i++) {
    assert.ok(OPENING_CUES[i][0] > OPENING_CUES[i - 1][0]);
  }
  assert.equal(cueIndexAt(0), 0);
  assert.ok(framePath(0).startsWith('/common/opening/'));

  let nowMs = 0;
  let scheduled = null;
  let drawn = [];
  let finished = false;
  const clock = makeOpeningClock(
    (fn, ms) => {
      scheduled = { fn, ms };
      return 1;
    },
    () => {
      scheduled = null;
    },
    () => nowMs,
    (src, x, y, kf) => drawn.push({ src, kf }),
    () => {
      finished = true;
    },
  );
  clock.reset();
  assert.equal(drawn[0].kf, 0);
  clock.resume();
  nowMs = OPENING_CUES[Math.min(5, OPENING_CUES.length - 1)][0];
  if (scheduled) scheduled.fn();
  assert.ok(drawn.length >= 2);
  nowMs = OPENING_DURATION + 100;
  if (scheduled) scheduled.fn();
  assert.equal(finished, true);
  clock.stop();
});
