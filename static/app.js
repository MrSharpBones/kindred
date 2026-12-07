'use strict';

const VAD_BASE = 'https://cdn.jsdelivr.net/npm/@ricky0123/vad-web@0.0.31/dist/';
const ORT_BASE = 'https://cdn.jsdelivr.net/npm/onnxruntime-web@1.22.0/dist/';

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const sleep = ms => new Promise(r => setTimeout(r, ms));
const stripMd = t => String(t ?? '').replace(/\*+/g, '').replace(/(\p{L}+)\/[ao](s?)(?!\p{L})/gu, '$1$2')
  .replace(/(\p{L}+)(?:·e|\(e\))(s?)(?!\p{L})/gu, '$1$2')  // content·e, content(e)
  .replace(/,?\s*\[[^\]\n]{1,40}\]/g, '');  // a stray "[nombre]" placeholder

async function api(path, body) {
  const opts = body === undefined ? {} : {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
  };
  const r = await fetch(path, opts);
  if (!r.ok) {
    let msg = r.statusText;
    try { msg = (await r.json()).detail || msg; } catch { /* not json */ }
    throw new Error(msg);
  }
  return r.json();
}

// ── State ────────────────────────────────────────────────────────────────────

const S = {
  opts: null,
  settings: Object.assign(
    { name: '', gender: null, character: null, level: null, scenario: null, voice: null, rate: '+0%', pauseMs: 1800, bargeIn: false, micId: '',
      length: 'normal',    // how much the person says each turn: corta, normal, larga
      topic: '',           // what you wrote for 'Your own topic'
      lang: null,          // the language you practise (the person's)
      native: null,        // your own language: corrections and translations come in it
      uiMode: 'native',    // the app's interface: 'native' (your language) or 'target'
      charByLang: {} },    // the last person you picked in each language
    JSON.parse(localStorage.getItem('elena.settings') || '{}'),
  ),
  ready: false,
  started: false,       // a conversation is running
  session: null,        // { id, started }
  history: [],          // [{role, content}]
  corrections: [],
  corrPromises: [],
  vad: null,
  micOn: false,
  hearing: false,       // VAD says the user is speaking right now
  ignoreSpeech: false,  // this speech began while Elena talked (no barge-in): drop it
  ducked: false,
  pending: 0,           // utterances being transcribed
  open: null,           // { bubble, context }: your last words sounded unfinished, waiting for more
  graceTimer: null,
  chain: Promise.resolve(),
  turn: null,           // Elena's reply in progress
};
const saveSettings = () => localStorage.setItem('elena.settings', JSON.stringify(S.settings));

// ── Audio playback queue ─────────────────────────────────────────────────────

class Speaker {
  constructor() {
    this.audio = new Audio();
    this.queue = [];
    this.busy = false;
    this.held = false;
    this.gen = 0;
    this.waiters = [];
    this._end = null;
  }
  get active() { return this.busy || this.queue.length > 0; }
  enqueue(urlPromise, onStart) {
    urlPromise.catch(() => {});  // handled when played
    this.queue.push({ urlPromise, onStart });
    if (!this.busy) this._run();
    refresh();
  }
  async _run() {
    const gen = this.gen;
    this.busy = true;
    while (this.queue.length && gen === this.gen) {
      const item = this.queue.shift();
      let url = null;
      try { url = await item.urlPromise; } catch (e) { toast('Sin voz: ' + e.message); }
      while (this.held && gen === this.gen) await sleep(80);
      if (gen !== this.gen) return;
      if (!url) continue;
      item.onStart?.();
      this.audio.src = url;
      await new Promise(res => {
        this._end = res;
        this.audio.onended = res;
        this.audio.onerror = res;
        this.audio.play().catch(res);
      });
    }
    if (gen === this.gen) this._idle();
  }
  _idle() {
    this.busy = false;
    this.waiters.splice(0).forEach(f => f());
    refresh();
  }
  whenIdle() { return this.active ? new Promise(r => this.waiters.push(r)) : Promise.resolve(); }
  stop() {
    this.gen++;
    this.queue = [];
    this.held = false;
    this.audio.pause();
    this._end?.();
    this._idle();
  }
  hold() { this.held = true; if (!this.audio.paused) this.audio.pause(); }
  release() {
    this.held = false;
    if (this.busy && this.audio.paused && this.audio.src && !this.audio.ended) this.audio.play().catch(() => {});
  }
}
const speaker = new Speaker();

function ttsUrl(text, rate = S.settings.rate) {
  // each character's own pitch and pace, on top of your chosen speed
  const p = person();
  const pct = Math.max(-50, Math.min(50, parseInt(rate, 10) + (p?.pace || 0)));
  return fetch('/api/tts', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text, voice: S.settings.voice, rate: `${pct >= 0 ? '+' : ''}${pct}%`, pitch: p?.pitch || '+0Hz' }),
  }).then(async r => {
    if (r.status === 204) return null;
    if (!r.ok) throw new Error((await r.text()) || r.statusText);
    return URL.createObjectURL(await r.blob());
  });
}

// ── Phase display ────────────────────────────────────────────────────────────

const person = (id = S.settings.character) => S.chars?.find(c => c.id === id) || S.chars?.[0];
const who = (id) => person(id)?.short || '';
// the language you practise, and its details from the server
const target = () => person()?.lang || S.settings.lang || 'es';
const langInfo = (code = target()) => S.opts?.languages.find(l => l.code === code);
// the interface: your own language (if it's one the app is translated into) or the one you practise
function uiLang() {
  const want = S.settings.uiMode === 'target' ? S.settings.lang : S.settings.native;
  return STRINGS[want] ? want : 'en';
}
const statusText = (st, k) => t('status.' + st[k + '_code'], { arg: st[k + '_arg'] ?? '' });
const elenaTalking = () => !!(S.turn?.speaking || speaker.active);

function refresh() {
  let p;
  if (!S.started) p = 'idle';
  else if (S.hearing) p = 'hearing';
  else if (S.pending > 0) p = 'transcribing';
  else if (S.turn && !S.turn.speaking) p = 'thinking';
  else if (elenaTalking()) p = 'speaking';
  else if (S.open && S.micOn) p = 'waiting';
  else if (S.micOn) p = 'listening';
  else p = 'off';
  document.body.dataset.phase = p;
  $('#phase').textContent = t('phases.' + p, { who: who() });
  $('#btnReview').disabled = !S.started || !S.history.some(m => m.role === 'user');
}

// ── Voice activity detection ─────────────────────────────────────────────────

// Diagnostics go to logs/client.log on the server.
function log(event, data = {}) {
  console.log('[elena]', event, data);
  fetch('/api/log', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ event, ...data }),
  }).catch(() => {});
}
window.addEventListener('error', e => log('error', { msg: e.message, src: e.filename, line: e.lineno }));
window.addEventListener('unhandledrejection', e => log('rejection', { msg: String(e.reason?.message || e.reason) }));

// Microphone stream (with device choice) and a level meter on it.
const M = { analyser: null, src: null, buf: null, peak: 0, since: 0, warned: false, heard: false };

async function getMicStream() {
  const base = { channelCount: 1, echoCancellation: true, autoGainControl: true, noiseSuppression: true };
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({
      audio: S.settings.micId ? { ...base, deviceId: { exact: S.settings.micId } } : base,
    });
  } catch (e) {
    if (!S.settings.micId || e.name === 'NotAllowedError') throw e;
    log('mic-fallback', { error: e.name });  // chosen device gone: use the default
    S.settings.micId = ''; saveSettings();
    stream = await navigator.mediaDevices.getUserMedia({ audio: base });
  }
  const track = stream.getAudioTracks()[0];
  log('mic-open', { label: track?.label, muted: track?.muted, state: track?.readyState, ctx: S.ctx?.state });
  track?.addEventListener('mute', () => log('mic-track-muted', { label: track.label }));
  track?.addEventListener('ended', () => log('mic-track-ended', { label: track.label }));
  attachMeter(stream);
  listMics();
  return stream;
}

function releaseMicStream(stream) {
  stream.getTracks().forEach(t => t.stop());
  M.src?.disconnect(); M.src = null;
  document.body.classList.remove('mic-live');
}

function attachMeter(stream) {
  M.src?.disconnect();
  if (!M.analyser) { M.analyser = S.ctx.createAnalyser(); M.analyser.fftSize = 1024; M.buf = new Float32Array(1024); }
  M.src = S.ctx.createMediaStreamSource(stream);
  M.src.connect(M.analyser);
  M.peak = 0; M.since = performance.now(); M.warned = false; M.heard = false;
  $('#meter').classList.remove('dead');
  document.body.classList.add('mic-live');
}

