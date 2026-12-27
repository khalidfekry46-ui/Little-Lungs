/* Scoring, the session record, and the flat tables sent to Google Sheets and used for statistics. */
window.S = window.S || {};

S.ITEM_MAX = [2, 2, 3, 3, 3]; /* best possible points for piece 1 to 5 in Part 1A */
S.ANATOMY_MAX = 18;   /* 2 + 2 + 3 + 3 + 3 in Part 1A, plus 5 in the full build */
S.BREATHING_MAX = 15; /* 2 trials x 2, plus 3 graph questions, plus reading scaled to 8 */

S.score = function (session) {
  const t1 = session.t1 || { items: [], build: null };
  const t2 = session.t2 || { trials: [], answers: [] };
  /* Parts marked "technical problem" in Review are left out: they score nothing and their maximum is removed */
  const ok = x => !(x && x.void);
  const items = t1.items.filter(ok);
  const build = t1.build && ok(t1.build) ? t1.build : null;
  const aRaw = items.reduce((t, i) => t + (i.points || 0), 0) + ((build && t1.qualified !== false && build.points) || 0);
  const aMax = session.mode && session.mode.quick ? items.reduce((t, i) => t + (i.level || 0), 0) : !S.anatomyRan(session) ? 0 : S.ANATOMY_MAX - t1.items.filter(i => !ok(i)).reduce((t, i) => t + S.ITEM_MAX[i.n - 1], 0) - (t1.build && !ok(t1.build) ? 5 : 0);
  const trialPts = (t2.trials || []).reduce((t, tr) => t + (tr.points || 0), 0);
  const graphAns = (t2.answers || []).filter(a => String(a.qid).startsWith('B'));
  const ansPts = graphAns.filter(ok).reduce((t, a) => t + (a.correct ? 1 : 0), 0);
  const passages = t2.reading && t2.reading.passages ? t2.reading.passages : [];
  const rd = passages.filter(ok).reduce((t, x) => t + x.points, 0);
  const readMax = S.READING_MAX - passages.filter(x => !ok(x)).reduce((t, x) => t + (x.max || 0), 0);
  const readPts = readMax > 0 ? S.READING_WEIGHT * rd / readMax : 0;
  const bRaw = +(trialPts + ansPts + readPts).toFixed(2);
  /* Breathing trials switched off: Task 2 is scored out of the graph questions and reading only */
  const bMax = (S.breathingRan(session) ? S.BREATHING_MAX : S.BREATHING_MAX - 4) - graphAns.filter(a => !ok(a)).length - (readMax > 0 ? 0 : S.READING_WEIGHT);
  const anatomy = aMax > 0 ? S.util.roundHalf(5 * aRaw / aMax) : null;
  const breathing = bMax > 0 && S.task2Ran(session) ? S.util.roundHalf(5 * bRaw / bMax) : null;
  const total = anatomy == null || breathing == null ? null : anatomy + breathing;
  const lab = total == null ? [0, 'Not scored', null] : S.LABELS.find(l => total >= l[0]);
  return { anatomy_raw: aRaw, anatomy_max: aMax, anatomy, reading_raw: rd, reading_points: +readPts.toFixed(2), breathing_raw: bRaw, breathing_max: bMax, breathing, total, label: lab[1], label_clip: lab[2] };
};

S.newSession = function ({ quick } = {}) {
  const st = S.settings.get();
  const seq = st.nextSeq || 1;
  if (!quick) S.settings.save({ nextSeq: seq + 1 }); /* an evaluator test does not use up a student number */
  const code = quick ? `${st.deviceCode}-EVAL` : `${st.deviceCode}-${S.util.pad(seq, 3)}`;
  return {
    id: `${st.deviceCode}-${S.util.stamp()}-${S.util.rand4()}`,
    app_version: S.APP_VERSION,
    device: { code: st.deviceCode, label: st.deviceLabel, ua: navigator.userAgent, screen: `${screen.width}x${screen.height}` },
    mode: { pico: st.picoMode, vision: st.visionMode, breathing: st.breathingTask !== false, task2: st.testParts !== 'task1' },
    demo: false,
    started_at: new Date().toISOString(),
    ended_at: null,
    duration_s: null,
    student: { code, name: '', student_id: '', grade: '', class: '', age: '', prior: '' },
    consent: null,
    station: null,
    operator: { checklist: null, events: [] },
    t1: { items: [], build: null, qualified: false, highest_level: 2 },
    t2: { calib: {}, trials: [], graph: null, answers: [], servo: [] },
    scores: null,
    end: null,
    review: { valid: true, exclude_reason: '', hr_ref_bpm: null, placements_done: false, breaths_done: false, at: null },
    sync: { synced_at: null, hash: null, error: null },
    raw: { hr: [], belts: [], windows: [] }
  };
};

