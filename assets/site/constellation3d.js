// Unobstructed Storytelling Attribution Constellation:
// LEFT: Glowing colored balls (known historical catalog incipits).
// RIGHT: Huge dense cluster of 280 bright white balls (anonymous RISM manuscripts).
// Continuously (every ~2.1s), a left ball shoots 5 feeler arcs into the right white cluster ->
// 4 non-matches retract -> bright golden light flash pops on the match ->
// the matched white ball permanently changes to the left ball's color AND its golden connection stays lit!
window.initRismConstellation = function initRismConstellation(siteData) {
  const canvas = document.getElementById('constellation-canvas');
  const hasHud = Boolean(document.getElementById('hud-title'));
  if ((!canvas && !hasHud) || !siteData || !Array.isArray(siteData.findings) || !siteData.findings.length) return;

  const byAnchor = new Map(siteData.findings.map(f => [f.anchor, f]));
  const heroList = (siteData.hero_anchors || [])
    .map(a => byAnchor.get(a))
    .filter(Boolean);
  const SPOTLIGHT = heroList.length ? heroList : siteData.findings.slice(0, 10);
  const reducedMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  const TIER_COLORS = {
    rediscovery: 0xe8ba64,
    conflict:    0xb094ff,
    attribution: 0x38d4b7,
    rejected:    0xd99b52
  };
  const TIER_HEX = {
    rediscovery: '#e8ba64',
    conflict:    '#b094ff',
    attribution: '#38d4b7',
    rejected:    '#d99b52'
  };

  // ==================== TOP-10 HERO SHEET-MUSIC SPOTLIGHT CARD ====================
  let activeSpotIdx = 0;
  let lastUserTouch = 0;

  const hudBadge   = document.getElementById('hud-badge');
  const hudTitle   = document.getElementById('hud-title');
  const hudRoute   = document.getElementById('hud-route');
  const hudVisuals = document.getElementById('hud-visuals');
  const hudPae     = document.getElementById('hud-pae');
  const hudPlay    = document.getElementById('hud-play');
  const hudPlayAll = document.getElementById('hud-play-all');
  const hudDossier = document.getElementById('hud-dossier');
  const hudCounter = document.getElementById('hud-counter');
  const hudPills   = document.getElementById('hud-pills');
  const hudPrev    = document.getElementById('hud-prev');
  const hudNext    = document.getElementById('hud-next');
  const stageCount = document.getElementById('stage-match-count');

  let triggerSpotlightFeeler = null;
  let playAllActive = false;
  let playAllTimer = null;

  function resetPlayAllBtn() {
    if (hudPlayAll) {
      hudPlayAll.classList.remove('playing');
      hudPlayAll.innerHTML = '&#9654; Play All';
      hudPlayAll.dataset.idleLabel = '&#9654; Play All';
    }
  }

  function stopPlayAll(alsoStopAudio = true) {
    playAllActive = false;
    if (playAllTimer) {
      clearTimeout(playAllTimer);
      playAllTimer = null;
    }
    resetPlayAllBtn();
    if (alsoStopAudio && window.RISM_AUDIO) {
      window.RISM_AUDIO.stopAudio();
    }
  }

  function buildSpotlightSteps(f) {
    const catPane = document.getElementById('hud-pane-cat');
    const rismPane = document.getElementById('hud-pane-rism');
    return [
      {
        notes: f.catalog_notes || f.notes,
        bpm: f.bpm,
        onStart: () => setHudPaneActive(catPane, rismPane, 'pane-playing', '▶ Playing Catalog'),
        onEnd: () => clearHudHighlights()
      },
      {
        notes: f.notes,
        bpm: f.bpm,
        onStart: () => setHudPaneActive(rismPane, catPane, 'pane-playing-rism', '▶ Playing Manuscript'),
        onEnd: () => { lastUserTouch = Date.now(); clearHudHighlights(); }
      }
    ];
  }

  function runPlayAllAt(idx) {
    if (!playAllActive || !window.RISM_AUDIO || idx >= SPOTLIGHT.length) {
      stopPlayAll(false);
      return;
    }
    updateHud(idx, { preservePlayAll: true });
    const f = SPOTLIGHT[activeSpotIdx];
    if (!f) { stopPlayAll(false); return; }

    // Clear .playing right before playSequence so audio.js doesn't treat auto-advance as a manual stop toggle
    if (hudPlayAll) hudPlayAll.classList.remove('playing');
    window.RISM_AUDIO.playSequence(buildSpotlightSteps(f), hudPlayAll, {
      bpm: f.bpm,
      playingLabel: `&#9632; Stop (${activeSpotIdx + 1}/${SPOTLIGHT.length})`,
      onCleanup: (completedNaturally) => {
        lastUserTouch = Date.now();
        clearHudHighlights();
        if (!completedNaturally) {
          playAllActive = false;
          if (playAllTimer) { clearTimeout(playAllTimer); playAllTimer = null; }
          resetPlayAllBtn();
        }
      },
      onComplete: () => {
        if (!playAllActive) return;
        const nextIdx = activeSpotIdx + 1;
        if (nextIdx >= SPOTLIGHT.length) {
          stopPlayAll(false);
          return;
        }
        // Keep button visibly active during the brief pause between pieces
        if (hudPlayAll) {
          hudPlayAll.classList.add('playing');
          hudPlayAll.innerHTML = `&#9632; Stop (${nextIdx + 1}/${SPOTLIGHT.length})`;
        }
        playAllTimer = setTimeout(() => {
          playAllTimer = null;
          if (playAllActive) runPlayAllAt(nextIdx);
        }, 650);
      }
    });
  }

  function escapeHtml(s) {
    return String(s ?? '').replace(/[&<>"']/g, c => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
    })[c]);
  }

  function shortComposer(name) {
    const clean = String(name || '').replace(/['"]/g, '');
    if (clean.includes('→')) return clean.split('→')[1].trim().split(' ').slice(-1)[0];
    if (clean.includes('Lombardini')) return 'Sirmen';
    if (clean.includes('Carl Philipp Emanuel')) return 'C.P.E. Bach';
    if (clean.includes('Carl Stamitz')) return 'C. Stamitz';
    return clean.split(' ').slice(-1)[0];
  }

  function clearHudHighlights() {
    document.querySelectorAll('#hud-visuals .hud-vis-pane').forEach(el => {
      el.classList.remove('pane-playing', 'pane-playing-rism', 'pane-dimmed');
      const chip = el.querySelector('.hud-vis-chip');
      if (chip && chip.dataset.idleChip) chip.textContent = chip.dataset.idleChip;
    });
  }

  function setHudPaneActive(activeEl, otherEl, cls, activeLabel) {
    clearHudHighlights();
    if (activeEl) {
      const chip = activeEl.querySelector('.hud-vis-chip');
      if (chip && !chip.dataset.idleChip) chip.dataset.idleChip = chip.textContent;
      activeEl.classList.add(cls);
      if (chip && activeLabel) chip.textContent = activeLabel;
    }
    if (otherEl) otherEl.classList.add('pane-dimmed');
  }

  function updateHud(idx, opts = {}) {
    activeSpotIdx = ((idx % SPOTLIGHT.length) + SPOTLIGHT.length) % SPOTLIGHT.length;
    const f = SPOTLIGHT[activeSpotIdx];
    if (!f) return;

    if (hudBadge) {
      hudBadge.textContent = `Top ${activeSpotIdx + 1} / ${SPOTLIGHT.length} · ${f.tier_short} · ${f.year}`;
      hudBadge.style.color = TIER_HEX[f.tier] || '#38d4b7';
    }
    if (hudTitle) {
      hudTitle.textContent = `${f.composer_short} — ${f.work_title.split('(')[0].trim()}`;
    }
    if (hudRoute) {
      hudRoute.innerHTML = `<span>${escapeHtml(f.source_label)}</span> &rarr; ${escapeHtml(f.rism_shelfmark)} (${escapeHtml(f.rism_library.split(',')[0])})`;
    }
    if (hudVisuals) {
      const srcImg = f.extra_facsimile_img || f.excerpt_img;
      const srcLabel = f.extra_facsimile_img ? 'Original Manuscript Page' : (f.excerpt_is_scan || f.batch === 'part1' ? `${f.source_label} Catalog Scan` : `${f.source_label} Catalog`);
      const witnessLabel = f.hero_witness_label || 'Anonymous Library Manuscript';
      hudVisuals.innerHTML = `
        <div class="hud-vis-pane hud-vis-parchment" id="hud-pane-cat">
          <span class="hud-vis-chip">${escapeHtml(srcLabel)}</span>
          <img src="${escapeHtml(srcImg)}" alt="${escapeHtml(srcLabel)} for ${escapeHtml(f.composer_short)}" />
        </div>
        <div class="hud-vis-pane hud-vis-white" id="hud-pane-rism">
          <span class="hud-vis-chip">${escapeHtml(witnessLabel)}</span>
          <img src="${escapeHtml(f.rism_img)}" alt="${escapeHtml(witnessLabel)} (${escapeHtml(f.rism_shelfmark)})" />
        </div>
      `;
    }
    if (hudPae) {
      hudPae.textContent = `PAE (${f.rism_clef} ${f.rism_key_sig || 'nat'} ${f.rism_time_sig}): ${f.rism_pae}`;
    }
    if (hudCounter) {
      hudCounter.textContent = `${activeSpotIdx + 1} / ${SPOTLIGHT.length}`;
    }
    if (hudPlay && window.RISM_AUDIO) {
      hudPlay.classList.remove('playing');
      hudPlay.innerHTML = '&#9654; Listen';
      hudPlay.dataset.idleLabel = '&#9654; Listen';
      hudPlay.onclick = () => {
        lastUserTouch = Date.now();
        if (playAllActive) stopPlayAll(false);
        const playSeqFn = window.RISM_AUDIO.playSequence;
        if (typeof playSeqFn !== 'function') {
          window.RISM_AUDIO.playNotes(f.notes, hudPlay, { bpm: f.bpm });
          return;
        }
        playSeqFn(buildSpotlightSteps(f), hudPlay, {
          bpm: f.bpm,
          onCleanup: () => { lastUserTouch = Date.now(); clearHudHighlights(); }
        });
      };
    }
    if (hudPlayAll && window.RISM_AUDIO && !opts.preservePlayAll) {
      resetPlayAllBtn();
      hudPlayAll.onclick = () => {
        lastUserTouch = Date.now();
        if (playAllActive) {
          stopPlayAll(true);
          return;
        }
        playAllActive = true;
        const startIdx = activeSpotIdx >= SPOTLIGHT.length - 1 ? 0 : activeSpotIdx;
        runPlayAllAt(startIdx);
      };
    }
    if (hudDossier) {
      hudDossier.onclick = () => {
        if (window.RISM_APP && window.RISM_APP.openCaseDrawer) {
          window.RISM_APP.openCaseDrawer(f.anchor);
        } else {
          window.location.href = `./discoveries.html#${encodeURIComponent(f.anchor)}`;
        }
      };
    }
    if (hudPills) {
      hudPills.querySelectorAll('.arc-pill').forEach(btn => {
        btn.classList.toggle('active', Number(btn.dataset.idx) === activeSpotIdx);
      });
    }
    if (opts.fireFeeler && triggerSpotlightFeeler) {
      triggerSpotlightFeeler(activeSpotIdx);
    }
  }

  if (hudPills) {
    hudPills.innerHTML = SPOTLIGHT.map((f, i) =>
      `<button type="button" class="arc-pill ${i === activeSpotIdx ? 'active' : ''}" data-idx="${i}">${escapeHtml(shortComposer(f.composer_short))}</button>`
    ).join('');
    hudPills.querySelectorAll('.arc-pill').forEach(btn => {
      btn.addEventListener('click', () => {
        lastUserTouch = Date.now();
        if (playAllActive) stopPlayAll(true);
        updateHud(Number(btn.dataset.idx), { fireFeeler: true });
      });
    });
  }
  if (hudPrev) {
    hudPrev.addEventListener('click', () => {
      lastUserTouch = Date.now();
      if (playAllActive) stopPlayAll(true);
      updateHud(activeSpotIdx - 1, { fireFeeler: true });
    });
  }
  if (hudNext) {
    hudNext.addEventListener('click', () => {
      lastUserTouch = Date.now();
      if (playAllActive) stopPlayAll(true);
      updateHud(activeSpotIdx + 1, { fireFeeler: true });
    });
  }

  // Calmly advance the Top-10 Spotlight card every 8.5s ONLY when music is NOT playing and user isn't interacting
  if (hasHud) {
    updateHud(0);
    if (!reducedMotion) {
      setInterval(() => {
        if (document.hidden || playAllActive) return;
        if (window.RISM_AUDIO && typeof window.RISM_AUDIO.isPlaying === 'function' && window.RISM_AUDIO.isPlaying()) return;
        if (Date.now() - lastUserTouch > 14000) {
          updateHud(activeSpotIdx + 1, { fireFeeler: false });
        }
      }, 8500);
    }
  }

  // Only initialize the 3D constellation stage if the canvas exists on this page (discoveries.html)
  if (!canvas) return;

  // ==================== CONTINUOUS 36-MATCH CONSTELLATION MODEL ====================
  // Deterministic PRNG for clean repeatable clusters
  let seed = 1767;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return seed / 4294967296;
  };

  const MAX_CONNECTIONS = 36;
  const RIGHT_TOTAL = 280; // Huge dense cluster of 280 white anonymous balls on the right!

  // Left cluster: 36 colored catalog balls
  const LEFT_BALLS = [];
  for (let i = 0; i < MAX_CONNECTIONS; i += 1) {
    const f = i < SPOTLIGHT.length ? SPOTLIGHT[i] : siteData.findings[i % siteData.findings.length];
    const angle = (i / MAX_CONNECTIONS) * Math.PI * 2 * 3.1;
    const rad = Math.sqrt((i + 0.5) / MAX_CONNECTIONS) * 4.5;
    LEFT_BALLS.push({
      idx: i,
      tier: f.tier,
      colorHex: TIER_COLORS[f.tier] || 0xe8ba64,
      cssColor: TIER_HEX[f.tier] || '#e8ba64',
      x: -13.2 + Math.cos(angle) * rad * 0.85,
      y: Math.sin(angle) * rad * 0.92,
      z: (rand() - 0.5) * 4.2
    });
  }

  // Right cluster: HUGE spherical galaxy of 280 bright WHITE balls representing anonymous library manuscripts
  const RIGHT_BALLS = [];
  for (let j = 0; j < RIGHT_TOTAL; j += 1) {
    const u = rand();
    const v = rand();
    const theta = u * Math.PI * 2;
    const phi = Math.acos(2 * v - 1);
    const rad = Math.pow(rand(), 0.56) * 6.9;
    RIGHT_BALLS.push({
      idx: j,
      x: 9.8 + rad * Math.sin(phi) * Math.cos(theta) * 1.12,
      y: rad * Math.sin(phi) * Math.sin(theta) * 0.72,
      z: rad * Math.cos(phi) * 0.85,
      matchedBy: -1 // index into LEFT_BALLS once illuminated
    });
  }

  // Pick 36 well-distributed target white balls inside the huge right cluster + 4 decoy white balls per feeler
  const TARGET_RIGHT_IDX = [];
  const usedTargets = new Set();
  for (let i = 0; i < MAX_CONNECTIONS; i += 1) {
    let pick = (i * 7 + 5) % RIGHT_TOTAL;
    while (usedTargets.has(pick)) pick = (pick + 1) % RIGHT_TOTAL;
    usedTargets.add(pick);
    TARGET_RIGHT_IDX.push(pick);
  }
  const DECOY_RIGHT_IDX = Array.from({ length: MAX_CONNECTIONS }, (_, i) => {
    const decoys = [];
    for (let k = 0; k < 4; k += 1) {
      let d = (i * 13 + k * 53 + 19) % RIGHT_TOTAL;
      if (d === TARGET_RIGHT_IDX[i]) d = (d + 1) % RIGHT_TOTAL;
      decoys.push(d);
    }
    return decoys;
  });

  // Animation state machine: fires a fresh match every ~2.1s!
  const PROBE_S = 0.55;
  const RETRACT_S = 0.40;
  const FLASH_S = 0.65;
  const STEP_S = 2.05;

  let activeConn = 0;
  let stepStartMs = performance.now();
  const litConnections = new Set(); // indices 0..35 permanently lit with golden line + colored right ball

  if (reducedMotion) {
    for (let i = 0; i < 18; i += 1) {
      litConnections.add(i);
      RIGHT_BALLS[TARGET_RIGHT_IDX[i]].matchedBy = i;
    }
  }

  function updateStageCounter() {
    if (stageCount) {
      stageCount.textContent = `${litConnections.size} connected`;
    }
  }

  function advanceConnection(forcedIdx) {
    if (typeof forcedIdx === 'number') {
      activeConn = ((forcedIdx % MAX_CONNECTIONS) + MAX_CONNECTIONS) % MAX_CONNECTIONS;
    } else {
      if (litConnections.size >= MAX_CONNECTIONS) {
        // Reset wave gracefully after all 36 have lit up
        litConnections.clear();
        RIGHT_BALLS.forEach(rb => { rb.matchedBy = -1; });
        activeConn = 0;
      } else {
        activeConn = (activeConn + 1) % MAX_CONNECTIONS;
        let guard = 0;
        while (litConnections.has(activeConn) && guard < MAX_CONNECTIONS) {
          activeConn = (activeConn + 1) % MAX_CONNECTIONS;
          guard += 1;
        }
      }
    }
    stepStartMs = performance.now();
  }

  function probeWebGLAvailable() {
    try {
      const probe = document.createElement('canvas');
      const gl = probe.getContext('webgl2', { failIfMajorPerformanceCaveat: false })
        || probe.getContext('webgl', { failIfMajorPerformanceCaveat: false })
        || probe.getContext('experimental-webgl');
      if (!gl) return false;
      const lose = gl.getExtension && gl.getExtension('WEBGL_lose_context');
      if (lose) lose.loseContext();
      return true;
    } catch (_) {
      return false;
    }
  }

  if (typeof window.THREE !== 'undefined' && probeWebGLAvailable()) {
    try {
      initThreeScene();
      return;
    } catch (_) {
      // Clean fallback to 2D Canvas
    }
  }
  initCanvas2DFallback();

  // ==================== THREE.JS WEBGL STAGE ====================
  function initThreeScene() {
    const THREE = window.THREE;
    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(34, 1, 0.1, 220);

    const world = new THREE.Group();
    scene.add(world);

    // Subtle deep background stars
    const bgPos = new Float32Array(300 * 3);
    for (let i = 0; i < 300; i += 1) {
      bgPos[i * 3]     = (rand() - 0.5) * 52;
      bgPos[i * 3 + 1] = (rand() - 0.5) * 18;
      bgPos[i * 3 + 2] = -8 - rand() * 12;
    }
    const bgGeo = new THREE.BufferGeometry();
    bgGeo.setAttribute('position', new THREE.BufferAttribute(bgPos, 3));
    world.add(new THREE.Points(bgGeo, new THREE.PointsMaterial({
      size: 0.11, color: 0x7b9ce0, transparent: true, opacity: 0.35, depthWrite: false
    })));

    // 1. LEFT CLUSTER: 36 Colored Catalog Balls
    const leftGeo = new THREE.SphereGeometry(0.24, 14, 14);
    const leftMeshes = LEFT_BALLS.map(lb => {
      const m = new THREE.Mesh(leftGeo, new THREE.MeshBasicMaterial({ color: lb.colorHex }));
      m.position.set(lb.x, lb.y, lb.z);
      world.add(m);
      return m;
    });

    // 2. RIGHT CLUSTER: HUGE Dense Cluster of 280 Bright White Anonymous Balls
    const whiteCol = new THREE.Color(0xf4f8ff);
    const rightGeo = new THREE.SphereGeometry(0.20, 12, 12);
    const rightMat = new THREE.MeshBasicMaterial({ color: 0xffffff });
    const rightInst = new THREE.InstancedMesh(rightGeo, rightMat, RIGHT_TOTAL);
    const dummy = new THREE.Object3D();
    const instColors = RIGHT_BALLS.map(() => whiteCol.clone());

    RIGHT_BALLS.forEach((rb, j) => {
      dummy.position.set(rb.x, rb.y, rb.z);
      const s = 0.64 + (j % 5) * 0.14;
      dummy.scale.setScalar(s);
      dummy.updateMatrix();
      rightInst.setMatrixAt(j, dummy.matrix);
      rightInst.setColorAt(j, whiteCol);
    });
    rightInst.instanceMatrix.needsUpdate = true;
    rightInst.instanceColor.needsUpdate = true;
    world.add(rightInst);

    // 3. Persistent Glowing Golden / Colored Connection Arcs (STAY LIT after match!)
    const SEG = 44;
    const persistentArcs = [];
    for (let i = 0; i < MAX_CONNECTIONS; i += 1) {
      const lb = LEFT_BALLS[i];
      const rb = RIGHT_BALLS[TARGET_RIGHT_IDX[i]];
      const start = new THREE.Vector3(lb.x, lb.y, lb.z);
      const end = new THREE.Vector3(rb.x, rb.y, rb.z);
      const mid = start.clone().lerp(end, 0.5);
      mid.y += ((i % 2 === 0 ? 1 : -1) * (1.2 + (i % 4) * 0.65));
      mid.z += (i % 3 - 1) * 1.6;
      const curve = new THREE.QuadraticBezierCurve3(start, mid, end);
      const geo = new THREE.BufferGeometry().setFromPoints(curve.getPoints(SEG));
      const mat = new THREE.LineBasicMaterial({
        color: 0xf4c96b, // Warm golden light stays lit!
        transparent: true,
        opacity: 0.0
      });
      const line = new THREE.Line(geo, mat);
      world.add(line);
      persistentArcs.push({ curve, mat, line, colorHex: lb.colorHex });
    }

    // 4. Active Feeler Probes (1 winner + 4 decoys that shoot out then retract!)
    const feelers = [];
    for (let k = 0; k < 5; k += 1) {
      const geo = new THREE.BufferGeometry();
      geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array((SEG + 1) * 3), 3));
      geo.setDrawRange(0, 0);
      const mat = new THREE.LineBasicMaterial({
        color: k === 0 ? 0xffdc84 : 0xdce7ff,
        transparent: true,
        opacity: 0.0
      });
      const line = new THREE.Line(geo, mat);
      world.add(line);
      feelers.push({ geo, mat, line, isWinner: k === 0 });
    }

    // 5. Golden Light Flash + Expanding Halo Ring on Matched Right Ball
    const flashRingMat = new THREE.MeshBasicMaterial({
      color: 0xffe28a, transparent: true, opacity: 0, side: THREE.DoubleSide,
      blending: THREE.AdditiveBlending, depthWrite: false
    });
    const flashRing = new THREE.Mesh(new THREE.RingGeometry(0.32, 0.62, 32), flashRingMat);
    world.add(flashRing);

    const flashCoreMat = new THREE.MeshBasicMaterial({
      color: 0xfff3c4, transparent: true, opacity: 0,
      blending: THREE.AdditiveBlending, depthWrite: false
    });
    const flashCore = new THREE.Mesh(new THREE.SphereGeometry(0.75, 16, 16), flashCoreMat);
    world.add(flashCore);

    function loadFeelersFor(connIdx) {
      const lb = LEFT_BALLS[connIdx];
      const start = new THREE.Vector3(lb.x, lb.y, lb.z);
      const targets = [TARGET_RIGHT_IDX[connIdx], ...DECOY_RIGHT_IDX[connIdx]];
      targets.forEach((rIdx, k) => {
        const rb = RIGHT_BALLS[rIdx];
        const end = new THREE.Vector3(rb.x, rb.y, rb.z);
        const mid = start.clone().lerp(end, 0.5);
        mid.y += (k === 0 ? ((connIdx % 2 === 0 ? 1 : -1) * (1.2 + (connIdx % 4) * 0.65)) : ((k - 2) * 2.2));
        mid.z += (k % 2 === 0 ? 1.8 : -1.8);
        const pts = new THREE.QuadraticBezierCurve3(start, mid, end).getPoints(SEG);
        const attr = feelers[k].geo.getAttribute('position');
        for (let p = 0; p <= SEG; p += 1) {
          attr.setXYZ(p, pts[p].x, pts[p].y, pts[p].z);
        }
        attr.needsUpdate = true;
        feelers[k].mat.color.setHex(k === 0 ? 0xffdc84 : 0xcfe0ff);
      });
      const winRb = RIGHT_BALLS[TARGET_RIGHT_IDX[connIdx]];
      flashRing.position.set(winRb.x, winRb.y, winRb.z);
      flashCore.position.copy(flashRing.position);
      flashRingMat.color.setHex(lb.colorHex);
    }

    triggerSpotlightFeeler = spotIdx => {
      advanceConnection(spotIdx);
      loadFeelersFor(activeConn);
    };
    loadFeelersFor(0);

    function resize() {
      const rect = canvas.parentElement.getBoundingClientRect();
      renderer.setSize(rect.width, rect.height, false);
      const aspect = rect.width / Math.max(rect.height, 1);
      camera.aspect = aspect;
      camera.updateProjectionMatrix();

      // Full-bleed Discoveries hero background: left catalog balls glow behind left scrim while
      // golden arcs streak across center into the completely unobstructed huge white galaxy on the right!
      const isNarrow = rect.width < 720;
      const vFov = (camera.fov * Math.PI) / 180;
      const hFov = 2 * Math.atan(Math.tan(vFov / 2) * Math.max(aspect, 0.5));
      const fitX = (isNarrow ? 18.4 : 18.8) / Math.tan(hFov / 2);
      const fitY = (isNarrow ? 8.2 : 7.6) / Math.tan(vFov / 2);
      camera.position.set(0, 0.2, Math.min(72, Math.max(fitX, fitY, 27)));
      camera.lookAt(0, 0, 0);
      world.position.set(isNarrow ? 0 : 1.6, 0, 0);
    }
    window.addEventListener('resize', resize);
    resize();

    function renderFrame(elapsed) {
      const now = performance.now();
      let dt = reducedMotion ? 1.8 : (now - stepStartMs) / 1000.0;
      const lockTime = PROBE_S + RETRACT_S;

      if (!reducedMotion && dt >= STEP_S) {
        advanceConnection();
        loadFeelersFor(activeConn);
        dt = 0;
      }

      // Gentle 3D depth sway
      if (!reducedMotion) {
        world.rotation.y = Math.sin(elapsed * 0.22) * 0.08;
        world.rotation.x = Math.sin(elapsed * 0.16) * 0.04;
      }

      // Lock match as soon as feelers retract!
      if (dt >= lockTime && !litConnections.has(activeConn)) {
        litConnections.add(activeConn);
        RIGHT_BALLS[TARGET_RIGHT_IDX[activeConn]].matchedBy = activeConn;
        updateStageCounter();
      }

      // Animate Left Colored Catalog Balls
      leftMeshes.forEach((m, i) => {
        const isAct = i === activeConn;
        const isLit = litConnections.has(i);
        const s = isAct ? (1.45 + Math.sin(elapsed * 7) * 0.16) : (isLit ? 1.12 : 0.9);
        m.scale.setScalar(s);
      });

      // Animate Right Huge White Cluster -> Matched Balls Permanently Keep Left Ball's Color!
      let colorsDirty = false;
      RIGHT_BALLS.forEach((rb, j) => {
        const targetCol = rb.matchedBy >= 0
          ? new THREE.Color(LEFT_BALLS[rb.matchedBy].colorHex)
          : whiteCol;
        if (instColors[j].distanceToSquared ? true : true) {
          instColors[j].lerp(targetCol, reducedMotion ? 1.0 : 0.18);
          rightInst.setColorAt(j, instColors[j]);
          colorsDirty = true;
        }
        dummy.position.set(rb.x, rb.y, rb.z);
        const isMatched = rb.matchedBy >= 0;
        const isActWin = rb.matchedBy === activeConn;
        const s = isActWin ? 1.65 : (isMatched ? 1.38 : (0.72 + (j % 5) * 0.12));
        dummy.scale.setScalar(s);
        dummy.updateMatrix();
        rightInst.setMatrixAt(j, dummy.matrix);
      });
      rightInst.instanceMatrix.needsUpdate = true;
      if (colorsDirty) rightInst.instanceColor.needsUpdate = true;

      // Persistent Golden Connection Arcs STAY LIT!
      persistentArcs.forEach((pa, i) => {
        const isLit = litConnections.has(i);
        const isAct = i === activeConn;
        const goalOp = !isLit ? 0.0 : (isAct ? 1.0 : 0.72);
        pa.mat.opacity += (goalOp - pa.mat.opacity) * (reducedMotion ? 1.0 : 0.18);
      });

      // Active Feeler Probes -> Retract Decoys -> Golden Light Flash
      if (!reducedMotion) {
        if (dt < PROBE_S) {
          const p = Math.min(1, dt / PROBE_S);
          const eased = 1 - Math.pow(1 - p, 2.2);
          const cnt = Math.max(2, Math.floor(eased * (SEG + 1)));
          feelers.forEach((fl, k) => {
            fl.geo.setDrawRange(0, cnt);
            fl.mat.opacity = k === 0 ? 0.92 : 0.55;
          });
          flashRingMat.opacity = 0;
          flashCoreMat.opacity = 0;
        } else if (dt < lockTime) {
          const p = (dt - PROBE_S) / RETRACT_S;
          const rem = Math.max(0, 1 - p * p);
          const cnt = Math.floor(rem * (SEG + 1));
          feelers.forEach((fl, k) => {
            if (k === 0) {
              fl.geo.setDrawRange(0, SEG + 1);
              fl.mat.opacity = 0.98;
            } else {
              fl.geo.setDrawRange(0, cnt);
              fl.mat.opacity = 0.55 * rem;
            }
          });
          flashRingMat.opacity = 0;
          flashCoreMat.opacity = 0;
        } else {
          // Winner locked! Hide feeler temp lines (persistent golden arc stays lit!), pop golden flash!
          feelers.forEach(fl => { fl.geo.setDrawRange(0, 0); fl.mat.opacity = 0; });
          const fdt = dt - lockTime;
          if (fdt < FLASH_S) {
            const fp = fdt / FLASH_S;
            flashRing.scale.setScalar(0.9 + fp * 4.8);
            flashRing.lookAt(camera.position);
            flashRingMat.opacity = (1 - fp) * 0.98;
            flashCore.scale.setScalar(1.9 - fp * 1.1);
            flashCoreMat.opacity = (1 - fp) * 0.95;
          } else {
            flashRingMat.opacity = 0;
            flashCoreMat.opacity = 0;
          }
        }
      }

      renderer.render(scene, camera);
    }

    updateStageCounter();
    if (reducedMotion) {
      renderFrame(0);
      return;
    }
    const clock = new THREE.Clock();
    function loop() {
      requestAnimationFrame(loop);
      if (!document.hidden) renderFrame(clock.getElapsedTime());
    }
    loop();
  }

  // ==================== 2D CANVAS FALLBACK (SAME HUGE WHITE CLUSTER + PERSISTENT GOLD) ====================
  function initCanvas2DFallback() {
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    function proj(pt, W, H) {
      const nx = (pt.x + 19.0) / 38.0;
      const ny = (7.4 - pt.y) / 14.8;
      return { x: nx * W, y: 0.08 * H + ny * 0.84 * H };
    }

    function drawQuad(p0, pc, p1, frac) {
      const n = Math.max(2, Math.round(30 * frac));
      ctx.beginPath();
      ctx.moveTo(p0.x, p0.y);
      for (let i = 1; i <= n; i += 1) {
        const t = i / 30;
        const x = (1 - t) * (1 - t) * p0.x + 2 * (1 - t) * t * pc.x + t * t * p1.x;
        const y = (1 - t) * (1 - t) * p0.y + 2 * (1 - t) * t * pc.y + t * t * p1.y;
        ctx.lineTo(x, y);
      }
      ctx.stroke();
    }

    triggerSpotlightFeeler = spotIdx => advanceConnection(spotIdx);

    function drawFrame() {
      const rect = canvas.parentElement.getBoundingClientRect();
      if (canvas.width !== Math.round(rect.width) || canvas.height !== Math.round(rect.height)) {
        canvas.width = Math.round(rect.width);
        canvas.height = Math.round(rect.height);
      }
      const W = canvas.width, H = canvas.height;
      ctx.clearRect(0, 0, W, H);

      const now = performance.now();
      let dt = reducedMotion ? 1.8 : (now - stepStartMs) / 1000.0;
      const lockTime = PROBE_S + RETRACT_S;
      if (!reducedMotion && dt >= STEP_S) { advanceConnection(); dt = 0; }
      if (dt >= lockTime && !litConnections.has(activeConn)) {
        litConnections.add(activeConn);
        RIGHT_BALLS[TARGET_RIGHT_IDX[activeConn]].matchedBy = activeConn;
        updateStageCounter();
      }

      // 1. Persistent golden connection arcs that STAY LIT
      litConnections.forEach(i => {
        const p0 = proj(LEFT_BALLS[i], W, H);
        const p1 = proj(RIGHT_BALLS[TARGET_RIGHT_IDX[i]], W, H);
        const pc = { x: (p0.x + p1.x) * 0.5, y: (p0.y + p1.y) * 0.5 + (i % 2 === 0 ? -24 : 24) };
        ctx.strokeStyle = i === activeConn ? '#ffe28a' : 'rgba(244,201,107,0.58)';
        ctx.lineWidth = i === activeConn ? 2.2 : 1.15;
        drawQuad(p0, pc, p1, 1.0);
      });

      // 2. Active feelers -> retract non-matches
      if (!reducedMotion && dt < lockTime) {
        const p0 = proj(LEFT_BALLS[activeConn], W, H);
        const targets = [TARGET_RIGHT_IDX[activeConn], ...DECOY_RIGHT_IDX[activeConn]];
        targets.forEach((rIdx, k) => {
          const p1 = proj(RIGHT_BALLS[rIdx], W, H);
          const pc = { x: (p0.x + p1.x) * 0.5, y: (p0.y + p1.y) * 0.5 + (k === 0 ? -24 : (k - 2) * 28) };
          let frac = dt < PROBE_S ? Math.min(1, dt / PROBE_S) : (k === 0 ? 1 : Math.max(0, 1 - (dt - PROBE_S) / RETRACT_S));
          if (frac > 0.02) {
            ctx.strokeStyle = k === 0 ? '#ffe28a' : 'rgba(210,226,255,0.52)';
            ctx.lineWidth = k === 0 ? 2.2 : 1.0;
            drawQuad(p0, pc, p1, frac);
          }
        });
      }

      // 3. Left colored catalog balls
      LEFT_BALLS.forEach(lb => {
        const p = proj(lb, W, H);
        ctx.fillStyle = lb.cssColor;
        ctx.beginPath();
        ctx.arc(p.x, p.y, lb.idx === activeConn ? 4.6 : 3.0, 0, Math.PI * 2);
        ctx.fill();
      });

      // 4. Right HUGE white cluster (matched ones permanently colored!)
      RIGHT_BALLS.forEach(rb => {
        const p = proj(rb, W, H);
        const matched = rb.matchedBy >= 0;
        ctx.fillStyle = matched ? LEFT_BALLS[rb.matchedBy].cssColor : 'rgba(242,246,255,0.84)';
        ctx.beginPath();
        ctx.arc(p.x, p.y, matched ? 4.2 : 2.3, 0, Math.PI * 2);
        ctx.fill();
      });

      // 5. Golden match flash ring
      const fdt = dt - lockTime;
      if (!reducedMotion && fdt >= 0 && fdt < FLASH_S) {
        const fp = fdt / FLASH_S;
        const p = proj(RIGHT_BALLS[TARGET_RIGHT_IDX[activeConn]], W, H);
        ctx.strokeStyle = '#ffe28a';
        ctx.globalAlpha = 1 - fp;
        ctx.lineWidth = 2.5;
        ctx.beginPath();
        ctx.arc(p.x, p.y, 5 + fp * 24, 0, Math.PI * 2);
        ctx.stroke();
        ctx.globalAlpha = 1;
      }
    }

    updateStageCounter();
    if (reducedMotion) { drawFrame(); window.addEventListener('resize', drawFrame); return; }
    function loop() {
      if (!document.hidden) drawFrame();
      requestAnimationFrame(loop);
    }
    loop();
  }
};