function meterLoop() {
  if (M.src && S.micOn) {
    M.analyser.getFloatTimeDomainData(M.buf);
    let sum = 0, pk = 0;
    for (const v of M.buf) { sum += v * v; pk = Math.max(pk, Math.abs(v)); }
    const rms = Math.sqrt(sum / M.buf.length);
    $('#meter i').style.width = Math.min(100, Math.sqrt(rms) * 220).toFixed(0) + '%';
    M.peak = Math.max(M.peak, pk);
    // A muted or blocked microphone sends pure digital silence, so 5 s of it is enough
    // to warn. Phones' noise suppression makes a quiet room almost as silent, though,
    // so a merely very quiet signal only counts after 15 s with no speech heard at all.
    const open = performance.now() - M.since;
    if (!M.warned && open > 5000) {
      const silent = M.peak < 1e-5 || (open > 15000 && M.peak < 0.001 && !M.heard);
      if (silent) {
        $('#meter').classList.add('dead');
        log('mic-silent', { label: M.src.mediaStream.getAudioTracks()[0]?.label, peak: M.peak, after: Math.round(open) });
        toast(t(S.opts?.on_phone ? 'micSilentPhone' : 'micSilent'), 9000);
      }
      if (silent || open > 15000 || M.heard) M.warned = true;
    }
  }
  requestAnimationFrame(meterLoop);
}
requestAnimationFrame(meterLoop);

async function listMics() {
  try {
    const devs = (await navigator.mediaDevices.enumerateDevices()).filter(d => d.kind === 'audioinput' && d.deviceId !== 'default' && d.deviceId !== 'communications');
    for (const sel of [$('#mic'), $('#micPick')]) {  // the bar's picker and the start screen's
      sel.innerHTML = `<option value="">${esc(t('micDefault'))}</option>`
        + devs.map((d, i) => `<option value="${esc(d.deviceId)}">${esc(d.label || t('micN', { n: i + 1 }))}</option>`).join('');
      sel.value = devs.some(d => d.deviceId === S.settings.micId) ? S.settings.micId : '';
    }
  } catch (e) { log('enumerate-failed', { msg: e.message }); }
}

// ── Microphone test (start screen) ───────────────────────────────────────────
// Opens the microphone for a few seconds and says in plain words whether it hears you,
// and if not, what's most likely wrong.
const MT = { stream: null, src: null, an: null, buf: null, raf: 0, state: 'idle', voiced: 0, peak: 0, t0: 0 };

function renderMicTest() {
  const btn = MT.state === 'listening' ? 'micTestStop' : MT.state === 'idle' ? 'micTest' : 'micTestAgain';
  $('#btnMicTest').textContent = t(btn);
  $('#micTestMsg').textContent = t('micTest_' + MT.state);
  $('#micTest').className = 'mictest ' + MT.state;
}

function stopMicTest(state) {
  cancelAnimationFrame(MT.raf);
  MT.src?.disconnect(); MT.src = null;
  MT.stream?.getTracks().forEach(tr => tr.stop()); MT.stream = null;
  $('#micTest .mt-meter i').style.width = '0';
  if (state) MT.state = state;
  renderMicTest();
}

async function micTest() {
  if (MT.state === 'listening') { stopMicTest(MT.voiced > 8 ? 'heard' : 'idle'); return; }
  // created inside the click, like the conversation's, so autoplay rules don't suspend it
  S.ctx ??= new AudioContext();
  S.ctx.resume().catch(() => {});
  const base = { channelCount: 1, echoCancellation: true, autoGainControl: true, noiseSuppression: true };
  try {
    MT.stream = await navigator.mediaDevices.getUserMedia({
      audio: S.settings.micId ? { ...base, deviceId: { exact: S.settings.micId } } : base,
    });
  } catch (e) {
    log('mictest-failed', { error: e.name, msg: e.message });
    const blocked = e.name === 'NotAllowedError' || e.name === 'SecurityError';
    stopMicTest(blocked ? (/system/i.test(e.message) ? 'blockedSystem' : 'blocked')
      : e.name === 'NotFoundError' || e.name === 'OverconstrainedError' ? 'none'
      : e.name === 'NotReadableError' ? 'busy' : 'failed');
    return;
  }
  listMics();  // the microphones' names only show once permission is given
  if (!MT.an) { MT.an = S.ctx.createAnalyser(); MT.an.fftSize = 1024; MT.buf = new Float32Array(1024); }
  MT.src = S.ctx.createMediaStreamSource(MT.stream);
  MT.src.connect(MT.an);
  Object.assign(MT, { state: 'listening', voiced: 0, peak: 0, t0: performance.now() });
  renderMicTest();
  const finish = state => { log('mictest-result', { state, peak: MT.peak, voiced: MT.voiced }); stopMicTest(state); };
  const tick = () => {
    MT.an.getFloatTimeDomainData(MT.buf);
    let sum = 0, pk = 0;
    for (const v of MT.buf) { sum += v * v; pk = Math.max(pk, Math.abs(v)); }
    const rms = Math.sqrt(sum / MT.buf.length);
    MT.peak = Math.max(MT.peak, pk);
    if (rms > 0.02) MT.voiced++;  // a frame at speaking level
    $('#micTest .mt-meter i').style.width = Math.min(100, Math.sqrt(rms) * 220).toFixed(0) + '%';
    const elapsed = performance.now() - MT.t0;
    if (MT.voiced > 20 && elapsed > 2500) return finish('heard');  // about a third of a second of speech
    if (elapsed > 8000) return finish(MT.peak < 0.001 ? 'silent' : MT.voiced > 8 ? 'heard' : 'quiet');
    MT.raf = requestAnimationFrame(tick);
  };
  MT.raf = requestAnimationFrame(tick);
}

async function initVad() {
  S.vad = await vad.MicVAD.new({
    model: 'v5',
    baseAssetPath: VAD_BASE,
    onnxWASMBasePath: ORT_BASE,
    audioContext: S.ctx,
    getStream: getMicStream,
    resumeStream: () => getMicStream(),
    pauseStream: async s => releaseMicStream(s),
    positiveSpeechThreshold: 0.5,
    negativeSpeechThreshold: 0.35,
    minSpeechMs: 250,
    preSpeechPadMs: 300,
    redemptionMs: S.settings.pauseMs,
    startOnLoad: false,
    onFrameProcessed: p => $('#orb').style.setProperty('--lvl', (p?.isSpeech ?? 0).toFixed(2)),
    onSpeechStart,
    onSpeechRealStart,
    onVADMisfire,
    onSpeechEnd,
  });
}

function onSpeechStart() {
  M.heard = true;  // the microphone works (see meterLoop)
  if (!S.started) return;
  if (elenaTalking() && !S.settings.bargeIn) { S.ignoreSpeech = true; return; }
  S.ignoreSpeech = false;
  S.hearing = true;
  if (S.graceTimer) { clearTimeout(S.graceTimer); S.graceTimer = null; }  // you're continuing
  refresh();
}

function onSpeechRealStart() {
  if (S.ignoreSpeech || !S.started) return;
  if (elenaTalking()) { speaker.hold(); S.ducked = true; }  // pause Elena while you talk
}

function onVADMisfire() {
  if (S.ignoreSpeech) { S.ignoreSpeech = false; return; }
  S.hearing = false;
  if (S.ducked) { S.ducked = false; speaker.release(); }  // false alarm: let her continue
  if (S.open && !S.graceTimer && !S.pending) startGrace();
  refresh();
  maybeReply();
}

function onSpeechEnd(audio) {
  const ignored = S.ignoreSpeech;
  S.ignoreSpeech = false;
  S.hearing = false;
  S.ducked = false;
  if (ignored || !S.started) { refresh(); return; }
  handleAudio(audio);
}

async function setMic(on) {
  if (!S.vad) return;
  try {
    if (on && S.vad.initializationState === 'errored') {
      // a failed first attempt (e.g. permission prompt dismissed) leaves the VAD dead: rebuild it
      try { await S.vad.destroy(); } catch { /* already broken */ }
      S.vad = null;
      await initVad();
    }
    if (on && S.ctx.state !== 'running') await S.ctx.resume();
    if (on && !S.micOn) await S.vad.start();
    if (!on && S.micOn) await S.vad.pause();
    S.micOn = on;
  } catch (e) {
    S.micOn = false;
    log('mic-failed', { name: e.name, msg: e.message });
    toast(t('micFailed', { msg: e.message }), 6000);
  }
  S.hearing = false;
  refresh();
}

// ── Conversation flow ────────────────────────────────────────────────────────

