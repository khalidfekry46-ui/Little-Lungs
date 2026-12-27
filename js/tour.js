/* Walkthrough: the whole test told in 12 steps, for explaining the station to visitors.
   One set of objects (tablet, board, five organ pieces) stays on the stage and moves from step to step.
   It uses drawings and example answers only: no camera, nothing saved, no Management pages.
   Move with Next / Back, a swipe, the arrow keys or a presentation remote. */
window.S = window.S || {};

S.tour = (() => {
  const { h, s, realSleep } = S.util;
  const calm = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let box = null, at = 0, token = 0, el = {}, lastTone = null, onKey = null, onSize = null;

  /* ---------- Objects ---------- */
  /* Board drawn from the team's photo of the real board, in the photo's own pixels */
  function boardArt() {
    const P = 'M233 545 C235 540 240 541 250 540 C330 536 420 530 490 512 C512 505 517 480 514 468 L482 470 C462 452 460 435 452 415 C444 405 443 395 444 385 L432 370 C436 350 446 335 444 318 C440 290 446 262 452 244 C470 205 520 188 575 190 C640 191 690 203 706 222 C722 245 718 300 712 330 C700 370 682 400 680 430 C678 470 676 500 690 520 C730 538 800 548 860 556 C885 562 895 575 900 610 C910 800 914 1100 914 1290 L910 1455 C700 1468 400 1468 162 1450 C170 1200 185 900 210 690 C220 620 226 575 233 545 Z';
    const code = (id, x, y) => {
      const bits = [0, 1, 2, 3, 4].map(i => S.aruco.CODES[id].slice(i * 5, i * 5 + 5)), k = 104 / 7;
      const on = []; bits.forEach((r, i) => Array.from(r).forEach((b, j) => { if (Number(b)) on.push(s('rect', { x: x - 52 + (j + 1) * k, y: y - 52 + (i + 1) * k, width: k + 0.5, height: k + 0.5, fill: '#fff' })); }));
      return s('g', null, s('rect', { x: x - 68, y: y - 68, width: 136, height: 136, fill: '#fff' }), s('rect', { x: x - 52, y: y - 52, width: 104, height: 104, fill: '#16181d' }), on);
    };
    const mags = [[603, 556], [573, 690], [564, 860], [372, 876], [702, 890], [301, 986], [717, 988], [545, 1052], [743, 1160], [540, 1220]];
    return s('svg', { viewBox: '150 180 780 1290', width: 780, height: 1290 },
      s('path', { d: P, fill: '#C9A878', transform: 'translate(10 12)' }), s('path', { d: P, fill: '#EBD6B4' }),
      ['M330 700 C350 900 320 1200 340 1440', 'M640 560 C660 800 640 1100 660 1440', 'M790 760 C800 950 790 1200 800 1280', 'M480 760 C470 960 490 1200 480 1440'].map(d => s('path', { d, fill: 'none', stroke: '#DDC39A', 'stroke-width': 5 })),
      mags.map(([x, y]) => s('g', null, s('circle', { cx: x + 3, cy: y + 5, r: 18, fill: '#A88C63' }), s('circle', { cx: x, cy: y, r: 18, fill: '#8C929C' }), s('circle', { cx: x - 3, cy: y - 4, r: 11, fill: '#B9BFC8' }))),
      code(31, 318, 624), code(115, 813, 628), code(161, 833, 1366), code(261, 256, 1366));
  }
  const ART = {
    rlung: { w: 219, vb: '0 0 32 73', art: () => S.art.piece.lung(0, 0, 1) },
    llung: { w: 205, vb: '0 0 32 73', art: () => S.art.piece.lung(32, 0, 1, true) },
    heart: { w: 180, vb: '-1 -1 50 46', art: () => S.art.piece.heart(0, 0, 1) },
    windpipe: { w: 190, vb: '1 0 46 67', art: () => S.art.piece.windpipe(0, 0, 1) },
    diaphragm: { w: 520, vb: '0 5 100 36', art: () => S.art.piece.diaphragm(0, 0, 1) }
  };
  /* Middle of each piece on the board, in photo pixels */
  const HOME = { rlung: [375, 960], llung: [728, 965], heart: [578, 1085], windpipe: [567, 700], diaphragm: [535, 1262] };
  const B = { x: 640, y: 95, k: 0.52 };                       /* the board on the 1000 x 860 stage */
  const onBoard = (o, b = B) => { const [x, y] = HOME[o]; return { x: b.x + (x - 540) * b.k, y: b.y + (y - 180) * b.k, k: b.k }; };
  const allOn = b => Object.fromEntries(S.ORGANS.map(o => [o, onBoard(o, b)]));
  const TRAY = { rlung: [80, 660], heart: [175, 640], windpipe: [255, 655], llung: [335, 660], diaphragm: [205, 790] };
  const tray = (k = 0.36) => Object.fromEntries(S.ORGANS.map(o => [o, { x: TRAY[o][0], y: TRAY[o][1], k }]));
  const hide = (x, y) => ({ x, y, k: 0.1, o: 0 });
  const away = Object.fromEntries(S.ORGANS.map((o, i) => [o, { x: [-140, 1140, 1140, -140, 500][i], y: [200, 180, 700, 720, 1050][i], k: 0.5, r: [-30, 25, 40, -20, 10][i], o: 0 }]));

  function put(node, p, delay = 0) {
    node.style.transitionDelay = delay + 'ms';
    node.style.transform = `translate(${p.x}px, ${p.y}px) scale(${p.k == null ? 1 : p.k}) rotate(${p.r || 0}deg)`;
    node.style.opacity = p.o == null ? 1 : p.o;
  }
  const organs = (map, step = 60) => S.ORGANS.forEach((o, i) => put(el[o], map[o], i * step));

  /* ---------- Tablet screens (example content) ---------- */
  const sbar = (left, right) => h('div', { class: 't-bar' }, h('b', null, 'Little Lungs'), h('span', null, left || ''), right ? h('em', null, right) : null);
  const btn = t => h('span', { class: 't-btn' }, t);
  const line = (cls, t) => h('p', { class: cls }, t);

  const SCENES = [
    { tone: 'blue', title: 'Little Lungs', text: 'A test of the chest and how it breathes. The student works alone at the station: a tablet gives the instructions, a camera checks the organ pieces and sensors follow the breathing.',
      tablet: { x: 500, y: 430, k: 0.98 },
      organs: { heart: { x: 905, y: 130, k: 0.75, r: 12 }, rlung: { x: 85, y: 190, k: 0.5, r: -16 }, llung: { x: 940, y: 620, k: 0.5, r: 18 }, windpipe: { x: 110, y: 690, k: 0.6, r: -14 }, diaphragm: { x: 560, y: 800, k: 0.46, r: 3 } },
      screen: () => h('div', { class: 't-home' }, h('div', null, line('t-h1', 'Little Lungs'), line('t-sub', 'Smart Anatomy Test'), btn('Start the test')), S.art.verity('xl')) },

    { tone: 'light', title: 'Prep comes first', text: 'Students can practise before the test. There are six passages at three levels, with five questions and five minutes each. Afterwards they see which answers were wrong and can look at the passage again.',
      tablet: { x: 500, y: 430, k: 1.06 },
      screen: () => { const p = S.reading.pool('prep', S.reading.LEVELS[0])[0], q = p.questions[0]; return h('div', { class: 't-prep' }, sbar('Prep', '5:00'),
        h('div', { class: 't-two' }, h('div', { class: 't-pass' }, h('h3', null, p.title), Array.from({ length: 9 }, (_, i) => h('i', { style: { width: [96, 100, 92, 98, 64, 100, 95, 99, 48][i] + '%' } }))),
          h('div', null, line('t-q', q.q), h('div', { class: 't-opts' }, q.o.map((o, i) => h('span', { 'data-ok': i === q.a ? '1' : null }, h('b', null, S.reading.LETTERS[i]), o)))))); },
      async play(ok, scr) { await ok(1300); const a = scr.querySelector('[data-ok]'); a.classList.add('on'); await ok(900); a.classList.add('right'); a.append(h('em', null, 'Correct')); } },

    { tone: 'light', title: 'The student fills in a form', text: 'Name, student ID, grade, class and age, and whether they have studied the respiratory system before. The same ID and password open their results later.',
      tablet: { x: 500, y: 430, k: 1.06 },
      screen: () => h('div', { class: 't-form' }, sbar(''), line('t-lead', 'Please fill in your details on the screen, then tap Next.'),
        [['Full name', ''], ['Student ID', '']].map(([l]) => h('label', null, h('span', null, l), h('u'))),
        h('div', { class: 't-3' }, ['Grade', 'Class', 'Age'].map(l => h('label', null, h('span', null, l), h('u')))), h('div', { class: 't-yes' }, h('span', null, 'Studied the respiratory system before?'), h('b', null, 'Yes'), h('b', null, 'No')), btn('Next')),
      async play(ok, scr) { const u = scr.querySelectorAll('u'); await ok(900); for (const [i, t] of ['Example Student', '1234', 'G10', 'B', '16'].entries()) { u[i].classList.add('on'); for (const c of t) { u[i].textContent += c; await ok(38); } u[i].classList.remove('on'); await ok(120); } scr.querySelector('.t-yes b').classList.add('on'); } },

    { tone: 'light', title: 'A short pledge', text: 'The student agrees to work alone and to photos of the board and hands being saved to improve the camera AI.',
      tablet: { x: 500, y: 430, k: 1.06 },
      screen: () => h('div', { class: 't-form' }, sbar(''), line('t-lead', 'Please read the two statements on the screen.'),
        ["I'll solve this by myself, without help from any external source.", 'I understand that photos of the board and my hands may be saved to improve the system.'].map(t => h('p', { class: 't-tick' }, h('i'), t)), btn('I agree')),
      async play(ok, scr) { await ok(1100); for (const t of scr.querySelectorAll('.t-tick')) { t.classList.add('on'); await ok(650); } scr.querySelector('.t-btn').classList.add('press'); } },

    { tone: 'navy', title: 'Task 1: anatomy assembly', text: 'Verity reads one instruction at a time. The student takes the right piece from the tray and has thirty seconds to place it on the board.',
      tablet: { x: 205, y: 270, k: 0.46 }, board: B, tray: true, organs: tray(),
      screen: () => h('div', { class: 't-form big' }, sbar('Piece 1 of 5', '0:30'), line('t-lead', S.PROMPTS.heart[2])) },

    { tone: 'navy', title: 'The camera checks the piece', text: 'When the hand has left, the AI on the tablet compares the spot with 10 categories: the five organs, empty, flipped, upside down, partly placed and hand. An empty spot is never recorded before the time runs out.',
      tablet: { x: 205, y: 270, k: 0.46 }, board: B, tray: true, organs: tray(),
      screen: () => h('div', { class: 't-form big' }, sbar('Piece 1 of 5', '0:21'), h('div', { class: 't-bars' }, ['Empty', 'Heart', 'Right lung', 'Partly placed', 'Hand'].map((c, i) => h('div', null, h('span', null, c), h('i', null, h('b', { style: { transform: `scaleX(${i ? 0.01 : 0.98})` } })))))),
      async play(ok, scr) {
        const b = scr.querySelectorAll('.t-bars b');
        await ok(900); put(el.heart, { ...onBoard('heart'), r: 0 });
        b[0].style.transform = 'scaleX(.05)'; b[4].style.transform = 'scaleX(.9)';
        await ok(1100); el.scan.classList.add('go'); b[4].style.transform = 'scaleX(.01)'; b[0].style.transform = 'scaleX(.01)'; b[1].style.transform = 'scaleX(.97)'; b[1].classList.add('ok');
        await ok(900); el.badge.textContent = 'Answer recorded'; el.badge.classList.add('on');
      } },

    { tone: 'navy', title: 'One hint, then harder', text: 'A wrong piece gets one hint and twenty more seconds, for half the points. Right answers make the next instruction harder, over three levels.',
      tablet: { x: 205, y: 270, k: 0.46 }, board: B, tray: true, organs: { ...tray(), heart: { ...tray().heart } },
      screen: () => h('div', { class: 't-form big' }, sbar('Piece 2 of 5', '0:18'), line('t-lead', S.PROMPTS.rlung[1])),
      async play(ok, scr) {
        const l = scr.querySelector('.t-lead');
        await ok(900); put(el.rlung, onBoard('llung'));
        await ok(1500); l.classList.add('swap'); await ok(220); l.textContent = "Hint: left and right mean the body's own sides."; l.classList.remove('swap');
        await ok(1700); put(el.rlung, onBoard('rlung')); await ok(1100); el.badge.textContent = 'Correct after the hint'; el.badge.classList.add('on');
      } },

    { tone: 'navy', title: 'The full build', text: 'Students who get at least four pieces right first time build the complete chest in ninety seconds, for extra points.',
      tablet: { x: 205, y: 270, k: 0.46 }, board: B, tray: true, organs: tray(),
      screen: () => h('div', { class: 't-form big' }, sbar('Full build', '1:30'), line('t-lead', 'Build the complete chest model.'), btn('Done')),
      async play(ok, scr) { await ok(700); for (const o of ['diaphragm', 'rlung', 'llung', 'windpipe', 'heart']) { put(el[o], onBoard(o)); await ok(420); } await ok(500); el.scan.classList.add('go'); await ok(900); scr.querySelector('.t-btn').classList.add('press'); el.badge.textContent = '5 of 5'; el.badge.classList.add('on'); } },

    { tone: 'teal', title: 'Task 2: breathing', text: 'A belt follows how the body moves and a finger sensor reads the heart rate. The student is asked for diaphragmatic or thoracic breathing: in for four seconds, out for four seconds, four times.',
      tablet: { x: 245, y: 300, k: 0.52 }, organs: allOn({ x: 720, y: -20, k: 0.58 }), breathe: true,
      screen: () => h('div', { class: 't-form big' }, sbar('Task 2 of 2'), line('t-lead', 'Breathe using diaphragmatic breathing.'), h('div', { class: 't-pace' }, h('strong', null, 'In'), h('span', null, '1'))),
      async play(ok, scr) { const w = scr.querySelector('.t-pace strong'), n = scr.querySelector('.t-pace span'); for (let i = 0; ; i++) { el.world.classList.toggle('inhale', i % 2 === 0); w.textContent = i % 2 ? 'Out' : 'In'; for (let k = 1; k <= 4; k++) { n.textContent = k; await ok(1000); } } } },

    { tone: 'teal', title: 'Reading the graph', text: 'Three questions about a graph of breathing and heart rate: when the heart rate rose, how it compared with rest, and which breathing changed it more.',
      tablet: { x: 500, y: 430, k: 1.06 },
      screen: () => { const W = 800, pts = (f) => Array.from({ length: 161 }, (_, i) => `${i * 5},${f(i / 160).toFixed(1)}`).join(' ');
        return h('div', { class: 't-form' }, sbar('Task 2 of 2'), s('svg', { viewBox: `0 0 ${W} 230`, class: 't-graph' }, [0, 1, 2, 3].map(i => s('rect', { x: i * 200, y: 0, width: 100, height: 230, class: 'bnd' })), s('polyline', { class: 'hrl', pathLength: 1, points: pts(t => 70 - 38 * Math.sin(t * 8 * Math.PI - 0.6)) }), s('polyline', { class: 'brl', pathLength: 1, points: pts(t => 185 - 30 * Math.sin(t * 8 * Math.PI)) })),
          h('div', { class: 't-key' }, h('span', { class: 'a' }, 'Heart rate'), h('span', { class: 'b' }, 'Breathing'), h('span', { class: 'c' }, 'Breathing in')), line('t-q', 'When did the heart rate go up?'), h('div', { class: 't-row' }, ['While breathing in', 'While breathing out', 'It did not change'].map(t => h('span', null, t)))); },
      async play(ok, scr) { scr.querySelector('.t-graph').classList.add('go'); await ok(3200); scr.querySelector('.t-row span').classList.add('on'); } },

    { tone: 'teal', title: 'Two short passages', text: 'Two passages about breathing and the heart, five questions and five minutes each. When the first goes well, the second is harder.',
      tablet: { x: 500, y: 430, k: 1.06 },
      screen: () => h('div', { class: 't-books' }, [['Passage 1', 0], ['Passage 2', 1]].map(([t]) => h('div', { class: 't-book' }, h('h3', null, t), Array.from({ length: 7 }, (_, i) => h('i', { style: { width: [100, 94, 98, 70, 100, 91, 55][i] + '%' } })), h('div', { class: 't-dots' }, [1, 2, 3, 4, 5].map(n => h('b', null, n)))))),
      async play(ok, scr) { await ok(900); for (const b of scr.querySelectorAll('.t-dots b')) { b.classList.add('on'); await ok(170); } } },

    { tone: 'blue', title: 'One score out of 10', text: 'Each task counts for five points. The result is saved on the tablet and sent to Google Sheets.', end: true,
      tablet: { x: 500, y: 430, k: 1 },
      organs: { heart: { x: 70, y: 150, k: 0.7, r: -12 }, rlung: { x: 930, y: 170, k: 0.5, r: 16 }, llung: { x: 70, y: 640, k: 0.5, r: -18 }, windpipe: { x: 930, y: 660, k: 0.6, r: 12 }, diaphragm: { x: 500, y: 800, k: 0.5, r: -3 } },
      screen: () => h('div', { class: 't-score' }, line('t-sub', 'Example result'), h('p', { class: 't-big' }, h('strong', null, '0'), h('span', null, 'out of 10')), h('div', { class: 't-split' }, [['Anatomy', 4.5], ['Breathing', 4]].map(([l, v]) => h('div', null, h('span', null, l), h('i', null, h('b', { 'data-v': v / 5 })), h('em', null, `${v} of 5`))))),
      async play(ok, scr) { const n = scr.querySelector('strong'); await ok(800); scr.querySelectorAll('[data-v]').forEach(b => { b.style.transform = `scaleX(${b.dataset.v})`; }); for (let v = 0; v <= 8.5; v += 0.5) { n.textContent = String(v); await ok(65); } } }
  ];

  /* ---------- Moving between steps ---------- */
  async function go(i, from) {
    if (!box || i < 0 || i >= SCENES.length) return;
    const fwd = i >= at, my = ++token, sc = SCENES[i];
    at = i;
    const ok = async ms => { await realSleep(calm() ? 0 : ms); if (my !== token || !box) throw new Error('moved on'); };

    /* A new part of the test washes in from the button that was tapped */
    if (sc.tone !== lastTone) {
      const r = (from || el.next).getBoundingClientRect();
      const wash = h('div', { class: `tour-bg ${sc.tone}`, style: { '--x': '' } });
      wash.style.setProperty('--x', `${r.left + r.width / 2}px`); wash.style.setProperty('--y', `${r.top + r.height / 2}px`);
      if (!lastTone || calm()) wash.classList.add('still');
      el.bgs.append(wash);
      setTimeout(() => { while (el.bgs.children.length > 1 && el.bgs.lastChild !== el.bgs.firstChild && el.bgs.children[1] && wash.isConnected && el.bgs.firstChild !== wash) el.bgs.firstChild.remove(); }, 1000);
      lastTone = sc.tone;
      box.dataset.tone = sc.tone;
    }
    /* Words */
    const words = h('div', { class: `tour-words ${fwd ? 'from-r' : 'from-l'}` }, h('h1', null, sc.title), h('p', null, sc.text),
      sc.end ? h('div', { class: 'row wrap' }, h('button', { class: 'btn', type: 'button', onclick: () => { close(); S.test.start(null, { quick: true }); } }, 'Start the evaluator test'), h('button', { class: 'btn ghost', type: 'button', onclick: e => go(0, e.currentTarget) }, 'Watch again')) : null);
    el.words.querySelectorAll('.tour-words').forEach(w => { w.classList.add(fwd ? 'to-l' : 'to-r'); setTimeout(() => w.remove(), 420); });
    el.words.append(words);
    /* Screen on the tablet */
    const scr = h('div', { class: `t-screen ${fwd ? 'from-r' : 'from-l'}` }, sc.screen());
    el.screen.querySelectorAll('.t-screen').forEach(x => { x.classList.add(fwd ? 'to-l' : 'to-r'); setTimeout(() => x.remove(), 620); });
    el.screen.append(scr);
    /* Objects */
    put(el.tablet, sc.tablet);
    put(el.board, sc.board ? { x: sc.board.x, y: sc.board.y, k: sc.board.k } : { x: 1500, y: 140, k: 0.52, r: 8, o: 0 });
    put(el.tray, sc.tray ? { x: 205, y: 725 } : { x: 215, y: 1200, o: 0 });
    organs(sc.organs || away);
    el.world.classList.toggle('breathe', !!sc.breathe);
    el.world.classList.remove('inhale');
    el.scan.classList.remove('go');
    el.badge.classList.remove('on');
    el.dots.forEach((d, k) => { d.classList.toggle('on', k === i); d.setAttribute('aria-current', k === i ? 'step' : 'false'); });
    el.back.disabled = i === 0;
    el.next.textContent = i === SCENES.length - 1 ? 'Finish' : 'Next';
    if (sc.play) { try { await sc.play(ok, scr); } catch (e) { if (e.message !== 'moved on') console.error(e); } }
  }
  const next = e => (at === SCENES.length - 1 ? close() : go(at + 1, e && e.currentTarget && e.currentTarget.getBoundingClientRect ? e.currentTarget : null));
  const back = e => go(at - 1, e && e.currentTarget && e.currentTarget.getBoundingClientRect ? e.currentTarget : null);

  function open() {
    if (box) return;
    S.art.ensureDefs();
    at = 0; lastTone = null;
    const obj = (cls, ...c) => h('div', { class: `tw ${cls}` }, ...c);
    el = { bgs: h('div', { class: 'tour-bgs' }), words: h('div', { class: 'tour-text' }), screen: h('div', { class: 't-view' }), scan: h('i', { class: 'tw-scan' }), badge: h('div', { class: 'tw-badge' }) };
    el.tablet = obj('tw-tablet', h('i', { class: 't-cam' }), el.screen);
    el.board = obj('tw-board', boardArt());
    el.tray = obj('tw-tray');
    S.ORGANS.forEach(o => { const a = ART[o], [, , w, hh] = a.vb.split(' ').map(Number), H = a.w * hh / w;
      el[o] = obj(`tw-organ ${o}`, h('div', { class: 'tw-in', style: { width: a.w + 'px', height: H + 'px', left: -a.w / 2 + 'px', top: -H / 2 + 'px' } }, s('svg', { viewBox: a.vb, width: a.w, height: H }, a.art()))); });
    el.world = h('div', { class: 'tour-world', 'aria-hidden': 'true' }, el.board, el.tray, el.tablet, S.ORGANS.slice().sort((a, b) => (a === 'heart') - (b === 'heart')).map(o => el[o]), el.scan, el.badge);
    el.stage = h('div', { class: 'tour-stage' }, el.world);
    el.dots = SCENES.map((sc, i) => h('button', { type: 'button', 'aria-label': `Step ${i + 1}: ${sc.title}`, onclick: e => go(i, e.currentTarget) }));
    el.back = h('button', { class: 'btn ghost', type: 'button', onclick: back }, 'Back');
    el.next = h('button', { class: 'btn', type: 'button', onclick: next }, 'Next');
    box = h('div', { class: 'tour', role: 'dialog', 'aria-modal': 'true', 'aria-label': 'Walkthrough of the test' }, el.bgs, el.words, el.stage,
      h('button', { class: 'btn ghost tour-close', type: 'button', onclick: close }, 'Close'),
      h('div', { class: 'tour-nav' }, el.back, h('div', { class: 'tour-dots' }, el.dots), el.next));
    S.ORGANS.forEach((o, i) => put(el[o], { ...away[o] }));
    put(el.tablet, { x: 500, y: 1300, k: 0.9 }); put(el.board, { x: 1500, y: 140, k: 0.52, o: 0 }); put(el.tray, { x: 215, y: 1200, o: 0 });
    document.body.append(box);
    document.body.classList.add('tour-open');
    onSize = () => { const r = el.stage.getBoundingClientRect(), k = Math.min(r.width / 1000, r.height / 860); el.world.style.transform = `translate(${(r.width - 1000 * k) / 2}px, ${(r.height - 860 * k) / 2}px) scale(${k})`; };
    onSize();
    window.addEventListener('resize', onSize);
    onKey = e => {
      if (['ArrowRight', 'ArrowDown', 'PageDown'].includes(e.key)) { e.preventDefault(); next(); }
      else if (['ArrowLeft', 'ArrowUp', 'PageUp'].includes(e.key)) { e.preventDefault(); back(); }
      else if (e.key === 'Escape') close();
    };
    window.addEventListener('keydown', onKey);
    /* Swipe, or roll a mouse wheel */
    let x0 = null, y0 = null, wheelAt = 0;
    box.addEventListener('pointerdown', e => { x0 = e.clientX; y0 = e.clientY; });
    box.addEventListener('pointerup', e => {
      if (x0 == null) return;
      const dx = e.clientX - x0, dy = e.clientY - y0; x0 = null;
      const d = Math.abs(dx) > Math.abs(dy) ? dx : dy;
      if (Math.abs(d) > 60) (d < 0 ? (at < SCENES.length - 1 && next()) : back());
    });
    box.addEventListener('wheel', e => { e.preventDefault(); const t = performance.now(); if (t - wheelAt < 900 || Math.abs(e.deltaY) < 12) return; wheelAt = t; e.deltaY > 0 ? (at < SCENES.length - 1 && next()) : back(); }, { passive: false });
    el.next.focus({ preventScroll: true });
    requestAnimationFrame(() => requestAnimationFrame(() => go(0)));
  }
  function close() {
    if (!box) return;
    token++;
    window.removeEventListener('keydown', onKey); window.removeEventListener('resize', onSize);
    const b = box; box = null;
    document.body.classList.remove('tour-open');
    b.classList.add('bye'); setTimeout(() => b.remove(), 300);
  }
  return { open, close, go, count: SCENES.length };
})();
