/* The test itself: pages P01 to P22 in order, following the test protocol. */
window.S = window.S || {};

S.test = (() => {
  const { h, shuffle } = S.util;
  const T = S.TIMING;
  const P = S.PAGES;
  let session = null;
  let page = null;
  let abortReject = null;
  let abortPromise = null;
  let offs = [];
  let menuOpen = false;
  let breather = null;
  let quick = false;      /* evaluator test: 2 pieces, about 1 minute, no operator PIN */
  let meter = null;       /* the evaluator's live AI panel (js/live.js) */

  const now = () => S.run.now();
  let save = () => S.store.saveSession(session).catch(e => console.error('save failed', e));
  const log = (type, note) => session.operator.events.push({ t: new Date().toISOString(), type, note: note || '' });

  /* Any wait for a tap must also end if the operator ends the session */
  function guard(p) { return Promise.race([p, abortPromise]); }
  const playMain = clip => S.audio.play(clip, { main: true });

  /* A Next/Start button. With auto, a hidden 1-minute timer continues on its own. */
  function tapNext(label = 'Next', { auto = false } = {}) {
    if (quick) auto = false; /* the presenter decides when to go on */
    let clicked = false;
    const btn = S.ui.button(label, () => { clicked = true; });
    page.controls.appendChild(btn);
    const waits = [S.run.until(() => clicked, auto ? T.autoMs : null)];
    return guard(Promise.race(waits)).then(r => { btn.remove(); if (auto && r && !r.ok) log('auto_continue', label); });
  }

  /* Plays a clip; a small Next button lets a quick student move on without waiting for it to end */
  async function playSkippable(clip) {
    let skipped = false;
    const btn = h('button', { class: 'btn skip', type: 'button', onclick: () => { skipped = true; S.audio.stop(); } }, 'Next');
    page.controls.appendChild(btn);
    await guard(Promise.race([playMain(clip), S.run.until(() => skipped, null)]));
    btn.remove();
  }

  /* An operator step: one button, PIN required. Cancelling the PIN keeps the same single button. */
  async function operatorGate(label, title, ready) {
    let clicked = false;
    const btn = S.ui.button(label, () => { clicked = true; });
    page.controls.appendChild(btn);
    for (;;) {
      await guard(S.run.until(() => clicked, null));
      clicked = false;
      if (ready && !ready()) { S.ui.toast('Sensors are not all ready yet.'); continue; }
      btn.disabled = true;
      const ok = await guard(S.ui.askPin(title));
      btn.disabled = false;
      if (ok) { btn.remove(); return true; }
    }
  }

  function task2Visual(extra) {
    breather = S.art.breathing();
    return h('div', { class: 'stack' }, extra || null, breather);
  }

  /* ---------- Session start and end ---------- */
  /* Student's own phone (quiz/ page): questions only. No operator, no camera, no belts, no password,
     no score shown (classmates take it at the same time). */
  let phone = false;
  async function start(stationResult, opts = {}) {
    const st = S.settings.get();
    phone = !!opts.phone;
    quick = !!opts.quick;
    S.run.reset(phone || quick ? 1 : st.visionMode === 'sim' && st.picoMode === 'sim' ? Number(st.simSpeed) || 1 : 1); /* a live part always runs in real time */
    abortPromise = new Promise((_, rej) => { abortReject = rej; });
    abortPromise.catch(() => {});
    session = S.newSession({ quick });
    if (quick) {
      /* Saved and uploaded like any session, but never counted in the statistics */
      Object.assign(session.mode, { quick: true, breathing: false, task2: false });
      session.review.valid = false;
      session.review.exclude_reason = 'Evaluator test (short demonstration)';
      S.makeVision();
      S.vision.show = true;
      S.vision.start().catch(() => {});
      S.ui.exit = leaveQuick;
    }
    if (phone) Object.assign(session.mode, { anatomy: false, breathing: false, phone: true, vision: 'none', pico: 'none' });
    session.station = stationResult;
    if (stationResult && stationResult.practice) { session.review.valid = false; session.review.exclude_reason = 'Practice: started with failed station checks (' + stationResult.failed + ')'; }
    log('session_start');
    await save();
    if (!phone) S.sync.live.start(() => session);
    let status = 'completed', note = '';
    try {
      if (phone) {
        await pForm();
        await pConsent();
        await pPhoneOverview();
        await graphQuestions();
        await readingSection();
        await pUsability();
        await pPhoneDone();
        throw { name: 'PhoneDone' };
      }
      if (quick) {
        await pWelcome();
        await pForm();
        await pConsent();
        await pQuickReady();
        await quickPieces();
        await pQuickResults();
        throw { name: 'QuickDone' };
      }
      await pWelcome();
      await pForm();
      await pConsent();
      await pWaitOperator();
      const t2 = S.task2Ran(session);
      if (t2) await pOverview(); /* Task 1 only: its own directions page (P06) is the overview */
      await task1();
      if (t2) await task2();
      await pUsability();
      await pResults();
      const end = await pThanks();
      status = end.status;
      note = end.note;
    } catch (e) {
      if (e && (e.name === 'PhoneDone' || e.name === 'QuickDone')) { /* finished normally on a phone */ }
      else if (e && e.name === 'Abort') { status = 'aborted'; note = session._abortNote || 'Ended early by the operator'; }
      else { console.error(e); status = 'problem'; note = 'App error: ' + (e && e.message); }
    } finally {
      offs.forEach(f => f());
      offs = [];
      S.audio.stop();
      if (S.ui.liveStop) S.ui.liveStop();
      S.ui.exit = null;
      if (meter) { meter.stop(); meter = null; }
      if (quick && S.vision && S.vision.stop) S.vision.stop(); /* the camera light goes off with the test */
    }
    return finish(status, note);
  }

  async function finish(status, note) {
    session.ended_at = new Date().toISOString();
    session.duration_s = Math.round((new Date(session.ended_at) - new Date(session.started_at)) / 1000);
    session.scores = S.score(session);
    session.end = { status, note };
    delete session._abortNote;
    log('session_end', status);
    S.sync.live.stop();
    await save();
    const done = session;
    session = null;
    if (phone) return done; /* the phone page sends it and shows the result */
    S.sync.session(done).catch(() => {});
    if (quick) { quick = false; S.admin.home(); return; }
    S.admin.home(`Session ${done.student.code} saved (${status === 'completed' ? 'completed normally' : status === 'aborted' ? 'ended early' : 'had a problem'}).`);
  }

  /* Press-and-hold menu for the operator: pause, flag a problem, or end the session */
  async function operatorMenu() {
    if (!session || menuOpen || phone) return; /* no operator on a student's phone */
    menuOpen = true;
    const ok = await S.ui.askPin('Operator menu');
    if (!ok) { menuOpen = false; return; }
    S.run.pause();
    log('paused');
    const fast = S.run.speed > 1;
    if (!fast) new Audio('audio/any_paused.mp3').play().catch(() => {});
    const note = h('textarea', { rows: 3, placeholder: 'What happened? (saved with the session)' });
    const m = S.ui.modal(h('div', null,
      h('h2', null, 'Test paused'),
      h('p', { class: 'muted' }, 'The timer is stopped. The student sees the paused message.'),
      h('label', { class: 'field' }, h('span', null, 'Note'), note),
      h('div', { class: 'row wrap end' },
        h('button', { class: 'btn', type: 'button', onclick: () => { if (note.value.trim()) log('problem_flag', note.value.trim()); S.ui.toast('Problem flagged'); } }, 'Flag a problem'),
        h('button', { class: 'btn danger', type: 'button', onclick: async () => {
          if (!(await S.ui.confirmBox('End this session now?', 'The session is saved as ended early and can be excluded from statistics.', 'End session', 'Keep going'))) return;
          session._abortNote = note.value.trim() || 'Ended early by the operator';
          m.close(); menuOpen = false;
          S.run.resume();
          S.run.abort();
          abortReject(new S.Abort());
        } }, 'End session now'),
        h('button', { class: 'btn primary', type: 'button', onclick: async () => {
          if (note.value.trim()) log('note', note.value.trim());
          m.close(); menuOpen = false;
          if (!fast) await new Promise(r => { const a = new Audio('audio/any_resumed.mp3'); a.onended = r; a.onerror = r; a.play().catch(r); });
          log('resumed');
          S.run.resume();
        } }, 'Resume test'))));
    const ov = h('div', { class: 'paused' }, S.art.verity('big'), h('p', null, S.TEXT.any_paused));
    document.body.appendChild(ov);
    const obs = new MutationObserver(() => { if (!document.body.contains(m.box)) { ov.remove(); obs.disconnect(); } });
    obs.observe(document.body, { childList: true });
  }

  /* ---------- Before the test ---------- */
  async function pPhoneOverview() {
    page = S.ui.studentPage({ code: 'P05', lead: S.TEXT.phone_overview, text: S.TEXT.phone_overview_body, center: true });
    await tapNext('Start');
  }

  async function pPhoneDone() {
    page = S.ui.studentPage({ code: 'P22', lead: 'Thank you!', text: 'Your answers are being sent. Please keep this page open until it says they were sent.', center: true, verity: 'big' });
    await S.run.wait(300);
  }

  async function pWelcome() {
    page = S.ui.studentPage({ code: 'P01', lead: P.P01.lead, text: P.P01.body, clip: 'p01_welcome_v3', center: true, verity: 'big' });
    playMain('p01_welcome_v3');
    await tapNext('Next', { auto: true });
  }

  async function pForm() {
    page = S.ui.studentPage({ code: 'P02', lead: S.TEXT.p02_form, clip: 'p02_form', verity: 'side' });
    playMain('p02_form');
    const f = (label, input) => h('label', { class: 'field' }, h('span', null, label), input);
    const name = h('input', { type: 'text', autocomplete: 'off', name: 'name', id: 'f-name' });
    const sid = h('input', { type: 'text', autocomplete: 'off', name: 'sid', inputmode: 'numeric', id: 'f-sid' });
    const grade = h('select', { name: 'grade', id: 'f-grade' }, h('option', { value: '' }, 'Choose'), ['G8', 'G9', 'G10', 'G11', 'G12'].map(g => h('option', { value: g }, g)));
    const cls = h('input', { type: 'text', autocomplete: 'off', name: 'class', id: 'f-class' });
    const age = h('input', { type: 'number', min: 10, max: 20, name: 'age', inputmode: 'numeric', id: 'f-age' });
    const prior = h('div', { class: 'seg', role: 'radiogroup', 'aria-label': 'Studied before' },
      ['yes', 'no'].map(v => h('label', null, h('input', { type: 'radio', name: 'prior', value: v }), h('span', null, v === 'yes' ? 'Yes' : 'No'))));
    const err = h('p', { class: 'error', role: 'alert' });
    const form = h('form', { class: 'sform', onsubmit: e => e.preventDefault() },
      f('Full name', name), f('Student ID', sid),
      h('div', { class: 'row2' }, f('Grade', grade), f('Class', cls), f('Age', age)),
      h('fieldset', { class: 'field' }, h('legend', null, 'Have you studied the respiratory system before?'), prior), err);
    page.controls.appendChild(form);
    if (S.settings.get().simAutoStudent && S.settings.get().visionMode === 'sim' && S.run.speed > 1) {
      name.value = 'Simulated student'; sid.value = String(1000 + Math.floor(Math.random() * 9000));
      grade.value = ['G8', 'G9', 'G10', 'G11', 'G12'][Math.floor(Math.random() * 5)]; cls.value = 'A'; age.value = 15;
      prior.querySelector('input[value="yes"]').checked = true;
    }
    let skip = false;
    if (quick) page.controls.appendChild(S.ui.button('Skip', () => { skip = true; page.controls.querySelector('.btn.primary').click(); }, 'btn skip'));
    for (;;) {
      await tapNext();
      if (skip) { await save(); return; }
      const pr = form.querySelector('input[name="prior"]:checked');
      const ag = Number(age.value);
      if (!name.value.trim()) err.textContent = 'Enter your full name.';
      else if (!sid.value.trim()) err.textContent = 'Enter your student ID.';
      else if (!grade.value) err.textContent = 'Choose your grade.';
      else if (!ag || ag < 10 || ag > 20) err.textContent = 'Enter your age in years.';
      else if (!pr) err.textContent = 'Answer the question about the respiratory system.';
      else {
        const simFast = S.settings.get().simAutoStudent && S.settings.get().visionMode === 'sim' && S.run.speed > 1;
        if (!simFast && !phone && !quick) {
          /* The student's own password: the same one opens Prep and History */
          const id = sid.value.trim();
          const box = h('div');
          form.replaceWith(box);
          const known = await S.accounts.exists(id);
          page.setText(known ? 'Type your password.' : 'Choose your password.');
          await guard(S.accounts.passwordForm(box, id, { mode: known ? 'enter' : 'create', forgot: true, info: { name: name.value.trim(), grade: grade.value }, intro: `Student ID ${id}` }));
          log(known ? 'password_ok' : 'password_created');
        }
        Object.assign(session.student, { name: name.value.trim(), student_id: sid.value.trim(), grade: grade.value, class: cls.value.trim(), age: ag, prior: pr.value });
        session.student.key = await S.studentKey(sid.value);
        await save();
        return;
      }
    }
  }

  async function pConsent() {
    page = S.ui.studentPage({ code: 'P03', lead: S.TEXT.p03_consent, clip: 'p03_consent', verity: 'side' });
    playMain('p03_consent');
    page.controls.appendChild(h('ol', { class: 'statements' },
      h('li', null, "I'll solve this by myself, without help from any external source."),
      h('li', null, 'I understand that photos of the board and my hands may be saved to improve the system.')));
    await tapNext('I agree');
    session.consent = { pledge: true, photos: true, at: new Date().toISOString() };
    log('consent');
  }

  async function pWaitOperator() {
    const cam = S.vision.preview();
    page = cam
      ? S.ui.studentPage({ code: 'P04', lead: S.TEXT.p04_wait_operator, text: 'Operator: check the camera picture. All 4 black corner squares should have a green frame.', clip: 'p04_wait_operator', visual: cam })
      : S.ui.studentPage({ code: 'P04', lead: S.TEXT.p04_wait_operator, clip: 'p04_wait_operator', center: true, verity: 'big' });
    playMain('p04_wait_operator');
    await operatorGate('Operator: continue', 'Operator checklist');
    const items = [
      ['sound', 'Test sound heard clearly'], ['mount', 'Tablet firmly mounted'], ['pieces', 'All 5 pieces present in the tray'],
      ['form', 'Student form details correct'], ['alone', 'Student alone at the station']];
    const boxes = items.map(([k, label]) => { const c = h('input', { type: 'checkbox', value: k, id: `chk-${k}` }); return h('label', { class: 'check' }, c, h('span', null, label)); });
    await guard(new Promise(resolve => {
      const err = h('p', { class: 'error' });
      const m = S.ui.modal(h('div', null, h('h2', null, 'Operator checklist'),
        h('p', { class: 'muted' }, `Student ${session.student.code}, ${session.student.name}, ${session.student.grade}`),
        h('div', { class: 'checks' }, boxes), err,
        h('div', { class: 'row end' }, h('button', { class: 'btn primary', type: 'button', onclick: () => {
          if (boxes.some(b => !b.querySelector('input').checked)) { err.textContent = 'Tick every item before starting.'; return; }
          m.close(); resolve();
        } }, 'Start the test'))));
    }));
    session.operator.checklist = { all: true, at: new Date().toISOString() };
    log('checklist_done');
    await save();
  }

  const breathingOn = () => S.breathingRan(session);
  const NB = S.NO_BREATHING_TEXT;

  async function pOverview() {
    if (!breathingOn()) {
      page = S.ui.studentPage({ code: 'P05', lead: NB.overview, text: NB.overview_body, clip: 'p05_overview_nb', center: true });
      playMain('p05_overview_nb');
      await tapNext('Start', { auto: true });
      return;
    }
    page = S.ui.studentPage({ code: 'P05', lead: P.P05.lead, text: P.P05.body, clip: 'p05_overview_v3', center: true });
    playMain('p05_overview_v3');
    await tapNext('Start', { auto: true });
  }

  /* ---------- Task 1 ---------- */
  const t1Label = () => S.task2Ran(session) ? 'Task 1 of 2' : 'Task 1';

  async function task1() {
    page = S.ui.studentPage({ code: 'P06', progress: t1Label(), title: P.P06.title, text: P.P06.body, clip: 'p06_t1_directions', visual: S.art.organsScan() });
    playMain('p06_t1_directions');
    await tapNext('Start', { auto: true });
    let level = 2, streak = 0, firstCorrect = 0, highest = 2;
    const order = shuffle(S.ORGANS);
    for (let i = 0; i < order.length; i++) {
      highest = Math.max(highest, level);
      const it = { n: i + 1, organ: order[i], level, attempts: [], result: null, points: 0 };
      session.t1.items.push(it);
      await placementItem(it);
      if (it.result === 'first') {
        firstCorrect++;
        streak++;
        if (streak >= 2 && level < 3) { level++; streak = 0; }
      } else { level = Math.max(1, level - 1); streak = 0; }
      await save();
    }
    session.t1.highest_level = highest;
    session.t1.qualified = firstCorrect >= 4;
    /* Task 1 only: every student does the full build (more full-build data for the station's evaluation).
       Its points still count only for students who qualified, so scores stay comparable with the full test. */
    if (session.t1.qualified || !S.task2Ran(session)) await fullBuild();
    if (!S.task2Ran(session)) {
      page = S.ui.studentPage({ code: 'P10', progress: 'Task 1', lead: P.P10.lead, text: 'Tap Next to continue.', clip: 'p10_t1_only', center: true, verity: 'big' });
      playMain('p10_t1_only');
      if (S.vision.kind === 'sim') S.vision.manual('clear');
      await tapNext('Next', { auto: true });
      return;
    }
    page = S.ui.studentPage({ code: 'P10', progress: t1Label(), lead: P.P10.lead, text: P.P10.body, clip: 'p10_t1_complete', center: true, verity: 'big' });
    playMain('p10_t1_complete');
    if (S.vision.kind === 'sim') S.vision.manual('clear');
    await operatorGate('Operator: start Task 2', 'Start Task 2');
    log('task2_ready');
  }

  function observe() {
    const o = S.vision.read();
    o.changedAt = Math.max(o.handClearAt || 0, (o.lastChange != null ? o.lastChange : S.vision.lastChange) || 0);
    return o;
  }

  /* While a corner marker has been covered for more than 3 s, or the camera AI is restarting, the student's clock stops,
     and it starts again as soon as all 4 markers can be seen. Returns el minus the stopped time. */
  function markerClock() {
    let frozen = 0, last = null;
    return el => {
      const dt = last == null ? 0 : el - last;
      last = el;
      const hid = S.vision.hiddenSince;
      const stopped = (hid != null && now() - hid > 3000) || (S.vision.kind === 'live' && S.zoneAI.healing);
      if (stopped) frozen += dt;
      if (page && page.stage) page.stage.classList.toggle('timer-stopped', stopped);
      return el - frozen;
    };
  }

  /* A corner marker covered for 3 s: ask the student to uncover it (says nothing about where pieces go), every 12 s */
  let markerNagAt = null;
  function markerReminder() {
    const hid = S.vision.hiddenSince;
    if (hid == null || now() - hid <= 3000) return;
    if (markerNagAt != null && now() - markerNagAt <= 12000 && markerNagAt >= hid) return;
    markerNagAt = now();
    S.ui.toast(S.TEXT.markers_covered);
    if (S.audio.canSay()) S.audio.say(S.TEXT.markers_covered);
    else S.audio.cue('p07_move_hand'); /* Verity's recording; a covered corner square is almost always a hand */
  }

  async function waitPlacement(target, ms, since, total, opts = {}) {
    const thr = S.settings.get().confThreshold;
    let warned = false, nagged = false, handSince = null, firstHand = null;
    const start = observe();
    const base = Object.fromEntries(S.ORGANS.map(z => [z, start.zones[z] ? start.zones[z].cls : 'empty']));
    const clock = markerClock();
    /* Why there is no verdict yet, counted every poll, so a time-out can be explained afterwards */
    const why = { hand: 0, markers: 0, moving: 0, unchanged: 0, nothing: 0, checking: 0, polls: 0 };
    let pend = null;
    const looks0 = S.vision.aiLooks || 0, heals0 = S.zoneAI ? S.zoneAI.heals : 0;
    const r = await S.run.until(elRaw => {
      const el = clock(elRaw);
      if (el >= ms) return { timeout: true };
      const o = observe();
      why.polls++;
      if (meter) meter.watch(o);
      markerReminder();
      const remaining = ms - el;
      S.ui.setTimer(page, remaining, total || ms);
      if (!warned && remaining <= 10000 && ms >= 20000) { warned = true; S.audio.cue('p07_10s_left'); }
      if (o.hand) { if (handSince == null) handSince = now(); if (firstHand == null) firstHand = now(); }
      else handSince = null;
      if (!nagged && handSince != null && now() - handSince > T.handNagMs && !S.vision.markersHidden && !S.boardEmpty(o.zones)) { nagged = true; S.audio.cue('p07_move_hand'); }
      if (o.hand) { why[S.vision.markersHidden ? 'markers' : 'hand']++; return null; }
      if (o.stableMs < T.stableMs) { why.moving++; return null; }
      const unclear = el >= Math.min(T.unclearFromMs, ms / 2) && o.stableMs >= T.letGoMs;
      if (o.changedAt <= since) {
        /* After the hint, a piece the student did not touch can still be judged right (the camera's first look was
           wrong); a "wrong" on an untouched board waits for the student to change something. */
        const j0 = opts.retry ? S.judge(target, o.zones, thr, { base, unclear }) : null;
        if (!j0 || j0.verdict !== 'correct') { why.unchanged++; return null; }
      }
      const j = S.judge(target, o.zones, thr, { base, unclear });
      if (!j) { why.nothing++; pend = null; return null; }
      /* Time to think: a wrong piece must be left alone for a moment, and never counts in the first seconds */
      if (j.verdict === 'wrong' && (el < T.wrongFromMs || o.stableMs < T.wrongStillMs)) { why.nothing++; return null; }
      /* Live camera: "wrong" costs the student a hint, so it is double-checked with a newer AI look first
         (one look can be fooled by glare or a piece still settling). "Not sure" gets up to three looks to become sure. */
      if (o.looks != null && j.verdict !== 'correct') {
        if (!pend || pend.verdict !== j.verdict) { pend = { verdict: j.verdict, looks: o.looks, n: 0 }; S.vision.lookAgain(); why.checking++; return null; }
        if (o.looks === pend.looks) { why.checking++; return null; }
        if (j.verdict === 'cant_verify' && pend.n < 2) { pend.n++; pend.looks = o.looks; S.vision.lookAgain(); why.checking++; return null; }
      }
      return { ...j, handClearAt: o.handClearAt, lastMove: o.lastMove, firstHand };
    }, null);
    if (page && page.stage) page.stage.classList.remove('timer-stopped');
    const v = S.vision;
    const diag = { ...why, ai_looks: (v.aiLooks || 0) - looks0, ai_error: v.aiError || '', ai_restarts: (S.zoneAI ? S.zoneAI.heals : 0) - heals0, model: v.kind !== 'live' || !!(S.zoneAI && S.zoneAI.model),
      last_seen: S.ORGANS.map(z => `${z}:${(observe().zones[z] || {}).cls || '?'}`).join(' ') };
    if (!r.ok || r.value.timeout) return { timeout: true, diag };
    return { ...r.value, verdictAt: now(), diag };
  }

  /* After each placement the student has 10 seconds to put the piece back in the tray.
     The next prompt waits the full 10 seconds, and longer (up to 20 s) if the board is not empty yet. */
  async function waitReturn() {
    S.vision.onReturn();
    page.setText(S.TEXT.p07_return || 'Please return the piece to the tray.');
    const r = await S.run.until(el => {
      S.ui.setTimer(page, Math.max(0, T.returnMs - el), T.returnMs);
      if (el < T.returnMs) return null;
      const o = observe();
      return !o.hand && S.boardEmpty(o.zones);
    }, T.returnMs + 10000);
    S.ui.setTimer(page, null);
    if (!r.ok) log('board_not_empty', 'Board not cleared within 20 s');
  }

  function recordAttempt(it, a, res, attemptStart) {
    const rec = { a, timeout: !!res.timeout, t_start: attemptStart, diag: res.diag };
    if (res.timeout) { rec.ai_verdict = 'timeout'; }
    else {
      /* Judged by the operator because the camera could not look: not an AI verdict, so it stays out of the AI accuracy */
      rec.ai_verdict = res.no_reading ? 'no_reading' : res.ai_raw || res.verdict;
      if (res.operator_confirmed) { rec.operator_confirmed = true; rec.operator_verdict = res.verdict; }
      rec.error = res.error; rec.seenZone = res.seenZone; rec.seenCls = res.seenCls; rec.conf = res.conf;
      rec.place_ms = res.handClearAt - attemptStart;
      rec.response_ms = res.verdictAt - res.handClearAt;
    }
    if (S.vision.kind === 'sim') {
      rec.gt = res.timeout ? 'timeout' : S.vision.truthVerdict(it.organ);
      rec.gt_source = 'sim';
    }
    it.attempts.push(rec);
    return rec;
  }

  /* Safety net: time ran out but the camera AI never managed to look at the board during the attempt
     (model not loaded, AI error, markers never all visible). That is the station's failure, not the student's:
     the operator judges the piece instead of the student losing it. */
  async function rescueNoReading(it, res) {
    if (!res.timeout || S.vision.kind !== 'live' || !res.diag) return res;
    const d = res.diag;
    const blind = !d.model || d.ai_error || d.ai_looks === 0 || d.markers > d.polls * 0.8;
    if (!blind) return res;
    log('camera_no_reading', `${it.organ}: ${JSON.stringify(d)}`);
    if (!(await guard(S.ui.askPin('The camera could not check this piece')))) return res;
    const ok = await S.ui.confirmBox(`Is the ${S.ORGAN_NAME[it.organ].toLowerCase()} placed correctly?`,
      `The camera could not look at the board during this try (${!d.model ? 'the AI model is not loaded' : d.ai_error ? 'AI error: ' + d.ai_error : d.ai_looks === 0 ? 'no AI reading' : 'corner markers covered'}). Look at the board and judge it yourself.`, 'Correct', 'Not correct');
    if (!ok) return res;
    return { verdict: 'correct', error: null, seenZone: it.organ, seenCls: 'operator', conf: null, operator_confirmed: true, no_reading: true, handClearAt: now(), verdictAt: now(), diag: d };
  }

  /* The camera stayed unsure after several looks: the operator decides, instead of the student getting a hint
     for a piece that may be right. The AI's own answer stays "not sure" in the data. */
  async function operatorJudge(it, res) {
    if (res.timeout || res.verdict !== 'cant_verify') return res;
    log('camera_unsure', it.organ);
    if (!(await guard(S.ui.askPin(`The camera is not sure about the ${S.ORGAN_NAME[it.organ].toLowerCase()}`)))) return { ...res, verdict: 'wrong', ai_raw: 'cant_verify' };
    const ok = await S.ui.confirmBox(`Is the ${S.ORGAN_NAME[it.organ].toLowerCase()} placed correctly?`,
      'The camera is not sure about this piece. Look at the board: is the right piece in the right place, the right way up?', 'Correct', 'Not correct');
    return { ...res, verdict: ok ? 'correct' : 'wrong', ai_raw: 'cant_verify', operator_confirmed: true };
  }

  async function placementItem(it) {
    const clip = `p07_${it.organ}_L${it.level}`;
    page = S.ui.studentPage({ code: 'P07', progress: `${t1Label()}, piece ${it.n} of 5`, steps: { n: it.n, of: 5 }, lead: S.PROMPTS[it.organ][it.level], clip, visual: S.vision.preview() });
    S.ui.simPanel.setTarget(it.organ);
    S.ui.setTimer(page, T.itemMs, T.itemMs);
    /* A piece put down while the instruction is still playing counts: changes are looked for from the moment the
       prompt appears (the board was cleared before it), not from the end of the audio. */
    const promptAt = now();
    await playMain(clip);
    let since = now();
    S.vision.onPrompt(it.organ, it.level, 1);
    let res = await operatorJudge(it, await rescueNoReading(it, await waitPlacement(it.organ, T.itemMs, promptAt - 1)));
    recordAttempt(it, 1, res, since);
    const firstMove = res.lastMove; /* real movement on the board up to the first verdict */
    if (res.timeout) {
      it.result = 'timeout'; it.points = 0;
      S.ui.setTimer(page, null);
      page.setText(S.TEXT.p07_time_up);
      await playMain('p07_time_up');
      await waitReturn();
      return;
    }
    if (res.verdict === 'correct') {
      it.result = 'first'; it.points = it.level;
    } else {
      S.ui.setTimer(page, T.hintMs, T.hintMs);
      page.setText(S.HINTS[it.organ]);
      const hintAt = now();
      await playMain(`p07_hint_${it.organ}`);
      since = now();
      S.vision.onPrompt(it.organ, it.level, 2);
      res = await operatorJudge(it, await rescueNoReading(it, await waitPlacement(it.organ, T.hintMs, hintAt, T.hintMs, { retry: true })));
      const rec2 = recordAttempt(it, 2, res, since);
      if (res.timeout) {
        it.result = 'wrong'; it.points = 0;
        S.ui.setTimer(page, null);
        page.setText(S.TEXT.p07_time_up);
        await playMain('p07_time_up');
        await waitReturn();
        return;
      }
      /* Right after the hint although nothing on the board moved since the first verdict: the student's piece
         was right all along and the first "wrong" was the camera's mistake. It counts as right first time. */
      const untouched = S.vision.kind === 'live' && firstMove != null && res.lastMove != null && res.lastMove <= firstMove + 50;
      if (res.verdict === 'correct' && untouched) { it.result = 'first'; it.points = it.level; it.ai_self_corrected = true; rec2.untouched = true; log('ai_corrected_itself', it.organ); }
      else if (res.verdict === 'correct') { it.result = 'hint'; it.points = it.level / 2; }
      else { it.result = 'wrong'; it.points = 0; }
    }
    S.ui.setTimer(page, null);
    page.setText(S.TEXT.p07_recorded);
    await playMain('p07_recorded');
    await waitReturn();
  }

  /* ---------- Evaluator test ----------
     About 1 minute: the same pages, but every page can be left with one tap and no PIN, then 2 pieces
     with the camera AI's live readings on the screen. */
  async function leaveQuick() {
    if (!session || !quick) return;
    if (!(await S.ui.confirmBox('Leave the evaluator test?', 'You go back to Home.', 'Leave', 'Stay')) || !session) return;
    session._abortNote = 'Evaluator test left early';
    S.run.abort();
    abortReject(new S.Abort());
  }

  async function pQuickReady() {
    const sim = S.vision.kind === 'sim';
    const st = S.settings.get();
    page = S.ui.studentPage({ code: 'P06', progress: 'Evaluator test', title: P.P06.title,
      text: 'You will place two pieces. Take the piece from the tray, put it on the board, then move your hand away so the camera can check it. You have thirty seconds for each piece.',
      clip: 'p06_t1_directions', visual: sim ? S.art.organsScan() : S.vision.preview() });
    const rows = [
      ['Camera', () => sim ? 'Simulator' : S.vision.error ? null : S.vision.video && S.vision.video.videoWidth ? 'On' : ''],
      ['Corner squares', () => sim ? 'Simulator' : S.vision.found === 4 ? 'All 4 seen' : ''],
      ['Camera AI', () => sim ? 'Simulator' : S.zoneAI.model ? 'Loaded on this tablet' : ''],
      ['Google Sheets', () => !st.syncUrl ? 'No cloud link in Settings' : navigator.onLine ? 'Online' : 'Offline']];
    const cells = rows.map(() => h('dd'));
    const err = h('p', { class: 'error' });
    let go = false;
    const btn = S.ui.button('Start', () => { go = true; });
    page.controls.append(h('dl', { class: 'ready' }, rows.map(([l], i) => [h('dt', null, l), cells[i]])), err, btn);
    await guard(S.run.until(() => {
      let ok = true;
      rows.forEach(([, f], i) => { const v = f(); cells[i].textContent = v || (v === null ? 'Not working' : 'Getting ready'); cells[i].className = v ? 'ok' : ''; if (!v && i < 3) ok = false; });
      if (S.vision.error) err.textContent = S.vision.error;
      btn.textContent = ok ? 'Start' : 'Start anyway';
      btn.classList.toggle('primary', ok);
      return go;
    }, null));
  }

  async function quickPieces() {
    const order = shuffle(S.ORGANS).slice(0, T.quickPieces);
    for (let i = 0; i < order.length; i++) {
      const it = { n: i + 1, organ: order[i], level: 2, attempts: [], result: null, points: 0 };
      session.t1.items.push(it);
      await quickPiece(it, order.length);
    }
  }

  async function quickPiece(it, of) {
    const clip = `p07_${it.organ}_L${it.level}`;
    if (meter) meter.stop();
    meter = S.live.panel(it.organ);
    page = S.ui.studentPage({ code: 'P07', progress: `Evaluator test, piece ${it.n} of ${of}`, steps: { n: it.n, of }, lead: S.PROMPTS[it.organ][it.level], clip, visual: meter.el });
    page.stage.classList.add('evaluator');
    page.controls.appendChild(meter.timers);
    S.ui.simPanel.setTarget(it.organ);
    S.ui.setTimer(page, T.itemMs, T.itemMs);
    const promptAt = now();
    await playMain(clip);
    const since = now();
    S.vision.onPrompt(it.organ, it.level, 1);
    const res = await waitPlacement(it.organ, T.itemMs, promptAt - 1);
    S.ui.setTimer(page, null);
    if (!res.timeout && res.lastMove != null) res.handClearAt = Math.max(res.handClearAt || 0, res.lastMove); /* the moment the board last moved */
    const rec = recordAttempt(it, 1, res, since);
    it.result = res.timeout ? 'timeout' : res.verdict === 'correct' ? 'first' : 'wrong';
    it.points = it.result === 'first' ? it.level : 0;
    meter.verdict(res, rec.response_ms);
    log('evaluator_piece', `${it.organ}: ${rec.ai_verdict}`);
    /* The answer goes to the Google Sheet at once; the second clock stops when the Sheet replies */
    const cloud = S.sync.live.flush().then(r => { if (r.ok) rec.cloud_ms = Math.round(r.ms); else rec.cloud_why = r.why; if (meter) meter.cloud(r); return r; });
    page.setText(res.timeout ? S.TEXT.p07_time_up : S.TEXT.p07_recorded);
    await playMain(res.timeout ? 'p07_time_up' : 'p07_recorded');
    const got = { done: false };
    cloud.finally(() => { got.done = true; });
    S.vision.onReturn();
    await guard(S.run.until(el => {
      if (el < T.quickReturnMs) return false;
      const o = observe();
      return (it.n === of || (!o.hand && S.boardEmpty(o.zones))) && (got.done || el > T.quickCloudWaitMs);
    }, T.returnMs + 10000));
    await save();
  }

  async function pQuickResults() {
    const looks = S.vision.detail ? S.vision.detail.seq : 0;
    session.scores = S.score(session);
    const items = session.t1.items;
    const right = items.filter(i => i.result === 'first').length;
    const sec = ms => ms == null ? '\u2013' : `${(ms / 1000).toFixed(1)} s`;
    const say = i => i.result === 'first' ? 'Correct' : i.result === 'timeout' ? 'No answer in time' : i.attempts[0].ai_verdict === 'cant_verify' ? 'The AI was not sure' : 'Wrong';
    page = S.ui.studentPage({ code: 'P21', progress: 'Evaluator test', lead: S.TEXT.p21_results_intro, clip: 'p21_results_intro' });
    page.controls.append(
      h('div', { class: 'qscore' }, h('strong', null, `${right} of ${items.length}`), h('span', null, 'pieces placed correctly')),
      h('table', { class: 'data qtable' },
        h('thead', null, h('tr', null, ['Piece', 'AI verdict', 'AI confidence', 'Response time', 'Stored in Google Sheets'].map(c => h('th', null, c)))),
        h('tbody', null, items.map(i => { const a = i.attempts[0]; return h('tr', null, h('td', null, S.ORGAN_NAME[i.organ]), h('td', { class: i.result === 'first' ? 'res met' : 'res miss' }, say(i)),
          h('td', null, a.conf != null ? `${Math.round(a.conf * 100)}%` : '\u2013'), h('td', null, sec(a.response_ms)),
          h('td', null, a.cloud_ms != null ? `after ${sec(a.cloud_ms)}` : a.cloud_why || 'Saved on the tablet, still uploading')); }))),
      h('p', { class: 'muted' }, `${S.vision.kind === 'sim' ? 'Simulator: these are not real camera readings. ' : `The camera AI looked at the board ${looks} times. `}The full test has five pieces, a full build, breathing, graph questions and two reading passages.`));
    playMain('p21_results_intro');
    await save();
    await tapNext('Finish');
  }

  async function fullBuild() {
    page = S.ui.studentPage({ code: 'P08', progress: t1Label() + ', full build', title: P.P08.title, text: P.P08.body, clip: 'p08_build_directions', visual: S.art.organsScan() });
    playMain('p08_build_directions');
    await tapNext('Start', { auto: true });
    page = S.ui.studentPage({ code: 'P09', progress: t1Label() + ', full build', lead: 'Build the complete chest model.', text: 'Tap Done when you have finished.', clip: 'p08_build_directions', visual: S.vision.preview() });
    const build = { pieces: [], timeout: false, points: 0 };
    session.t1.build = build;
    let doneTap = false;
    const doneBtn = S.ui.button('Done', () => { doneTap = true; doneBtn.disabled = true; });
    page.controls.appendChild(doneBtn);
    S.vision.onBuild();
    let warned = false;
    const auto = S.vision.kind === 'sim' && S.settings.get().simAutoStudent;
    const clock = markerClock();
    const r = await S.run.until(elRaw => {
      const el = clock(elRaw);
      if (el >= T.buildMs) return 'timeout';
      const rem = T.buildMs - el;
      S.ui.setTimer(page, rem, T.buildMs);
      if (!warned && rem <= 30000) { warned = true; S.audio.cue('p09_30s_left'); }
      if (doneTap) return true;
      if (auto) { const o = observe(); if (!o.hand && o.stableMs > 2000 && S.ORGANS.every(z => o.zones[z].cls !== 'empty')) return true; }
      markerReminder();
      return null;
    }, null);
    doneBtn.remove();
    S.ui.setTimer(page, null);
    page.stage.classList.remove('timer-stopped');
    if (r.value === 'timeout') { build.timeout = true; page.setText(S.TEXT.p09_time_up); await playMain('p09_time_up'); }
    const markStart = now();
    await S.run.until(() => { const o = observe(); return !o.hand && o.stableMs >= T.stableMs; }, 5000);
    const o = observe();
    const thr = S.settings.get().confThreshold;
    build.response_ms = now() - Math.max(markStart, o.handClearAt || 0);
    S.ORGANS.forEach(org => {
      const z = o.zones[org] || { cls: 'empty', conf: 1 };
      const verdict = z.cls === org ? (z.conf >= thr ? 'correct' : 'cant_verify') : (z.cls === 'hand' || z.cls === 'partial') ? 'cant_verify' : 'wrong';
      const p = { organ: org, ai_verdict: verdict, seenCls: z.cls, conf: z.conf };
      if (S.vision.kind === 'sim') {
        const t = S.vision.truth[org];
        p.gt = t && t.piece === org && !t.rotated ? 'correct' : 'wrong';
        p.gt_source = 'sim';
      }
      build.pieces.push(p);
    });
    const unsure = build.pieces.filter(p => p.ai_verdict === 'cant_verify');
    if (unsure.length) await confirmUnsure(unsure);
    build.points = build.pieces.filter(p => p.ai_verdict === 'correct').length;
    page.setText(S.TEXT.p09_recorded);
    await playSkippable('p09_recorded');
    await save();
  }

  async function confirmUnsure(pieces) {
    if (!(await guard(S.ui.askPin('Camera could not verify some pieces')))) return;
    for (const p of pieces) {
      const ok = await S.ui.confirmBox(`Is the ${S.ORGAN_NAME[p.organ].toLowerCase()} placed correctly?`, `The camera is not sure about the ${S.ORGAN_NAME[p.organ].toLowerCase()}. Look at the board: is it the right piece, in the right place, the right way up?`, 'Correct', 'Wrong');
      p.ai_verdict = ok ? 'correct' : 'wrong';
      p.operator_confirmed = true;
      log('operator_confirmed_piece', `${p.organ}: ${p.ai_verdict}`);
    }
  }

  /* ---------- Task 2 ---------- */
  function startRecording() {
    const raw = session.raw;
    offs.push(S.pico.on('hr', d => { raw.hr.push({ t: Math.round(d.t), bpm: +d.bpm.toFixed(2), q: +d.q.toFixed(2), good: d.good }); }));
    offs.push(S.pico.on('servo', d => { if (Number.isFinite(d.latency_ms)) session.t2.servo.push(+d.latency_ms.toFixed(0)); }));
    let lastBelt = -1e9;
    offs.push(S.pico.on('belts', d => { if (d.t - lastBelt >= 95) { lastBelt = d.t; raw.belts.push({ t: Math.round(d.t), chest: +d.chest.toFixed(1), abd: +d.abd.toFixed(1) }); } }));
  }
  function markPhase(name, n) {
    const ph = session.raw.phases || (session.raw.phases = []);
    const t = Math.round(now());
    const last = ph[ph.length - 1];
    if (last && last.end == null) last.end = t;
    if (name) ph.push({ name, start: t, end: null, n: n || null });
  }

  /* Breathing trials switched off in Settings: Task 2 is the graph questions on the sample graph, then reading */
  async function task2Questions() {
    page = S.ui.studentPage({ code: 'P11', progress: 'Task 2 of 2', title: NB.t2_title, text: NB.t2_body, clip: 'p11_t2_nb', visual: task2Visual(S.art.heartbeat()) });
    playMain('p11_t2_nb');
    log('breathing_task_off');
    await tapNext('Next', { auto: true });
    await graphQuestions();
    await readingSection();
    page = S.ui.studentPage({ code: 'P20', progress: 'Task 2 of 2', text: NB.done, clip: 'p20_t2_complete_nb', visual: task2Visual() });
    playMain('p20_t2_complete_nb');
    await tapNext('Next', { auto: true });
  }

  async function task2() {
    if (!breathingOn()) return task2Questions();
    page = S.ui.studentPage({ code: 'P11', progress: 'Task 2 of 2', title: P.P11.title, text: P.P11.body, clip: 'p11_t2_directions', visual: task2Visual(S.art.heartbeat()) });
    playMain('p11_t2_directions');
    await tapNext('Next', { auto: true });
    await sensorSetup();
    startRecording();
    await calibration();
    page = S.ui.studentPage({ code: 'P14', progress: 'Task 2 of 2', lead: P.P14.lead, text: P.P14.body, clip: 'p14_trial_directions', visual: task2Visual() });
    playMain('p14_trial_directions');
    await tapNext('Start', { auto: true });
    const order = shuffle(['diaphragmatic', 'thoracic']);
    for (let i = 0; i < order.length; i++) {
      const cmd = order[i];
      const t1 = await runTrial(i + 1, cmd, 1);
      await rest(i + 1);
      if (!t1.pass) {
        page = trialPage(i + 1, S.TEXT[`p15_retry_${cmd}`], `p15_retry_${cmd}`);
        await playMain(`p15_retry_${cmd}`);
        await runTrial(i + 1, cmd, 2);
        await rest(i + 1);
      }
      await save();
    }
    page = trialPage(order.length, S.TEXT.p15_trials_done, 'p15_trials_done');
    await playSkippable('p15_trials_done');
    await graphQuestions();
    await readingSection();
    page = S.ui.studentPage({ code: 'P20', progress: 'Task 2 of 2', text: P.P20.body, clip: 'p20_t2_complete', visual: task2Visual() });
    playMain('p20_t2_complete');
    await operatorGate('Operator: belts removed', 'Belts and clip removed');
    S.pico.simWear(false);
    S.pico.setMode('idle');
    log('belts_removed');
  }

  async function sensorSetup() {
    page = S.ui.studentPage({ code: 'P12', progress: 'Task 2 of 2', lead: S.TEXT.p12_setup, clip: 'p12_setup', verity: 'side', visual: task2Visual() });
    playMain('p12_setup');
    const rows = { hr: h('li'), chest: h('li'), abd: h('li') };
    page.controls.appendChild(h('ul', { class: 'sensors' }, rows.hr, rows.chest, rows.abd));
    let goodHr = 0, lastHr = 0;
    offs.push(S.pico.on('hr', d => { lastHr = now(); goodHr = d.good ? goodHr + 1 : 0; }));
    const draw = () => {
      const st = S.pico.status();
      const ok = (el, yes, label) => { el.className = yes ? 'ok' : ''; el.textContent = `${label}: ${yes ? 'ready' : 'waiting'}`; };
      ok(rows.hr, st.finger && goodHr >= 3 && now() - lastHr < 3000, 'Heart sensor');
      ok(rows.chest, st.beltsInRange, 'Chest belt');
      ok(rows.abd, st.beltsInRange, 'Belly belt');
      return st.finger && goodHr >= 3 && st.beltsInRange;
    };
    if (S.pico.kind === 'sim') {
      const simBtn = h('button', { class: 'btn', type: 'button', onclick: () => { S.pico.simWear(true); simBtn.remove(); } }, 'Simulator: put on belts and clip');
      page.controls.appendChild(simBtn);
      if (S.settings.get().simAutoStudent) setTimeout(() => { if (document.body.contains(simBtn)) simBtn.click(); }, 1500 / S.run.speed);
    }
    let fingerCued = false, beltCued = false;
    const t0 = now();
    await S.run.until(() => {
      const ok = draw();
      const st = S.pico.status();
      if (!fingerCued && now() - t0 > 15000 && st.finger && goodHr < 3) { fingerCued = true; S.audio.cue('p12_finger_retry'); }
      if (!beltCued && now() - t0 > 20000 && !st.beltsInRange) { beltCued = true; S.audio.cue('p12_belt_adjust'); }
      return ok;
    }, null);
    await operatorGate('Operator: fit confirmed', 'Confirm belts and clip fit', draw);
    log('fit_confirmed');
  }

  async function calibration() {
    for (let attempt = 1; attempt <= 2; attempt++) {
      const live = S.ui.liveHr(session.raw.hr);
      S.ui.liveStop = live.stop;
      page = S.ui.studentPage({ code: 'P13', progress: 'Task 2 of 2', lead: S.TEXT.p13_calibration, clip: 'p13_calibration', visual: task2Visual(), extraLeft: live, layout: 'stacked' });
      S.pico.setMode('calibrate');
      S.pico.setMirror(true);
      S.pico.pace('rest', 0);
      await playMain('p13_calibration');
      const w = { name: 'rest', t0: Math.round(now()), t1: null };
      await S.run.wait(T.calibrationMs, el => S.ui.setTimer(page, T.calibrationMs - el, T.calibrationMs));
      w.t1 = Math.round(now());
      S.ui.setTimer(page, null);
      const st = S.graph.stats(S.graph.windowData(session, w));
      const belts = session.raw.belts.filter(p => p.t >= w.t0);
      session.t2.calib = { hr_mean: st.mean, hr_quality: st.quality, chest_base: S.util.mean(belts.map(b => b.chest)), abd_base: S.util.mean(belts.map(b => b.abd)), attempt };
      session.raw.windows.push(w);
      live.stop();
      if (st.quality >= 0.7 || attempt === 2) {
        page.setText(S.TEXT.p13_calibration_done);
        await playSkippable('p13_calibration_done');
        return;
      }
      page.setText(S.TEXT.p12_finger_retry);
      await playMain('p12_finger_retry');
      session.raw.windows.pop();
    }
  }

  function trialPage(n, text, clip, lead = true) {
    const live = S.ui.liveHr(session.raw.hr);
    S.ui.liveStop = live.stop;
    const p = S.ui.studentPage({ code: 'P15', progress: `Task 2 of 2, breathing trial ${n} of 2`, lead: lead ? text : null, text: lead ? null : text, clip, visual: task2Visual(), extraLeft: live, layout: 'stacked' });
    p.live = live;
    return p;
  }

  async function runTrial(n, command, attempt) {
    page = trialPage(n, S.TEXT[`p15_cmd_${command}`], `p15_cmd_${command}`);
    const pace = h('div', { class: 'pace', 'aria-live': 'polite' }, h('span', { class: 'word' }, ''), h('span', { class: 'count' }, ''));
    await playMain(`p15_cmd_${command}`);
    await countdownGo();
    page.controls.prepend(pace);
    const st = S.settings.get();
    S.pico.setMode('trial');
    S.pico.setMirror(!!st.mirrorDuringTrials);
    if (S.pico.kind === 'sim') {
      const p = attempt === 1 ? Math.min(0.97, st.simSkill + 0.12) : 0.8;
      S.pico.simPerform(Math.random() < p ? command : (command === 'diaphragmatic' ? 'thoracic' : 'diaphragmatic'));
    }
    const trial = { n, command, attempt, breaths: [], valid: 0, matched: 0, pass: false, points: 0 };
    session.t2.trials.push(trial);
    const w = { name: 'trial', n, command, attempt, t0: Math.round(now()), t1: null };
    const inbox = [];
    const off = S.pico.on('breath', d => inbox.push({ ...d, recv: now() }));
    let counted = 0, extras = 0, b = 0;
    const word = pace.querySelector('.word'), count = pace.querySelector('.count');
    while (counted < 4) {
      b++;
      for (const ph of ['in', 'out']) {
        S.pico.pace(ph, T.phaseMs, { breath: b });
        markPhase(ph, n);
        if (breather) breather.pace(ph);
        S.audio.cue(ph === 'in' ? 'p15_count_in' : 'p15_count_out');
        word.textContent = ph === 'in' ? 'In' : 'Out';
        await S.run.wait(T.phaseMs, el => { count.textContent = String(Math.min(4, 1 + Math.floor(el / 1000))); });
      }
      const outEnd = now();
      S.pico.pace('gap', 0, {});
      markPhase(null);
      word.textContent = ''; count.textContent = '';
      const got = await S.run.until(() => inbox.find(x => x.n === b), T.breathWaitMs);
      const ev = got.ok ? got.value : null;
      const rec = ev
        ? { b, label: ev.label, conf: ev.conf, chest_amp: ev.chest_amp, abd_amp: ev.abd_amp, rejected: !!ev.rejected, latency_ms: ev.recv - outEnd }
        : { b, label: 'unclear', rejected: true, missing: true, latency_ms: null };
      if (ev && S.pico.kind === 'sim') { rec.gt = ev.sim_truth; rec.gt_source = 'sim'; }
      trial.breaths.push(rec);
      if (!rec.rejected) { counted++; trial.valid++; if (rec.label === command) trial.matched++; }
      else if (extras < T.maxExtraBreaths) { extras++; await playMain('p15_repeat_breath'); S.audio.setMain(`p15_cmd_${command}`); }
      else counted++;
    }
    off();
    if (breather) breather.free();
    w.t1 = Math.round(now());
    session.raw.windows.push(w);
    trial.pass = trial.matched >= 3;
    trial.points = trial.pass ? (attempt === 1 ? 2 : 1) : 0;
    const hs = S.graph.stats(S.graph.windowData(session, w));
    trial.hr_mean = hs.mean;
    trial.rsa = hs.swing;
    S.pico.setMode('idle');
    S.pico.setMirror(true);
    if (page.live) page.live.stop();
    return trial;
  }

  /* 1, 2, 3, 4, 5 on screen and in Verity's voice, then a Go button the student taps to start breathing */
  async function countdownGo() {
    const num = h('div', { class: 'countdown', 'aria-live': 'assertive' });
    page.controls.prepend(num);
    for (let i = 1; i <= 5; i++) {
      num.textContent = String(i);
      num.classList.remove('pop'); void num.offsetWidth; num.classList.add('pop');
      S.audio.cue(`p21_num_${i}`);
      await S.run.wait(1000);
    }
    let tapped = false;
    const go = h('button', { class: 'btn go', type: 'button', onclick: () => { tapped = true; } }, 'Go');
    num.replaceWith(go);
    const sim = S.pico.kind === 'sim' && S.settings.get().simAutoStudent;
    const r = await guard(S.run.until(el => tapped || (sim && el > 900), T.autoMs));
    if (!r.ok) log('auto_continue', 'Go');
    S.audio.cue('p15_go');
    go.remove();
  }

  /* Rest stays compulsory: it prevents dizziness between trials */
  async function rest(n) {
    page = trialPage(n, S.TEXT.p15_rest, 'p15_rest', false);
    S.pico.pace('rest', 0);
    await playMain('p15_rest');
    await S.run.wait(T.restMs, el => S.ui.setTimer(page, T.restMs - el, T.restMs));
    S.ui.setTimer(page, null);
    if (page.live) page.live.stop();
  }

  /* Question page: choices show at once, the 20-second timer starts when the question has been read */
  async function askQuestion(q, code, progress, title, visual, extraLeft, layout) {
    page = S.ui.studentPage({ code, progress, title, text: q.text, clip: q.clip, visual, extraLeft, layout });
    let choice = null;
    S.ui.choose(page.controls, q.options).then(v => { choice = v; });
    const start = now();
    await guard(Promise.race([playMain(q.clip), S.run.until(() => choice !== null, null)]));
    let warned = false;
    await S.run.until(el => {
      const rem = T.questionMs - el;
      S.ui.setTimer(page, rem, T.questionMs);
      if (!warned && rem <= 5000) { warned = true; S.audio.cue('p17_5s_left'); }
      return choice !== null;
    }, T.questionMs);
    S.ui.setTimer(page, null);
    if (choice === null) page.controls.querySelectorAll('.choices button').forEach(b => (b.disabled = true));
    return { choice, time_ms: now() - start };
  }

  async function graphQuestions() {
    const g = S.graph.choose(session);
    if (!breathingOn()) g.reason = 'Breathing trials off';
    session.t2.graph = { source: g.source, reason: g.reason };
    const ans = S.graph.answers(g.st);
    session.t2.graph.answers = ans;
    if (breathingOn()) {
      const clip = g.source === 'own' ? 'p16_graph_own' : 'p16_graph_backup';
      page = S.ui.studentPage({ code: 'P16', progress: 'Task 2 of 2, graph questions', text: S.TEXT[clip], clip, visual: S.graph.panels(g), layout: 'wide' });
      playMain(clip);
    } else {
      page = S.ui.studentPage({ code: 'P16', progress: 'Task 2 of 2, graph questions', text: NB.graph, clip: 'p16_graph_sample', visual: S.graph.panels(g), layout: 'wide' });
      playMain('p16_graph_sample');
    }
    await tapNext('Next', { auto: true });
    for (let i = 0; i < S.GRAPH_QUESTIONS.length; i++) {
      const q = S.GRAPH_QUESTIONS[i];
      if (S.vision.kind === 'sim' && S.settings.get().simAutoStudent) autoAnswer(q, ans[q.id], 0.7);
      const r = await askQuestion(q, 'P17', 'Task 2 of 2, graph questions', `Question ${i + 1} of 3`, S.graph.panels(g, { compact: true }), null, 'wide');
      session.t2.answers.push({ qid: q.id, choice: r.choice, correct_answer: ans[q.id], correct: r.choice === ans[q.id], time_ms: r.time_ms, graph_source: g.source });
      await save();
    }
  }

  /* Reading: two URT-style passages, 5 minutes each. G8-G9 start at foundation, G10-G12 at intermediate.
     Doing well on passage 1 (all intermediate questions and at least one hard question correct) moves passage 2 up a level. */
  async function readingSection() {
    page = S.ui.studentPage({ code: 'P18', progress: 'Task 2 of 2, reading', lead: 'Reading passages.', text: S.TEXT.p18_reading_directions, clip: 'p18_reading_directions', visual: task2Visual() });
    playMain('p18_reading_directions');
    await tapNext('Start', { auto: true });
    const seen = (await S.store.sessions()).filter(x => x.id !== session.id && x.student.student_id === session.student.student_id)
      .flatMap(x => ((x.t2 && x.t2.reading && x.t2.reading.passages) || []).map(r => r.id));
    const R = { passages: [], raw: 0, max_path: 0, path: [], moved_up: false };
    session.t2.reading = R;
    let level = S.reading.startLevel(session.student.grade);
    const avoid = [...seen];
    for (let n = 1; n <= 2; n++) {
      const p = S.reading.pick('test', level, avoid);
      avoid.push(p.id);
      const article = h('div'), slot = h('div');
      page = S.ui.studentPage({ code: 'P19', progress: `Task 2 of 2, reading passage ${n} of 2 (${S.reading.LEVEL_NAME[level]})`, text: S.TEXT.p19_passage, clip: 'p19_passage', extraLeft: article, visual: slot });
      page.stage.classList.add('reading');
      page.article = article;
      page.visualSlot = slot;
      playMain('p19_passage');
      const r = await S.reading.runPassage(p, { page, ms: T.passageMs, onWarn: () => S.audio.cue('p19_1min_left'), guard });
      if (r.ended === 'timeout') await playMain('p19_time_up');
      const well = S.reading.doingWell(p, r.answers);
      R.passages.push({ n, id: p.id, level, points: S.reading.points(p, r.answers), max: S.reading.maxPoints(p), well, ended: r.ended, time_ms: r.time_ms, answers: r.answers });
      R.path.push(level);
      level = S.reading.nextLevel(level, well);
      await save();
    }
    R.raw = R.passages.reduce((t, x) => t + x.points, 0);
    R.max_path = R.passages.reduce((t, x) => t + x.max, 0);
    R.moved_up = R.path[1] !== R.path[0];
    await save();
  }

  /* Simulator: the pretend student taps an answer after a few seconds */
  function autoAnswer(q, right, p) {
    const pick = Math.random() < p ? right : q.options.map(o => o[0]).filter(v => v !== right)[0];
    const wait = (3000 + Math.random() * 6000) / S.run.speed + 600;
    setTimeout(() => {
      const btns = Array.from(document.querySelectorAll('.choices button'));
      const idx = q.options.findIndex(o => o[0] === pick);
      if (btns[idx] && !btns[idx].disabled) btns[idx].click();
    }, wait);
  }

  /* ---------- Usability (DR4): System Usability Scale, before the student sees the score ---------- */
  async function pUsability() {
    page = S.ui.studentPage({ code: 'P20b', progress: 'Your opinion', lead: 'What did you think of the station?',
      text: 'Tap one answer for each sentence. There are no right or wrong answers, and your answers do not change your score.' });
    const answers = new Array(S.SUS.length).fill(null);
    const start = now();
    const next = h('button', { class: 'btn primary big', type: 'button', disabled: true }, 'Next');
    const list = h('ol', { class: 'sus' }, S.SUS.map((q, i) => h('li', null,
      h('p', null, q),
      h('div', { class: 'sus-scale', role: 'radiogroup', 'aria-label': q }, S.SUS_SCALE.map((lab, k) => h('button', {
        type: 'button', class: 'sus-opt', 'aria-pressed': 'false',
        onclick: ev => {
          answers[i] = k + 1;
          ev.currentTarget.parentNode.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b === ev.currentTarget)));
          next.disabled = answers.some(v => v === null);
        } }, lab))))));
    page.controls.append(list, h('div', { class: 'row end' }, next));
    if (S.vision && S.vision.kind === 'sim' && S.settings.get().simAutoStudent) {
      setTimeout(() => {
        list.querySelectorAll('.sus-scale').forEach((g, i) => { const v = i % 2 === 0 ? 3 + Math.round(Math.random() * 2) : 1 + Math.round(Math.random() * 2); g.children[v - 1].click(); });
      }, 600 / S.run.speed);
    }
    await guard(new Promise(res => next.addEventListener('click', res, { once: true })));
    session.sus = { answers, score: S.susScore(answers), time_ms: Math.round(now() - start) };
    log('sus_done', String(session.sus.score));
    await save();
  }

  /* ---------- Results ---------- */
  async function pResults() {
    session.scores = S.score(session);
    const sc = session.scores;
    const own = session.t2.graph && session.t2.graph.source === 'own' ? S.graph.choose(session) : null;
    page = S.ui.studentPage({ code: 'P21', lead: S.TEXT.p21_results_intro, clip: 'p21_results_intro',
      visual: own && own.source === 'own' ? h('div', null, h('h2', { class: 'sub' }, 'Your heart rate and breathing'), S.graph.panels(own)) : null });
    page.controls.appendChild(S.report.summary(session));
    await playMain('p21_results_intro');
    if (sc.total != null) await S.audio.sayScore(sc.total, sc.label_clip); /* Task 1 only: the summary shows the anatomy score */
    await save();
    await tapNext('Finish', { auto: true });
  }

  async function pThanks() {
    page = S.ui.studentPage({ code: 'P22', lead: S.TEXT.p22_thank_you, clip: 'p22_thank_you', center: true, verity: 'big' });
    playMain('p22_thank_you');
    await operatorGate('Operator: end session', 'End session');
    return new Promise(resolve => {
      const note = h('textarea', { rows: 3, placeholder: 'Optional note' });
      const m = S.ui.modal(h('div', null, h('h2', null, 'How did this session go?'),
        h('label', { class: 'field' }, h('span', null, 'Note'), note),
        h('div', { class: 'row end' },
          h('button', { class: 'btn', type: 'button', onclick: () => { m.close(); resolve({ status: 'problem', note: note.value.trim() }); } }, 'Had a problem'),
          h('button', { class: 'btn primary', type: 'button', onclick: () => { m.close(); resolve({ status: 'completed', note: note.value.trim() }); } }, 'Completed normally'))));
    });
  }

  /* Test hook: show only the usability page with a throwaway session (nothing is saved) */
  async function _tryUsability() {
    abortPromise = new Promise(() => {});
    session = S.newSession();
    const keep = save; save = async () => {};
    try { await pUsability(); return session.sus; } finally { save = keep; session = null; }
  }

  return { start, operatorMenu, _tryUsability, get session() { return session; } };
})();