function handleAudio(audio) {
  if (S.turn) interruptElena();
  const bubble = addUserMessage(null);
  S.pending++;
  refresh();
  const request = fetch('/api/transcribe?lang=' + encodeURIComponent(target()), { method: 'POST', body: audio })
    .then(async r => {
      if (!r.ok) {
        let msg = r.statusText;
        try { msg = (await r.json()).detail || msg; } catch { /* not json */ }
        throw new Error(msg);
      }
      return r.json();
    });
  request.catch(() => {});
  S.chain = S.chain.then(async () => {
    let text = '';
    try { text = (await request).text; } catch (e) { toast(t('transcribeError', { msg: e.message })); }
    S.pending--;
    if (!text) {
      bubble.remove();
      if (S.open && !S.graceTimer && !S.hearing) startGrace();  // that was just noise
    } else commitUser(text, bubble, true);
    refresh();
    maybeReply();
  });
}

function sendTyped(text) {
  if (!S.started || !text.trim()) return;
  if (S.turn) interruptElena();
  S.chain = S.chain.then(() => {
    commitUser(text.trim(), addUserMessage(text.trim()), false);
    maybeReply();
  });
}

// Words a sentence doesn't normally end on, per language (from langs/<code>.py): if you
// stop after one, you're probably still thinking ("Ayer fui al mercado y…"), so they wait.
const danglingSets = {};
function dangling() {
  const code = target();
  return danglingSets[code] ??= new Set(((langInfo(code)?.dangling || '') + ' um uh umm').split(/\s+/));
}

function seemsUnfinished(text) {
  const t = text.trim();
  if (!t) return false;
  if (/(\.\.\.|…|,|;|:|-|—)$/.test(t)) return true;  // trailing off
  if (/[?!]$/.test(t)) return false;
  // keep accents: "sé", "tú", "él", "qué" are fine endings; "se", "tu", "el", "que" are not
  const last = t.toLowerCase().normalize('NFC').replace(/[^\p{L}\s]/gu, ' ').trim().split(/\s+/).at(-1);
  return dangling().has(last);
}

function startGrace() {
  clearTimeout(S.graceTimer);
  const ms = Math.max(2500, S.settings.pauseMs * 1.4);
  S.graceTimer = setTimeout(closeOpen, ms);
  refresh();
}

// Your (possibly multi-part) message is complete: check it and let Elena answer.
function closeOpen(reply = true) {
  clearTimeout(S.graceTimer);
  S.graceTimer = null;
  const o = S.open;
  S.open = null;
  if (o && S.history.at(-1)?.role === 'user') requestCorrection(S.history.at(-1).content, o.context, o.bubble);
  refresh();
  if (reply) maybeReply();
}

function commitUser(text, bubble, spoken) {
  let full = text;
  if (S.open && S.history.at(-1)?.role === 'user') {
    // continuation of an unfinished message: join it to the previous bubble
    const prev = S.history.at(-1);
    full = prev.content = prev.content.replace(/(\.\.\.|…)$/, '').trim() + ' ' + text;
    bubble.remove();
    bubble = S.open.bubble;
    $('.text', bubble).textContent = full;
  } else {
    $('.text', bubble).textContent = text;
    const context = [...S.history].reverse().find(m => m.role === 'assistant')?.content || '';
    S.history.push({ role: 'user', content: text });
    S.open = { bubble, context };
  }
  clearTimeout(S.graceTimer);
  S.graceTimer = null;
  if (spoken && seemsUnfinished(full)) {
    if (!S.hearing) startGrace();  // else onSpeechEnd brings the rest
  } else closeOpen(false);
  saveSession();
}

function maybeReply() {
  // never answer while you're still talking or might be about to continue
  if (S.pending > 0 || S.turn || !S.started || S.hearing || S.open) return;
  if (S.history.at(-1)?.role === 'user') startReply();
}

async function startReply() {
  const turn = {
    ctrl: new AbortController(), text: '', speaking: false, committed: false,
    el: addAssistantMessage(), audio: [],
  };
  S.turn = turn;
  refresh();
  try {
    const res = await fetch('/api/chat', {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, signal: turn.ctrl.signal,
      body: JSON.stringify({ history: S.history, settings: S.settings, session: S.session?.id }),
    });
    if (!res.ok) throw new Error(res.statusText);
    const reader = res.body.getReader();
    const dec = new TextDecoder();
    let buf = '';
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      buf += dec.decode(value, { stream: true });
      let i;
      while ((i = buf.indexOf('\n\n')) >= 0) {
        const raw = buf.slice(0, i);
        buf = buf.slice(i + 2);
        if (!raw.startsWith('data: ')) continue;
        const ev = JSON.parse(raw.slice(6));
        if (ev.type === 'delta') {
          turn.text += ev.text;
          $('.text', turn.el).textContent = stripMd(turn.text);
          scrollChat();
        } else if (ev.type === 'sentence') {
          const p = ttsUrl(ev.text);
          turn.audio.push(p);
          speaker.enqueue(p, () => {
            if (S.turn !== turn) return;
            turn.speaking = true;
            turn.el.classList.add('speaking');
            refresh();
          });
        } else if (ev.type === 'done') {
          turn.text = ev.text || turn.text;
        } else if (ev.type === 'error') {
          throw Object.assign(new Error(ev.text), { retry: !!ev.retry });
        }
      }
    }
    finalizeAssistant(turn);
    await speaker.whenIdle();
  } catch (e) {
    if (e.name !== 'AbortError' && S.turn === turn) {
      if (!turn.committed) turn.el.remove();
      if (e.retry || e instanceof TypeError) {  // model restarting, or the server briefly unreachable
        S.turn = null;
        retryWhenBack();
        return;
      }
      toast(t('modelError', { msg: e.message }));
    }
  } finally {
    turn.el.classList.remove('speaking');
    if (S.turn === turn) { S.turn = null; refresh(); }
  }
}

// LM Studio went away: wait for the server to bring the model back, then answer.
let retrying = false;
async function retryWhenBack() {
  if (retrying) return;
  retrying = true;
  toast(t('lostModel', { who: who() }), 8000);
  try {
    for (let i = 0; i < 120; i++) {  // up to ~4 minutes
      $('#phase').textContent = t('reconnecting');
      await sleep(2000);
      let st = null;
      try { st = await api('/api/status'); } catch { /* server busy */ }
      if (st?.llm === 'ready') {
        toast(t('backAgain'), 2500);
        refresh();
        if (S.started && !S.turn && S.history.at(-1)?.role === 'user') startReply();
        return;
      }
      if (st?.llm === 'error') $('#phase').textContent = statusText(st, 'llm');
    }
    toast(t('cantRestart'), 10000);
  } finally {
    retrying = false;
    refresh();
  }
}

function finalizeAssistant(turn) {
  if (turn.committed) return;
  turn.committed = true;
  turn.text = stripMd(turn.text);
  if (!turn.text.trim()) { turn.el.remove(); return; }
  S.history.push({ role: 'assistant', content: turn.text.trim() });
  renderAssistant(turn.el, turn.text.trim(), turn.audio);
  saveSession();
}

function interruptElena() {
  const t = S.turn;
  if (!t) return;
  S.turn = null;
  t.ctrl.abort();
  speaker.stop();
  t.el.classList.remove('speaking');
  if (!t.committed) {
    // Keep what she already started saying; drop a reply she never voiced.
    if (t.speaking && t.text.trim()) { t.text = t.text.trim() + ' …'; finalizeAssistant(t); }
    else { t.committed = true; t.el.remove(); }
  }
  refresh();
}

// ── Messages ─────────────────────────────────────────────────────────────────

function scrollChat() { const m = $('#messages'); m.scrollTop = m.scrollHeight; }

function addMsg(role) {
  const el = document.createElement('div');
  el.className = 'msg ' + role;
  el.innerHTML = '<div class="bubble"><div class="text"></div></div>';
  $('#messages').append(el);
  scrollChat();
  return el;
}
const DOTS = '<span class="dots"><i></i><i></i><i></i></span>';

function addUserMessage(text) {
  const el = addMsg('user');
  if (text == null) $('.text', el).innerHTML = DOTS; else $('.text', el).textContent = text;
  return el;
}

function addAssistantMessage() {
  const el = addMsg('assistant');
  $('.text', el).innerHTML = DOTS;
  return el;
}

function renderAssistant(el, text, audio) {
  el.dataset.text = text;
  el._audio = audio;
  $('.text', el).innerHTML = text.split(/(\s+)/)
    .map(tok => (!tok || /^\s+$/.test(tok)) ? esc(tok) : `<span class="w">${esc(tok)}</span>`).join('');
  const actions = document.createElement('div');
  actions.className = 'actions';
  const native = S.settings.native || 'en';
  actions.innerHTML = `<button data-act="replay">${esc(t('replay'))}</button><button data-act="slow">${esc(t('slow'))}</button>`
    + (native !== target() ? `<button data-act="translate">${esc(native.toUpperCase())}</button>` : '');
  $('.bubble', el).append(actions);
  scrollChat();
}