/* The Pico counts only when the breathing trials ran: with them switched off, a session with a live camera is real data */
S.task2Ran = s => !(s.mode && s.mode.task2 === false);
S.breathingRan = s => !(s.mode && (s.mode.breathing === false || s.mode.task2 === false));
/* Task 1 is not taken on a student's phone (questions only), so the camera setting does not matter there */
S.anatomyRan = s => !(s.mode && s.mode.anatomy === false);
S.isSimulated = s => !!(s.demo || (s.mode && ((s.mode.pico === 'sim' && S.breathingRan(s)) || (s.mode.vision === 'sim' && S.anatomyRan(s)))));

/* Flat rows, one table per kind. Names stay in Roster only. */
S.flatten = function (s) {
  const sc = s.scores || S.score(s);
  const dev = s.device || {};
  const base = { session_id: s.id, device_code: dev.code };
  const simulated = S.isSimulated(s);
  /* Placements come only from the camera AI, so they are real whenever the camera AI was live, even if the Pico was simulated */
  const simCam = !!(s.demo || (s.mode && s.mode.vision === 'sim'));
  const roster = [{ session_id: s.id, student_code: s.student.code, name: s.student.name, student_id: s.student.student_id, grade: s.student.grade, class: s.student.class }];
  const servo = (s.t2.servo || []).filter(Number.isFinite);
  const sessions = [{
    ...base, student_code: s.student.code, grade: s.student.grade, age: s.student.age, prior_study: s.student.prior,
    device_label: dev.label, pico_mode: s.mode.pico, vision_mode: s.mode.vision, breathing_task: S.breathingRan(s), anatomy_task: S.anatomyRan(s), task2_taken: S.task2Ran(s), student_phone: !!s.mode.phone, demo: !!s.demo, simulated,
    started_at: s.started_at, ended_at: s.ended_at, duration_s: s.duration_s,
    station_status: s.station && s.station.status, end_status: s.end && s.end.status, end_note: s.end && s.end.note,
    valid: s.review.valid !== false, exclude_reason: s.review.exclude_reason || '',
    anatomy_raw: sc.anatomy_raw, anatomy_score: sc.anatomy, breathing_raw: sc.breathing_raw, breathing_score: sc.breathing,
    total: sc.total, label: sc.label, highest_level: s.t1.highest_level, qualified_build: !!s.t1.qualified,
    parta_first_try: (s.t1.items || []).filter(i => i.result === 'first').length,
    parta_points: (s.t1.items || []).reduce((t, i) => t + (i.points || 0), 0),
    build_correct: s.t1.build && s.t1.build.pieces ? s.t1.build.pieces.filter(p => p.ai_verdict === 'correct').length : null,
    graph_source: s.t2.graph && s.t2.graph.source, graph_reason: s.t2.graph && s.t2.graph.reason,
    hr_rest_bpm: s.t2.calib && s.t2.calib.hr_mean != null ? +s.t2.calib.hr_mean.toFixed(1) : null,
    hr_ref_bpm: s.review.hr_ref_bpm,
    servo_latency_ms: servo.length ? +S.util.median(servo).toFixed(0) : null,
    app_version: s.app_version
  }];
  const placements = [];
  (s.t1.items || []).forEach(it => {
    it.attempts.forEach(at => placements.push({
      ...base, simulated: simCam, part: '1A', item_no: it.n, organ: it.organ, level: it.level, attempt: at.a,
      ai_verdict: at.ai_verdict, ai_error: at.error || '', ai_zone: at.seenZone || '', ai_class: at.seenCls || '', ai_conf: at.conf != null ? +at.conf.toFixed(3) : null,
      time_to_place_ms: at.place_ms != null ? Math.round(at.place_ms) : null, response_ms: at.response_ms != null ? Math.round(at.response_ms) : null,
      timeout: !!at.timeout, hint_used: at.a === 2, item_result: it.result, item_points: it.points,
      gt_verdict: at.gt || '', gt_source: at.gt_source || '', void: !!it.void, void_reason: it.void ? it.void.reason : '',
      operator_confirmed: !!at.operator_confirmed, ai_looks: at.diag ? at.diag.ai_looks : null, ai_self_corrected: !!it.ai_self_corrected,
      no_verdict_reason: at.timeout && at.diag ? S.noVerdictReason(at.diag) : ''
    }));
  });
  if (s.t1.build && s.t1.build.pieces) {
    s.t1.build.pieces.forEach((p, i) => placements.push({
      ...base, simulated: simCam, part: '1B', item_no: i + 1, organ: p.organ, level: '', attempt: 1,
      ai_verdict: p.ai_verdict, ai_error: '', ai_zone: p.organ, ai_class: p.seenCls || '', ai_conf: p.conf != null ? +p.conf.toFixed(3) : null,
      time_to_place_ms: null, response_ms: s.t1.build.response_ms != null ? Math.round(s.t1.build.response_ms) : null,
      timeout: !!s.t1.build.timeout, hint_used: false, item_result: p.ai_verdict, item_points: p.ai_verdict === 'correct' ? 1 : 0,
      gt_verdict: p.gt || '', gt_source: p.gt_source || '', void: !!s.t1.build.void, void_reason: s.t1.build.void ? s.t1.build.void.reason : ''
    }));
  }
  const trials = [], breaths = [];
  (s.t2.trials || []).forEach(tr => {
    trials.push({ ...base, simulated, trial_no: tr.n, command: tr.command, attempt: tr.attempt, valid_breaths: tr.valid, matched: tr.matched, pass: tr.pass, points: tr.points, hr_mean: tr.hr_mean != null ? +tr.hr_mean.toFixed(1) : null, hr_swing: tr.rsa != null ? +tr.rsa.toFixed(2) : null });
    tr.breaths.forEach(b => breaths.push({
      ...base, simulated, trial_no: tr.n, attempt: tr.attempt, command: tr.command, breath_no: b.b,
      ai_label: b.label, ai_conf: b.conf != null ? +b.conf.toFixed(3) : null, chest_amp: b.chest_amp, abd_amp: b.abd_amp,
      ratio: b.abd_amp && b.chest_amp ? +(b.abd_amp / b.chest_amp).toFixed(2) : null, rejected: !!b.rejected,
      latency_ms: b.latency_ms != null ? Math.round(b.latency_ms) : null, missing: !!b.missing,
      gt_label: b.gt || '', gt_source: b.gt_source || ''
    }));
  });
  const answers = (s.t2.answers || []).map(a => ({ ...base, simulated, qid: a.qid, choice: a.choice || '', correct_answer: a.correct_answer, correct: !!a.correct, time_ms: a.time_ms != null ? Math.round(a.time_ms) : null, graph_source: a.graph_source || '', void: !!a.void, void_reason: a.void ? a.void.reason : '' }));
  const events = (s.operator.events || []).map(e => ({ ...base, t: e.t, type: e.type, note: e.note || '' }));
  const rdg = s.t2.reading || { passages: [] };
  const reading = [];
  rdg.passages.forEach(x => x.answers.forEach(a => reading.push({
    ...base, simulated, student_key: s.student.key || '', grade: s.student.grade, passage_no: x.n, passage_id: x.id, level: x.level,
    q_no: a.q, question_id: a.id, difficulty: a.d, choice: a.choice == null ? '' : 'ABCD'[a.choice], correct: !!a.correct,
    changes: a.changes, time_ms: a.time_ms, first_ms: a.first_ms, ended: x.ended, passage_points: x.points, did_well: !!x.well, void: !!x.void, void_reason: x.void ? x.void.reason : '' })));
  const okP = rdg.passages.filter(x => !x.void);
  Object.assign(sessions[0], {
    student_key: s.student.key || '',
    reading_raw: okP.length ? okP.reduce((t, x) => t + x.points, 0) : null,
    reading_max_path: okP.length ? okP.reduce((t, x) => t + x.max, 0) : null,
    reading_correct: okP.length ? okP.reduce((t, x) => t + x.answers.filter(a => a.correct).length, 0) : null,
    reading_questions: okP.length * 5,
    reading_path: (rdg.path || []).join('>'), reading_moved_up: !!rdg.moved_up,
    graph_correct: (s.t2.answers || []).filter(a => String(a.qid).startsWith('B') && !a.void && a.correct).length,
    graph_questions: (s.t2.answers || []).filter(a => String(a.qid).startsWith('B') && !a.void).length,
    technical_voids: S.voidCount(s)
  });
  if (s.mode.quick) sessions[0].evaluator_test = true; /* only on these rows, so older sessions are not uploaded again */
  /* DR4: one row per SUS sentence */
  const sus = s.sus && s.sus.answers ? s.sus.answers.map((v, i) => ({ ...base, simulated, item: i + 1, statement: S.SUS[i], answer: v, positive: i % 2 === 0, void: !!s.sus.void, void_reason: s.sus.void ? s.sus.void.reason : '' })) : [];
  /* DR3: how long live rows took to be stored in the Sheet (tablet clock, from the event to the Sheet's reply) */
  const lv = (s.sync && s.sync.live_delays) || [];
  const U = S.util;
  Object.assign(sessions[0], {
    sus_score: s.sus && !s.sus.void ? s.sus.score : null,
    cloud_live_rows: lv.length,
    cloud_delay_median_ms: lv.length ? Math.round(U.median(lv)) : null,
    cloud_delay_p95_ms: lv.length ? Math.round(U.quantile(lv, 0.95)) : null,
    cloud_delay_max_ms: lv.length ? Math.round(Math.max(...lv)) : null,
    cloud_live_fails: (s.sync && s.sync.live_fails) || 0
  });
  const out = { Roster: roster, Sessions: sessions, Placements: placements, Trials: trials, Breaths: breaths, Answers: answers, Reading: reading, Events: events, Sensors: S.sensorRows(s, base, simulated), Usability: sus };
  /* DR3 completeness: the Sheet must end up with exactly this many rows for the session */
  sessions[0].records_total = Object.values(out).reduce((t, rows) => t + rows.length, 0);
  return out;
};

