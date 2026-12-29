// Production Three.js 3D Attribution Constellation (all 18 audited findings + 2D Canvas fallback + reduced-motion support)
window.initRismConstellation = function initRismConstellation(siteData) {
  const canvas = document.getElementById('constellation-canvas');
  if (!canvas || !siteData || !Array.isArray(siteData.findings) || !siteData.findings.length) return;

  const FINDINGS = siteData.findings;
  const reducedMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  // Source catalog & corpus hubs on left hemisphere (all Part 1 + Part 2 hubs)
  const SOURCE_HUBS = {
    breitkopf:         { x: -13.4, y:  4.2, z:  2.4, label: 'Breitkopf (1762–87)', color: 0xe3b35c },
    ringmacher:        { x: -12.6, y:  2.4, z:  4.4, label: 'Ringmacher (1773)',   color: 0xe3b35c },
    sarasin:           { x: -13.0, y:  0.8, z:  2.6, label: 'Sarasin (Basel)',     color: 0xe3b35c },
    dresden_church:    { x: -11.8, y: -0.6, z: -1.4, label: 'Dresden Church',      color: 0x34c2a7 },
    brtnice:           { x: -12.4, y: -2.0, z:  3.6, label: 'Brtnice (1752)',      color: 0xe3b35c },
    munich_1648:       { x: -13.2, y: -3.4, z:  1.2, label: 'Munich Court (1648)', color: 0xe3b35c },
    schaffgotsch:      { x: -11.6, y: -4.6, z:  3.0, label: 'Schaffgotsch',        color: 0x34c2a7 },
    usti:              { x: -12.8, y: -5.6, z: -0.4, label: 'Ústí / Hnilička',     color: 0x34c2a7 },
    fuchs_haydn:       { x: -11.2, y:  5.4, z: -1.6, label: 'Fuchs Haydn',         color: 0xa78bfa },
    cpe_bach:          { x: -12.0, y:  3.6, z: -2.8, label: 'C. P. E. Bach',       color: 0x34c2a7 },
    scheibe_schw:      { x: -11.0, y:  1.8, z: -3.4, label: 'Scheibe SchW',        color: 0xe3b35c },
    opac_sbn:          { x: -13.6, y: -1.0, z: -2.6, label: 'OPAC SBN (Italy)',    color: 0xa78bfa },
    philidor:          { x: -13.8, y:  1.6, z: -0.8, label: 'CMBV Philidor',       color: 0xa78bfa },
    werkverzeichnisse: { x: -11.8, y: -3.0, z: -3.2, label: 'Werkverzeichnisse',   color: 0x34c2a7 },
    curated_kern:      { x: -12.2, y:  5.8, z:  1.2, label: 'Curated **kern',      color: 0x34c2a7 },
    esser_skala:       { x: -11.4, y: -5.8, z:  1.6, label: 'Esser-Skala',         color: 0x34c2a7 },
    opera_libretti:    { x: -13.0, y: -4.2, z: -2.4, label: 'Corago Libretti',     color: 0x34c2a7 }
  };

  const TIER_COLORS = {
    rediscovery: 0xe3b35c,
    conflict:    0xa78bfa,
    attribution: 0x34c2a7,
    rejected:    0xd99b52
  };
  const TIER_HEX = {
    rediscovery: '#e3b35c',
    conflict:    '#a78bfa',
    attribution: '#34c2a7',
    rejected:    '#d99b52'
  };

  let currentMode = 'all'; // 'all' | 'lost' | 'timeline'
  let activeIdx = 0; // Start on #2 Fasch or #1 Agnesi — let's start on #2 Fasch (index 1) for balanced spotlight
  if (FINDINGS.length > 1) activeIdx = 1;

  const hudBadge   = document.getElementById('hud-badge');
  const hudTitle   = document.getElementById('hud-title');
  const hudRoute   = document.getElementById('hud-route');
  const hudPae     = document.getElementById('hud-pae');
  const hudPlay    = document.getElementById('hud-play');
  const hudDossier = document.getElementById('hud-dossier');
  const hudCounter = document.getElementById('hud-counter');
  const hudPills   = document.getElementById('hud-pills');
  const hudPrev    = document.getElementById('hud-prev');
  const hudNext    = document.getElementById('hud-next');

  // Show 6 diverse quick-pick pills spanning Part 1 + Part 2 crown jewels, plus prev/next across all findings
  const quickPickList = [1, 0];
  ['R9-02', 'munich_1648:p056_r01', 'munich_1648:p051_r02', 'R10-05', 'dime:3842:u3_opening'].forEach(jid => {
    const found = FINDINGS.findIndex(x => x.jsonl_id === jid);
    if (found >= 0 && !quickPickList.includes(found)) quickPickList.push(found);
  });
  const QUICK_INDICES = quickPickList.slice(0, 6).filter(i => i < FINDINGS.length);

  let rerenderStatic = null;

  function shortComposer(name) {
    const clean = String(name || '').replace(/['"]/g, '');
    if (clean.includes('→')) return clean.split('→')[1].trim().split(' ').slice(-1)[0];
    return clean.split(' ').slice(-1)[0];
  }

  function updateHud(idx) {
    activeIdx = ((idx % FINDINGS.length) + FINDINGS.length) % FINDINGS.length;
    const f = FINDINGS[activeIdx];
    if (!f) return;

    if (hudBadge) {
      hudBadge.textContent = `#${f.index} · ${f.tier_short} · ${f.year}`;
      hudBadge.style.color = TIER_HEX[f.tier] || '#34c2a7';
    }
    if (hudTitle) {
      hudTitle.textContent = `${f.composer_short} — ${f.work_title.split('(')[0].trim()}`;
    }
    if (hudRoute) {
      hudRoute.innerHTML = `<span>${escapeHtml(f.source_label)}</span> &rarr; ${escapeHtml(f.rism_shelfmark)} (${escapeHtml(f.rism_library.split(',')[0])})`;
    }
    if (hudPae) {
      hudPae.textContent = `PAEC (${f.rism_clef} ${f.rism_key_sig || 'nat'} ${f.rism_time_sig}): ${f.rism_pae}`;
    }
    if (hudCounter) {
      hudCounter.textContent = `${activeIdx + 1} / ${FINDINGS.length}`;
    }
    if (hudPlay && window.RISM_AUDIO) {
      hudPlay.classList.remove('playing');
      hudPlay.innerHTML = '&#9654; Play 2-Bar Incipit';
      hudPlay.dataset.idleLabel = '&#9654; Play 2-Bar Incipit';
      hudPlay.onclick = () => window.RISM_AUDIO.playNotes(f.notes, hudPlay, { bpm: f.bpm });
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
        btn.classList.toggle('active', Number(btn.dataset.idx) === activeIdx);
      });
    }
    if (rerenderStatic) rerenderStatic();
  }

  function escapeHtml(s) {
    return String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
  }

  if (hudPills) {
    hudPills.innerHTML = QUICK_INDICES.map(i => {
      const f = FINDINGS[i];
      return `<button type="button" class="arc-pill ${i === activeIdx ? 'active' : ''}" data-idx="${i}">${escapeHtml(shortComposer(f.composer_short))} · ${f.year}</button>`;
    }).join('');
    hudPills.querySelectorAll('.arc-pill').forEach(btn => {
      btn.addEventListener('click', () => {
        lastUserTouch = Date.now();
        updateHud(Number(btn.dataset.idx));
      });
    });
  }

  if (hudPrev) {
    hudPrev.addEventListener('click', () => {
      lastUserTouch = Date.now();
      updateHud(activeIdx - 1);
    });
  }
  if (hudNext) {
    hudNext.addEventListener('click', () => {
      lastUserTouch = Date.now();
      updateHud(activeIdx + 1);
    });
  }

  document.querySelectorAll('.mode-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.mode-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      currentMode = btn.dataset.mode || 'all';
      if (currentMode === 'lost' && FINDINGS[activeIdx].tier !== 'rediscovery') {
        const firstLost = FINDINGS.findIndex(x => x.tier === 'rediscovery');
        if (firstLost >= 0) updateHud(firstLost);
      }
      if (rerenderStatic) rerenderStatic();
    });
  });

  let lastUserTouch = 0;
  canvas.addEventListener('pointerdown', () => { lastUserTouch = Date.now(); });
  if (!reducedMotion) {
    setInterval(() => {
      if (Date.now() - lastUserTouch > 15000 && !document.hidden) {
        if (currentMode === 'lost') {
          const lostIndices = FINDINGS.map((f, i) => (f.tier === 'rediscovery' ? i : -1)).filter(i => i >= 0);
          const pos = lostIndices.indexOf(activeIdx);
          updateHud(lostIndices[(pos + 1) % lostIndices.length]);
        } else {
          updateHud(activeIdx + 1);
        }
      }
    }, 7500);
  }

  updateHud(activeIdx);

  // ==================== THREE.JS WEBGL SCENE ====================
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
      // Fall through cleanly to 2D Canvas fallback
    }
  }
  initCanvas2DFallback();

  function initThreeScene() {
    const THREE = window.THREE;
    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));

    const scene = new THREE.Scene();
    scene.fog = new THREE.FogExp2(0x0c101a, 0.016);

    const camera = new THREE.PerspectiveCamera(42, 1, 0.1, 200);
    camera.position.set(1.5, 2.2, 31.5);

    const world = new THREE.Group();
    world.position.set(2.6, 0, 0);
    scene.add(world);

    // 1. Archival celestial stave rings
    const ringMat = new THREE.LineBasicMaterial({ color: 0xb88738, transparent: true, opacity: 0.13 });
    [9.2, 13.8, 18.2].forEach(r => {
      const pts = [];
      for (let a = 0; a <= 96; a += 1) {
        const th = (a / 96) * Math.PI * 2;
        pts.push(new THREE.Vector3(Math.cos(th) * r, Math.sin(th) * r * 0.48, Math.sin(th * 2) * 1.4));
      }
      const line = new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), ringMat);
      line.rotation.x = 0.42;
      world.add(line);
    });

    // 2. RISM 2.15M Incipits Starfield Cloud
    const STAR_COUNT = 2200;
    const starPos = new Float32Array(STAR_COUNT * 3);
    const starCol = new Float32Array(STAR_COUNT * 3);
    const cBlue = new THREE.Color(0x5282e8);
    const cIce  = new THREE.Color(0xc5dafc);
    const cTeal = new THREE.Color(0x34c2a7);
    const cGold = new THREE.Color(0xe3b35c);

    // Deterministic pseudo-random for crisp repeatable starfield
    let seed = 1762;
    const rand = () => {
      seed = (seed * 1664525 + 1013904223) % 4294967296;
      return seed / 4294967296;
    };

    for (let i = 0; i < STAR_COUNT; i += 1) {
      const u = rand();
      const v = rand();
      const theta = u * 2.0 * Math.PI;
      const phi = Math.acos(2.0 * v - 1.0);
      const radius = 5.4 + Math.pow(rand(), 0.72) * 11.4;
      const cx = i < 1760 ? 6.6 : -11.2;
      starPos[i * 3]     = cx + radius * Math.sin(phi) * Math.cos(theta) * (i < 1760 ? 1.05 : 0.42);
      starPos[i * 3 + 1] = radius * Math.sin(phi) * Math.sin(theta) * 0.68;
      starPos[i * 3 + 2] = radius * Math.cos(phi) * 0.72;

      const mix = rand();
      const col = i >= 1760 ? cGold : (mix < 0.56 ? cBlue : (mix < 0.85 ? cIce : cTeal));
      starCol[i * 3] = col.r;
      starCol[i * 3 + 1] = col.g;
      starCol[i * 3 + 2] = col.b;
    }
    const starGeo = new THREE.BufferGeometry();
    starGeo.setAttribute('position', new THREE.BufferAttribute(starPos, 3));
    starGeo.setAttribute('color', new THREE.BufferAttribute(starCol, 3));
    const stars = new THREE.Points(starGeo, new THREE.PointsMaterial({
      size: 0.16,
      vertexColors: true,
      transparent: true,
      opacity: 0.76,
      blending: THREE.AdditiveBlending,
      depthWrite: false
    }));
    world.add(stars);

    // 3. Thematic Catalog Hubs (left)
    const hubGeo = new THREE.SphereGeometry(0.42, 20, 20);
    const haloGeo = new THREE.RingGeometry(0.56, 0.75, 32);
    Object.values(SOURCE_HUBS).forEach(sp => {
      const m = new THREE.Mesh(hubGeo, new THREE.MeshBasicMaterial({ color: sp.color }));
      m.position.set(sp.x, sp.y, sp.z);
      world.add(m);
      const h = new THREE.Mesh(haloGeo, new THREE.MeshBasicMaterial({
        color: sp.color, transparent: true, opacity: 0.42, side: THREE.DoubleSide
      }));
      h.position.copy(m.position);
      world.add(h);
    });

    // 4. All 18 Audited Attribution Arcs + Raycast-Clickable Archive Target Nodes
    const arcObjs = [];
    const clickableMeshes = [];
    const pulseGeo = new THREE.SphereGeometry(0.18, 10, 10);
    const targetGeo = new THREE.SphereGeometry(0.36, 16, 16);
    const hitGeo = new THREE.SphereGeometry(0.75, 10, 10);

    FINDINGS.forEach((f, idx) => {
      const sp = SOURCE_HUBS[f.source_catalog] || SOURCE_HUBS.breitkopf;
      const start = new THREE.Vector3(sp.x, sp.y, sp.z);
      const [gx, gy] = Array.isArray(f.archive_geo) ? f.archive_geo : [0.5, 0.5];
      // Slight deterministic jitter when multiple findings share an archive city (e.g. Berlin)
      const jitterX = ((idx % 3) - 1) * 0.55;
      const jitterY = (((idx * 7) % 5) - 2) * 0.42;
      const end = new THREE.Vector3(
        2.2 + gx * 12.2 + jitterX,
        -6.4 + gy * 13.0 + jitterY,
        ((idx % 7) - 3) * 1.85
      );
      const mid = start.clone().lerp(end, 0.5);
      mid.y += 2.6 + (idx % 4) * 1.15;
      mid.z += (idx % 2 === 0 ? 2.8 : -2.4);

      const curve = new THREE.QuadraticBezierCurve3(start, mid, end);
      const pts = curve.getPoints(56);
      const baseColor = TIER_COLORS[f.tier] || 0xe3b35c;
      const isLost = f.tier === 'rediscovery';

      const lineMat = new THREE.LineBasicMaterial({
        color: baseColor,
        transparent: true,
        opacity: 0.34
      });
      const line = new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), lineMat);
      world.add(line);

      const tNode = new THREE.Mesh(targetGeo, new THREE.MeshBasicMaterial({
        color: baseColor, transparent: true, opacity: 0.92
      }));
      tNode.position.copy(end);
      world.add(tNode);

      // Larger invisible hit-sphere for easy clicking
      const hitMesh = new THREE.Mesh(hitGeo, new THREE.MeshBasicMaterial({ visible: false }));
      hitMesh.position.copy(end);
      hitMesh.userData = { findingIdx: idx };
      world.add(hitMesh);
      clickableMeshes.push(hitMesh);

      const pulses = reducedMotion ? [] : [0, 0.5].map(offset => {
        const pm = new THREE.Mesh(pulseGeo, new THREE.MeshBasicMaterial({
          color: 0xffffff, transparent: true, opacity: 0.92
        }));
        world.add(pm);
        return { mesh: pm, t: (offset + idx * 0.11) % 1, speed: 0.0024 + (idx % 4) * 0.0004 };
      });

      arcObjs.push({ idx, f, isLost, curve, line, lineMat, tNode, pulses, baseColor });
    });

    // Pointer orbit + Raycaster node click/hover
    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();
    let targetRotY = -0.14, targetRotX = 0.08;
    let curRotY = targetRotY, curRotX = targetRotX;
    let dragging = false, downX = 0, downY = 0, prevX = 0, prevY = 0;

    function pickNode(clientX, clientY) {
      const rect = canvas.getBoundingClientRect();
      pointer.x = ((clientX - rect.left) / rect.width) * 2 - 1;
      pointer.y = -((clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(pointer, camera);
      const hits = raycaster.intersectObjects(clickableMeshes, false);
      return hits.length ? hits[0].object.userData.findingIdx : -1;
    }

    canvas.addEventListener('pointerdown', e => {
      dragging = true;
      downX = prevX = e.clientX;
      downY = prevY = e.clientY;
    });

    window.addEventListener('pointerup', e => {
      if (!dragging) return;
      dragging = false;
      const moved = Math.hypot(e.clientX - downX, e.clientY - downY);
      if (moved < 6) {
        const hitIdx = pickNode(e.clientX, e.clientY);
        if (hitIdx >= 0) {
          lastUserTouch = Date.now();
          updateHud(hitIdx);
        }
      }
    });

    window.addEventListener('pointermove', e => {
      if (dragging) {
        targetRotY += (e.clientX - prevX) * 0.0045;
        targetRotX = Math.max(-0.55, Math.min(0.55, targetRotX + (e.clientY - prevY) * 0.0035));
        prevX = e.clientX;
        prevY = e.clientY;
        if (reducedMotion) renderSingleFrame(0);
      } else if (e.target === canvas) {
        const hitIdx = pickNode(e.clientX, e.clientY);
        canvas.classList.toggle('node-hover', hitIdx >= 0);
      }
    });

    function resize() {
      const rect = canvas.parentElement.getBoundingClientRect();
      renderer.setSize(rect.width, rect.height, false);
      camera.aspect = rect.width / Math.max(rect.height, 1);
      camera.updateProjectionMatrix();
      if (reducedMotion) renderSingleFrame(0);
    }
    window.addEventListener('resize', resize);

    function applySceneState(elapsed, instant) {
      let goalCamX = 1.5, goalCamY = 2.2, goalCamZ = 31.5;
      let autoDrift = reducedMotion ? 0 : Math.sin(elapsed * 0.16) * 0.12;
      if (currentMode === 'lost') {
        goalCamX = 0.6; goalCamY = 1.0; goalCamZ = 28.0;
      } else if (currentMode === 'timeline') {
        goalCamX = 4.2; goalCamY = 8.4; goalCamZ = 29.5;
        autoDrift = reducedMotion ? 0.22 : (0.24 + Math.sin(elapsed * 0.14) * 0.08);
      }

      const lerpFactor = instant ? 1.0 : 0.045;
      camera.position.x += (goalCamX - camera.position.x) * lerpFactor;
      camera.position.y += (goalCamY - camera.position.y) * lerpFactor;
      camera.position.z += (goalCamZ - camera.position.z) * lerpFactor;
      camera.lookAt(1.8, 0, 0);

      curRotY += (targetRotY + autoDrift - curRotY) * lerpFactor;
      curRotX += (targetRotX - curRotX) * lerpFactor;
      world.rotation.y = curRotY;
      world.rotation.x = curRotX;
      if (!reducedMotion) stars.rotation.y = elapsed * 0.013;

      arcObjs.forEach(a => {
        const isActive = a.idx === activeIdx;
        const hiddenByMode = currentMode === 'lost' && !a.isLost;
        const goalOpacity = hiddenByMode ? 0.06 : (isActive ? 0.98 : 0.28);
        a.lineMat.opacity = instant ? goalOpacity : a.lineMat.opacity + (goalOpacity - a.lineMat.opacity) * 0.08;
        const baseScale = isActive ? (reducedMotion ? 1.55 : 1.5 + Math.sin(elapsed * 4) * 0.16) : (hiddenByMode ? 0.45 : 0.85);
        a.tNode.scale.setScalar(baseScale);

        a.pulses.forEach(p => {
          p.t = (p.t + (isActive ? p.speed * 1.6 : p.speed)) % 1;
          p.mesh.position.copy(a.curve.getPoint(p.t));
          p.mesh.visible = !hiddenByMode;
          p.mesh.scale.setScalar(isActive ? 1.3 : 0.68);
        });
      });
    }

    function renderSingleFrame(elapsed) {
      applySceneState(elapsed, reducedMotion);
      renderer.render(scene, camera);
    }

    rerenderStatic = () => {
      if (reducedMotion) renderSingleFrame(0);
    };

    resize();
    if (reducedMotion) {
      renderSingleFrame(0);
      return;
    }

    const clock = new THREE.Clock();
    function animate() {
      requestAnimationFrame(animate);
      if (document.hidden) return;
      renderSingleFrame(clock.getElapsedTime());
    }
    animate();
  }

  // ==================== 2D CANVAS FALLBACK ====================
  function initCanvas2DFallback() {
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    let seed = 1767;
    const rand = () => { seed = (seed * 1664525 + 1013904223) % 4294967296; return seed / 4294967296; };
    const stars = Array.from({ length: 380 }, () => ({
      x: rand(), y: rand(), r: 0.7 + rand() * 1.5, a: 0.2 + rand() * 0.65
    }));
    let tick = 0;
    let nodeCoords = [];

    function drawFrame() {
      const rect = canvas.parentElement.getBoundingClientRect();
      if (canvas.width !== Math.round(rect.width) || canvas.height !== Math.round(rect.height)) {
        canvas.width = Math.round(rect.width);
        canvas.height = Math.round(rect.height);
      }
      const W = canvas.width, H = canvas.height;
      ctx.clearRect(0, 0, W, H);
      if (!reducedMotion) tick += 0.008;

      stars.forEach(s => {
        const twinkle = reducedMotion ? 1 : (0.72 + 0.28 * Math.sin(tick * 2 + s.x * 12));
        ctx.fillStyle = `rgba(140, 180, 250, ${s.a * twinkle})`;
        ctx.beginPath();
        ctx.arc(s.x * W, s.y * H, s.r, 0, Math.PI * 2);
        ctx.fill();
      });

      nodeCoords = [];
      FINDINGS.forEach((f, i) => {
        const isLost = f.tier === 'rediscovery';
        const hiddenByMode = currentMode === 'lost' && !isLost;
        const sx = W * 0.42;
        const sy = H * (0.2 + (i / FINDINGS.length) * 0.6);
        const [gx, gy] = Array.isArray(f.archive_geo) ? f.archive_geo : [0.5, 0.5];
        const ex = W * (0.60 + gx * 0.34);
        const ey = H * (0.82 - gy * 0.58);
        const cx = (sx + ex) * 0.5;
        const cy = Math.min(sy, ey) - 55 - (i % 3) * 18;
        const active = i === activeIdx;

        ctx.strokeStyle = hiddenByMode
          ? 'rgba(255,255,255,0.05)'
          : (active ? (TIER_HEX[f.tier] || '#e3b35c') : 'rgba(52,194,167,0.28)');
        ctx.lineWidth = active ? 2.2 : 1.0;
        ctx.beginPath();
        ctx.moveTo(sx, sy);
        ctx.quadraticCurveTo(cx, cy, ex, ey);
        ctx.stroke();

        ctx.fillStyle = hiddenByMode ? 'rgba(255,255,255,0.12)' : (TIER_HEX[f.tier] || '#e3b35c');
        ctx.beginPath();
        ctx.arc(ex, ey, active ? 5.2 : 3.0, 0, Math.PI * 2);
        ctx.fill();
        nodeCoords.push({ idx: i, x: ex, y: ey });

        if (!reducedMotion && !hiddenByMode) {
          const t = (tick * (active ? 0.52 : 0.28) + i * 0.13) % 1;
          const px = (1 - t) * (1 - t) * sx + 2 * (1 - t) * t * cx + t * t * ex;
          const py = (1 - t) * (1 - t) * sy + 2 * (1 - t) * t * cy + t * t * ey;
          ctx.fillStyle = '#ffffff';
          ctx.beginPath();
          ctx.arc(px, py, active ? 3.4 : 2.0, 0, Math.PI * 2);
          ctx.fill();
        }
      });
    }

    canvas.addEventListener('click', e => {
      const rect = canvas.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const y = e.clientY - rect.top;
      let best = -1, bestDist = 18;
      nodeCoords.forEach(nc => {
        const d = Math.hypot(nc.x - x, nc.y - y);
        if (d < bestDist) { bestDist = d; best = nc.idx; }
      });
      if (best >= 0) {
        lastUserTouch = Date.now();
        updateHud(best);
      }
    });

    rerenderStatic = drawFrame;
    if (reducedMotion) {
      drawFrame();
      window.addEventListener('resize', drawFrame);
      return;
    }
    function loop() {
      if (!document.hidden) drawFrame();
      requestAnimationFrame(loop);
    }
    loop();
  }
};
