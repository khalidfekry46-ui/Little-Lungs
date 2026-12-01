/**
 * Little Lungs: Smart Anatomy Test. Cloud receiver for Google Sheets.
 *
 * Setup (once):
 * 1. Create a new Google Sheet. Open Extensions > Apps Script. Paste this whole file.
 * 2. Project Settings > Script properties > Add property: SYNC_KEY = any secret word.
 *    Type the same word in the app under Settings > Sync key.
 * 3. Deploy > New deployment > Web app. Execute as: Me. Who has access: Anyone.
 * 4. Copy the web app URL (ends in /exec) into the app under Settings > Cloud link.
 * After editing this file, use Deploy > Manage deployments > Edit > New version.
 *
 * Each full upload replaces that session's rows, so re-uploading after ground truth is added never duplicates data.
 * During a session the app also sends 'live' uploads every 10 s: Roster and Sessions rows are replaced,
 * other rows (including one Sensors row per second) are appended. The full upload at the end tidies everything.
 */

var TABS = ['Roster', 'Sessions', 'Placements', 'Trials', 'Breaths', 'Answers', 'Reading', 'Prep', 'Events', 'Sensors', 'Usability', 'Recorder', 'Belt'];
/* Belt: one row per cued breath (belly or chest) of the breathing-belt test, session results repeated on each row, (belt/ page on the laptop), keyed by its session_id (BT-...) */
/* Recorder: one row per student from the recorder's phone page (recorder/), keyed by its own session_id (REC-...) */
var PHOTO_FOLDER = 'Anatomy Station board photos';

/* Student phones (quiz/ page) use a second key, SUBMIT_KEY, that can only add a finished phone session
   (session id starting with PH) to the tabs below. It cannot read, delete or change anything else. */
var PHONE_TABS = ['Roster', 'Sessions', 'Answers', 'Reading', 'Events', 'Usability'];

function doPost(e) {
  var lock = LockService.getScriptLock();
  if (!lock.tryLock(28000)) return json({ ok: false, error: 'Busy, try again' }); /* many phones at once: they retry */
  try {
    var body = JSON.parse(e.postData.contents);
    if (!keyOk(body.key)) {
      if (!submitKeyOk(body.key)) return json({ ok: false, error: 'Wrong sync key' });
      if (body.type || !body.session_id || String(body.session_id).indexOf('PH') !== 0 || !body.tables) return json({ ok: false, error: 'Not allowed with the student key' });
      var sb = SpreadsheetApp.getActiveSpreadsheet();
      PHONE_TABS.forEach(function (name) { if (body.tables[name]) upsert(sb, name, body.session_id, body.tables[name]); });
      return json({ ok: true, session_id: body.session_id });
    }
    if (body.type === 'photo') return json(savePhoto(body));
    if (body.type === 'delete') {
      var book = SpreadsheetApp.getActiveSpreadsheet();
      TABS.forEach(function (name) { if (book.getSheetByName(name)) upsert(book, name, body.session_id, []); });
      return json({ ok: true, deleted: body.session_id });
    }
    if (body.type === 'live') {
      if (!body.session_id) return json({ ok: false, error: 'Missing session id' });
      var bk = SpreadsheetApp.getActiveSpreadsheet();
      TABS.forEach(function (name) {
        if (body.replace && body.replace[name]) upsert(bk, name, body.session_id, body.replace[name]);
        if (body.append && body.append[name] && body.append[name].length) appendRows(bk, name, body.append[name]);
      });
      return json({ ok: true, session_id: body.session_id, live: true });
    }
    if (!body.session_id || !body.tables) return json({ ok: false, error: 'Missing session data' });
    var ss = SpreadsheetApp.getActiveSpreadsheet();
    TABS.forEach(function (name) {
      if (body.tables[name]) upsert(ss, name, body.session_id, body.tables[name]);
    });
    return json({ ok: true, session_id: body.session_id });
  } catch (err) {
    return json({ ok: false, error: String(err) });
  } finally {
    lock.releaseLock();
  }
}

