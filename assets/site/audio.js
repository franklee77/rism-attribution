// Shared WebAudio 18th-century harpsichord/fortepiano synth + PAEC parser + pitch contour renderer
window.RISM_AUDIO = (() => {
  const LETTER_SEMITONE = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 };
  const DURATION_MAP = {
    '0': 4.0,
    '9': 2.0,
    '1': 1.0,
    '2': 0.5,
    '4': 0.25,
    '8': 0.125,
    '6': 0.0625,
    '3': 0.03125,
    '5': 0.015625,
    '7': 0.0078125
  };
  const SHARP_ORDER = 'FCGDAEB';
  const FLAT_ORDER = 'BEADGCF';

  let audioCtx = null;
  let activeNodes = [];
  let stopTimers = [];
  let activeCleanup = null;
  let silentAudioEl = null;
  let silentPauseTimer = null;

  function createSilentWavUrl() {
    // Minimal valid 0.5s 8kHz 8-bit mono silent PCM WAV (switches iOS audio session to Playback)
    const numSamples = 4000;
    const buf = new ArrayBuffer(44 + numSamples);
    const v = new DataView(buf);
    const writeStr = (off, s) => { for (let i = 0; i < s.length; i += 1) v.setUint8(off + i, s.charCodeAt(i)); };
    writeStr(0, 'RIFF');
    v.setUint32(4, 36 + numSamples, true);
    writeStr(8, 'WAVE');
    writeStr(12, 'fmt ');
    v.setUint32(16, 16, true);
    v.setUint16(20, 1, true);     // PCM
    v.setUint16(22, 1, true);     // mono
    v.setUint32(24, 8000, true);  // sample rate
    v.setUint32(28, 8000, true);  // byte rate
    v.setUint16(32, 1, true);     // block align
    v.setUint16(34, 8, true);     // bits per sample
    writeStr(36, 'data');
    v.setUint32(40, numSamples, true);
    for (let i = 0; i < numSamples; i += 1) v.setUint8(44 + i, 128); // 8-bit unsigned silence = 128
    return URL.createObjectURL(new Blob([buf], { type: 'audio/wav' }));
  }

  function unlockMobileAudioSync() {
    // 1. Modern Safari/iOS 16.4+ Audio Session API: bypass hardware Ring/Silent mute switch
    try {
      if (typeof navigator !== 'undefined' && navigator.audioSession && navigator.audioSession.type !== 'playback') {
        navigator.audioSession.type = 'playback';
      }
    } catch (_) {}

    // 2. Universal iOS WebKit fallback: play a tiny silent HTML5 <audio> element synchronously inside the tap
    try {
      if (silentPauseTimer) {
        clearTimeout(silentPauseTimer);
        silentPauseTimer = null;
      }
      if (!silentAudioEl) {
        silentAudioEl = document.createElement('audio');
        silentAudioEl.setAttribute('playsinline', '');
        silentAudioEl.setAttribute('webkit-playsinline', '');
        silentAudioEl.setAttribute('x-webkit-airplay', 'deny');
        silentAudioEl.preload = 'auto';
        silentAudioEl.loop = true;
        silentAudioEl.volume = 0.01;
        silentAudioEl.src = createSilentWavUrl();
      }
      if (silentAudioEl.paused) {
        const p = silentAudioEl.play();
        if (p && typeof p.catch === 'function') p.catch(() => {});
      }
    } catch (_) {}

    // 3. Synchronously create/resume AudioContext + fire 1-sample silent buffer inside user gesture
    const AudioCtor = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtor) return;
    if (!audioCtx || audioCtx.state === 'closed') {
      audioCtx = new AudioCtor();
    }
    try {
      if (audioCtx.state !== 'running') {
        const r = audioCtx.resume();
        if (r && typeof r.catch === 'function') r.catch(() => {});
      }
      const b = audioCtx.createBuffer(1, 1, audioCtx.sampleRate || 22050);
      const src = audioCtx.createBufferSource();
      src.buffer = b;
      src.connect(audioCtx.destination);
      src.start(0);
    } catch (_) {}
  }

  function scheduleSilentPause() {
    if (silentPauseTimer) clearTimeout(silentPauseTimer);
    // Keep session alive briefly so Play All transitions seamlessly on iOS, then release cleanly
    silentPauseTimer = setTimeout(() => {
      silentPauseTimer = null;
      if (silentAudioEl && !silentAudioEl.paused && !isPlaying()) {
        try { silentAudioEl.pause(); } catch (_) {}
      }
    }, 1500);
  }

  function stopAudio(completedNaturally = false) {
    stopTimers.forEach(id => clearTimeout(id));
    stopTimers = [];
    activeNodes.forEach(node => {
      try { node.stop(); } catch (_) {}
      try { node.disconnect(); } catch (_) {}
    });
    activeNodes = [];
    if (typeof activeCleanup === 'function') {
      const fn = activeCleanup;
      activeCleanup = null;
      try { fn(completedNaturally); } catch (_) {}
    }
    document.querySelectorAll('.play-btn.playing').forEach(btn => {
      btn.classList.remove('playing');
      btn.innerHTML = btn.dataset.idleLabel || '&#9654; Play';
    });
    scheduleSilentPause();
  }

  function scheduleNotes(notes, startAt, bpm) {
    const secPerBeat = 60.0 / (Number(bpm) > 0 ? Number(bpm) : 108);
    const master = audioCtx.createGain();
    master.gain.setValueAtTime(0.82, startAt);
    master.connect(audioCtx.destination);

    // Trim leading rests so playback starts promptly
    let firstPitch = 0;
    while (firstPitch < notes.length) {
      const ev = notes[firstPitch];
      const m = ev && typeof ev === 'object' && !Array.isArray(ev) ? ev.midi : (Array.isArray(ev) ? ev[0] : null);
      if (m !== null && m !== undefined && Number.isFinite(Number(m))) break;
      firstPitch += 1;
    }
    const trimmed = notes.slice(firstPitch);

    let t = startAt;
    trimmed.forEach(ev => {
      const midi = ev && typeof ev === 'object' && !Array.isArray(ev) ? ev.midi : (Array.isArray(ev) ? ev[0] : null);
      const rawBeats = ev && typeof ev === 'object' && !Array.isArray(ev) ? Number(ev.beats) : (Array.isArray(ev) ? Number(ev[1]) : 0.5);
      const isGrace = Boolean(ev && ev.grace);
      const safeBeats = Number.isFinite(rawBeats) ? rawBeats : 0.5;

      if (midi === null || midi === undefined || !Number.isFinite(Number(midi))) {
        t += Math.max(Math.min(safeBeats, 2.0) * secPerBeat, 0.08);
        return;
      }

      const dur = Math.max(safeBeats * secPerBeat, isGrace ? 0.06 : 0.08);
      const freq = 440 * Math.pow(2, (Number(midi) - 69) / 12);
      const osc1 = audioCtx.createOscillator();
      const osc2 = audioCtx.createOscillator();
      const g2 = audioCtx.createGain();
      const filter = audioCtx.createBiquadFilter();
      const env = audioCtx.createGain();

      // Warm plucked harpsichord / fortepiano hybrid voice
      osc1.type = 'triangle';
      osc2.type = 'sawtooth';
      osc1.frequency.setValueAtTime(freq, t);
      osc2.frequency.setValueAtTime(freq * 2, t);

      g2.gain.setValueAtTime(isGrace ? 0.09 : 0.13, t);

      filter.type = 'lowpass';
      filter.frequency.setValueAtTime(isGrace ? 2100 : 2500, t);
      filter.frequency.exponentialRampToValueAtTime(580, t + Math.max(dur * 0.95, 0.14));

      const peak = isGrace ? 0.11 : 0.17;
      env.gain.setValueAtTime(0.0001, t);
      env.gain.linearRampToValueAtTime(peak, t + 0.01);
      env.gain.exponentialRampToValueAtTime(0.0008, t + Math.max(dur * 1.08, 0.14));

      osc1.connect(filter);
      osc2.connect(g2);
      g2.connect(filter);
      filter.connect(env);
      env.connect(master);

      osc1.start(t);
      osc2.start(t);
      const endAt = t + dur + 0.12;
      osc1.stop(endAt);
      osc2.stop(endAt);
      activeNodes.push(osc1, osc2);
      t += dur;
    });

    return Math.max(0.2, t - startAt);
  }

  // Early-prime iOS Audio Session on first touch/click anywhere on the page
  try {
    const primeSession = () => {
      try {
        if (typeof navigator !== 'undefined' && navigator.audioSession && navigator.audioSession.type !== 'playback') {
          navigator.audioSession.type = 'playback';
        }
      } catch (_) {}
    };
    window.addEventListener('touchstart', primeSession, { once: true, passive: true });
    window.addEventListener('pointerdown', primeSession, { once: true, passive: true });
  } catch (_) {}

  function ensureAudioReady(cb) {
    unlockMobileAudioSync();
    if (!audioCtx) return;
    if (audioCtx.state !== 'running') {
      let called = false;
      const fire = () => {
        if (called) return;
        called = true;
        cb();
      };
      try {
        const p = audioCtx.resume();
        if (p && typeof p.then === 'function') {
          p.then(fire).catch(fire);
          // Safety fallback in case an in-app mobile WebView delays resolving resume()
          setTimeout(fire, 180);
          return;
        }
      } catch (_) {}
      fire();
      return;
    }
    cb();
  }

  function playNotes(notes, btnEl, opts = {}) {
    if (!Array.isArray(notes) || !notes.length) return;
    if (btnEl && btnEl.classList.contains('playing')) {
      stopAudio();
      return;
    }
    stopAudio();

    if (btnEl) {
      if (!btnEl.dataset.idleLabel) btnEl.dataset.idleLabel = btnEl.innerHTML;
      btnEl.classList.add('playing');
      btnEl.innerHTML = '&#9632; Stop';
    }

    ensureAudioReady(() => {
      if (btnEl && !btnEl.classList.contains('playing')) return;
      const startAt = audioCtx.currentTime + 0.05;
      const durSec = scheduleNotes(notes, startAt, opts.bpm);
      const totalMs = Math.max(220, Math.round(durSec * 1000) + 180);
      stopTimers.push(setTimeout(() => {
        stopAudio();
      }, totalMs));
    });
  }

  function playSequence(steps, btnEl, opts = {}) {
    const valid = (steps || []).filter(s => s && Array.isArray(s.notes) && s.notes.length);
    if (!valid.length) return;
    if (btnEl && btnEl.classList.contains('playing')) {
      stopAudio();
      return;
    }
    stopAudio();

    if (btnEl) {
      if (!btnEl.dataset.idleLabel) btnEl.dataset.idleLabel = btnEl.innerHTML;
      btnEl.classList.add('playing');
      btnEl.innerHTML = opts.playingLabel || '&#9632; Stop';
    }
    if (typeof opts.onCleanup === 'function') {
      activeCleanup = opts.onCleanup;
    }

    ensureAudioReady(() => {
      if (btnEl && !btnEl.classList.contains('playing')) return;
      const gapSec = Number(opts.gapSec) > 0 ? Number(opts.gapSec) : 0.36;
      const baseTime = audioCtx.currentTime + 0.05;
      let cursor = baseTime;

      valid.forEach((step, idx) => {
        const startDelayMs = Math.max(0, Math.round((cursor - audioCtx.currentTime) * 1000));
        const durSec = scheduleNotes(step.notes, cursor, step.bpm || opts.bpm);
        const endDelayMs = Math.max(startDelayMs + 120, Math.round((cursor + durSec - audioCtx.currentTime) * 1000) + 60);

        if (typeof step.onStart === 'function') {
          stopTimers.push(setTimeout(() => step.onStart(idx), startDelayMs));
        }
        if (typeof step.onEnd === 'function') {
          stopTimers.push(setTimeout(() => step.onEnd(idx), endDelayMs));
        }
        cursor += durSec + gapSec;
      });

      const totalMs = Math.max(250, Math.round((cursor - gapSec - audioCtx.currentTime) * 1000) + 200);
      stopTimers.push(setTimeout(() => {
        stopAudio(true);
        if (typeof opts.onComplete === 'function') {
          try { opts.onComplete(); } catch (_) {}
        }
      }, totalMs));
    });
  }

  function normalizePae(pae) {
    if (!pae) return '';
    let s = String(pae).trim();
    s = s.replace(/(%[GCFgcf][+-]?\d)(?=\S)/g, '$1 ');
    s = s.replace(/([A-Ga-g])(t?)\}\+/g, '$1+$2}');
    s = s.replace(/(?<![0-9.])\((\{?)([0-9]+\.?)(?=[^()]*;\d+\))/g, '$2($1');
    s = s.replace(/(?<![0-9.])\(3(\{?)([0-9]+\.?)([^()]+)\)/g, (m, brace, dur, body) => {
      if (body.includes(';')) return m;
      return `${dur}(${brace}${body};3)`;
    });
    return s;
  }

  function parseKeySig(keySig) {
    const acc = { C: 0, D: 0, E: 0, F: 0, G: 0, A: 0, B: 0 };
    if (!keySig) return acc;
    const s = String(keySig).trim().replace(/[\[\]]/g, '');
    let sign = null;
    for (const ch of s) {
      if (ch === 'x') sign = 1;
      else if (ch === 'b') sign = -1;
      else if (ch === 'n') sign = 0;
      else if (ch in acc && sign !== null) acc[ch] = sign;
    }
    return acc;
  }

  function expandBangRepeats(pae) {
    let out = '';
    let i = 0;
    let lastBlock = '';
    while (i < pae.length) {
      if (pae[i] === '!') {
        const j = pae.indexOf('!', i + 1);
        if (j === -1) { out += pae.slice(i + 1); break; }
        lastBlock = pae.slice(i + 1, j);
        out += lastBlock;
        i = j + 1;
        while (i < pae.length && pae[i] === 'f') { out += lastBlock; i += 1; }
      } else if (pae[i] === 'f' && lastBlock) {
        out += lastBlock;
        i += 1;
      } else {
        out += pae[i];
        i += 1;
      }
    }
    return out;
  }

  function matchInlineKeySig(s, start) {
    let i = start + 1;
    if (i >= s.length) return ['', i];
    let bracketed = false;
    if (s[i] === '[') { bracketed = true; i += 1; }
    const contentStart = i;
    if (i < s.length && s[i] === 'x') {
      i += 1;
      let oi = 0;
      while (i < s.length && oi < SHARP_ORDER.length && s[i] === SHARP_ORDER[oi]) { i += 1; oi += 1; }
    } else if (i < s.length && s[i] === 'b') {
      i += 1;
      let oi = 0;
      while (i < s.length && oi < FLAT_ORDER.length && s[i] === FLAT_ORDER[oi]) { i += 1; oi += 1; }
    } else if (i < s.length && s[i] === 'n') {
      i += 1;
      if (bracketed) {
        while (i < s.length && 'ABCDEFG'.includes(s[i])) i += 1;
      }
    }
    const ks = s.slice(contentStart, i);
    if (bracketed && i < s.length && s[i] === ']') i += 1;
    return [ks, i];
  }

  function tupletScaleForNum(num) {
    if (num <= 1) return 1.0;
    if (num === 2) return 1.5;
    if (num === 3) return 2 / 3;
    if (num === 4) return 0.75;
    if (num === 5) return 0.8;
    if (num === 6) return 4 / 6;
    if (num === 7) return 4 / 7;
    if (num === 9) return 8 / 9;
    return 1.0;
  }

  // Client-side PAEC -> [{midi, beats, grace?}] parser (mirrors pae.py semantics for Explorer playback)
  function parsePaeToNotes(pae, clef, keySig, timeSig, maxEvents = 48) {
    if (!pae || !String(pae).trim()) return [];
    const s = expandBangRepeats(normalizePae(pae));
    let keyAcc = parseKeySig(keySig || '');
    const barAcc = new Map();

    let octave = 4;
    let durPattern = [[0.25, 1.0]];
    let durIdx = 0;
    let pendingAcc = null;
    let inGraceSingle = false;
    let inGraceGroup = false;
    let tieNext = false;
    let chordPending = false;
    let chordNotes = [];
    let chordSlotDur = null;
    let chordHasTie = false;
    const tupletStack = [];

    const events = [];
    let prevMeasure = [];
    let curMeasure = [];

    function curTupletScale() {
      return tupletStack.reduce((a, b) => a * b, 1.0);
    }
    function nextDur() {
      const [base, mult] = durPattern[durIdx % durPattern.length];
      durIdx += 1;
      return base * mult;
    }
    function pushEvent(ev) {
      if (events.length < maxEvents) events.push(ev);
      if (!ev.grace) curMeasure.push({ ...ev });
    }
    function flushChord() {
      if (!chordNotes.length) { chordSlotDur = null; return; }
      const best = chordNotes.reduce((a, b) => (b.midi > a.midi ? b : a), chordNotes[0]);
      if (best.isGrace) {
        pushEvent({ midi: best.midi, beats: 0.14, grace: true });
      } else {
        const beats = Math.round(Math.max(best.dur * 4.0, 0.0625) * 10000) / 10000;
        const last = events.length ? events[events.length - 1] : null;
        if (tieNext && last && !last.grace && last.midi === best.midi) {
          last.beats = Math.round((last.beats + beats) * 10000) / 10000;
        } else {
          pushEvent({ midi: best.midi, beats });
        }
        tieNext = false;
      }
      if (chordHasTie) { tieNext = true; chordHasTie = false; }
      chordNotes = [];
      chordSlotDur = null;
    }

    let i = 0;
    const n = s.length;
    while (i < n && events.length < maxEvents) {
      const ch = s[i];
      if (/\s/.test(ch)) { i += 1; continue; }
      if (ch === '/') {
        flushChord();
        while (i < n && (s[i] === '/' || s[i] === ':')) i += 1;
        if (curMeasure.length) { prevMeasure = curMeasure.slice(); curMeasure = []; }
        barAcc.clear();
        continue;
      }
      if (ch === '%') {
        flushChord();
        const m = s.slice(i).match(/^%[GCFgcf][+-]?\d/);
        i += m ? m[0].length : 1;
        continue;
      }
      if (ch === '$') {
        flushChord();
        const [ks, ni] = matchInlineKeySig(s, i);
        if (ni > i + 1) { keyAcc = parseKeySig(ks); barAcc.clear(); i = ni; }
        else i += 1;
        continue;
      }
      if (ch === '@') {
        flushChord();
        const m = s.slice(i).match(/^@[0-9]+\/[0-9]+|^@[cCoO][./|]?/);
        i += m ? m[0].length : 1;
        continue;
      }
      if (ch === '=') {
        flushChord();
        const m = s.slice(i).match(/^=\d*/);
        i += m ? m[0].length : 1;
        continue;
      }
      if (ch === 'i') {
        flushChord();
        for (const ev of prevMeasure) {
          if (events.length >= maxEvents) break;
          pushEvent({ ...ev });
        }
        i += 1;
        continue;
      }
      if (ch === 'q') {
        flushChord();
        if (i + 1 < n && s[i + 1] === 'q') { inGraceGroup = true; i += 2; }
        else { inGraceSingle = true; i += 1; }
        continue;
      }
      if (ch === 'g') { flushChord(); inGraceSingle = true; i += 1; continue; }
      if (ch === 'r') { flushChord(); inGraceGroup = false; i += 1; continue; }
      if (ch === '+') {
        let j = i + 1;
        while (j < n && /\s/.test(s[j])) j += 1;
        if (j < n && s[j] === '^') { chordHasTie = true; i += 1; continue; }
        flushChord();
        tieNext = true;
        i += 1;
        continue;
      }
      if (ch === '^') { chordPending = true; i += 1; continue; }
      if (ch === '(') {
        let depth = 0, closeIdx = -1;
        for (let k = i; k < n; k += 1) {
          if (s[k] === '(') depth += 1;
          else if (s[k] === ')') { depth -= 1; if (depth === 0) { closeIdx = k; break; } }
        }
        let sc = 1.0;
        if (closeIdx !== -1) {
          const inner = s.slice(i + 1, closeIdx);
          const mSemi = inner.match(/;(\d+)$/);
          if (mSemi) sc = tupletScaleForNum(Number(mSemi[1]));
          else {
            const noteMatches = inner.replace(/qq.*?r|[qg][A-G]|\^[A-G]/g, '').match(/[A-G-]/g);
            if (noteMatches && noteMatches.length === 3) sc = 2 / 3;
          }
        }
        tupletStack.push(sc);
        i += 1;
        continue;
      }
      if (ch === ';') {
        const m = s.slice(i).match(/^;\d+/);
        i += m ? m[0].length : 1;
        continue;
      }
      if (ch === ')') { if (tupletStack.length) tupletStack.pop(); i += 1; continue; }
      if (ch === "'") {
        let cnt = 0;
        while (i < n && s[i] === "'") { cnt += 1; i += 1; }
        octave = 3 + cnt;
        continue;
      }
      if (ch === ',') {
        let cnt = 0;
        while (i < n && s[i] === ',') { cnt += 1; i += 1; }
        octave = 4 - cnt;
        continue;
      }
      if (ch === 'x') {
        if (i + 1 < n && s[i + 1] === 'x') { pendingAcc = 2; i += 2; }
        else { pendingAcc = 1; i += 1; }
        continue;
      }
      if (ch === 'b') {
        if (i + 1 < n && s[i + 1] === 'b') { pendingAcc = -2; i += 2; }
        else { pendingAcc = -1; i += 1; }
        continue;
      }
      if (ch === 'n') { pendingAcc = 0; i += 1; continue; }
      if (ch in DURATION_MAP) {
        flushChord();
        const pat = [];
        while (i < n && s[i] in DURATION_MAP) {
          const dval = DURATION_MAP[s[i]];
          i += 1;
          let dots = 0;
          while (i < n && s[i] === '.') { dots += 1; i += 1; }
          const mult = dots > 0 ? 2.0 - Math.pow(0.5, dots) : 1.0;
          pat.push([dval, mult]);
        }
        durPattern = pat;
        durIdx = 0;
        continue;
      }
      if (ch === '.') {
        let dots = 0;
        while (i < n && s[i] === '.') { dots += 1; i += 1; }
        const base0 = durPattern[durIdx % durPattern.length][0];
        durPattern = [[base0, 2.0 - Math.pow(0.5, dots)]];
        durIdx = 0;
        continue;
      }
      if (ch === '-') {
        flushChord();
        const rdur = nextDur() * curTupletScale();
        if (events.length > 0) {
          pushEvent({ midi: null, beats: Math.round(Math.min(rdur * 4.0, 4.0) * 10000) / 10000 });
        }
        pendingAcc = null;
        inGraceSingle = false;
        tieNext = false;
        i += 1;
        continue;
      }
      if (ch in LETTER_SEMITONE) {
        if (!chordPending) flushChord();
        const isCont = chordPending;
        chordPending = false;
        const isGrace = inGraceSingle || inGraceGroup;
        const barKey = `${ch}${octave}`;
        let acc = 0;
        if (pendingAcc !== null) {
          acc = pendingAcc;
          if (!isGrace) barAcc.set(barKey, acc);
          pendingAcc = null;
        } else if (barAcc.has(barKey)) {
          acc = barAcc.get(barKey);
        } else {
          acc = keyAcc[ch] || 0;
        }
        const midi = (octave + 1) * 12 + LETTER_SEMITONE[ch] + acc;
        let dur = 0.0625;
        if (!isGrace) {
          if (isCont && chordSlotDur !== null) dur = chordSlotDur;
          else { dur = nextDur() * curTupletScale(); chordSlotDur = dur; }
        }
        chordNotes.push({ midi, dur, isGrace });
        if (inGraceSingle) { flushChord(); inGraceSingle = false; }
        i += 1;
        continue;
      }
      i += 1;
    }
    flushChord();
    return events;
  }

  function inferBpm(label, timeSig) {
    const s = String(label || '').toLowerCase();
    let bpm = 108;
    if (s.includes('largo') || s.includes('grave')) bpm = 62;
    else if (s.includes('adagio')) bpm = 68;
    else if (s.includes('andantino')) bpm = 96;
    else if (s.includes('andante')) bpm = 86;
    else if (s.includes('allegretto')) bpm = 108;
    else if (s.includes('presto')) bpm = 140;
    else if (s.includes('allegro')) bpm = 124;
    const ts = String(timeSig || '').trim().toLowerCase();
    if ((ts === 'c/' || ts === '2/2') && bpm < 130) bpm += 12;
    return bpm;
  }

  function renderContourSVG(notes) {
    const pitched = (notes || [])
      .filter(n => n && n.midi !== null && n.midi !== undefined && !n.grace)
      .map(n => Number(n.midi));
    if (pitched.length < 2) return '';
    const minP = Math.min(...pitched) - 1;
    const maxP = Math.max(...pitched) + 1;
    const W = 320, H = 76, padX = 12, padY = 11;
    const pts = pitched.map((p, idx) => {
      const x = padX + (idx / (pitched.length - 1)) * (W - padX * 2);
      const y = H - padY - ((p - minP) / Math.max(maxP - minP, 1)) * (H - padY * 2);
      return [x, y];
    });
    const pathD = pts.map((pt, idx) => `${idx === 0 ? 'M' : 'L'}${pt[0].toFixed(1)},${pt[1].toFixed(1)}`).join(' ');
    const areaD = `${pathD} L${pts[pts.length - 1][0].toFixed(1)},${H - 4} L${pts[0][0].toFixed(1)},${H - 4} Z`;
    const dots = pts.map(pt => `<circle cx="${pt[0].toFixed(1)}" cy="${pt[1].toFixed(1)}" r="2.9" fill="#e3b35c" stroke="#141822" stroke-width="1.1"/>`).join('');
    const gid = `cg_${Math.floor(Math.random() * 1e6)}`;
    return `<svg class="contour-svg" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" aria-hidden="true">
      <defs>
        <linearGradient id="${gid}" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#34c2a7" stop-opacity="0.34"/>
          <stop offset="100%" stop-color="#34c2a7" stop-opacity="0.0"/>
        </linearGradient>
      </defs>
      <line x1="0" y1="20" x2="${W}" y2="20" stroke="rgba(255,255,255,0.07)"/>
      <line x1="0" y1="38" x2="${W}" y2="38" stroke="rgba(255,255,255,0.07)"/>
      <line x1="0" y1="56" x2="${W}" y2="56" stroke="rgba(255,255,255,0.07)"/>
      <path d="${areaD}" fill="url(#${gid})"/>
      <path d="${pathD}" fill="none" stroke="#34c2a7" stroke-width="2" stroke-linejoin="round"/>
      ${dots}
    </svg>`;
  }

  function isPlaying() {
    return stopTimers.length > 0 || activeNodes.length > 0 || Boolean(document.querySelector('.play-btn.playing'));
  }

  return { playNotes, playSequence, stopAudio, stopAll: stopAudio, isPlaying, parsePaeToNotes, normalizePae, inferBpm, renderContourSVG };
})();
