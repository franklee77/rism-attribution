// Interactive 4-Catalog Thematic Explorer (15,145+ Incipits, Lazy JSONL, Verovio WASM, WebAudio)
(() => {
  if (document.body.dataset.page !== 'explorer') return;

  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  })[c]);

  let MANIFEST = null;
  let CAT_BY_SLUG = {};
  const loadedVolumes = new Map(); // "catSlug/volSlug" -> records[]
  const loadingVolumes = new Set();

  const state = {
    catalog: 'breitkopf',
    vol: '',
    tab: 'volumes',
    q: '',
    key: '',
    clef: '',
    type: 'all',
    perPage: 10,
    page: 1
  };

  // ==================== VEROVIO WASM ENGRAVING ====================
  let vrvToolkit = null;
  let vrvState = 'loading'; // loading | ready | error
  const svgCache = new Map();
  let currentVisibleSlice = [];

  function engraveRecordSvg(rec) {
    if (svgCache.has(rec.id)) return svgCache.get(rec.id);
    if (!vrvToolkit) return null;
    const n = rec.notation || {};
    const clef = String(n.clef || 'G-2').trim();
    const keySig = String(n.key_sig || '').trim();
    const timeSig = String(n.time_sig || '').trim();
    const candidates = [];
    if (n.pae_full) candidates.push(n.pae_full);
    if (n.pae_soprano) candidates.push(n.pae_soprano);

    for (const raw of candidates) {
      const norm = window.RISM_AUDIO ? window.RISM_AUDIO.normalizePae(raw) : String(raw || '').trim();
      if (!norm) continue;
      const lines = [`@clef:${clef}`];
      if (keySig) lines.push(`@keysig:${keySig}`);
      if (timeSig) lines.push(`@timesig:${timeSig}`);
      lines.push(`@data:${norm}`);
      try {
        vrvToolkit.setOptions({
          inputFrom: 'pae',
          scale: 42,
          pageWidth: 1650,
          pageHeight: 340,
          pageMarginTop: 12,
          pageMarginBottom: 12,
          pageMarginLeft: 12,
          pageMarginRight: 12,
          adjustPageHeight: true,
          adjustPageWidth: true,
          header: 'none',
          footer: 'none'
        });
        const ok = vrvToolkit.loadData(lines.join('\n') + '\n');
        if (ok && vrvToolkit.getPageCount() > 0) {
          const svg = vrvToolkit.renderToSVG(1);
          if (svg && svg.includes('<svg')) {
            svgCache.set(rec.id, svg);
            return svg;
          }
        }
      } catch (_) {}
    }
    svgCache.set(rec.id, '');
    return '';
  }

  function renderVisibleScores(slice) {
    currentVisibleSlice = slice || [];
    if (vrvState !== 'ready') return;
    const byId = new Map(currentVisibleSlice.map(r => [r.id, r]));
    document.querySelectorAll('.score-box[data-score-id]').forEach(box => {
      const rec = byId.get(box.dataset.scoreId);
      if (!rec) return;
      const svg = engraveRecordSvg(rec);
      box.innerHTML = svg || '<span class="score-status">Could not engrave this PAEC incipit &mdash; raw PAEC shown below.</span>';
    });
  }

  function initVerovio() {
    if (!window.verovio || !window.verovio.module) return;
    const onReady = () => {
      try {
        vrvToolkit = new window.verovio.toolkit();
        vrvState = 'ready';
        renderVisibleScores(currentVisibleSlice);
      } catch (_) {
        markVerovioError();
      }
    };
    if (window.verovio.module.calledRun) onReady();
    else window.verovio.module.onRuntimeInitialized = onReady;
  }

  function markVerovioError() {
    vrvState = 'error';
    document.querySelectorAll('.score-box .score-status').forEach(el => {
      el.textContent = 'Live Verovio WASM engraving requires network access — raw PAEC and WebAudio playback remain active.';
    });
  }

  const vrvScript = document.getElementById('verovioScript');
  if (vrvScript) {
    vrvScript.addEventListener('load', initVerovio);
    vrvScript.addEventListener('error', markVerovioError);
  }
  if (window.verovio) initVerovio();

  // ==================== KEY SIGNATURE LABEL HELPER ====================
  function inferKeyLabel(keySig) {
    const s = String(keySig || '').trim().replace(/[\[\]]/g, '');
    if (!s) return '0 (C/a)';
    const sharps = s.startsWith('x') ? s.length - 1 : 0;
    const flats = s.startsWith('b') ? s.length - 1 : 0;
    const majS = ['C', 'G', 'D', 'A', 'E', 'B', 'F#', 'C#'];
    const minS = ['a', 'e', 'b', 'f#', 'c#', 'g#', 'd#', 'a#'];
    const majF = ['C', 'F', 'Bb', 'Eb', 'Ab', 'Db', 'Gb', 'Cb'];
    const minF = ['a', 'd', 'g', 'c', 'f', 'bb', 'eb', 'ab'];
    if (sharps > 0 && sharps <= 7) return `+${sharps} (${majS[sharps]}/${minS[sharps]})`;
    if (flats > 0 && flats <= 7) return `-${flats} (${majF[flats]}/${minF[flats]})`;
    return s;
  }

  function derivePageScanUrl(catSlug, vol, rec) {
    const src = rec.source || {};
    if (catSlug === 'breitkopf' || catSlug === 'ringmacher') {
      const bsb = src.bsb_id || vol.bsb_id || (catSlug === 'ringmacher' ? 'bsb10599934' : '');
      const sf = String(src.scan_file || '');
      const m = sf.match(/(\d+)/);
      const pg = m ? Number(m[1]) : null;
      if (bsb) return `https://www.digitale-sammlungen.de/en/view/${bsb}${pg ? `?page=${pg}` : ''}`;
    }
    if (catSlug === 'sarasin') return 'https://doi.org/10.7891/e-manuscripta-13836';
    return vol.scan_url || '';
  }

  // ==================== URL QUERY SYNC ====================
  function readUrlParams() {
    const p = new URLSearchParams(window.location.search);
    if (p.get('catalog') && CAT_BY_SLUG[p.get('catalog')]) state.catalog = p.get('catalog');
    const cat = CAT_BY_SLUG[state.catalog];
    if (p.get('vol') && cat && cat.volumes.some(v => v.slug === p.get('vol'))) {
      state.vol = p.get('vol');
    } else if (cat && cat.volumes.length) {
      state.vol = cat.volumes[0].slug;
    }
    if (p.has('q')) state.q = p.get('q') || '';
    if (p.has('key')) state.key = p.get('key') || '';
    if (p.has('clef')) state.clef = p.get('clef') || '';
    if (p.get('type')) state.type = p.get('type');
  }

  function syncUrlParams() {
    const p = new URLSearchParams();
    p.set('catalog', state.catalog);
    if (state.vol) p.set('vol', state.vol);
    if (state.q.trim()) p.set('q', state.q.trim());
    if (state.key) p.set('key', state.key);
    if (state.clef) p.set('clef', state.clef);
    if (state.type && state.type !== 'all') p.set('type', state.type);
    try {
      history.replaceState(null, '', `${window.location.pathname}?${p.toString()}`);
    } catch (_) {}
  }

  // ==================== VOLUME LOADING ====================
  function volCacheKey(catSlug, volSlug) {
    return `${catSlug}/${volSlug}`;
  }

  function getActiveCat() {
    return CAT_BY_SLUG[state.catalog] || MANIFEST.catalogs[0];
  }

  function getActiveVol() {
    const cat = getActiveCat();
    return cat.volumes.find(v => v.slug === state.vol) || cat.volumes[0];
  }

  async function loadFullVolume(catSlug, vol, silent) {
    const ck = volCacheKey(catSlug, vol.slug);
    if (loadedVolumes.has(ck) || loadingVolumes.has(ck)) return;
    loadingVolumes.add(ck);
    try {
      const resp = await fetch(vol.jsonl_url);
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const text = await resp.text();
      const rows = text.split(/\r?\n/).filter(Boolean).map(line => JSON.parse(line));
      loadedVolumes.set(ck, rows);
      if (state.catalog === catSlug && state.vol === vol.slug) {
        populateFilterOptions();
        renderVolumeHeader();
        renderRecords();
      }
    } catch (_) {
      if (!silent) {
        const fb = document.getElementById('exp-file-fallback');
        if (fb) fb.classList.remove('hidden');
      }
    } finally {
      loadingVolumes.delete(ck);
    }
  }

  function handleLocalJsonl(catSlug, vol, file) {
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      const rows = String(reader.result || '').split(/\r?\n/).filter(Boolean).map(line => JSON.parse(line));
      loadedVolumes.set(volCacheKey(catSlug, vol.slug), rows);
      state.page = 1;
      populateFilterOptions();
      renderVolumeHeader();
      renderRecords();
    };
    reader.readAsText(file, 'utf-8');
  }

  // ==================== RENDERING ====================
  function renderCatalogTabs() {
    const el = document.getElementById('exp-catalog-tabs');
    if (!el) return;
    el.innerHTML = MANIFEST.catalogs.map(c => `
      <button type="button" role="tab" class="cat-tab ${c.slug === state.catalog ? 'active' : ''}" data-cat="${esc(c.slug)}">
        <span class="cat-tab-name">${esc(c.short_name)} (${c.records.toLocaleString()})</span>
        <span class="cat-tab-meta">${esc(c.era)} &middot; ${c.volumes.length} ${c.volumes.length === 1 ? 'vol' : 'vols'} &middot; ${c.composers_total.toLocaleString()} composers</span>
      </button>
    `).join('');
    el.querySelectorAll('.cat-tab').forEach(btn => {
      btn.addEventListener('click', () => selectCatalog(btn.dataset.cat));
    });
  }

  function selectCatalog(catSlug) {
    if (!CAT_BY_SLUG[catSlug]) return;
    state.catalog = catSlug;
    const cat = getActiveCat();
    state.vol = cat.volumes[0].slug;
    state.page = 1;
    state.key = '';
    state.clef = '';
    state.type = 'all';
    document.getElementById('exp-key-filter').value = '';
    document.getElementById('exp-clef-filter').value = '';
    document.getElementById('exp-type-filter').value = 'all';
    renderCatalogTabs();
    renderVolumeSidebar();
    selectVolume(state.vol, { keepQuery: true });
    if (state.tab === 'composers') renderComposers();
  }

  function renderVolumeSidebar() {
    const cat = getActiveCat();
    const titleEl = document.getElementById('exp-sidebar-title');
    if (titleEl) {
      titleEl.textContent = `${cat.short_name} · ${cat.volumes.length} ${cat.volumes.length === 1 ? 'Volume' : 'Volumes'}`;
    }
    const listEl = document.getElementById('exp-vol-list');
    if (!listEl) return;
    listEl.innerHTML = cat.volumes.map(v => `
      <button type="button" class="vol-btn ${v.slug === state.vol ? 'active' : ''}" data-vol="${esc(v.slug)}">
        <span>${esc(v.short_label)}</span>
        <span class="vcnt">${v.count.toLocaleString()}</span>
      </button>
    `).join('');
    listEl.querySelectorAll('.vol-btn').forEach(btn => {
      btn.addEventListener('click', () => selectVolume(btn.dataset.vol, { keepQuery: false }));
    });
  }

  function selectVolume(volSlug, opts = {}) {
    const cat = getActiveCat();
    const vol = cat.volumes.find(v => v.slug === volSlug) || cat.volumes[0];
    state.vol = vol.slug;
    state.page = 1;
    if (!opts.keepQuery) {
      state.q = '';
      document.getElementById('exp-search').value = '';
    }
    if (opts.presetQuery !== undefined) {
      state.q = opts.presetQuery;
      document.getElementById('exp-search').value = state.q;
    }
    renderVolumeSidebar();
    populateFilterOptions();
    renderVolumeHeader();
    renderRecords();
    syncUrlParams();

    // Auto-fetch full volume JSONL over HTTP/HTTPS
    if (!loadedVolumes.has(volCacheKey(cat.slug, vol.slug)) && (location.protocol === 'http:' || location.protocol === 'https:')) {
      loadFullVolume(cat.slug, vol, true);
    }
  }

  function populateFilterOptions() {
    const cat = getActiveCat();
    const vol = getActiveVol();
    const pool = loadedVolumes.get(volCacheKey(cat.slug, vol.slug)) || vol.samples || [];

    const keysSet = new Set(vol.keys || []);
    const clefsSet = new Set(vol.clefs || []);
    pool.forEach(r => {
      const n = r.notation || {};
      const f = r.features || {};
      if (n.clef) clefsSet.add(n.clef);
      keysSet.add(f.inferred_key || inferKeyLabel(n.key_sig));
    });

    const keySel = document.getElementById('exp-key-filter');
    const clefSel = document.getElementById('exp-clef-filter');
    if (keySel) {
      const sortedKeys = Array.from(keysSet).filter(Boolean).sort();
      keySel.innerHTML = `<option value="">All keys (${sortedKeys.length})</option>` +
        sortedKeys.map(k => `<option value="${esc(k)}" ${state.key === k ? 'selected' : ''}>${esc(k)}</option>`).join('');
    }
    if (clefSel) {
      const sortedClefs = Array.from(clefsSet).filter(Boolean).sort();
      clefSel.innerHTML = `<option value="">All clefs (${sortedClefs.length})</option>` +
        sortedClefs.map(c => `<option value="${esc(c)}" ${state.clef === c ? 'selected' : ''}>${esc(c)}</option>`).join('');
    }
  }

  function renderVolumeHeader() {
    const cat = getActiveCat();
    const vol = getActiveVol();
    const fullRows = loadedVolumes.get(volCacheKey(cat.slug, vol.slug));
    const el = document.getElementById('exp-vol-header');
    if (!el) return;

    const banner = fullRows
      ? `<div class="vol-banner vol-banner-ok">
           <span>Loaded all <strong>${fullRows.length.toLocaleString()}</strong> incipits from <code>${esc(vol.jsonl_url)}</code>.</span>
           <span><a href="${esc(vol.jsonl_url)}" target="_blank" rel="noopener">Download JSONL &#8599;</a></span>
         </div>`
      : `<div class="vol-banner vol-banner-info">
           <span>Showing <strong>${(vol.samples || []).length} featured samples</strong> of ${vol.count.toLocaleString()} incipits in this volume.</span>
           <span style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
             <button type="button" class="btn btn-ink btn-sm" id="exp-load-full-btn">Load all ${vol.count.toLocaleString()} entries</button>
             <label class="btn btn-outline btn-sm hidden" id="exp-file-fallback" style="cursor:pointer;">
               Open local JSONL
               <input type="file" accept=".jsonl" id="exp-local-file" style="display:none;" />
             </label>
           </span>
         </div>`;

    const links = [];
    if (vol.scan_url) links.push(`<a href="${esc(vol.scan_url)}" target="_blank" rel="noopener">Archival Scans &#8599;</a>`);
    if (cat.github_url) links.push(`<a href="${esc(cat.github_url)}" target="_blank" rel="noopener">Dataset Docs &#8599;</a>`);
    if (cat.standalone_url) links.push(`<a href="${esc(cat.standalone_url)}">Classic Breitkopf Viewer</a>`);

    el.innerHTML = `
      <h2>${esc(vol.title)}</h2>
      <p class="vol-meta-line">
        ${vol.count.toLocaleString()} incipits &middot; ${vol.n_composers.toLocaleString()} composers &middot;
        ${vol.n_chordal.toLocaleString()} chordal &middot; ${vol.n_vocal.toLocaleString()} vocal
        ${links.length ? ' &middot; ' + links.join(' &middot; ') : ''}
      </p>
      ${banner}
    `;

    const loadBtn = document.getElementById('exp-load-full-btn');
    if (loadBtn) loadBtn.onclick = () => loadFullVolume(cat.slug, vol, false);
    const localInp = document.getElementById('exp-local-file');
    if (localInp) localInp.onchange = e => handleLocalJsonl(cat.slug, vol, e.target.files[0]);
  }

  function getFilteredRecords() {
    const cat = getActiveCat();
    const vol = getActiveVol();
    const pool = loadedVolumes.get(volCacheKey(cat.slug, vol.slug)) || vol.samples || [];
    const q = state.q.trim().toLowerCase();

    return pool.filter(r => {
      const m = r.metadata || {};
      const n = r.notation || {};
      const f = r.features || {};
      const keyLbl = f.inferred_key || inferKeyLabel(n.key_sig);

      if (state.type === 'chordal' && !n.has_chords) return false;
      if (state.type === 'vocal' && !m.text_incipit) return false;
      if (state.type === 'anonymo' && !m.is_anonymo) return false;
      if (state.key && keyLbl !== state.key) return false;
      if (state.clef && String(n.clef || '').trim() !== state.clef) return false;

      if (!q) return true;
      const hay = [
        r.id, m.composer_norm, m.composer_raw, (m.composer_aliases || []).join(' '),
        m.section, m.work_type, m.work_label, m.instrumentation, m.text_incipit,
        m.opera_title, n.clef, n.key_sig, n.time_sig, n.pae_soprano, keyLbl
      ].join(' ').toLowerCase();
      return hay.includes(q);
    });
  }

  function renderPager(id, total, totalPages) {
    const el = document.getElementById(id);
    if (!el) return;
    const start = total ? (state.page - 1) * state.perPage + 1 : 0;
    const end = Math.min(total, state.page * state.perPage);
    el.innerHTML = `
      <div>Showing <strong>${start}&ndash;${end}</strong> of <strong>${total.toLocaleString()}</strong> matching entries</div>
      <div class="pager-btns">
        <button type="button" class="btn btn-outline btn-sm" data-nav="prev" ${state.page <= 1 ? 'disabled' : ''}>&larr; Prev</button>
        <span>Page ${state.page} / ${Math.max(1, totalPages)}</span>
        <button type="button" class="btn btn-outline btn-sm" data-nav="next" ${state.page >= totalPages ? 'disabled' : ''}>Next &rarr;</button>
      </div>
    `;
    el.querySelectorAll('[data-nav]').forEach(btn => {
      btn.addEventListener('click', () => {
        state.page += btn.dataset.nav === 'next' ? 1 : -1;
        renderRecords();
        window.scrollTo({ top: 180, behavior: 'smooth' });
      });
    });
  }

  function renderRecords() {
    const cat = getActiveCat();
    const vol = getActiveVol();
    const filtered = getFilteredRecords();
    const totalPages = Math.max(1, Math.ceil(filtered.length / state.perPage));
    if (state.page > totalPages) state.page = totalPages;

    renderPager('exp-pager-top', filtered.length, totalPages);
    renderPager('exp-pager-bottom', filtered.length, totalPages);

    const slice = filtered.slice((state.page - 1) * state.perPage, state.page * state.perPage);
    const listEl = document.getElementById('exp-records');
    if (!slice.length) {
      const fullLoaded = loadedVolumes.has(volCacheKey(cat.slug, vol.slug));
      listEl.innerHTML = `<div class="loading-placeholder">No matching incipits in this view.${fullLoaded ? '' : ' Click <strong>Load all entries</strong> above to search the entire volume.'}</div>`;
      return;
    }

    listEl.innerHTML = slice.map((r, idx) => {
      const src = r.source || {};
      const m = r.metadata || {};
      const n = r.notation || {};
      const f = r.features || {};
      const keyLbl = f.inferred_key || inferKeyLabel(n.key_sig);
      const scanUrl = derivePageScanUrl(cat.slug, vol, r);
      const pageLabel = src.printed_page != null
        ? `p. ${src.printed_page}`
        : (src.folio_or_page ? `fol. ${src.folio_or_page}` : (src.scan_file || '?'));

      return `
        <article class="rec-card">
          <div class="rec-top">
            <div>
              <h3 class="rec-comp">
                ${esc(m.composer_norm || 'Unknown')}
                ${m.composer_raw && m.composer_raw !== m.composer_norm ? `<span class="rec-raw">(source: &ldquo;${esc(m.composer_raw)}&rdquo;)</span>` : ''}
              </h3>
              <p class="rec-sub">${esc(m.work_label || m.instrumentation || m.section || '')}</p>
            </div>
            <div class="rec-actions">
              <button type="button" class="play-btn play-btn-sm" data-play-idx="${idx}">&#9654; Play</button>
              <span class="id-chip">${esc(r.id)}</span>
            </div>
          </div>

          <div class="score-box" data-score-id="${esc(r.id)}">
            <span class="score-status">${vrvState === 'error' ? 'Live Verovio WASM engraving requires network access — raw PAEC and WebAudio playback remain active.' : 'Engraving sheet music via Verovio WASM…'}</span>
          </div>

          <div class="meta-table">
            <div><span>Section</span>${esc(m.section || '—')}</div>
            <div><span>Instrumentation</span>${esc(m.instrumentation || '—')}</div>
            <div><span>Location</span>${esc(pageLabel)} ${scanUrl ? `<a href="${esc(scanUrl)}" target="_blank" rel="noopener">Scan &#8599;</a>` : ''}</div>
            <div><span>Clef / Key / Meter</span><code>${esc(n.clef || '?')}</code> &middot; <code>${esc(n.key_sig || 'nat')}</code> (${esc(keyLbl)}) &middot; <code>${esc(n.time_sig || '?')}</code></div>
            ${m.text_incipit ? `<div><span>Lyrics</span><em>&ldquo;${esc(m.text_incipit)}&rdquo;</em></div>` : ''}
            ${m.set_id ? `<div><span>Commercial Set</span><code>${esc(m.set_id)}</code>${m.set_size ? ` (${esc(m.index_in_set || '?')}/${esc(m.set_size)})` : ''}</div>` : ''}
          </div>

          <div class="pae-box">
            <div class="pae-label">Plaine &amp; Easie Code (PAEC)${n.has_chords ? ' · Chordal' : ''} &middot; ${f.note_count ?? '?'} notes</div>
            <div>${esc(n.pae_soprano || '')}</div>
            ${n.pae_full ? `<div style="margin-top:4px;color:var(--ink-soft);">Full chords: ${esc(n.pae_full)}</div>` : ''}
          </div>

          <details class="raw-json">
            <summary>Inspect raw JSONL record</summary>
            <pre>${esc(JSON.stringify(r, null, 2))}</pre>
          </details>
        </article>
      `;
    }).join('');

    listEl.querySelectorAll('.play-btn[data-play-idx]').forEach(btn => {
      btn.addEventListener('click', () => {
        const rec = slice[Number(btn.dataset.playIdx)];
        if (!rec || !window.RISM_AUDIO) return;
        const n = rec.notation || {};
        const m = rec.metadata || {};
        const notes = window.RISM_AUDIO.parsePaeToNotes(n.pae_soprano || n.pae_full || '', n.clef, n.key_sig, n.time_sig);
        const bpm = window.RISM_AUDIO.inferBpm(`${m.work_label || ''} ${m.tempo || ''}`, n.time_sig);
        window.RISM_AUDIO.playNotes(notes, btn, { bpm });
      });
    });

    renderVisibleScores(slice);
  }

  // ==================== COMPOSER INDEX TAB ====================
  function renderComposers() {
    const cat = getActiveCat();
    const q = (document.getElementById('exp-comp-search').value || '').trim().toLowerCase();
    const matches = (cat.composers || []).filter(c => !q || c.name.toLowerCase().includes(q));
    const shown = matches.slice(0, 200);
    const cntEl = document.getElementById('exp-comp-count');
    if (cntEl) {
      cntEl.textContent = `Showing ${shown.length} of ${matches.length.toLocaleString()} indexed composers (${cat.composers_total.toLocaleString()} total in ${cat.short_name})`;
    }
    const grid = document.getElementById('exp-comp-grid');
    if (!grid) return;
    grid.innerHTML = shown.map(c => `
      <div class="comp-card">
        <div class="comp-card-head">
          <h4>${esc(c.name)}</h4>
          <span class="id-chip">${c.count}</span>
        </div>
        <div class="comp-vols">
          ${c.vols.map(([vslug, cnt]) => `<button type="button" class="vchip" data-jump-vol="${esc(vslug)}" data-jump-comp="${esc(c.name)}">${esc(vslug.replace(/_\d.*$/, ''))} (${cnt})</button>`).join('')}
        </div>
      </div>
    `).join('');

    grid.querySelectorAll('[data-jump-vol]').forEach(btn => {
      btn.addEventListener('click', () => {
        switchModeTab('volumes');
        selectVolume(btn.dataset.jumpVol, { presetQuery: btn.dataset.jumpComp });
      });
    });
  }

  function switchModeTab(tabName) {
    state.tab = tabName;
    document.querySelectorAll('.exp-mode-btn').forEach(b => b.classList.toggle('active', b.dataset.expTab === tabName));
    document.getElementById('exp-tab-volumes').classList.toggle('hidden', tabName !== 'volumes');
    document.getElementById('exp-tab-composers').classList.toggle('hidden', tabName !== 'composers');
    if (tabName === 'composers') renderComposers();
  }

  // ==================== EVENT BINDINGS ====================
  document.querySelectorAll('.exp-mode-btn').forEach(btn => {
    btn.addEventListener('click', () => switchModeTab(btn.dataset.expTab));
  });

  document.getElementById('exp-search').addEventListener('input', e => {
    state.q = e.target.value;
    state.page = 1;
    renderRecords();
    syncUrlParams();
  });
  document.getElementById('exp-key-filter').addEventListener('change', e => {
    state.key = e.target.value;
    state.page = 1;
    renderRecords();
    syncUrlParams();
  });
  document.getElementById('exp-clef-filter').addEventListener('change', e => {
    state.clef = e.target.value;
    state.page = 1;
    renderRecords();
    syncUrlParams();
  });
  document.getElementById('exp-type-filter').addEventListener('change', e => {
    state.type = e.target.value;
    state.page = 1;
    renderRecords();
    syncUrlParams();
  });
  document.getElementById('exp-per-page').addEventListener('change', e => {
    state.perPage = Number(e.target.value) || 10;
    state.page = 1;
    renderRecords();
  });
  document.getElementById('exp-comp-search').addEventListener('input', renderComposers);

  // ==================== BOOTSTRAP ====================
  fetch('./assets/site/explorer_manifest.json')
    .then(r => {
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      return r.json();
    })
    .then(manifest => {
      MANIFEST = manifest;
      CAT_BY_SLUG = Object.fromEntries((manifest.catalogs || []).map(c => [c.slug, c]));
      readUrlParams();
      document.getElementById('exp-search').value = state.q;
      document.getElementById('exp-type-filter').value = state.type;
      renderCatalogTabs();
      renderVolumeSidebar();
      selectVolume(state.vol, { keepQuery: true });
    })
    .catch(err => {
      console.error('Failed to load explorer_manifest.json:', err);
      document.getElementById('exp-vol-header').innerHTML =
        '<div class="loading-placeholder">Could not load <code>./assets/site/explorer_manifest.json</code>. Serve over HTTP (e.g. <code>python3 -m http.server</code>) or GitHub Pages.</div>';
    });
})();