/* One row per second of Pico data: belt range and mean, heart rate and signal quality.
   t_s is test time (pauses removed); time is the clock time it maps to. */
S.sensorRows = function (s, base, simulated) {
  const raw = s.raw || {};
  const secs = new Map();
  const slot = t => { const k = Math.floor(t / 1000); if (!secs.has(k)) secs.set(k, { c: [], a: [], hr: [], q: [] }); return secs.get(k); };
  (raw.belts || []).forEach(b => { const x = slot(b.t); x.c.push(b.chest); x.a.push(b.abd); });
  (raw.hr || []).forEach(h => { const x = slot(h.t); if (h.bpm > 0) x.hr.push(h.bpm); x.q.push(h.q); });
  const t0 = s.started_at ? new Date(s.started_at).getTime() : null;
  const mean = v => v.length ? v.reduce((a, b) => a + b, 0) / v.length : null;
  const f = v => (v == null ? null : +v.toFixed(1));
  return [...secs.keys()].sort((a, b) => a - b).map(k => {
    const x = secs.get(k);
    return {
      ...base, simulated, t_s: k, time: t0 != null ? new Date(t0 + k * 1000).toISOString() : '',
      chest_min: x.c.length ? f(Math.min(...x.c)) : null, chest_max: x.c.length ? f(Math.max(...x.c)) : null, chest_mean: f(mean(x.c)),
      abd_min: x.a.length ? f(Math.min(...x.a)) : null, abd_max: x.a.length ? f(Math.max(...x.a)) : null, abd_mean: f(mean(x.a)),
      hr_bpm: f(mean(x.hr)), hr_q: x.q.length ? +mean(x.q).toFixed(2) : null, belt_samples: x.c.length
    };
  });
};