function doGet(e) {
  var p = (e && e.parameter) || {};
  if (p.action === 'ping') { var good = keyOk(p.key) || submitKeyOk(p.key); return json({ ok: good, error: good ? '' : 'Wrong sync key', message: 'Anatomy Station sync is running' }); }
  if (p.action !== 'export') return json({ ok: true, message: 'Anatomy Station sync is running' });
  if (!keyOk(p.key)) return json({ ok: false, error: 'Wrong sync key' });
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var tables = {};
  TABS.forEach(function (name) {
    if (name === 'Roster') return; /* names never leave the Sheet */
    var sh = ss.getSheetByName(name);
    if (!sh || sh.getLastRow() < 2) { tables[name] = []; return; }
    var values = sh.getRange(1, 1, sh.getLastRow(), sh.getLastColumn()).getValues();
    var header = values.shift();
    tables[name] = values.map(function (row) {
      var o = {};
      header.forEach(function (k, i) { if (!(name === 'Recorder' && k === 'name')) o[k] = row[i]; });
      return o;
    });
  });
  return json({ ok: true, tables: tables });
}

function submitKeyOk(k) {
  var key = PropertiesService.getScriptProperties().getProperty('SUBMIT_KEY');
  return !!key && k === key;
}

function keyOk(k) {
  var key = PropertiesService.getScriptProperties().getProperty('SYNC_KEY');
  return !key || k === key;
}

/* Make sure the tab exists and its header row has every column used by these rows */
function prepare(ss, name, rows) {
  var sh = ss.getSheetByName(name) || ss.insertSheet(name);
  var header = sh.getLastRow() > 0 ? sh.getRange(1, 1, 1, sh.getLastColumn()).getValues()[0].filter(String) : [];
  rows.forEach(function (r) {
    Object.keys(r).forEach(function (k) { if (header.indexOf(k) < 0) header.push(k); });
  });
  if (header.length) {
    sh.getRange(1, 1, 1, header.length).setValues([header]);
    sh.setFrozenRows(1);
  }
  return { sh: sh, header: header };
}

function upsert(ss, name, sid, rows) {
  var p = prepare(ss, name, rows), sh = p.sh, header = p.header;
  if (!header.length) return;
  var col = header.indexOf('session_id') + 1;
  var last = sh.getLastRow();
  if (last > 1 && col > 0) {
    /* delete this session's rows in blocks (one call per run of neighbouring rows, not per row) */
    var ids = sh.getRange(2, col, last - 1, 1).getValues();
    var i = ids.length - 1;
    while (i >= 0) {
      if (String(ids[i][0]) !== String(sid)) { i--; continue; }
      var end = i;
      while (i >= 0 && String(ids[i][0]) === String(sid)) i--;
      sh.deleteRows(i + 3, end - i);
    }
  }
  writeRows(sh, header, rows);
}

function appendRows(ss, name, rows) {
  var p = prepare(ss, name, rows);
  if (p.header.length) writeRows(p.sh, p.header, rows);
}

function writeRows(sh, header, rows) {
  if (!rows.length) return;
  var values = rows.map(function (r) {
    return header.map(function (k) {
      var v = r[k];
      if (v === undefined || v === null) return '';
      return typeof v === 'object' ? JSON.stringify(v) : v;
    });
  });
  sh.getRange(sh.getLastRow() + 1, 1, values.length, header.length).setValues(values);
}

function savePhoto(b) {
  var it = DriveApp.getFoldersByName(PHOTO_FOLDER);
  var folder = it.hasNext() ? it.next() : DriveApp.createFolder(PHOTO_FOLDER);
  var blob = Utilities.newBlob(Utilities.base64Decode(b.data), b.mime || 'image/jpeg', b.name);
  folder.createFile(blob);
  return { ok: true, name: b.name };
}

function json(o) {
  return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
}
