// Shared Site v2 Controller: Navigation, Slide-Over Case Dossier Drawer, Home & Discoveries pages
(() => {
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  })[c]);

  // ==================== MOBILE NAVIGATION ====================
  const navToggle = document.querySelector('.nav-toggle');
  const navLinks = document.getElementById('primary-nav-links');
  if (navToggle && navLinks) {
    navToggle.addEventListener('click', () => {
      const open = navLinks.classList.toggle('open');
      navToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    navLinks.querySelectorAll('a').forEach(a => {
      a.addEventListener('click', () => {
        navLinks.classList.remove('open');
        navToggle.setAttribute('aria-expanded', 'false');
      });
    });
  }

  const page = document.body.dataset.page || '';
  if (page !== 'home' && page !== 'discoveries') {
    return;
  }

  // ==================== SHARED CASE DOSSIER DRAWER ====================
  const backdrop = document.getElementById('drawer-backdrop');
  const drawer = document.getElementById('case-drawer');
  let SITE_DATA = null;
  let FINDING_BY_ANCHOR = new Map();

  function closeCaseDrawer() {
    if (window.RISM_AUDIO) window.RISM_AUDIO.stopAudio();
    if (backdrop) backdrop.classList.remove('open');
    if (drawer) {
      drawer.classList.remove('open');
      drawer.setAttribute('aria-hidden', 'true');
    }
  }

  if (backdrop) backdrop.addEventListener('click', closeCaseDrawer);
  window.addEventListener('keydown', e => {
    if (e.key === 'Escape') {
      closeCaseDrawer();
      if (navLinks) navLinks.classList.remove('open');
    }
  });

  function openCaseDrawer(anchor, opts = {}) {
    const f = FINDING_BY_ANCHOR.get(anchor);
    if (!f || !drawer || !backdrop) return;

    const audio = window.RISM_AUDIO;
    const extraHtml = f.extra_facsimile_img ? `
      <div class="extra-facsimile-box">
        <label>${esc(f.extra_facsimile_caption || 'Primary Manuscript Opening')}</label>
        <img src="${esc(f.extra_facsimile_img)}" alt="${esc(f.extra_facsimile_caption || f.work_title)}" />
      </div>` : '';

    const actionPills = [];
    (f.edition_links || []).forEach(ed => {
      actionPills.push(`<a class="edition-pill" href="${esc(ed.href)}" target="_blank" rel="noopener">${esc(ed.label)} &#8599;</a>`);
    });
    if (f.facsimile_url) {
      actionPills.push(`<a class="edition-pill" href="${esc(f.facsimile_url)}" target="_blank" rel="noopener">${esc(f.facsimile_label || 'Open-Access Facsimile ↗')}</a>`);
    }
    if (f.scan_url) {
      actionPills.push(`<a class="edition-pill edition-pill-soft" href="${esc(f.scan_url)}" target="_blank" rel="noopener">${esc(f.scan_label)} &#8599;</a>`);
    }
    actionPills.push(`<a class="edition-pill edition-pill-soft" href="${esc(f.rism_url)}" target="_blank" rel="noopener">RISM Record (${esc(f.rism_id)}) &#8599;</a>`);

    const ivStr = (f.interval_tokens || []).join(', ');
    const textMeta = f.rism_text ? `<div><span>Vocal Text</span><em>&ldquo;${esc(f.rism_text)}&rdquo;</em></div>` : '';

    drawer.innerHTML = `
      <button type="button" class="drawer-close" id="close-drawer-btn" aria-label="Close dossier">&times;</button>
      <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
        <span class="badge ${esc(f.badge_class)}">#${f.index} &middot; ${esc(f.tier_label)}</span>
        <span class="id-chip">${esc(f.jsonl_id)}</span>
      </div>
      <h2 class="drawer-heading">${esc(f.composer_display)}</h2>
      <div class="drawer-work">${esc(f.work_title)}</div>
      <div class="drawer-route">
        ${esc(f.catalog_citation)} &rarr; <strong>${esc(f.rism_shelfmark)}</strong> (${esc(f.rism_library)})
      </div>

      <div class="drawer-bar">
        <button type="button" class="play-btn" id="drawer-play-rism">&#9654; Play RISM Incipit (${f.note_count} notes)</button>
        <button type="button" class="play-btn play-btn-sm" id="drawer-play-cat">&#9654; Play Catalog Incipit</button>
        <span class="mono-meta">${f.bpm} BPM &middot; ${esc(f.key_label)}</span>
      </div>

      <div class="edition-strip">${actionPills.join('')}</div>

      <div class="compare-pair">
        <div class="compare-box">
          <label>${esc(f.excerpt_title)} (${esc(f.catalog_citation)})</label>
          <img src="${esc(f.excerpt_img)}" alt="${esc(f.excerpt_title)} for ${esc(f.composer_short)}" />
          <div class="compare-caption">${esc(f.catalog_heading)}</div>
        </div>
        <div class="compare-box compare-box-white">
          <label>${f.rism_col_label_html} (${esc(f.rism_shelfmark)})</label>
          <img src="${esc(f.rism_img)}" alt="Verovio RISM incipit for ${esc(f.rism_shelfmark)}" />
          <div class="compare-caption">Part <code>${esc(f.rism_voice)}</code> &middot; Clef <code>${esc(f.rism_clef)}</code> &middot; Key <code>${esc(f.rism_key_sig || 'nat')}</code> &middot; Meter <code>${esc(f.rism_time_sig)}</code></div>
        </div>
      </div>
      ${extraHtml}

      <div class="drawer-meta-grid">
        <div><span>Holding Archive</span>${esc(f.rism_library)} &mdash; <code>${esc(f.rism_shelfmark)}</code></div>
        <div><span>Source Date</span>${esc(f.rism_date)}</div>
        <div><span>Key &amp; Scoring</span>${esc(f.key_label)} &middot; ${esc(f.rism_scoring)}</div>
        <div><span>Audit Badge</span>${esc(f.badge_label)}</div>
        ${textMeta}
      </div>

      <div class="drawer-section-label"><span>Key Evidence</span></div>
      ${f.musical_significance ? `<div class="significance-box"><strong>Why It Matters:</strong> ${esc(f.musical_significance)}</div>` : ''}
      <ul class="drawer-evidence">
        ${(f.plain_evidence_html && f.plain_evidence_html.length ? f.plain_evidence_html : f.evidence_bullets_html).map(([k, v]) => `<li><strong>${esc(k)}:</strong> ${v}</li>`).join('')}
      </ul>

      <div class="verify-box">
        <strong>What Still Needs Archival Checking:</strong> ${f.verification_html}
      </div>

      <details class="tech-accordion">
        <summary>Technical Match Data, Model Audit Logs &amp; BibTeX</summary>
        <div class="tech-accordion-body">
          ${(f.technical_bullets_html && f.technical_bullets_html.length) ? `
            <div class="drawer-section-label"><span>Verbatim Model Audit Critiques</span></div>
            <ul class="drawer-evidence drawer-evidence-tech">
              ${f.technical_bullets_html.map(([k, v]) => `<li><strong>${esc(k)}:</strong> ${v}</li>`).join('')}
            </ul>
          ` : ''}
          <div class="drawer-section-label"><span>Plaine &amp; Easie (PAE) &amp; Pitch-Interval Fingerprint</span></div>
          <div class="bibtex-box" style="margin-bottom:14px;">${esc(f.paec_label)}: ${esc(f.catalog_pae)}
RISM PAE (${esc(f.rism_clef)} ${esc(f.rism_key_sig || 'nat')} ${esc(f.rism_time_sig)}): ${esc(f.rism_pae)}
Chromatic Intervals: [${esc(ivStr)}]</div>

          <div class="drawer-section-label">
            <span>Citation (BibTeX)</span>
            <button type="button" class="copy-btn" id="drawer-copy-bib">Copy BibTeX</button>
          </div>
          <div class="bibtex-box" id="drawer-bibtex">${esc(f.bibtex)}</div>
        </div>
      </details>
    `;

    document.getElementById('close-drawer-btn').onclick = closeCaseDrawer;
    if (audio) {
      const btnR = document.getElementById('drawer-play-rism');
      const btnC = document.getElementById('drawer-play-cat');
      btnR.onclick = () => audio.playNotes(f.notes, btnR, { bpm: f.bpm });
      btnC.onclick = () => audio.playNotes(f.catalog_notes, btnC, { bpm: f.bpm });
    }
    const copyBtn = document.getElementById('drawer-copy-bib');
    copyBtn.onclick = () => copyText(f.bibtex, copyBtn);

    backdrop.classList.add('open');
    drawer.classList.add('open');
    drawer.setAttribute('aria-hidden', 'false');
    drawer.scrollTop = 0;

    if (page === 'discoveries' && !opts.skipHashUpdate) {
      try {
        history.replaceState(null, '', `#${f.anchor}`);
      } catch (_) {}
    }
  }

  function copyText(text, btn) {
    const done = () => {
      const prev = btn.textContent;
      btn.textContent = 'Copied ✓';
      btn.classList.add('copied');
      setTimeout(() => {
        btn.textContent = prev;
        btn.classList.remove('copied');
      }, 1800);
    };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(done).catch(() => fallbackCopy(text, done));
    } else {
      fallbackCopy(text, done);
    }
  }

  function fallbackCopy(text, cb) {
    const ta = document.createElement('textarea');
    ta.value = text;
    ta.style.position = 'fixed';
    ta.style.opacity = '0';
    document.body.appendChild(ta);
    ta.select();
    try { document.execCommand('copy'); cb(); } catch (_) {}
    document.body.removeChild(ta);
  }

  window.RISM_APP = { openCaseDrawer, closeCaseDrawer };

  function clearAllCardHighlights() {
    document.querySelectorAll('.case-visual-pane.pane-playing, .case-visual-pane.pane-playing-rism, .case-visual-pane.pane-dimmed').forEach(el => {
      el.classList.remove('pane-playing', 'pane-playing-rism', 'pane-dimmed');
      const chip = el.querySelector('.pane-chip');
      if (chip && chip.dataset.idleChip) chip.textContent = chip.dataset.idleChip;
    });
  }

  // Global delegated click handlers for sequential Catalog->RISM Play and Open Case Dossier
  document.body.addEventListener('click', e => {
    const playEl = e.target.closest('.play-btn[data-anchor]');
    if (playEl && window.RISM_AUDIO) {
      const f = FINDING_BY_ANCHOR.get(playEl.dataset.anchor);
      if (!f) return;
      const card = playEl.closest('.case-card');
      const catPane = card ? card.querySelector('.case-visual-pane[data-pane="catalog"]') : null;
      const rismPane = card ? card.querySelector('.case-visual-pane[data-pane="rism"]') : null;
      const setPaneState = (activePane, otherPane, cls, activeText) => {
        clearAllCardHighlights();
        if (activePane) {
          const chip = activePane.querySelector('.pane-chip');
          if (chip && !chip.dataset.idleChip) chip.dataset.idleChip = chip.textContent;
          activePane.classList.add(cls);
          if (chip && activeText) chip.textContent = activeText;
        }
        if (otherPane) otherPane.classList.add('pane-dimmed');
      };

      if (!card) {
        window.RISM_AUDIO.playSequence([{
          notes: f.notes,
          bpm: f.bpm,
          onStart: () => setPaneState(rismPane, catPane, 'pane-playing-rism', '▶ Playing RISM'),
          onEnd: () => clearAllCardHighlights()
        }], playEl, { bpm: f.bpm, onCleanup: clearAllCardHighlights });
      } else {
        window.RISM_AUDIO.playSequence([
          {
            notes: f.catalog_notes || f.notes,
            bpm: f.bpm,
            onStart: () => setPaneState(catPane, rismPane, 'pane-playing', '▶ Playing Catalog'),
            onEnd: () => clearAllCardHighlights()
          },
          {
            notes: f.notes,
            bpm: f.bpm,
            onStart: () => setPaneState(rismPane, catPane, 'pane-playing-rism', '▶ Playing RISM'),
            onEnd: () => clearAllCardHighlights()
          }
        ], playEl, { bpm: f.bpm, onCleanup: clearAllCardHighlights });
      }
      return;
    }
    const openEl = e.target.closest('[data-open-anchor]');
    if (openEl) {
      openCaseDrawer(openEl.dataset.openAnchor);
    }
  });

  // ==================== HOME PAGE RENDERERS ====================
  function initHomePage(data) {
    if (typeof window.initRismConstellation === 'function') {
      window.initRismConstellation(data);
    }

    // 1. 4-Work Interactive "Two-Bar Ghost" Demo
    const demoCases = (data.demo_anchors || [])
      .map(a => FINDING_BY_ANCHOR.get(a))
      .filter(Boolean);
    const demoTabs = document.getElementById('demo-tabs');
    const demoStage = document.getElementById('demo-stage');
    const showFacMap = {};

    function shortTabName(f) {
      const c = f.composer_short.includes('→')
        ? f.composer_short
        : f.composer_short.split(' ').slice(-1)[0];
      return `${c} · ${f.source_label}`;
    }

    function renderDemo(idx) {
      const f = demoCases[idx];
      if (!f || !demoStage) return;
      demoTabs.querySelectorAll('.demo-tab').forEach((t, i) => {
        t.classList.toggle('active', i === idx);
        t.setAttribute('aria-selected', i === idx ? 'true' : 'false');
      });

      const hasExtra = Boolean(f.extra_facsimile_img);
      const useFac = hasExtra && showFacMap[f.anchor] !== false;
      const rightImg = useFac ? f.extra_facsimile_img : f.rism_img;
      const rightAlt = useFac
        ? `Primary manuscript facsimile for ${f.composer_short}`
        : `Verovio RISM engraving for ${f.rism_shelfmark}`;
      const rightCap = useFac
        ? `<strong>Primary Prague Facsimile:</strong> ${esc(f.rism_shelfmark)} (<a href="${esc(f.rism_url)}" target="_blank" rel="noopener">${esc(f.rism_id)} &#8599;</a>).`
        : `<strong>Surviving RISM Engraving:</strong> ${esc(f.rism_shelfmark)} &mdash; ${esc(f.rism_library)} (<a href="${esc(f.rism_url)}" target="_blank" rel="noopener">${esc(f.rism_id)} &#8599;</a>).`;
      const toggleBtn = hasExtra
        ? `<button type="button" class="mini-toggle-btn" id="demo-fac-toggle">${useFac ? 'Show Verovio RISM' : 'Show Prague Facsimile'}</button>`
        : `<span>${esc(f.tier_short)}</span>`;

      const contour = window.RISM_AUDIO ? window.RISM_AUDIO.renderContourSVG(f.notes) : '';
      const ivText = (f.interval_tokens || []).slice(0, 11).join(' ');

      demoStage.innerHTML = `
        <div class="demo-panel">
          <div>
            <div class="demo-step-label">
              <span class="demo-step-num">01 &middot; Archival Catalog Excerpt</span>
              <span>${esc(f.catalog_citation)}</span>
            </div>
            <div class="scan-frame">
              <img src="${esc(f.excerpt_img)}" alt="${esc(f.excerpt_title)} for ${esc(f.composer_short)}" />
            </div>
          </div>
          <p class="demo-caption">
            <strong>${esc(f.composer_short)}</strong> &mdash; ${esc(f.work_title)}.
            ${f.scan_url ? `<a href="${esc(f.scan_url)}" target="_blank" rel="noopener">${esc(f.scan_label)} &#8599;</a>` : ''}
          </p>
        </div>

        <div class="demo-panel">
          <div>
            <div class="demo-step-label">
              <span class="demo-step-num">02 &middot; Shared Melodic Bridge</span>
              <span>PAE + Intervals</span>
            </div>
            <div class="dna-box">
              <div class="dna-pae">${esc(f.rism_pae)}</div>
              <div class="dna-intervals">Intervals: ${esc(ivText)}</div>
              ${contour}
              <div class="dna-chips">
                <span class="dna-chip">Clef ${esc(f.rism_clef)}</span>
                <span class="dna-chip">${esc(f.key_label)}</span>
                <span class="dna-chip">${esc(f.rism_time_sig)}</span>
                <span class="dna-chip">${f.bpm} BPM</span>
              </div>
            </div>
          </div>
          <p class="demo-caption">Interval sequences match the <strong>Catalog Extract</strong> (left) to the <strong>RISM Manuscript</strong> (right)&mdash;even when transposed to another key or clef.</p>
        </div>

        <div class="demo-panel">
          <div>
            <div class="demo-step-label">
              <span class="demo-step-num">03 &middot; Surviving RISM Witness</span>
              ${toggleBtn}
            </div>
            <div class="scan-frame ${useFac ? '' : 'scan-frame-white'}">
              <img src="${esc(rightImg)}" alt="${esc(rightAlt)}" />
            </div>
          </div>
          <p class="demo-caption">${rightCap}</p>
          <div class="demo-actions-row">
            <button type="button" class="case-link" data-open-anchor="${esc(f.anchor)}">Open Full Case Dossier &rarr;</button>
          </div>
        </div>
      `;

      const fbtn = document.getElementById('demo-fac-toggle');
      if (fbtn) {
        fbtn.onclick = () => {
          showFacMap[f.anchor] = !useFac;
          renderDemo(idx);
        };
      }
    }

    if (demoTabs && demoCases.length) {
      demoTabs.innerHTML = demoCases.map((f, i) =>
        `<button type="button" role="tab" class="demo-tab ${i === 0 ? 'active' : ''}" data-demo-i="${i}">${esc(shortTabName(f))}</button>`
      ).join('');
      demoTabs.querySelectorAll('.demo-tab').forEach(btn => {
        btn.addEventListener('click', () => renderDemo(Number(btn.dataset.demoI)));
      });
      renderDemo(0);
    }

    // 2. Four Balanced Featured Showcase Cards
    const featEl = document.getElementById('featured-cards');
    if (featEl) {
      const featured = (data.featured_anchors || [])
        .map(a => FINDING_BY_ANCHOR.get(a))
        .filter(Boolean);
      featEl.innerHTML = featured.map(renderCaseCardHtml).join('');
    }

    // 3. Catalog & Scholarly Database Shelves (each with archival scan snippet or Verovio preview)
    const catShelf = document.getElementById('catalog-shelf');
    if (catShelf) {
      catShelf.innerHTML = (data.catalogs || []).map(c => `
        <article class="shelf-card shelf-card-published">
          ${c.preview_img ? `
            <div class="shelf-preview ${c.preview_is_scan ? 'shelf-preview-scan' : 'shelf-preview-svg'}">
              <img src="${esc(c.preview_img)}" alt="${esc(c.preview_caption || c.name)}" loading="lazy" />
              <span class="shelf-preview-cap">${esc(c.preview_caption || '')}</span>
            </div>
          ` : ''}
          <div class="shelf-top">
            <span class="shelf-era">${esc(c.era)} &middot; ${esc(c.place)}</span>
            <span class="badge badge-verdigris">Open Dataset</span>
          </div>
          <h3 class="shelf-name">${esc(c.name)}</h3>
          <div class="shelf-stat">${c.records.toLocaleString()} incipits <span>&middot; ${c.volumes} ${c.volumes === 1 ? 'vol' : 'vols'} &middot; ${c.composers.toLocaleString()} composers</span></div>
          <p class="shelf-desc">${esc(c.desc)}</p>
          <div class="shelf-highlight">${esc(c.highlight)}</div>
          <div class="shelf-actions">
            <a href="${esc(c.explorer_url)}">Browse in Explorer &rarr;</a>
            <a href="${esc(c.github_url)}" target="_blank" rel="noopener">GitHub JSONL &#8599;</a>
          </div>
        </article>
      `).join('');
    }

    const corpShelf = document.getElementById('corpus-shelf');
    if (corpShelf) {
      corpShelf.innerHTML = (data.pipeline_corpora || []).map(c => `
        <article class="shelf-card shelf-card-pipeline">
          ${c.preview_img ? `
            <div class="shelf-preview shelf-preview-svg">
              <img src="${esc(c.preview_img)}" alt="${esc(c.preview_caption || c.name)}" loading="lazy" />
              <span class="shelf-preview-cap">${esc(c.preview_caption || '')}</span>
            </div>
          ` : ''}
          <div class="shelf-top">
            <span class="shelf-era">${esc(c.era)}</span>
            <span class="badge ${esc(c.status_class || 'badge-pipeline')}">${esc(c.status)}</span>
          </div>
          <h3 class="shelf-name">${esc(c.name)}</h3>
          <div class="shelf-stat">${esc(c.count_label)} <span>&middot; ${esc(c.repo_label)}</span></div>
          <p class="shelf-desc">${esc(c.desc)}</p>
          <div class="progress-bar"><div class="progress-fill ${c.pct === 100 ? '' : 'gold'}" style="width:${c.pct}%"></div></div>
        </article>
      `).join('');
    }
  }

  function renderCaseCardHtml(f) {
    return `
      <article class="case-card" id="card-${esc(f.anchor)}" data-anchor="${esc(f.anchor)}">
        <div class="case-visual">
          <div class="case-visual-pane pane-parchment" data-pane="catalog">
            <span class="pane-chip">${esc(f.source_label)}</span>
            <img src="${esc(f.excerpt_img)}" alt="${esc(f.excerpt_title)} for ${esc(f.composer_short)}" loading="lazy" />
          </div>
          <div class="case-visual-pane" data-pane="rism">
            <span class="pane-chip">${esc(f.rism_shelfmark.split(' ')[0])} RISM</span>
            <img src="${esc(f.rism_img)}" alt="RISM incipit for ${esc(f.rism_shelfmark)}" loading="lazy" />
          </div>
        </div>
        <div class="case-body">
          <div class="case-meta-row">
            <span class="badge ${esc(f.badge_class)}">${esc(f.tier_label)}</span>
            <span class="case-num">#${f.index} &middot; ${esc(f.catalog_citation)}</span>
          </div>
          <h3 class="case-title">${esc(f.composer_short)}</h3>
          <div class="case-work">${esc(f.work_title)}</div>
          <div class="case-sub">${esc(f.rism_shelfmark)} &middot; ${esc(f.rism_library)}</div>
          <p class="case-summary">${esc(f.summary)}</p>
          <div class="case-footer">
            <button type="button" class="play-btn play-btn-sm" data-anchor="${esc(f.anchor)}">&#9654; Listen</button>
            <div class="case-links-right">
              ${page === 'home' ? `<a class="mono-link" href="./discoveries.html#${esc(f.anchor)}">Archive Link</a>` : ''}
              <button type="button" class="case-link" data-open-anchor="${esc(f.anchor)}">Open Case Dossier &rarr;</button>
            </div>
          </div>
        </div>
      </article>
    `;
  }

  // ==================== DISCOVERIES PAGE RENDERER ====================
  function initDiscoveriesPage(data) {
    if (typeof window.initRismConstellation === 'function') {
      window.initRismConstellation(data);
    }
    const FINDINGS = data.findings || [];
    let activeTier = 'all';
    let activeWave = 'all';
    let activeSource = 'all';
    let viewMode = 'cards';
    let query = '';
    let sortKey = 'index';
    let sortDir = 1;
    let visibleLimit = 24;

    const container = document.getElementById('disc-container');
    const countEl = document.getElementById('disc-result-count');
    const tierEl = document.getElementById('tier-filters');
    const waveEl = document.getElementById('wave-filters');
    const sourceSel = document.getElementById('source-select');
    const searchEl = document.getElementById('disc-search');
    const viewCardsBtn = document.getElementById('view-cards');
    const viewTableBtn = document.getElementById('view-table');

    function getFiltered() {
      const q = query.trim().toLowerCase();
      const rows = FINDINGS.filter(f => {
        if (activeTier !== 'all' && f.tier !== activeTier) return false;
        if (activeWave === 'highlights' && !f.is_flagship) return false;
        if (activeWave === 'unanimous_high' && f.consensus !== 'unanimous_high' && f.consensus !== 'part1_flagship') return false;
        if (activeWave === 'confirmed' && f.consensus !== 'confirmed') return false;
        if (activeSource !== 'all' && f.source_catalog !== activeSource) return false;
        if (q) {
          const hay = [
            f.composer_display, f.composer_short, f.work_title, f.rism_library,
            f.rism_shelfmark, f.rism_id, f.rism_pae, f.catalog_pae, f.catalog_heading,
            f.catalog_citation, f.rism_text, f.jsonl_id, f.tier_label, f.source_label, f.badge_label
          ].join(' ').toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      });
      if (viewMode === 'table') {
        rows.sort((a, b) => {
          const va = sortKey === 'index' ? a.index : String(a[sortKey] || '').toLowerCase();
          const vb = sortKey === 'index' ? b.index : String(b[sortKey] || '').toLowerCase();
          return va < vb ? -sortDir : (va > vb ? sortDir : 0);
        });
      }
      return rows;
    }

    function render() {
      const list = getFiltered();
      if (countEl) {
        countEl.textContent = `Showing ${list.length} of ${FINDINGS.length} audited findings`;
      }
      if (!list.length) {
        container.innerHTML = '<div class="loading-placeholder">No audited findings match the current filter.</div>';
        return;
      }

      if (viewMode === 'table') {
        const arrow = key => (sortKey === key ? (sortDir === 1 ? ' ▲' : ' ▼') : '');
        container.innerHTML = `
          <div class="table-wrap">
            <table class="scholarly-table">
              <thead>
                <tr>
                  <th class="sortable" data-sort="index">#${arrow('index')}</th>
                  <th class="sortable" data-sort="composer_short">Composer &amp; Work${arrow('composer_short')}</th>
                  <th class="sortable" data-sort="tier">Tier &amp; Audit${arrow('tier')}</th>
                  <th class="sortable" data-sort="source_label">Source Catalog${arrow('source_label')}</th>
                  <th class="sortable" data-sort="rism_shelfmark">RISM Archive &amp; ID${arrow('rism_shelfmark')}</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                ${list.map(f => `
                  <tr id="row-${esc(f.anchor)}">
                    <td class="mono-meta">${f.index}</td>
                    <td><strong>${esc(f.composer_short)}</strong><br><span style="color:var(--ink-muted);">${esc(f.work_title)}</span></td>
                    <td><span class="badge ${esc(f.badge_class)}">${esc(f.tier_label)}</span><br><span class="mono-meta">${esc(f.badge_label)}</span></td>
                    <td class="mono-meta">${esc(f.catalog_citation)}<br><code>${esc(f.jsonl_id)}</code></td>
                    <td class="mono-meta"><strong>${esc(f.rism_shelfmark)}</strong><br>${esc(f.rism_library)}<br><a href="${esc(f.rism_url)}" target="_blank" rel="noopener">${esc(f.rism_id)} &#8599;</a></td>
                    <td style="white-space:nowrap;">
                      <button type="button" class="play-btn play-btn-sm" data-anchor="${esc(f.anchor)}">&#9654;</button>
                      <button type="button" class="case-link" style="margin-left:8px;" data-open-anchor="${esc(f.anchor)}">Dossier &rarr;</button>
                    </td>
                  </tr>
                `).join('')}
              </tbody>
            </table>
          </div>
        `;
        container.querySelectorAll('th.sortable').forEach(th => {
          th.addEventListener('click', () => {
            const k = th.dataset.sort;
            if (sortKey === k) sortDir *= -1;
            else { sortKey = k; sortDir = 1; }
            render();
          });
        });
        return;
      }

      const slice = list.slice(0, visibleLimit);
      const remaining = list.length - slice.length;
      const moreHtml = remaining > 0 ? `
        <div class="load-more-wrap">
          <button type="button" class="btn btn-outline" id="disc-load-more">Show ${Math.min(24, remaining)} More (${remaining} remaining)</button>
          <button type="button" class="btn btn-ghost" id="disc-show-all">Show All ${list.length}</button>
        </div>
      ` : '';
      container.innerHTML = `<div class="cards-grid">${slice.map(renderCaseCardHtml).join('')}</div>${moreHtml}`;
      const moreBtn = document.getElementById('disc-load-more');
      if (moreBtn) moreBtn.onclick = () => { visibleLimit += 24; render(); };
      const allBtn = document.getElementById('disc-show-all');
      if (allBtn) allBtn.onclick = () => { visibleLimit = list.length; render(); };
    }

    if (tierEl) {
      tierEl.addEventListener('click', e => {
        const b = e.target.closest('.pill-btn');
        if (!b) return;
        tierEl.querySelectorAll('.pill-btn').forEach(x => x.classList.remove('active'));
        b.classList.add('active');
        activeTier = b.dataset.tier || 'all';
        visibleLimit = 24;
        render();
      });
    }
    if (waveEl) {
      waveEl.addEventListener('click', e => {
        const b = e.target.closest('.pill-btn');
        if (!b) return;
        waveEl.querySelectorAll('.pill-btn').forEach(x => x.classList.remove('active'));
        b.classList.add('active');
        activeWave = b.dataset.wave || 'all';
        visibleLimit = 24;
        render();
      });
    }
    if (sourceSel) {
      sourceSel.addEventListener('change', e => {
        activeSource = e.target.value || 'all';
        visibleLimit = 24;
        render();
      });
    }
    if (searchEl) {
      searchEl.addEventListener('input', e => {
        query = e.target.value;
        visibleLimit = 24;
        render();
      });
    }
    if (viewCardsBtn && viewTableBtn) {
      viewCardsBtn.onclick = () => {
        viewMode = 'cards';
        viewCardsBtn.classList.add('active');
        viewTableBtn.classList.remove('active');
        render();
      };
      viewTableBtn.onclick = () => {
        viewMode = 'table';
        viewTableBtn.classList.add('active');
        viewCardsBtn.classList.remove('active');
        render();
      };
    }

    function handleHashDeepLink() {
      const rawHash = decodeURIComponent((window.location.hash || '').replace(/^#/, ''));
      if (!rawHash || !FINDING_BY_ANCHOR.has(rawHash)) return;
      activeTier = 'all';
      activeWave = 'all';
      activeSource = 'all';
      query = '';
      visibleLimit = FINDINGS.length;
      if (tierEl) tierEl.querySelectorAll('.pill-btn').forEach(x => x.classList.toggle('active', x.dataset.tier === 'all'));
      if (waveEl) waveEl.querySelectorAll('.pill-btn').forEach(x => x.classList.toggle('active', x.dataset.wave === 'all'));
      if (sourceSel) sourceSel.value = 'all';
      if (searchEl) searchEl.value = '';
      render();
      const targetCard = document.getElementById(`card-${rawHash}`) || document.getElementById(`row-${rawHash}`);
      if (targetCard) {
        targetCard.classList.add('highlighted');
        targetCard.scrollIntoView({ behavior: 'smooth', block: 'center' });
      }
      openCaseDrawer(rawHash, { skipHashUpdate: true });
    }

    render();
    handleHashDeepLink();
    window.addEventListener('hashchange', handleHashDeepLink);
  }

  // ==================== BOOTSTRAP DATA LOAD ====================
  fetch('./assets/site/site_data.json')
    .then(r => {
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      return r.json();
    })
    .then(data => {
      SITE_DATA = data;
      window.RISM_SITE_DATA = data;
      FINDING_BY_ANCHOR = new Map((data.findings || []).map(f => [f.anchor, f]));
      if (page === 'home') initHomePage(data);
      if (page === 'discoveries') initDiscoveriesPage(data);
    })
    .catch(err => {
      console.error('Failed to load site_data.json:', err);
      const target = document.getElementById('disc-container') || document.getElementById('demo-stage');
      if (target) {
        target.innerHTML = `<div class="loading-placeholder">Could not load <code>./assets/site/site_data.json</code>. Serve this directory over HTTP (e.g. <code>python3 -m http.server</code>) or GitHub Pages.</div>`;
      }
    });
})();