S.flattenAll = function (list) {
  const out = { Sessions: [], Placements: [], Trials: [], Breaths: [], Answers: [], Reading: [], Events: [], Sensors: [], Usability: [] };
  list.forEach(s => {
    const f = S.flatten(s);
    Object.keys(out).forEach(k => out[k].push(...f[k]));
  });
  return out;
};

/* Why a try ended with no verdict, in words, from the counts kept while waiting */
S.noVerdictReason = d => {
  if (!d) return '';
  if (!d.model) return 'AI model not loaded';
  if (d.ai_error) return 'AI error: ' + d.ai_error;
  if (d.ai_looks === 0) return 'the AI never looked at the board';
  const parts = [['markers', 'corner markers covered'], ['hand', 'hand seen on the board'], ['moving', 'board not still'], ['unchanged', 'nothing new placed'], ['nothing', 'no piece seen in the zones'], ['checking', 'double-checking a wrong or unsure reading']];
  const [k, label] = parts.reduce((a, b) => (d[b[0]] || 0) > (d[a[0]] || 0) ? b : a);
  return d.polls ? `${label} (${Math.round(100 * (d[k] || 0) / d.polls)}% of the time)` : '';
};

/* How many parts of a session were marked "technical problem" */
S.voidCount = s => (s.t1.items || []).filter(i => i.void).length + (s.t1.build && s.t1.build.void ? 1 : 0)
  + (s.t2.answers || []).filter(a => a.void).length + ((s.t2.reading && s.t2.reading.passages) || []).filter(x => x.void).length + (s.sus && s.sus.void ? 1 : 0);

