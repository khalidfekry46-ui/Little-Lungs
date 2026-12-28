/* Live dashboard: the breathing belt and the heart sensor, straight from the Pico W over Bluetooth.
   Only real readings are drawn. With no Pico connected the graphs stay empty (the simulator is never used here).
   Opened from Home. The Pico accepts one Bluetooth connection at a time, so the link is closed on leaving. */
window.S = window.S || {};

S.dash = (() => {
  const { h } = S.util;
  const BELT_MS = 30000, HR_MS = 60000, STALE_MS = 2500;

  function open() {
    if (document.querySelector('.dash')) return;
    let belts = [], hr = [], pico = null, run = true, busy = false, useChest = true, offs = [], lastRx = 0, view = null, lock = null;
    const clock = () => performance.now();

    const link = h('p', { class: 'ds-link', role: 'status' }, 'Not connected');
    const connectBtn = h('button', { class: 'btn primary', type: 'button', onclick: () => connect(true) }, 'Connect the Pico');
    const closeBtn = h('button', { class: 'btn', type: 'button', onclick: close }, 'Close');
    const beltNum = h('b', null, '\u2013'), beltNote = h('p', { class: 'ds-note' }, 'Slider position, in % of its travel');
    const hrNum = h('b', null, '\u2013'), hrNote = h('p', { class: 'ds-note' }, 'Put a finger on the sensor');
    const beltCv = h('canvas', { role: 'img', 'aria-label': 'Breathing belt, last 30 seconds' });
    const hrCv = h('canvas', { role: 'img', 'aria-label': 'Heart rate, last 60 seconds' });
    const el = h('div', { class: 'dash', role: 'dialog', 'aria-modal': 'true', 'aria-label': 'Live dashboard' },
      h('header', null, h('h1', null, 'Live dashboard'), link, h('div', { class: 'ds-btns' }, connectBtn, closeBtn)),
      h('section', { class: 'ds-belt' },
        h('div', { class: 'ds-side' }, h('h2', null, 'Breathing belt'), h('div', { class: 'ds-num' }, beltNum, h('span', null, '%')), beltNote),
        h('div', { class: 'ds-graph' }, beltCv)),
      h('section', { class: 'ds-hr' },
        h('div', { class: 'ds-side' }, h('h2', null, 'Heart rate'), h('div', { class: 'ds-num' }, hrNum, h('span', null, 'bpm')), hrNote),
        h('div', { class: 'ds-graph' }, hrCv)));
    document.body.append(el);
    const onKey = e => { if (e.key === 'Escape') close(); };
    document.addEventListener('keydown', onKey);
    if (navigator.wakeLock) navigator.wakeLock.request('screen').then(l => { if (run) lock = l; else l.release(); }).catch(() => {});

    async function connect(ask) {
      if (busy) return;
      if (!S.PicoBLE.available()) { link.textContent = 'This browser has no Bluetooth. Open the app in Chrome.'; link.className = 'ds-link bad'; return; }
      busy = true; connectBtn.disabled = true;
      try {
        if (ask || !S.PicoBLE.chosen()) { try { await S.PicoBLE.choose(); } catch (e) { if (!S.PicoBLE.chosen()) { link.textContent = 'No Pico was chosen'; link.className = 'ds-link bad'; return; } } }
        link.textContent = 'Connecting...'; link.className = 'ds-link';
        offs.forEach(f => f()); offs = [];
        S.settings.save({ picoMode: 'ble' }); /* the test uses the real Pico from now on, not the simulator */
        pico = S.makePico();
        offs.push(pico.on('belts', d => {
          lastRx = clock();
          if (d.abd > 0) useChest = false; /* one belt: use the input that is fitted */
          const v = useChest ? d.chest : d.abd;
          if (Number.isFinite(v)) belts.push({ t: lastRx, v: v / 10 });
        }));
        offs.push(pico.on('hr', d => { lastRx = clock(); hr.push({ t: lastRx, bpm: d.bpm, ok: d.good && d.bpm > 0 && pico.status().finger }); }));
        const ok = await pico.connect();
        if (!run) { pico.disconnect(); return; }
        if (!ok) { link.textContent = pico.error || 'Could not connect'; link.className = 'ds-link bad'; }
      } finally { busy = false; connectBtn.disabled = false; }
    }

    function graph(cv, pts, span, now, lo, hi, step, colour, unit) {
      const r = cv.getBoundingClientRect(), k = Math.min(2, window.devicePixelRatio || 1);
      if (r.width < 10) return;
      const W = Math.round(r.width * k), H = Math.round(r.height * k);
      if (cv.width !== W || cv.height !== H) { cv.width = W; cv.height = H; }
      const c = cv.getContext('2d'), css = getComputedStyle(el), L = 52 * k, B = 30 * k, T = 12 * k;
      const X = t => L + (W - L - 8 * k) * (1 - (now - t) / span), Y = v => T + (H - T - B) * (1 - (v - lo) / (hi - lo));
      c.clearRect(0, 0, W, H);
      c.font = `${14 * k}px ${css.fontFamily}`; c.fillStyle = css.getPropertyValue('--ink-2'); c.strokeStyle = css.getPropertyValue('--rule'); c.lineWidth = k;
      c.textAlign = 'right'; c.textBaseline = 'middle';
      for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-6; v += step) { c.beginPath(); c.moveTo(L, Y(v)); c.lineTo(W, Y(v)); c.stroke(); c.fillText((step < 1 ? v.toFixed(1) : String(Math.round(v))) + unit, L - 8 * k, Y(v)); }
      c.textBaseline = 'alphabetic';
      for (let s = 0; s <= span / 1000; s += span > 40000 ? 20 : 10) { c.textAlign = s ? 'center' : 'right'; c.fillText(s ? `${s} s ago` : 'now', Math.max(L + 26 * k, X(now - s * 1000)), H - 8 * k); }
      c.save(); c.beginPath(); c.rect(L, 0, W - L, H - B); c.clip();
      c.strokeStyle = css.getPropertyValue(colour); c.lineWidth = 3.5 * k; c.lineJoin = c.lineCap = 'round'; c.beginPath();
      let last = null;
      pts.forEach(p => { if (p.gap) { last = null; return; } if (last == null || p.t - last > 1500) c.moveTo(X(p.t), Y(p.v)); else c.lineTo(X(p.t), Y(p.v)); last = p.t; });
      c.stroke();
      if (last != null && now - last < STALE_MS) { const p = pts[pts.length - 1]; c.fillStyle = css.getPropertyValue(colour); c.beginPath(); c.arc(X(p.t), Y(p.v), 6 * k, 0, 7); c.fill(); }
      c.restore();
    }

    function frame() {
      if (!run) return;
      requestAnimationFrame(frame);
      const now = clock(), on = !!(pico && pico.connected), fresh = on && now - lastRx < STALE_MS;
      belts = belts.filter(p => now - p.t < BELT_MS + 1000); hr = hr.filter(p => now - p.t < HR_MS + 1000);
      if (!busy && pico) {
        if (fresh) { link.textContent = 'Connected to ' + (S.PicoBLE.deviceName() || 'the Pico'); link.className = 'ds-link ok'; }
        else if (on) { link.textContent = 'Connected, but no readings are arriving'; link.className = 'ds-link bad'; }
        else if (lastRx) { link.textContent = 'Connection lost. Trying again...'; link.className = 'ds-link bad'; }
      }
      connectBtn.textContent = on ? 'Choose another Pico' : 'Connect the Pico';
      /* Belt: zoom to the movement, but never closer than 2% of the slider (this belt moves only a little with each breath) */
      const b = belts[belts.length - 1];
      beltNum.textContent = fresh && b ? b.v.toFixed(1) : '\u2013';
      let lo = 0, hi = 100;
      if (belts.length > 5) {
        const v = belts.map(p => p.v), a = Math.min(...v), z = Math.max(...v), mid = (a + z) / 2, half = Math.max(1, (z - a) * 0.65);
        lo = Math.max(0, mid - half); hi = Math.min(100, mid + half);
      }
      view = view ? { lo: view.lo + (lo - view.lo) * 0.06, hi: view.hi + (hi - view.hi) * 0.06 } : { lo, hi };
      const w = view.hi - view.lo;
      graph(beltCv, belts, BELT_MS, now, view.lo, view.hi, w > 60 ? 20 : w > 25 ? 10 : w > 12 ? 5 : w > 5 ? 2 : w > 2.5 ? 1 : 0.5, '--breath', '%');
      /* Heart rate: shown only with a finger on the sensor and a steady signal */
      const st = pico ? pico.status() : {}, q = hr[hr.length - 1];
      hrNum.textContent = fresh && q && q.ok ? Math.round(q.bpm) : '\u2013';
      hrNote.textContent = !fresh ? 'Waiting for the Pico' : !st.hrSensor ? 'Heart sensor not found. Check its wires.' : !st.finger ? 'Put a finger on the sensor' : q && q.ok ? 'Good signal' : 'Finding the pulse. Keep the finger still.';
      beltNote.textContent = fresh && b && (b.v < 2 || b.v > 98) ? 'The slider is at its end. Adjust the belt.' : 'Slider position, in % of its travel';
      const good = hr.filter(p => p.ok).map(p => p.bpm);
      const l2 = Math.min(50, ...good.map(v => Math.floor(v / 10) * 10)), h2 = Math.max(110, ...good.map(v => Math.ceil(v / 10) * 10));
      graph(hrCv, hr.map(p => p.ok ? { t: p.t, v: p.bpm } : { gap: true }), HR_MS, now, l2, h2, 20, '--hr', '');
    }

    function close() {
      if (!run) return;
      run = false;
      offs.forEach(f => f());
      document.removeEventListener('keydown', onKey);
      if (lock) lock.release().catch(() => {});
      if (pico) { const p = pico; p.disconnect(); }
      el.remove();
    }
    requestAnimationFrame(frame);
    if (S.PicoBLE.chosen()) connect(false);
  }
  return { open };
})();
