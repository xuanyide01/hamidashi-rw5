const test = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const { pathToFileURL } = require('node:url');

function loadModule(rel) {
  return import(pathToFileURL(path.resolve(__dirname, '..', rel)).href);
}

test('sprite state machine is slot-keyed, idempotent, and supports 2-layer body+face', async () => {
  const { createSpriteMachine } = await loadModule('src/common/sprite-machine.js');
  const sm = createSpriteMachine();

  sm.apply({
    op: 'SHOW',
    slot: '妃爱',
    src: '/common/images/sp/b/hiy/hiy_noa0200.png',
    width: 143,
    height: 222,
    left: 149,
    top: 21,
    faceSrc: '/common/images/sp/f/hiy/a0001.png',
    faceWidth: 40,
    faceHeight: 31,
    faceLeft: 195,
    faceTop: 58,
  });
  assert.equal(sm.list().length, 1);

  // Repeated SHOW on same slot updates face in-place without adding a second entry
  sm.apply({
    op: 'SHOW',
    slot: '妃爱',
    src: '/common/images/sp/b/hiy/hiy_noa0200.png',
    width: 143,
    height: 222,
    left: 149,
    top: 21,
    faceSrc: '/common/images/sp/f/hiy/a0053.png',
    faceWidth: 40,
    faceHeight: 31,
    faceLeft: 195,
    faceTop: 58,
  });
  assert.equal(sm.list().length, 1);
  assert.equal(sm.list()[0].faceSrc, '/common/images/sp/f/hiy/a0053.png');

  // Second character on distinct slot
  sm.apply({
    op: 'SHOW',
    slot: '华乃',
    src: '/common/images/sp/b/kan/kan_noa0200.png',
    width: 140,
    height: 220,
    left: 40,
    top: 23,
  });
  assert.equal(sm.list().length, 2);

  sm.apply({ op: 'HIDE', slot: '妃爱' });
  assert.equal(sm.list().length, 1);
  assert.equal(sm.list()[0].slot, '华乃');

  // CG_LOAD and CHAPTER_JUMP clear all slots
  sm.apply({ op: 'CG_LOAD' });
  assert.equal(sm.list().length, 0);

  sm.setFrameSprites([
    ['/common/images/sp/b/asu/asu_noa0200.png', 130, 210, 150, 33, '亚澄', 1, '/common/images/sp/f/asu/a0001.png', 36, 30, 190, 62],
    ['/common/images/sp/b/asu/asu_noa0200.png', 130, 210, 150, 33, '亚澄', 1, '/common/images/sp/f/asu/a0002.png', 36, 30, 190, 62],
  ]);
  assert.equal(sm.list().length, 1);
  assert.equal(sm.list()[0].faceSrc, '/common/images/sp/f/asu/a0002.png');

  sm.apply({ op: 'CHAPTER_JUMP' });
  assert.equal(sm.list().length, 0);
});