S.reviewStatus = function (s) {
  const pl = [];
  (s.t1.items || []).filter(it => !it.void).forEach(it => it.attempts.forEach(a => pl.push(a)));
  if (s.t1.build && s.t1.build.pieces && !s.t1.build.void) pl.push(...s.t1.build.pieces);
  const br = [];
  (s.t2.trials || []).forEach(t => t.breaths.forEach(b => { if (!b.missing) br.push(b); }));
  const done = x => x.gt && x.gt_source === 'recorder';
  return {
    placements: [pl.filter(done).length, pl.length],
    breaths: [br.filter(done).length, br.length],
    hr: s.review.hr_ref_bpm != null && s.review.hr_ref_bpm !== ''
  };
};

/* Prep (practice) attempts: one row per question, linked to the test only through the student key */
S.flattenPrep = function (r) {
  return { Prep: r.answers.map(a => ({
    session_id: r.id, student_key: r.student_key, grade: r.grade, device_code: r.device_code, demo: !!r.demo,
    passage_id: r.passage_id, level: r.level, started_at: r.started_at, finished_at: r.finished_at, ended: r.ended,
    q_no: a.q, question_id: a.id, difficulty: a.d, choice: a.choice == null ? '' : 'ABCD'[a.choice], correct: !!a.correct, time_ms: a.time_ms,
    score: r.score, wrong_count: r.answers.filter(x => !x.correct).length,
    looked_again: !!(r.review && r.review.looks && r.review.looks.some(l => l.q === a.q)),
    look_ms: r.review && r.review.looks ? r.review.looks.filter(l => l.q === a.q).reduce((t, l) => t + l.ms, 0) : 0,
    review_ms: r.review ? r.review.ms : 0, self_report: r.review ? r.review.self_report || '' : ''
  })) };
};
S.studentKey = async id => (await S.util.sha256('little-lungs:' + String(id).trim().toLowerCase())).slice(0, 12);