function sentenceAround(text, word) {
  const parts = text.split(/(?<=[.!?…])\s+/);
  return parts.find(p => p.includes(word)) || text;
}

async function messageAction(el, act) {
  const text = el.dataset.text;
  if (act === 'translate') {
    let tr = $('.translation', el);
    if (tr) { tr.remove(); return; }
    tr = document.createElement('div');
    tr.className = 'translation';
    tr.textContent = '…';
    $('.text', el).after(tr);
    try { tr.textContent = (await api('/api/translate', { text, settings: S.settings })).translation; }
    catch (e) { tr.textContent = t('translateFail', { msg: e.message }); }
    return;
  }
  if (S.turn) return;  // don't talk over a reply in progress
  speaker.stop();
  if (act === 'replay') {
    const parts = el._audio?.length ? el._audio : [ttsUrl(text)];
    parts.forEach(p => speaker.enqueue(p));
  } else if (act === 'slow') {
    speaker.enqueue(ttsUrl(text, '-35%'));
  }
}

// ── Word popover ─────────────────────────────────────────────────────────────

const glossCache = new Map();

async function showWord(span) {
  const word = span.textContent.replace(/^[¿¡"«“(]+|[.,;:!?…"»”)]+$/g, '');
  if (!word) return;
  const el = span.closest('.msg');
  const context = sentenceAround(el.dataset.text, span.textContent);
  $$('.w.on').forEach(w => w.classList.remove('on'));
  span.classList.add('on');

  const pop = $('#pop');
  pop.innerHTML = `<b>${esc(word)}</b><button class="icon" data-say="${esc(word)}" title="${esc(t('listen'))}">🔊</button><span class="gloss">…</span>`;
  pop.classList.remove('hidden');
  const r = span.getBoundingClientRect();
  const w = pop.offsetWidth;
  pop.style.left = Math.max(8, Math.min(window.innerWidth - w - 8, r.left + r.width / 2 - w / 2)) + 'px';
  pop.style.top = (r.bottom + 8) + 'px';

  const key = word + '|' + context + '|' + S.settings.native;
  try {
    if (!glossCache.has(key)) glossCache.set(key, api('/api/translate', { text: word, context, settings: S.settings }));
    const res = await glossCache.get(key);
    if (span.classList.contains('on')) $('.gloss', pop).textContent = res.translation;
  } catch (e) {
    glossCache.delete(key);
    $('.gloss', pop).textContent = 'Error: ' + e.message;
  }
}

function hidePop() {
  $('#pop').classList.add('hidden');
  $$('.w.on').forEach(w => w.classList.remove('on'));
}

function sayOnce(text, rate = '-20%') {
  if (S.turn) return;
  speaker.stop();
  speaker.enqueue(ttsUrl(text, rate));
}

// ── Corrections ──────────────────────────────────────────────────────────────

// Phones show the conversation and the corrections as two tabs. The Corrections tab
// counts new mistakes you haven't looked at yet.
const onPhoneLayout = matchMedia('(max-width: 600px)');
function showTab(tab) {
  document.body.classList.toggle('tab-corr', tab === 'corr');
  $$('#tabs [data-tab]').forEach(b => b.classList.toggle('on', b.dataset.tab === tab));
  if (tab === 'corr') setUnseen(0);
}
function setUnseen(n) {
  S.unseen = n;
  $('#corrCount').textContent = n;
  $('#corrCount').classList.toggle('hidden', !n);
}


function requestCorrection(text, context, bubble) {
  const c = { id: 'c' + Math.random().toString(36).slice(2, 10), original: text, status: 'pending', corrected: '', explanation: '' };
  S.corrections.push(c);
  bubble.dataset.cid = c.id;
  const list = $('#corrections');
  $('.empty', list)?.remove();
  const card = document.createElement('div');
  card.id = c.id;
  list.prepend(card);
  drawCard(card, c);

  const p = (async () => {
    await sleep(300);  // let Elena's reply get to the model first
    try {
      const r = await api('/api/correct', { text, context, settings: S.settings });
      Object.assign(c, { status: r.status, corrected: stripMd(r.corrected), explanation: stripMd(r.explanation) });
    }
    catch (e) { c.status = 'failed'; c.explanation = e.message; }
    drawCard(card, c);
    if ((c.status === 'error' || c.status === 'natural') && !document.body.classList.contains('tab-corr')) setUnseen((S.unseen || 0) + 1);
    bubble.classList.add('mark-' + c.status);
    if (['error', 'natural', 'correct'].includes(c.status)) {
      const m = document.createElement('span');
      m.className = 'mark';
      m.textContent = c.status === 'correct' ? '✓' : c.status === 'error' ? '!' : '~';
      $('.bubble', bubble).append(m);
    }
    saveSession();
  })();
  S.corrPromises.push(p);
}

function drawCard(card, c) {
  card.className = 'c status-' + c.status;
  const showFix = (c.status === 'error' || c.status === 'natural') && c.corrected;
  card.innerHTML = `
    <div class="c-head"><span class="badge">${esc(t('badges.' + c.status))}</span>
      ${showFix ? `<button class="icon" data-say="${esc(c.corrected)}" title="${esc(t('listenFix'))}">🔊</button>` : ''}</div>
    <div class="c-orig">${esc(c.original)}</div>
    ${showFix ? `<div class="c-fix">${esc(c.corrected)}</div>` : ''}
    ${c.explanation ? `<div class="c-expl">${esc(c.explanation)}</div>` : ''}`;
}

// ── Sessions ─────────────────────────────────────────────────────────────────

