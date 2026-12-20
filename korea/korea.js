/* Korea Special — shared behaviour: language (EN default / KO), Leaflet map, filters */
(function () {
  'use strict';
  var html = document.documentElement;
  var LANG = 'en';
  try {
    var q = new URLSearchParams(location.search).get('lang');
    if (q && /^(ko|kr)$/i.test(q)) LANG = 'ko';
    else if (q && /^(en|zh|zh-cn|zh-hans|cn)$/i.test(q)) LANG = 'en';
    else {
      var sv = localStorage.getItem('trip-lang-2026');
      if (sv === 'ko') LANG = 'ko';
    }
  } catch (e) {}

  function $(s, r) { return (r || document).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }
  function gaEv(n, p) { try { if (window.gaTrack) window.gaTrack(n, p); } catch (e) {} }

  /* ---------- language ---------- */
  function applyLang() {
    html.lang = LANG;
    $$('[data-en],[data-ko]').forEach(function (e) {
      if (e.__ko === undefined) e.__ko = e.getAttribute('data-ko') !== null ? e.getAttribute('data-ko') : e.innerHTML;
      var en = e.getAttribute('data-en');
      if (LANG === 'ko') { e.innerHTML = e.__ko; }
      else if (en !== null) { e.textContent = en; }
      else { e.innerHTML = e.__ko; }
    });
    var t = html.getAttribute('data-t-' + LANG);
    if (t) document.title = t;
    var d = $('meta[name="description"]');
    if (d) { var dv = d.getAttribute('data-' + LANG); if (dv) d.setAttribute('content', dv); }
    var c = $('link[rel="canonical"]');
    if (c && c.getAttribute('data-base')) c.href = c.getAttribute('data-base') + (LANG === 'ko' ? '?lang=ko' : '');
    $$('.ks-lang button').forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-l') === LANG ? 'true' : 'false'); });
    $$('[data-ph-en]').forEach(function (e) {
      e.setAttribute('placeholder', LANG === 'ko' ? e.getAttribute('data-ph-ko') : e.getAttribute('data-ph-en'));
    });
    /* keep the chosen language when moving between Korea Special pages */
    $$('a[href]').forEach(function (a) {
      var h = a.getAttribute('href');
      if (!h || /^(https?:|mailto:|tel:|#)/.test(h)) return;
      if (a.__ksH === undefined) a.__ksH = h;
      var p = a.__ksH.split('#');
      if (p[0].indexOf('?') >= 0) return;
      a.setAttribute('href', p[0] + (LANG === 'ko' ? '?lang=ko' : '') + (p[1] ? '#' + p[1] : ''));
    });
  }

  $$('.ks-lang button').forEach(function (b) {
    b.addEventListener('click', function () {
      var l = b.getAttribute('data-l');
      if (l === LANG) return;
      var from = LANG; LANG = l;
      gaEv('switch_language', { language: l, from_language: from, site_language: l });
      try { localStorage.setItem('trip-lang-2026', l); } catch (e) {}
      try {
        var u = new URL(location.href);
        if (l === 'en') u.searchParams.delete('lang'); else u.searchParams.set('lang', l);
        history.replaceState(null, '', u.pathname + u.search + u.hash);
      } catch (e) {}
      applyLang();
      if (window.KS && window.KS.refresh) window.KS.refresh();
    });
  });

  /* ---------- data ---------- */
  var dataEl = $('#ks-data');
  var DATA = { spots: [] };
  if (dataEl) { try { DATA = JSON.parse(dataEl.textContent); } catch (e) {} }
  var PAGE = document.body.getAttribute('data-page') || 'hub';
  var spots = DATA.spots || [];

  /* ---------- map ---------- */
  var map = null, markers = {}, STAY = DATA.stay || {};
  function pinClass(s) { return s.theme === 'bts' ? 'bts' : (s.theme === 'kdrama' ? 'kd' : 'lock'); }
  function pinLetter(s) { return s.theme === 'bts' ? 'B' : (s.theme === 'kdrama' ? 'K' : '!'); }
  function popHTML(s) {
    var ko = LANG === 'ko';
    var name = ko ? s.name_ko : s.name_en;
    var work = ko ? s.work_ko : s.work_en;
    var tip = ko ? s.tip_ko : s.tip_en;
    var tag = ko ? s.tag_ko : s.tag_en;
    var theme = ko ? s.theme_ko : s.theme_en;
    var h = '<div class="ks-pop"><span class="ptag">' + theme + ' · ' + (ko ? s.region_ko : s.region_en) + '</span><strong>' + name + '</strong>';
    if (work) h += '<em>' + work + '</em>';
    if (tip) h += '<p>' + tip + '</p>';
    h += '<div class="plinks"><a href="' + s.google + '" target="_blank" rel="noopener noreferrer">Google Maps ↗</a><a href="' + s.naver + '" target="_blank" rel="noopener noreferrer">Naver Map ↗</a>';
    if (s.klook_url) h += '<a href="' + s.klook_url + '" target="_blank" rel="sponsored nofollow noopener noreferrer" data-ga="affiliate_klook_korea_pin">Klook ↗</a>';
    h += '</div>';
    if (PAGE === 'hub') h += '<a class="pgoto" href="' + s.url + '#' + s.id + '">' + (ko ? '자세히 보기 →' : 'View details →') + '</a>';
    else h += '<button type="button" class="pgoto ks-plain" data-goto="' + s.id + '">' + (ko ? '카드로 이동 ↓' : 'Show card ↓') + '</button>';
    return h + '</div>';
  }
  function markerFor(s) {
    var cls = pinClass(s), letter = pinLetter(s);
    var icon = L.divIcon({ className: 'ks-micon', html: '<div class="ks-pin ' + cls + '" aria-hidden="true"><span>' + letter + '</span></div>', iconSize: [28, 28], iconAnchor: [14, 26], popupAnchor: [0, -24] });
    var m = L.marker([s.lat, s.lng], { icon: icon, title: s.name_en, alt: s.name_en, keyboard: true, riseOnHover: true });
    m.bindPopup(function () { return popHTML(s); }, { maxWidth: 280 });
    m.bindTooltip(LANG === 'ko' ? s.name_ko : s.name_en, { direction: 'top', offset: [0, -22], opacity: 0.95 });
    m.on('click', function () { gaEv('korea_pin_click', { spot_id: s.id, theme: s.theme, site_language: LANG }); });
    m._ks = s;
    return m;
  }
  function initMap() {
    var el = $('#map');
    if (!el || !window.L) return;
    map = L.map(el, { scrollWheelZoom: false, worldCopyJump: false });
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors'
    }).addTo(map);
    spots.forEach(function (s) {
      if (s.cat === 'caution') return;
      var m = markerFor(s);
      markers[s.id] = m;
      m.addTo(map);
    });
    fitShown();
    el.addEventListener('keydown', function (e) { if (e.key === 'Escape') map.closePopup(); });
  }
  function shownIds() {
    if (PAGE === 'hub') return Object.keys(markers).filter(function (id) { return hubTheme === '' || markers[id]._ks.theme === hubTheme; });
    return $$('.ks-card:not(.is-hidden)').map(function (c) { return c.getAttribute('data-id'); }).filter(function (id) { return markers[id]; });
  }
  function fitShown() {
    if (!map) return;
    var ids = shownIds(); var pts = [];
    ids.forEach(function (id) {
      var m = markers[id]; if (!m) return;
      var s = m._ks;
      if (PAGE !== 'hub' && m._onMap === false) return;
      pts.push([s.lat, s.lng]);
    });
    if (!pts.length) return;
    if (pts.length === 1) { map.setView(pts[0], 12); return; }
    map.fitBounds(L.latLngBounds(pts), { padding: [28, 28], maxZoom: 11 });
  }
  function syncMarkers() {
    if (!map) return;
    spots.forEach(function (s) {
      if (s.cat === 'caution') return;
      var m = markers[s.id]; if (!m) return;
      var show = true;
      if (PAGE === 'hub') show = (hubTheme === '' || s.theme === hubTheme);
      else {
        var c = document.getElementById(s.id);
        show = !!(c && !c.classList.contains('is-hidden'));
      }
      if (show) { if (!map.hasLayer(m)) m.addTo(map); }
      else { if (map.hasLayer(m)) map.removeLayer(m); }
    });
  }

  /* ---------- show on map ---------- */
  function showOnMap(id) {
    if (!map) return;
    var m = markers[id]; if (!m) return;
    if (!map.hasLayer(m)) m.addTo(map);
    var s = m._ks;
    map.setView([s.lat, s.lng], 15);
    m.openPopup();
    var el = $('#map');
    if (el && PAGE !== 'hub') el.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'center' });
    gaEv('korea_show_on_map', { spot_id: id, site_language: LANG });
  }

  document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('[data-goto]');
    if (b) {
      var id = b.getAttribute('data-goto');
      showOnMap(id);
      var card = document.getElementById(id);
      if (card) card.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' });
      return;
    }
    var sm = e.target.closest && e.target.closest('[data-show-map]');
    if (sm) { e.preventDefault(); showOnMap(sm.getAttribute('data-show-map')); }
  });

  /* ---------- details GA ---------- */
  $$('details.ks-more').forEach(function (d) {
    d.addEventListener('toggle', function () {
      if (d.open) {
        var card = d.closest('.ks-card');
        gaEv('korea_spot_expand', { spot_id: card ? card.getAttribute('data-id') : '', site_language: LANG });
      }
    });
  });

  /* ---------- hub theme filter ---------- */
  var hubTheme = '';
  $$('[data-hub-theme]').forEach(function (b) {
    b.addEventListener('click', function () {
      hubTheme = b.getAttribute('data-hub-theme');
      $$('[data-hub-theme]').forEach(function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
      syncMarkers(); fitShown();
      gaEv('korea_filter_apply', { filter: 'hub_theme', value: hubTheme || 'all', site_language: LANG });
    });
  });

  /* ---------- explore filters (subpages) ---------- */
  var F = { region: '', type: '', series: '', q: '' };
  function applyFilters() {
    var cards = $$('.ks-card[data-id]');
    var shown = 0;
    cards.forEach(function (c) {
      var ok = true;
      if (F.region && c.getAttribute('data-region') !== F.region) ok = false;
      if (ok && F.type && c.getAttribute('data-status') !== F.type) ok = false;
      if (ok && F.series && c.getAttribute('data-series') !== F.series) ok = false;
      if (ok && F.q && (c.getAttribute('data-search') || '').indexOf(F.q) < 0) ok = false;
      c.classList.toggle('is-hidden', !ok);
      if (ok) shown++;
    });
    var cnt = $('#ks-count');
    if (cnt) {
      var total = cards.length;
      var tpl = cnt.getAttribute('data-tpl-' + LANG) || '{n} of {total}';
      cnt.textContent = tpl.replace('{n}', shown).replace('{total}', total);
    }
    syncMarkers(); fitShown(); updateStay(); updateEmpty(shown);
    gaEv('korea_filter_apply', { region: F.region || 'all', type: F.type || 'all', series: F.series || 'all', query: F.q || '', shown: shown, site_language: LANG });
  }
  function updateEmpty(shown) {
    var el = $('#ks-empty');
    if (el) el.classList.toggle('ks-hidden', shown > 0);
  }
  function updateStay() {
    var box = $('#stay-box');
    if (!box) return;
    var r = F.region || 'Seoul';
    var st = STAY[r] || STAY['Seoul'] || null;
    if (!st) return;
    var b = box.querySelector('[data-stay-title]');
    var l = box.querySelector('a');
    var s = box.querySelector('[data-stay-sub]');
    if (b) b.textContent = (LANG === 'ko' ? st.label_ko : st.label_en);
    if (s) s.textContent = (LANG === 'ko' ? st.sub_ko : st.sub_en);
    if (l) { l.href = st.url; l.setAttribute('data-ga', 'affiliate_booking_korea_region_' + r.toLowerCase()); }
  }
  $$('[data-filter-region]').forEach(function (b) {
    b.addEventListener('click', function () {
      F.region = b.getAttribute('data-filter-region');
      $$('[data-filter-region]').forEach(function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
      applyFilters();
    });
  });
  $$('[data-filter-type]').forEach(function (b) {
    b.addEventListener('click', function () {
      F.type = b.getAttribute('data-filter-type');
      $$('[data-filter-type]').forEach(function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
      applyFilters();
    });
  });
  $$('[data-filter-series]').forEach(function (b) {
    b.addEventListener('click', function () {
      F.series = b.getAttribute('data-filter-series');
      $$('[data-filter-series]').forEach(function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
      applyFilters();
    });
  });
  var search = $('#ks-search');
  if (search) {
    var tmr = null;
    search.addEventListener('input', function () {
      clearTimeout(tmr);
      tmr = setTimeout(function () {
        F.q = (search.value || '').trim().toLowerCase();
        applyFilters();
      }, 160);
    });
  }
  var resetBtn = $('#ks-reset');
  if (resetBtn) {
    resetBtn.addEventListener('click', function () {
      F = { region: '', type: '', series: '', q: '' };
      if (search) search.value = '';
      $$('[data-filter-region]').forEach(function (x) { x.setAttribute('aria-pressed', x.getAttribute('data-filter-region') === '' ? 'true' : 'false'); });
      $$('[data-filter-type]').forEach(function (x) { x.setAttribute('aria-pressed', x.getAttribute('data-filter-type') === '' ? 'true' : 'false'); });
      $$('[data-filter-series]').forEach(function (x) { x.setAttribute('aria-pressed', x.getAttribute('data-filter-series') === '' ? 'true' : 'false'); });
      applyFilters();
    });
  }

  /* ---------- public ---------- */
  window.KS = {
    refresh: function () {
      applyLang();
      if (map) { map.closePopup(); }
      updateStay();
      /* rebuild chips count text & card labels are data-* so applyLang handles them */
      Object.keys(markers).forEach(function (id) {
        var m = markers[id], s = m._ks;
        m.setTooltipContent(LANG === 'ko' ? s.name_ko : s.name_en);
      });
    }
  };

  /* ---------- init ---------- */
  applyLang();
  initMap();
  if (PAGE !== 'hub') {
    /* only cards on this page should be filtered; count stays correct */
    applyFilters();
  } else {
    updateStay();
  }
})();
