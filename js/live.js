/* Evaluator test: what the camera AI is doing, drawn while it works.
   Every number here is read from the running model (S.vision.detail) or the clock; nothing is animated for show.
   - the camera picture with the 5 spots the AI looks at, placed with the 4 corner squares
   - the exact picture of the target spot that is given to the AI, and its confidence for all 10 categories
   - how that confidence changed during the try
   - two clocks: response time, and the time until Google Sheets confirms the answer */
window.S = window.S || {};

S.live = (() => {
  const { h, s } = S.util;
  const NAME = { empty: 'Empty', right_lung: 'Right lung', left_lung: 'Left lung', heart: 'Heart', trachea: 'Windpipe', diaphragm: 'Diaphragm', flipped: 'Flipped over', upside_down: 'Upside down', partial: 'Partly placed', hand: 'Hand' };
  const SPAN = 20000; /* the line shows the last 20 seconds */

  function panel(target) {
    const own = S.OWN_CAT[target];
    const thr = S.settings.get().confThreshold;
    const sim = S.vision.kind === 'sim';
    let run = true, seq = -1, answered = false, hist = [];

    /* Camera picture */
    const cam = h('canvas', { class: 'lv-cam', 'aria-label': 'Live camera picture with the spots the AI looks at' });
    const crop = h('canvas', { class: 'lv-crop', width: 224, height: 224, 'aria-label': 'The picture given to the AI' });
    /* 10 categories */
    const bars = {};
    const list = h('div', { class: 'lv-bars', role: 'img', 'aria-label': 'AI confidence for the 10 categories' }, S.AI_CLASSES.map(c => {
      const fill = h('i'), val = h('b', null, '0%');
      const row = h('div', { class: `lv-row ${c === own ? 'own' : ''}` }, h('span', null, NAME[c]), h('div', { class: 'lv-track' }, fill), val);
      bars[c] = { row, fill, val };
      return row;
    }));
    /* Confidence over time */
    const line = s('polyline', { class: 'lv-line', points: '' });
    const Y = p => 92 - p * 84;
    const chart = s('svg', { viewBox: '0 0 600 100', class: 'lv-chart', preserveAspectRatio: 'none', role: 'img', 'aria-label': 'Confidence that the right piece is in place, last 20 seconds' },
      s('rect', { x: 0, y: Y(1), width: 600, height: Y(thr) - Y(1), class: 'lv-sure' }),
      s('line', { x1: 0, x2: 600, y1: Y(thr), y2: Y(thr), class: 'lv-thr' }), line);
    const info = h('p', { class: 'lv-info' }, '');

    /* Clocks */
    const clock = (label, note) => {
      const num = h('b', null, '0.0'), st = h('span', { class: 'lv-note' }, note);
      const el = h('div', { class: 'lv-clock' }, h('span', { class: 'lv-label' }, label), h('div', { class: 'lv-num' }, num, h('span', null, ' s')), st);
      return { el, num, st, set: (ms, cls, text) => { num.textContent = (ms / 1000).toFixed(1); el.className = 'lv-clock ' + (cls || ''); if (text) st.textContent = text; } };
    };
    const resp = clock('Response time', 'Starts when the hand leaves');
    const cloud = clock('Stored in Google Sheets', 'Starts with the verdict');
    const verdictEl = h('p', { class: 'lv-verdict', role: 'status' }, 'Waiting for a piece');
    let verdictAt = null, cloudDone = false;

    function drawCam() {
      const v = S.vision.video, M = S.vision.boardH;
      if (sim || !v || !v.videoWidth) {
        cam.width = 480; cam.height = 600;
        const c = cam.getContext('2d');
        c.fillStyle = '#16213A'; c.fillRect(0, 0, 480, 600);
        const Z = S.BOARD.view, k = 600 / (Z.y1 - Z.y0), ox = (480 - (Z.x1 - Z.x0) * k) / 2;
        zones(c, (x, y) => [ox + (x - Z.x0) * k, (y - Z.y0) * k], 1);
        return;
      }
      /* Zoom to the board: everything between the corner squares, with a margin */
      const sx = v.videoWidth / (S.vision.workW || v.videoWidth);
      const at = M ? (x, y) => S.aruco.apply(M, x, y).map(q => q * sx) : null;
      let R = [0, 0, v.videoWidth, v.videoHeight];
      if (at) {
        const q = [[-5, -8], [33.5, -8], [33.5, 44], [-5, 44]].map(p => at(...p));
        const xs = q.map(p => p[0]), ys = q.map(p => p[1]);
        const x0 = Math.max(0, Math.min(...xs)), y0 = Math.max(0, Math.min(...ys)), x1 = Math.min(v.videoWidth, Math.max(...xs)), y1 = Math.min(v.videoHeight, Math.max(...ys));
        if (x1 - x0 > 50 && y1 - y0 > 50) R = [x0, y0, x1 - x0, y1 - y0];
      }
      const k = 600 / R[3];
      cam.width = Math.round(R[2] * k); cam.height = 600;
      const c = cam.getContext('2d');
      c.drawImage(v, R[0], R[1], R[2], R[3], 0, 0, cam.width, 600);
      if (!at) return;
      const seen = new Set((S.vision.foundList || []).map(f => f.id));
      Object.entries(S.vision.lastPos).forEach(([id, q]) => {
        c.strokeStyle = seen.has(Number(id)) ? '#2FD07A' : '#FF5A4D'; c.lineWidth = 3;
        c.beginPath(); q.forEach(([x, y], i) => { const X = (x * sx - R[0]) * k, Yy = (y * sx - R[1]) * k; i ? c.lineTo(X, Yy) : c.moveTo(X, Yy); }); c.closePath(); c.stroke();
      });
      zones(c, (x, y) => { const p = at(x, y); return [(p[0] - R[0]) * k, (p[1] - R[1]) * k]; });
    }
    /* The spot being asked for is drawn in full; the others only as thin outlines, with what the AI sees there */
    function zones(c, P) {
      const d = S.vision.detail;
      const order = S.ORGANS.filter(o => o !== target).concat(target);
      order.forEach(o => {
        const z = S.BOARD.zones[o], r = d && d.zones[o], main = o === target;
        const q = [[z.x, z.y], [z.x + z.w, z.y], [z.x + z.w, z.y + z.h], [z.x, z.y + z.h]].map(p => P(...p));
        const busy = r && r.name !== 'empty';
        c.lineWidth = main ? 4 : 1.5;
        c.strokeStyle = main ? '#3B8CFF' : 'rgba(255,255,255,0.75)';
        c.beginPath(); q.forEach((p, i) => (i ? c.lineTo(...p) : c.moveTo(...p))); c.closePath(); c.stroke();
        if (r && (main || busy)) {
          const t = `${NAME[r.name]} ${Math.round(r.conf * 100)}%`;
          c.font = '700 19px "Atkinson Hyperlegible Next", system-ui, sans-serif';
          const w = c.measureText(t).width + 14;
          const x = Math.max(0, Math.min(cam.width - w, q[0][0])), y = Math.max(26, q[0][1]);
          c.fillStyle = main ? '#2B48B0' : 'rgba(16,24,44,0.8)'; c.fillRect(x, y - 26, w, 26);
          c.fillStyle = '#fff'; c.fillText(t, x + 7, y - 7);
        }
      });
    }
    function readings() {
      const d = S.vision.detail;
      if (!sim && S.zoneAI.healing) { info.textContent = 'The camera AI is restarting. The clock waits.'; return; }
      if (!sim && S.vision.aiError) { info.textContent = S.vision.aiError; return; }
      if (!d) { info.textContent = 'The AI is getting ready.'; return; }
      const r = d.zones[target];
      if (d.seq !== seq) {
        seq = d.seq;
        S.AI_CLASSES.forEach(c => {
          const p = r.probs[c] || 0, b = bars[c];
          b.fill.style.transform = `scaleX(${p})`;
          b.val.textContent = `${(p * 100).toFixed(p >= 0.0995 ? 0 : 1)}%`;
          b.row.classList.toggle('top', c === r.name);
        });
        const x = d.crops[target], c = crop.getContext('2d');
        if (x) c.drawImage(x, 0, 0); else { c.fillStyle = '#16213A'; c.fillRect(0, 0, 224, 224); }
        hist.push({ t: d.at, p: r.probs[own] || 0 });
        info.textContent = sim ? 'Simulator: these are not real camera readings.'
          : `Reading ${d.seq}. ${Math.round(d.ms)} ms for all 5 spots. Movement ${(S.vision.movedPct || 0).toFixed(1)}% of the board.`;
      }
      const t = performance.now();
      hist = hist.filter(q => t - q.t < SPAN + 2000);
      line.setAttribute('points', hist.map((q, i) => { const x = (600 - (t - q.t) / SPAN * 600).toFixed(1); return `${i ? `${x},${Y(hist[i - 1].p).toFixed(1)} ` : ''}${x},${Y(q.p).toFixed(1)}`; }).join(' ') + (hist.length ? ` 600,${Y(hist[hist.length - 1].p).toFixed(1)}` : ''));
    }
    async function loop() {
      while (run) {
        try {
          drawCam(); readings();
          if (verdictAt != null && !cloudDone) cloud.set(performance.now() - verdictAt, 'on');
        } catch (e) { console.warn('[live]', e); }
        await S.util.realSleep(80);
      }
    }
    setTimeout(loop, 0);

    return {
      timers: h('div', { class: 'lv-side' }, verdictEl, h('div', { class: 'lv-clocks' }, resp.el, cloud.el)),
      el: h('div', { class: 'lv' },
        cam,
        h('div', { class: 'lv-ai' },
          h('div', { class: 'lv-head' }, crop, h('div', null, h('h2', null, `What the AI sees where the ${S.ORGAN_NAME[target].toLowerCase()} goes`), h('p', { class: 'muted' }, 'Its confidence for each of the 10 categories.'))),
          list,
          h('div', { class: 'lv-time' }, h('p', null, `${S.ORGAN_NAME[target]} confidence, last 20 seconds. Accepted above ${Math.round(thr * 100)}%.`), chart),
          info)),
      /* Called while waiting for the answer: the response clock runs only when a piece is down and the hand is gone */
      watch(o) {
        if (answered) return;
        const any = S.ORGANS.some(z => o.zones[z] && o.zones[z].cls !== 'empty');
        if (o.hand) { verdictEl.textContent = 'Hand on the board'; resp.set(0, '', 'Starts when the hand leaves'); return; }
        if (!any) { verdictEl.textContent = 'Waiting for a piece'; resp.set(0, '', 'Starts when the hand leaves'); return; }
        verdictEl.textContent = 'Checking';
        resp.set(Math.max(0, S.run.now() - Math.max(o.handClearAt || 0, o.lastMove || 0)), 'on', 'Checking');
      },
      verdict(res, ms) {
        answered = true;
        verdictAt = performance.now();
        const ok = res.verdict === 'correct';
        verdictEl.className = 'lv-verdict ' + (ok ? 'ok' : 'no');
        const why = { orientation: 'Wrong way round', left_right_swap: 'Left and right lungs are swapped', wrong_zone: 'Right piece, wrong place', wrong_piece: 'Wrong piece', position: 'Only partly in place' };
        verdictEl.textContent = res.timeout ? (!sim && res.diag && (res.diag.ai_error || !res.diag.ai_looks) ? 'The camera AI could not look' : 'No answer in time') : ok ? 'Correct' : res.verdict === 'cant_verify' ? 'The AI is not sure' : why[res.error] || 'Wrong';
        if (res.timeout) resp.set(0, '', 'No piece was recorded');
        else if (ms <= S.TARGETS.placementResponseMs) resp.set(ms, 'done', `Target: ${S.TARGETS.placementResponseMs / 1000} s or less`);
        else resp.set(ms, 'late', ok ? `Target: ${S.TARGETS.placementResponseMs / 1000} s or less` : 'Unclear pieces get extra time before they are recorded');
        cloud.set(0, 'on', 'Waiting for the reply');
      },
      cloud(r) {
        cloudDone = true;
        if (r.ok) cloud.set(r.ms, 'done', `Confirmed. Target: ${S.TARGETS.cloudDelayMs / 1000} s or less`);
        else { cloud.set(0, 'off', r.why); cloud.num.textContent = '\u2013'; }
      },
      stop() { run = false; }
    };
  }
  return { panel, NAME };
})();