/* The score summary used on the results page and in History */
S.report = {
  summary(session) {
    const { h } = S.util;
    const sc = session.scores || S.score(session);
    const trialsOk = new Set((session.t2.trials || []).filter(t => t.pass).map(t => t.n)).size;
    const graphOk = (session.t2.answers || []).filter(a => a.qid.startsWith('B') && a.correct).length;
    const rd = session.t2.reading || { passages: [] };
    const readOk = rd.passages.reduce((t, x) => t + x.answers.filter(a => a.correct).length, 0);
    const levels = rd.passages.map(x => S.reading.LEVEL_NAME[x.level]).join(', then ');
    return h('div', { class: 'results' },
      h('div', { class: 'total' }, h('span', { class: 'big' }, sc.total != null ? String(sc.total) : !S.task2Ran(session) && sc.anatomy != null ? String(sc.anatomy) : '\u2013'), h('span', { class: 'of' }, sc.total == null && !S.task2Ran(session) ? 'out of 5 (anatomy)' : 'out of 10'), h('span', { class: 'label' }, sc.total == null ? '' : sc.label)),
      h('dl', { class: 'breakdown' },
        h('dt', null, 'Anatomy'), h('dd', null, sc.anatomy == null ? 'Not scored (technical problem)' : `${sc.anatomy} out of 5`),
        h('dt', null, 'Highest level reached'), h('dd', null, `Level ${session.t1.highest_level}`),
        h('dt', null, 'Breathing'), h('dd', null, !S.task2Ran(session) ? 'Not taken' : sc.breathing == null ? 'Not scored (technical problem)' : `${sc.breathing} out of 5`),
        h('dt', null, 'Breathing control'), h('dd', null, S.breathingRan(session) ? `${trialsOk} of 2 trials correct` : 'Not taken'),
        h('dt', null, 'Physiology understanding'), h('dd', null, `${graphOk} of 3 graph questions correct`),
        h('dt', null, 'Reading'), h('dd', null, rd.passages.length ? `${readOk} of ${rd.passages.length * 5} correct (${levels})` : 'Not taken')));
  }
};