function newSessionId() {
  const d = new Date();
  const p = n => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}_${p(d.getHours())}${p(d.getMinutes())}${p(d.getSeconds())}`;
}

let saveTimer = null;
function saveSession(now = false) {
  if (!S.session) return Promise.resolve();
  clearTimeout(saveTimer);
  const doSave = () => api('/api/sessions/save', {
    id: S.session.id, started: S.session.started, settings: S.settings, history: S.history,
    corrections: S.corrections.filter(c => c.status !== 'pending'),
  }).catch(e => console.warn('save failed', e));
  if (now) return doSave();
  saveTimer = setTimeout(doSave, 400);
  return Promise.resolve();
}

function topicText(s = S.settings) {
  const sc = s.scenario === 'tema' && s.topic?.trim() ? s.topic.trim()
    : s.scenario ? t('scenarios.' + s.scenario) : '';
  const lv = s.level ? t('levels.' + s.level) : '';
  const p = S.chars ? person(s.character) : null;
  return [p ? `${p.city}, ${p.country}` : '', sc, lv].filter(Boolean).join(' · ');
}

async function startConversation() {
  // create the audio context inside the click, so autoplay rules never leave it suspended
  S.ctx ??= new AudioContext();
  S.ctx.resume().catch(() => {});
  if (MT.state === 'listening') stopMicTest('idle');
  $('#setup').classList.add('hidden');
  hidePop();
  S.session = { id: newSessionId(), started: new Date().toISOString() };
  S.history = [];
  S.corrections = [];
  S.corrPromises = [];
  $('#messages').innerHTML = '';
  $('#corrections').innerHTML = `<p class="empty">${esc(t('corrEmpty'))}</p>`;
  showTab('chat');
  setUnseen(0);
  $('#topicLabel').textContent = topicText();
  setHeader();
  S.started = true;
  refresh();

  // make sure they remember your last conversations before saying hello
  $('#phase').textContent = t('remembering', { who: who() });
  try { await api('/api/memory/sync', { character: S.settings.character }); } catch { /* not fatal */ }
  if (!S.started) return;
  startReply();  // they open the conversation
  if (!S.vad) {
    try { await initVad(); }
    catch (e) { toast(t('micFailed', { msg: e.message }), 6000); }
  }
  await setMic(true);
}

function stopConversation() {
  interruptElena();
  speaker.stop();
  clearTimeout(S.graceTimer);
  S.graceTimer = null;
  S.open = null;
  S.started = false;
  setMic(false);
  refresh();
}

function openSetup() {
  stopConversation();
  $('#setup').classList.remove('hidden');
  const prev = S.session?.id;
  loadPeople();
  // fold the conversation that just ended into memory, then show updated counts
  if (prev) api('/api/memory/sync', {}).then(loadPeople).catch(() => {});
}

// ── Review & history ─────────────────────────────────────────────────────────

function openModal(html) {
  $('#modalBody').innerHTML = html;
  $('#modal').classList.remove('hidden');
}
function closeModal() { $('#modal').classList.add('hidden'); }
const LOADING = msg => `<div class="loading"><div class="spinner"></div>${esc(msg)}</div>`;

// The model's **bold** and *italics*, shown as such instead of as asterisks.
const md = s => esc(s).replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/\*(.+?)\*/g, '<em>$1</em>').replace(/\*/g, '');

function renderReview(r) {
  const list = items => items?.length ? `<ul>${items.map(i => `<li>${md(i)}</li>`).join('')}</ul>` : '<p class="meta">—</p>';
  return `
    <h2>${esc(t('summary'))}</h2><p>${md(r.summary)}</p>
    <h2>${esc(t('strengths'))}</h2>${list(r.strengths)}
    <h2>${esc(t('mistakes'))}</h2>
    ${r.mistakes?.length ? `<div class="mistakes">${r.mistakes.map(m => `
      <div class="mistake"><b>${md(m.pattern)}</b>
        <span class="ex">${esc(m.example)}</span> → <span class="fx">${esc(m.fix)}</span>
        <button class="icon" data-say="${esc(m.fix)}" title="${esc(t('listen'))}">🔊</button>
        <div class="tip">${md(m.tip)}</div></div>`).join('')}</div>` : `<p class="meta">${esc(t('noneMistakes'))}</p>`}
    <h2>${esc(t('vocab'))}</h2>
    <div class="vocab">${(r.vocabulary || []).map(v => {
      const word = v.word ?? v.es, meaning = v.meaning ?? v.en;  // older reviews used es/en
      return `<div><span><span class="es">${esc(word)}</span><br><span class="en">${esc(meaning)}</span></span>
      <button class="icon" data-say="${esc(word)}" title="${esc(t('listen'))}">🔊</button></div>`;
    }).join('')}</div>
    <h2>${esc(t('nextTime'))}</h2>${list(r.next_steps)}`;
}

async function finishAndReview() {
  const id = S.session?.id;
  if (!id) return;
  interruptElena();
  await setMic(false);
  if (S.open) closeOpen(false);  // check a message that was left hanging
  openModal(LOADING(t('waitCorr')));
  await Promise.race([Promise.allSettled(S.corrPromises), sleep(15000)]);
  await saveSession(true);
  openModal(LOADING(t('preparing', { who: who() })));
  try {
    const r = await api('/api/review', { id, native: S.settings.native });
    api('/api/memory/sync', { character: S.settings.character }).catch(() => {});  // remember it
    openModal(`<h1>${esc(t('reviewTitle'))}</h1><div class="meta">${esc(topicText())} · ${esc(plural('turns', S.history.filter(m => m.role === 'user').length))}</div>
      ${renderReview(r)}
      <div class="modal-actions">
        <button class="secondary" data-modal="continue">${esc(t('keepTalking'))}</button>
        <button class="primary" data-modal="new">${esc(t('newConv'))}</button>
      </div>`);
  } catch (e) {
    openModal(`<h1>${esc(t('reviewShort'))}</h1><p>${esc(t('reviewFail', { msg: e.message }))}</p>
      <div class="modal-actions"><button class="secondary" data-modal="continue">${esc(t('back'))}</button></div>`);
  }
}

// "1 talk" / "3 talks": key1 for one, key for the rest
const plural = (key, n) => (n === 1 ? t(key + '1') : t(key, { n }));

function fmtDate(iso) {
  try {
    return new Date(iso).toLocaleString(t('locale'), { weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
  } catch { return iso; }
}

async function openHistory() {
  openModal(LOADING(t('loadingHistory')));
  try {
    const rows = await api('/api/sessions');
    openModal(`<h1>${esc(t('history'))}</h1><div class="meta">${t('historyMeta')}</div>
      <div class="sessions" style="margin-top:16px">${rows.length ? rows.map(s => `
        <button class="session-row" data-session="${esc(s.id)}">
          <span><b>${esc(fmtDate(s.started))}</b><br><small>${esc(s.character)} (${esc(t('langName.' + s.lang))}) · ${esc(s.topic || t('scenarios.' + s.scenario))} · ${esc(t('levels.' + s.level))} · ${esc(plural('turns', s.turns))} · ${esc(plural('errors', s.errors))}</small></span>
          ${s.has_review ? `<span class="tag">${esc(t('reviewed'))}</span>` : ''}
        </button>`).join('') : `<p class="meta">${esc(t('noHistory'))}</p>`}</div>`);
  } catch (e) {
    openModal(`<h1>${esc(t('history'))}</h1><p>${esc(t('error'))}: ${esc(e.message)}</p>`);
  }
}

async function openSession(id) {
  openModal(LOADING(t('loading')));
  try {
    const d = await api('/api/sessions/' + encodeURIComponent(id));
    const transcript = (d.history || []).map(m =>
      `<p><span class="who">${m.role === 'user' ? esc(t('you')) : esc(who(d.settings?.character))}:</span> ${esc(m.content)}</p>`).join('');
    openModal(`<h1>${esc(fmtDate(d.started))}</h1><div class="meta">${esc(topicText(d.settings || {}))}</div>
      ${d.review ? renderReview(d.review)
                 : `<p style="margin-top:20px"><button class="primary" data-review="${esc(id)}">${esc(t('makeReview'))}</button></p>`}
      <details><summary>${esc(t('fullConv'))}</summary><div class="transcript">${transcript}</div></details>
      <div class="modal-actions"><button class="secondary" data-modal="history">${esc(t('backHistory'))}</button></div>`);
  } catch (e) {
    openModal(`<p>${esc(t('error'))}: ${esc(e.message)}</p>`);
  }
}

async function reviewPast(id) {
  openModal(LOADING(t('preparingReview')));
  try { await api('/api/review', { id, native: S.settings.native }); } catch (e) { toast(t('error') + ': ' + e.message); }
  openSession(id);
}

// ── Setup screen ─────────────────────────────────────────────────────────────

function renderChips(container, items, key) {
  let roleplay = false;
  container.innerHTML = items.map(i => {
    const sep = i.roleplay && !roleplay ? `<div class="chip-group">${esc(t('roleplays'))}</div>` : '';
    roleplay ||= !!i.roleplay;
    return sep + `<button class="chip${S.settings[key] === i.id ? ' on' : ''}" data-id="${esc(i.id)}">${esc(i.label)}</button>`;
  }).join('');
  container.onclick = e => {
    const b = e.target.closest('.chip');
    if (!b) return;
    S.settings[key] = b.dataset.id;
    saveSettings();
    $$('.chip', container).forEach(c => c.classList.toggle('on', c === b));
    if (key === 'scenario') showOwnTopic(true);
  };
}

// 'Your own topic' opens a box to write it in, on its own line just after that chip
// (the chips are redrawn, so keep hold of the box).
const OWN_TOPIC = $('#ownTopic');
function showOwnTopic(focus = false) {
  const box = OWN_TOPIC, on = S.settings.scenario === 'tema';
  $('[data-id="tema"]', $('#scenarios'))?.after(box);
  box.classList.toggle('hidden', !on);
  if (on && focus) box.focus();
}

// ── People ───────────────────────────────────────────────────────────────────

function setHeader() {
  const p = person();
  if (!p) return;
  $('#hdrAvatar').textContent = p.short[0];
  $('#hdrAvatar').style.background = p.color;
  $('#hdrName').textContent = p.name;
  document.title = `${p.short} · ${t('convIn', { lang: t('langName.' + p.lang) })}`;
}

async function loadPeople() {
  try { S.chars = await api('/api/characters'); } catch { return; }
  renderPeople();
}

function renderPeople() {
  if (!S.chars?.length) return;
  const lang = S.settings.lang;
  const mine = S.chars.filter(c => c.lang === lang);
  if (!mine.some(c => c.id === S.settings.character)) {
    const id = [S.settings.charByLang[lang], langInfo(lang)?.default_character, mine[0]?.id]
      .find(x => mine.some(c => c.id === x));
    if (id) { pickPerson(id); return; }
  }
  $('#people').innerHTML = mine.map(c => {
    const n = c.memory.conversations;
    const badge = n ? `<span class="knows">${esc(plural('talks', n))}${c.memory.student_name ? ' · ' + esc(t('knowsYou')) : ''}</span>`
                    : `<span class="knows new">${esc(t('notMet'))}</span>`;
    const tl = c.tagline[uiLang()] || c.tagline.en;
    return `<button class="person${c.id === S.settings.character ? ' on' : ''}" data-person="${esc(c.id)}" style="--pc:${esc(c.color)}" title="${esc(tl)}">
      <span class="pav">${esc(c.short[0])}</span>
      <span><b>${esc(c.short)}</b>, ${c.age}<div class="where">${esc(c.city)}, ${esc(c.country)}</div>
        <div class="tl">${esc(tl)}</div>${badge}</span></button>`;
  }).join('');
  renderPersonMem();
  setHeader();
}

function renderPersonMem() {
  const p = person();
  const m = p?.memory;
  $('#personMem').innerHTML = !m?.conversations ? esc(t('firstTime', { who: p?.short || '' }))
    : `${esc(t('lastMet', { when: fmtDate(m.last_talk) }))} · <a data-memory="${esc(p.id)}">${esc(t('whatRemembers', { who: p.short }))}</a>`;
}

function pickPerson(id) {
  const p = S.chars?.find(c => c.id === id);
  if (!p) return;
  S.settings.character = id;
  S.settings.lang = p.lang;
  S.settings.charByLang[p.lang] = id;
  S.settings.voice = p.voice;  // their own regional voice
  saveSettings();
  if (!$$('.person').some(b => b.dataset.person === id)) { applyUi(); return; }  // another language: redraw it all
  $$('.person').forEach(b => b.classList.toggle('on', b.dataset.person === id));
  renderVoices();
  renderPersonMem();
  setHeader();
}

async function showMemory(id) {
  const p = person(id);
  openModal(LOADING(t('recalling')));
  try {
    const m = await api('/api/memory/' + encodeURIComponent(id));
    const li = a => a?.length ? `<ul class="mem-list">${a.map(x => `<li>${esc(x)}</li>`).join('')}</ul>` : '<p class="meta">—</p>';
    openModal(`<h1>${esc(t('whatRemembers', { who: p.short }))}</h1>
      <div class="meta">${esc(plural('convs', m.conversations || 0))} · ${esc(t('savedIn'))} <code>memories/${esc(id)}.json</code></div>
      ${m.student_name ? `<h2>${esc(t('yourName'))}</h2><p>${esc(m.student_name)}</p>` : ''}
      <h2>${esc(t('aboutYou'))}</h2>${li(m.about_student)}
      <h2>${esc(t('toldYou', { who: p.short }))}</h2>${li(m.told_student)}
      <h2>${esc(t('relationship'))}</h2><p>${esc(m.relationship || '—')}</p>
      <h2>${esc(t('yourTalks'))}</h2>${m.episodes?.length
        ? `<ul class="mem-list">${[...m.episodes].reverse().map(e => `<li><b>${esc(e.date)}</b> · ${esc(e.summary)}</li>`).join('')}</ul>`
        : `<p>${esc(m.last_conversation || '—')}</p>`}
      <h2>${esc(t('forNext'))}</h2>${li(m.follow_ups)}
      <div class="modal-actions"><button class="danger" data-forget="${esc(id)}">${esc(t('forget'))}</button>
        <button class="secondary" data-modal="close">${esc(t('close'))}</button></div>`);
  } catch (e) { openModal(`<p>${esc(t('error'))}: ${esc(e.message)}</p>`); }
}

async function forgetPerson(id) {
  if (!confirm(t('forgetConfirm', { who: who(id) }))) return;
  await fetch('/api/memory/' + encodeURIComponent(id), { method: 'DELETE' });
  closeModal();
  loadPeople();
}

// ── Phone companion ──────────────────────────────────────────────────────────
// Turned on from the computer: the panel shows a QR code that pairs a phone, which
// then uses Kindred over the home Wi-Fi while this computer does the work.

async function openPhone() {
  openModal(LOADING(t('loading')));
  try { renderPhone(await api('/api/companion')); }
  catch (e) { openModal(`<h1>${esc(t('phoneTitle'))}</h1><p>${esc(t('error'))}: ${esc(e.message)}</p>`); }
}

async function changePhone(body) {
  try { return renderPhone(await api('/api/companion', body)); }
  catch (e) { toast(t('error') + ': ' + e.message, 6000); openPhone(); }
}

function renderPhone(c) {
  const warn = msg => `<p class="phone-warn">${esc(msg)}</p>`;
  let body = '';
  if (!c.available) body = warn(t('phoneMissing'));
  else {
    body = `<label class="phone-switch"><input type="checkbox" id="phoneOn"${c.enabled ? ' checked' : ''}>
      <span>${esc(t('phoneSwitch'))}</span></label>`;
    if (!c.enabled) body += `<p class="meta">${esc(t('phoneOffNote'))}</p>`;
    else if (c.error) body += warn(t('phoneError', { msg: c.error }));
    else if (!c.network) body += warn(t('phoneNoNet'));
    else if (c.qr) {
      body += `<div class="phone-pair"><div class="qr" role="img" aria-label="${esc(t('phoneQr'))}">${c.qr}</div>
        <ol>${t('phoneSteps').map(s => `<li>${esc(s)}</li>`).join('')}</ol></div>
        <p class="meta">${esc(t('phoneFirewall'))}</p>
        <div class="phone-actions"><span class="phone-addr">${esc(c.address)}</span>
          <button type="button" class="secondary" id="phoneUnpair">${esc(t('phoneUnpair'))}</button></div>
        <section id="away" class="away">${LOADING(t('loading'))}</section>
        <section id="learners" class="away learners"></section>`;
    } else body += LOADING(t('loading'));
  }
  openModal(`<h1>${esc(t('phoneTitle'))}</h1><p class="meta">${esc(t('phoneLead'))}</p>${body}`);
  const on = $('#phoneOn');
  if (on) on.onchange = () => { on.disabled = true; changePhone({ enabled: on.checked }); };
  const unpair = $('#phoneUnpair');
  if (unpair) unpair.onclick = async () => {
    if (!confirm(t('phoneUnpairAsk'))) return;
    await changePhone({ unpair: true });
    toast(t('phoneUnpaired'), 6000);
  };
  if (c.enabled && !c.running && !c.error && c.network && c.available) setTimeout(() => { if (!$('#modal').classList.contains('hidden') && $('#phoneOn')) openPhone(); }, 1000);
  if ($('#away')) loadAway();
  if ($('#learners')) loadLearners();
}

// ── Other learners ───────────────────────────────────────────────────────────
// Someone else (a brother, a partner) practises from their own phone, with their own
// conversations and memories: each gets a code of their own, and the server keeps
// everyone's apart by the secret in it.

async function loadLearners(show = null) {
  try { renderLearners(await api('/api/learners'), show); }
  catch (e) { $('#learners').innerHTML = `<p class="phone-warn">${esc(t('error'))}: ${esc(e.message)}</p>`; }
}

function renderLearners(list, show) {
  const box = $('#learners');
  if (!box) return;
  const rows = list.length ? `<ul class="learner-list">${list.map(l => `<li><b>${esc(l.name)}</b>
      <span><button type="button" class="secondary" data-code="${esc(l.id)}">${esc(t('learnerShow'))}</button>
      <button type="button" class="secondary" data-remove="${esc(l.id)}">${esc(t('learnerRemove'))}</button></span></li>`).join('')}</ul>`
    : `<p class="meta">${esc(t('learnersNone'))}</p>`;
  box.innerHTML = `<h2>${esc(t('learnersTitle'))}</h2><p class="meta">${esc(t('learnersLead'))}</p>${rows}
    <form class="learner-add" id="learnerAdd"><input id="learnerName" maxlength="40" placeholder="${esc(t('learnerNamePh'))}" aria-label="${esc(t('learnerNamePh'))}">
      <button type="submit" class="secondary">${esc(t('learnerAdd'))}</button></form>
    <div id="learnerCode"></div>`;
  $('#learnerAdd').onsubmit = async e => {
    e.preventDefault();
    const name = $('#learnerName').value.trim();
    if (!name) return $('#learnerName').focus();
    try { const l = await api('/api/learners', { name }); loadLearners(l.id); }
    catch (err) { toast(t('error') + ': ' + err.message, 6000); }
  };
  box.onclick = async e => {
    const code = e.target.closest('[data-code]'), rm = e.target.closest('[data-remove]');
    if (code) showLearnerCode(code.dataset.code);
    if (rm) {
      const l = list.find(x => x.id === rm.dataset.remove);
      if (!confirm(t('learnerRemoveAsk', { name: l?.name || '' }))) return;
      try {
        const r = await fetch('/api/learners/' + encodeURIComponent(rm.dataset.remove), { method: 'DELETE' });
        if (!r.ok) throw new Error(r.statusText);
        loadLearners();
      }
      catch (err) { toast(t('error') + ': ' + err.message, 6000); }
    }
  };
  if (show) showLearnerCode(show);
}

async function showLearnerCode(id) {
  const box = $('#learnerCode');
  box.innerHTML = LOADING(t('loading'));
  try {
    const c = await api('/api/learners/' + encodeURIComponent(id) + '/code');
    const qr = svg => `<div class="qr" role="img" aria-label="${esc(t('phoneQr'))}">${svg}</div>`;
    box.innerHTML = `<h3>${esc(t('learnerCodeTitle', { name: c.name }))}</h3>${c.qr
      ? `<div class="phone-pair">${qr(c.qr)}<p>${esc(t('learnerCodeSteps', { name: c.name }))}</p></div>`
      : `<p class="meta">${esc(t('learnerCodeOff'))}</p>`}${c.away_qr
      ? `<div class="phone-pair away-pair">${qr(c.away_qr)}<p>${esc(t('learnerAwayCode'))}</p></div>` : ''}`;
    box.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
  } catch (e) { box.innerHTML = `<p class="phone-warn">${esc(t('error'))}: ${esc(e.message)}</p>`; }
}

// ── Away from home (Tailscale) ───────────────────────────────────────────────
// Live checks, each with a ✓, and a button for the next step. Refreshed every few
// seconds while the panel is open, so each ✓ appears as soon as the step is done.

let awayTimer = null;
let awayNote = '';  // what the last button did, shown under the checks

async function loadAway() {
  clearTimeout(awayTimer);
  if (!$('#away') || $('#modal').classList.contains('hidden')) return;
  try { renderAway(await api('/api/companion/away')); } catch (e) { /* try again below */ }
  awayTimer = setTimeout(loadAway, 4000);
}

async function changeAway(body) {
  try {
    const a = await api('/api/companion/away', body);
    const r = a.result || {};
    if (r.command) awayNote = `<p>${esc(t(body.action === 'install' ? 'awayInstallLinux' : 'awaySignInLinux'))}</p><pre class="away-cmd">${esc(r.command)}</pre>`;
    else if (r.started === 'winget') awayNote = `<p>${esc(t('awayInstalling'))}</p>`;
    else if (r.started === 'firewall') awayNote = `<p>${esc(t('awayFirewallStarted'))}</p>`;
    else if (r.opened) awayNote = `<p>${esc(t(body.action === 'install' ? 'awayOpenedDownload' : 'awaySignInOpened'))}</p>`;
    else if (r.error) awayNote = `<p>${esc(t('awaySignInNoLink'))}</p>`;
    renderAway(a);
  } catch (e) { toast(t('error') + ': ' + e.message, 6000); }
}

function renderAway(a) {
  const box = $('#away');
  if (!box) return;
  const check = (state, title, body) => `<li class="away-${state}"><span class="away-mark" aria-hidden="true">${
    state === 'ok' ? '&#10003;' : state === 'warn' ? '!' : '&#9675;'}</span><div><b>${esc(title)}</b>${body}</div></li>`;
  const btn = (id, label, primary) => `<button type="button" class="${primary ? '' : 'secondary'}" id="${id}">${esc(label)}</button>`;
  const p = s => `<p>${esc(s)}</p>`;

  let installed = a.installed ? p(t('awayInstalledYes')) : p(t('awayInstalledNo')) + btn('awayInstall', t('awayInstall'), true);
  let signed;
  if (a.running) signed = p(a.tailnet ? t('awaySignedInYes', { tailnet: a.tailnet, addr: a.address }) : t('awaySignedInYesNoName', { addr: a.address }));
  else if (!a.installed) signed = p(t('awaySignInNeeded'));
  else if (a.state === 'Stopped') signed = p(t('awayStopped'));
  else signed = p(t('awaySignInNeeded')) + btn('awaySignIn', t('awaySignIn'), true);

  let reachState = a.phone_seen ? 'ok' : 'todo';
  let reach = a.phone_seen ? p(t('awayReachYes')) : p(t('awayReachSteps'));
  if (!a.phone_seen && a.running && a.firewall && a.firewall.allowed === false) {
    reachState = 'warn';
    reach = p(t('awayFirewall', { category: a.firewall.category || '?' })) + btn('awayFirewall', t('awayFirewallBtn'), true) + reach;
  }

  let browser = '';
  if (a.url) {
    const trusted = a.ts_cert && a.ts_cert_state === 'on';
    browser = `<div class="phone-pair away-pair"><div class="qr" role="img" aria-label="${esc(t('phoneQr'))}">${a.qr}</div>
      <div>${p(t('awayBrowser'))}<p class="phone-addr">${esc(a.url.replace(/\?pair=.*/, ''))}</p>
      ${p(t(trusted ? 'awayBrowserTrusted' : 'awayBrowserWarn'))}</div></div>`;
  }

  let cert = '';
  if (a.running) {
    let note;
    if (!a.https_available) note = p(t('awayCertNeedsHttps')) + `<p><a href="https://login.tailscale.com/admin/dns" target="_blank" rel="noopener">${esc(t('awayCertAdmin'))}</a></p>`;
    else if (a.ts_cert && a.ts_cert_state === 'failed') note = `<p class="phone-warn">${esc(t('awayCertFailed'))}</p>`;
    else if (a.ts_cert && !a.ts_cert_state) note = p(t('awayCertWorking'));
    else note = '';
    cert = `<label class="phone-switch"><input type="checkbox" id="awayCert"${a.ts_cert ? ' checked' : ''}${a.https_available ? '' : ' disabled'}>
      <span>${esc(t('awayCert'))}</span></label><p class="meta">${esc(t('awayCertNote', { dns: a.dns || '…ts.net' }))}</p>${note}`;
  }

  const awake = a.awake_supported
    ? `<label class="phone-switch"><input type="checkbox" id="awayAwake"${a.keep_awake ? ' checked' : ''}>
        <span>${esc(t('awayAwake'))}</span></label><p class="meta">${esc(t('awayAwakeNote'))}</p>`
    : `<p class="meta">${esc(t('awayAwakeUnsupported'))}</p>`;

  box.innerHTML = `<h2>${esc(t('awayTitle'))}</h2><p class="meta">${esc(t('awayLead'))}</p>
    <ul class="away-checks">
      ${check(a.installed ? 'ok' : 'todo', t('awayInstalled'), installed)}
      ${check(a.running ? 'ok' : 'todo', t('awaySignedIn'), signed)}
      ${check(reachState, t('awayReach'), reach)}
    </ul>
    ${awayNote ? `<div class="away-note">${awayNote}</div>` : ''}
    ${browser}${cert}${awake}`;

  const on = (id, fn) => { const el = $('#' + id); if (el) el.onclick = fn; };
  on('awayInstall', () => changeAway({ action: 'install' }));
  on('awaySignIn', () => changeAway({ action: 'sign_in' }));
  on('awayFirewall', () => changeAway({ action: 'firewall' }));
  const certBox = $('#awayCert');
  if (certBox) certBox.onchange = () => { certBox.disabled = true; changeAway({ ts_cert: certBox.checked }); };
  const awakeBox = $('#awayAwake');
  if (awakeBox) awakeBox.onchange = () => changeAway({ keep_awake: awakeBox.checked });
}

// First launch: take "your language" from the browser (which follows the system's
// language), so the app opens in it. If that's also the default language to practise,
// start with someone who speaks another one, English if you're not an English speaker.
function firstLaunchLanguages(d) {
  const codes = S.opts.native.map(n => n.code);
  const prefs = navigator.languages?.length ? navigator.languages : [navigator.language || ''];
  const native = prefs.map(l => l.toLowerCase().split('-')[0]).find(c => codes.includes(c));
  if (!native) return;
  S.settings.native = native;
  if (S.settings.character || native !== d.lang) return;
  const other = S.opts.languages.map(l => l.code).filter(c => c !== native);
  const lang = other.includes('en') ? 'en' : other[0];
  const id = langInfo(lang)?.default_character;
  if (id && S.chars.some(c => c.id === id)) { S.settings.character = id; S.settings.lang = lang; }
}

async function loadOptions() {
  S.opts = await api('/api/options');
  $('#appVersion').textContent = `Kindred ${S.opts.app_version || ''}`;
  $('#btnPhone').classList.toggle('hidden', !!S.opts.on_phone);  // offered on the computer only
  if (S.opts.learner_name && !S.settings.name) S.settings.name = S.opts.learner_name;
  S.chars = (S.opts.characters || []).map(c => ({ ...c, memory: { conversations: 0 } }));
  const d = S.opts.defaults;
  if (!S.settings.native) firstLaunchLanguages(d);
  S.settings.character ||= d.character;
  S.settings.lang = S.chars.find(c => c.id === S.settings.character)?.lang || S.settings.lang || d.lang;
  S.settings.native ||= d.native;
  S.settings.gender ||= d.gender || 'masculino';
  S.settings.level ||= d.level;
  S.settings.scenario ||= d.scenario;
  $('#myName').value = S.settings.name || '';
  $('#myGender').value = S.settings.gender;
  $('#myNative').innerHTML = S.opts.native.map(n => `<option value="${esc(n.code)}">${esc(n.name)}</option>`).join('');
  $('#myNative').value = S.settings.native;
  $('#uiMode').value = S.settings.uiMode;
  saveSettings();
  applyUi();
  loadPeople();
  $('#rate').value = S.settings.rate;
  $('#length').value = S.settings.length;
  OWN_TOPIC.value = S.settings.topic || '';
  $('#pause').value = String(S.settings.pauseMs);
  $('#bargeIn').checked = S.settings.bargeIn;
}

// Draw everything that depends on the languages: the interface, the language chips,
// the people, voices, levels and topics.
function applyUi() {
  UI = uiLang();
  applyStatic();
  const lang = S.settings.lang;
  $('#langs').innerHTML = S.opts.languages.map(l =>
    `<button class="chip${l.code === lang ? ' on' : ''}" data-lang="${esc(l.code)}">${esc(l.name)}</button>`).join('');
  $('#genderRow').hidden = !langInfo(lang)?.gendered;
  renderChips($('#levels'), S.opts.levels.map(id => ({ id, label: t('levels.' + id) })), 'level');
  renderChips($('#scenarios'), S.opts.scenarios.map(s => ({ ...s, label: t('scenarios.' + s.id) })), 'scenario');
  showOwnTopic();
  renderPeople();
  renderVoices();
  renderPersonMem();
  setHeader();
  renderMicTest();
  if (!S.started) $('#topicLabel').textContent = t('convIn', { lang: t('langName.' + lang) });
  if (S.lastStatus) showStatus(S.lastStatus);
  refresh();
}

function renderVoices() {
  const voices = langInfo()?.voices || [];
  $('#voice').innerHTML = voices.map(v => `<option value="${esc(v.code)}">${esc(v.label)}</option>`).join('');
  if (!voices.some(v => v.code === S.settings.voice)) S.settings.voice = person()?.voice || voices[0]?.code;
  $('#voice').value = S.settings.voice;
}

function pickLanguage(code) {
  if (code === S.settings.lang) return;
  S.settings.lang = code;
  saveSettings();
  applyUi();  // renderPeople picks your last person in that language
}

async function pollStatus() {
  for (;;) {
    let st = null;
    try { st = await api('/api/status'); } catch { /* server restarting */ }
    if (st) { S.lastStatus = st; showStatus(st); }
    await sleep(S.ready ? 5000 : 1500);  // keep watching, so a restart shows up in the header
  }
}

function showStatus(st) {
  for (const [k, id] of [['llm', '#stLLM'], ['stt', '#stSTT']]) {
    $(id).className = 'st ' + st[k];
    $('span', $(id)).textContent = statusText(st, k);
  }
  const all = st.llm === 'ready' && st.stt === 'ready';
  const err = st.llm === 'error' || st.stt === 'error';
  $('#btnStart').disabled = !all;
  $('#health').className = 'health ' + (all ? 'ready' : err ? 'error' : 'starting');
  $('#healthText').textContent = t(all ? 'allReady' : err ? 'error' : S.ready ? 'restarting' : 'loading');
  $('#health').title = `${statusText(st, 'llm')}
