// Idempotent slot-keyed 2-layer (body + face) sprite state machine for Hamidashi Creative.
export function createSpriteMachine() {
  const slots = {};
  const order = [];

  function clearAll() {
    for (const k of Object.keys(slots)) delete slots[k];
    order.length = 0;
  }

  function normalizeSlot(rawSlot) {
    return String(rawSlot == null || rawSlot === '' ? '0' : rawSlot);
  }

  function apply(cmd) {
    if (!cmd || !cmd.op) return list();
    const op = String(cmd.op).toUpperCase();
    if (op === 'CLEAR' || op === 'CHAPTER_JUMP' || op === 'CG_LOAD' || op === 'NTCLEAR') {
      clearAll();
      return list();
    }
    if (op === 'HIDE') {
      const slot = normalizeSlot(cmd.slot);
      delete slots[slot];
      const idx = order.indexOf(slot);
      if (idx >= 0) order.splice(idx, 1);
      return list();
    }
    if (op === 'SHOW' || op === 'FG') {
      const slot = normalizeSlot(cmd.slot);
      const src = cmd.src || '';
      if (!src) return list();
      if (!slots[slot]) order.push(slot);
      slots[slot] = {
        id: 'slot-' + slot + ':' + src + ':' + (cmd.faceSrc || '') + ':' + (cmd.left || 0) + ',' + (cmd.top || 0),
        slot,
        src,
        width: cmd.width || 0,
        height: cmd.height || 0,
        left: cmd.left || 0,
        top: cmd.top || 0,
        opacity: cmd.opacity == null ? 1 : cmd.opacity,
        faceSrc: cmd.faceSrc || '',
        faceWidth: cmd.faceWidth || 0,
        faceHeight: cmd.faceHeight || 0,
        faceLeft: cmd.faceLeft || 0,
        faceTop: cmd.faceTop || 0,
      };
      return list();
    }
    return list();
  }

  function setFrameSprites(arr) {
    clearAll();
    if (!arr || !arr.length) return [];
    for (let i = 0; i < arr.length; i++) {
      const s = arr[i];
      if (Array.isArray(s)) {
        const slot = normalizeSlot(s[5]);
        if (!slots[slot]) order.push(slot);
        slots[slot] = {
          id: 'slot-' + slot + ':' + s[0] + ':' + (s[7] || '') + ':' + s[3] + ',' + s[4],
          slot,
          src: s[0],
          width: s[1],
          height: s[2],
          left: s[3],
          top: s[4],
          opacity: s[6] == null ? 1 : s[6],
          faceSrc: s[7] || '',
          faceWidth: s[8] || 0,
          faceHeight: s[9] || 0,
          faceLeft: s[10] || 0,
          faceTop: s[11] || 0,
        };
      } else if (s && s.src) {
        const slot = normalizeSlot(s.slot);
        if (!slots[slot]) order.push(slot);
        slots[slot] = Object.assign({}, s, {
          id: s.id || 'slot-' + slot + ':' + s.src + ':' + (s.faceSrc || ''),
          slot,
        });
      }
    }
    return list();
  }

  function list() {
    return order.filter((k) => Boolean(slots[k])).map((k) => slots[k]);
  }

  function getSlots() {
    return Object.assign({}, slots);
  }

  return { apply, setFrameSprites, clear: clearAll, list, getSlots };
}