${statusText(st, 'stt')}`;
  if (all && !S.ready) {  // first time ready: catch up on memories, refresh the cards
    api('/api/memory/sync', {}).then(loadPeople).catch(() => {});
  }
  S.ready = all;
}

// ── Toast ────────────────────────────────────────────────────────────────────

let toastTimer = null;
function toast(msg, ms = 3500) {
  const t = $('#toast');
  t.textContent = msg;
  t.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.remove('show'), ms);
}

// ── Wiring ───────────────────────────────────────────────────────────────────

function orbClick() {
  if (!S.started) { $('#setup').classList.remove('hidden'); return; }
  if (S.turn || speaker.active) { interruptElena(); speaker.stop(); return; }
  setMic(!S.micOn);
}

$('#btnStart').onclick = startConversation;
$('#btnNew').onclick = openSetup;
$('#btnReview').onclick = finishAndReview;
$('#btnHistory').onclick = openHistory;
$('#btnPhone').onclick = openPhone;
$('#tabs').onclick = e => { const b = e.target.closest('[data-tab]'); if (b) showTab(b.dataset.tab); };
$('#orb').onclick = orbClick;
$('#modalClose').onclick = closeModal;

$('#typeForm').onsubmit = e => {
  e.preventDefault();
  sendTyped($('#typeInput').value);
  $('#typeInput').value = '';
};

$('#voice').onchange = e => {
  S.settings.voice = e.target.value;
  saveSettings();
  if (!S.turn) sayOnce(langInfo()?.sample || 'Hola', S.settings.rate);
};
$('#rate').onchange = e => { S.settings.rate = e.target.value; saveSettings(); };
$('#length').onchange = e => { S.settings.length = e.target.value; saveSettings(); };  // from the next reply
OWN_TOPIC.oninput = e => { S.settings.topic = e.target.value; saveSettings(); };
OWN_TOPIC.onkeydown = e => { if (e.key === 'Enter' && !$('#btnStart').disabled) $('#btnStart').click(); };
$('#pause').onchange = e => {
  S.settings.pauseMs = Number(e.target.value);
  saveSettings();
  S.vad?.setOptions({ redemptionMs: S.settings.pauseMs });
};
$('#bargeIn').onchange = e => { S.settings.bargeIn = e.target.checked; saveSettings(); };
$('#myName').oninput = e => { S.settings.name = e.target.value.trim(); saveSettings(); };
$('#myGender').onchange = e => { S.settings.gender = e.target.value; saveSettings(); };
$('#myNative').onchange = e => { S.settings.native = e.target.value; saveSettings(); applyUi(); };
$('#uiMode').onchange = e => { S.settings.uiMode = e.target.value; saveSettings(); applyUi(); };
$('#langs').onclick = e => { const b = e.target.closest('[data-lang]'); if (b) pickLanguage(b.dataset.lang); };
$('#mic').onchange = async e => {
  S.settings.micId = e.target.value;
  saveSettings();
  $('#micPick').value = e.target.value;
  if (S.vad && S.micOn) { await setMic(false); await setMic(true); }  // reopen on the new device
};
$('#micPick').onchange = e => {
  S.settings.micId = e.target.value;
  saveSettings();
  $('#mic').value = e.target.value;
  if (MT.state === 'listening') { stopMicTest('idle'); micTest(); }  // test the new one
};
$('#btnMicTest').onclick = micTest;
navigator.mediaDevices?.addEventListener?.('devicechange', listMics);
$('#onlyIssues').onchange = e => $('#corrections').classList.toggle('only-issues', e.target.checked);

$('#messages').addEventListener('click', e => {
  const w = e.target.closest('.w');
  if (w) { e.stopPropagation(); showWord(w); return; }
  const act = e.target.closest('[data-act]');
  if (act) { messageAction(act.closest('.msg'), act.dataset.act); return; }
  const user = e.target.closest('.msg.user');
  if (user?.dataset.cid) {
    const card = document.getElementById(user.dataset.cid);
    if (card) {
      if (onPhoneLayout.matches) showTab('corr');
      card.scrollIntoView({ behavior: 'smooth', block: 'center' });
      card.classList.add('flash');
      setTimeout(() => card.classList.remove('flash'), 1200);
    }
  }
});

document.addEventListener('click', e => {
  const say = e.target.closest('[data-say]');
  if (say) { sayOnce(say.dataset.say); return; }
  const m = e.target.closest('[data-modal]');
  if (m) {
    const a = m.dataset.modal;
    if (a === 'continue') { closeModal(); if (S.started) setMic(true); }
    else if (a === 'new') { closeModal(); openSetup(); }
    else if (a === 'history') openHistory();
    else if (a === 'close') closeModal();
    return;
  }
  const pp = e.target.closest('[data-person]');
  if (pp) { pickPerson(pp.dataset.person); return; }
  const mm = e.target.closest('[data-memory]');
  if (mm) { showMemory(mm.dataset.memory); return; }
  const fg = e.target.closest('[data-forget]');
  if (fg) { forgetPerson(fg.dataset.forget); return; }
  const s = e.target.closest('[data-session]');
  if (s) { openSession(s.dataset.session); return; }
  const rv = e.target.closest('[data-review]');
  if (rv) { reviewPast(rv.dataset.review); return; }
  if (!e.target.closest('#pop')) hidePop();
});
$('#modal').addEventListener('click', e => { if (e.target.id === 'modal') closeModal(); });

document.addEventListener('keydown', e => {
  if (e.key === 'Escape') { hidePop(); closeModal(); return; }
  const typing = ['INPUT', 'SELECT', 'TEXTAREA'].includes(document.activeElement?.tagName);
  if (e.code === 'Space' && !typing && S.started && $('#modal').classList.contains('hidden')) {
    e.preventDefault();
    orbClick();
  }
});

UI = uiLang();
applyStatic();
loadOptions().catch(e => toast(t('noServer', { msg: e.message }), 8000));
pollStatus();
refresh();
