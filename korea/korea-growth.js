/* Korea Special growth layer (2026-12-20)
   - Save list (localStorage key tg_saved_korea_v1) + ?saved= share links
   - Saved (N) drawer, Google Maps links, copy list link
   - One-tap Share (Web Share API -> clipboard toast with X / WhatsApp options)
   - Adds Share / Save buttons to header, course cards, spot cards and map popups */
(function () {
  'use strict';
  var html = document.documentElement;
  var PAGE = (document.body && document.body.getAttribute('data-page')) || 'hub';
  var SKEY = 'tg_saved_korea_v1';
  var IDX = {"bts-hybe-yongsan":{"en":"HYBE Headquarters (HYBE Yongsan)","ko":"하이브 용산 사옥","theme":"bts","ren":"Seoul","rko":"서울","lat":37.5246,"lng":126.9642},"bts-gyeongbokgung":{"en":"Gyeongbokgung Palace (Geunjeongjeon Hall & Gyeonghoeru Pavilion)","ko":"경복궁 (근정전·경회루)","theme":"bts","ren":"Seoul","rko":"서울","lat":37.5796,"lng":126.977},"bts-sungnyemun":{"en":"Sungnyemun Gate (Namdaemun)","ko":"숭례문 (남대문)","theme":"bts","ren":"Seoul","rko":"서울","lat":37.56,"lng":126.9753},"bts-national-museum-of-korea":{"en":"National Museum of Korea","ko":"국립중앙박물관","theme":"bts","ren":"Seoul","rko":"서울","lat":37.524,"lng":126.9803},"bts-yeouido-hangang-park":{"en":"Yeouido Hangang Park","ko":"여의도 한강공원","theme":"bts","ren":"Seoul","rko":"서울","lat":37.5267,"lng":126.9347},"bts-nodeul-island":{"en":"Nodeul Island (Nodeulseom)","ko":"노들섬","theme":"bts","ren":"Seoul","rko":"서울","lat":37.5176,"lng":126.9586},"bts-yujeong-sikdang":{"en":"Yoojung Restaurant (Yujeong Sikdang)","ko":"유정식당","theme":"bts","ren":"Seoul","rko":"서울","lat":37.5185,"lng":127.028},"bts-hakdong-park":{"en":"Hakdong Park (Hakdong Neighborhood Park)","ko":"학동공원 (학동근린공원)","theme":"bts","ren":"Seoul","rko":"서울","lat":37.5157,"lng":127.0254},"bts-korea-house":{"en":"Korea House","ko":"한국의집","theme":"bts","ren":"Seoul","rko":"서울","lat":37.5602,"lng":126.9947},"bts-hyangho-bus-stop":{"en":"BTS Bus Stop, Hyangho Beach, Jumunjin","ko":"강릉 주문진 향호해변 BTS 버스정류장","theme":"bts","ren":"Gangwon","rko":"강원","lat":37.9123,"lng":128.8171},"bts-maengbang-beach":{"en":"Maengbang Beach (Butter Beach)","ko":"삼척 맹방해변","theme":"bts","ren":"Gangwon","rko":"강원","lat":37.3902,"lng":129.2323},"bts-gimyujeong-old-station":{"en":"Gimyujeong Station (Old Station), Chuncheon","ko":"춘천 구 김유정역 (폐역사)","theme":"bts","ren":"Gangwon","rko":"강원","lat":37.8181,"lng":127.7145},"bts-in-the-soop-pyeongchang":{"en":"In the SOOP BTS ver. Season 2 Filming Site, Pyeongchang","ko":"평창 'In the SOOP BTS' 시즌2 촬영지 (인더숲 평창)","theme":"bts","ren":"Gangwon","rko":"강원","lat":37.5799,"lng":128.3202},"bts-iryeong-station":{"en":"Iryeong Station, Yangju (Gyooe Line)","ko":"양주 일영역","theme":"bts","ren":"Gyeonggi","rko":"경기","lat":37.7006,"lng":126.9292},"bts-daejanggeum-park":{"en":"Daejanggeum Park (MBC Dramia), Yongin","ko":"용인 대장금파크 (MBC 드라미아)","theme":"bts","ren":"Gyeonggi","rko":"경기","lat":37.1212,"lng":127.3371},"bts-awon-gotaek":{"en":"Awon Gotaek (Awon Museum & Hotel), Wanju","ko":"완주 아원고택 (아원뮤지엄&호텔)","theme":"bts","ren":"Jeonbuk","rko":"전북","lat":35.9033,"lng":127.2443},"bts-damyang-metasequoia-road":{"en":"Damyang Metasequoia-lined Road","ko":"담양 메타세쿼이아길","theme":"bts","ren":"Jeonnam","rko":"전남","lat":35.3239,"lng":127.0042},"bts-gamcheon-village":{"en":"Gamcheon Culture Village — BTS Mural","ko":"감천문화마을 BTS 벽화","theme":"bts","ren":"Busan","rko":"부산","lat":35.0974,"lng":129.0106},"bts-daeseong-elementary-mural":{"en":"Daeseong Elementary School — V Mural Street, Daegu","ko":"대구 대성초 뷔(V) 벽화거리","theme":"bts","ren":"Daegu","rko":"대구","lat":35.8709,"lng":128.5773},"kdrama-seongsan-ilchulbong":{"en":"Seongsan Ilchulbong (Seongsan Sunrise Peak)","ko":"성산일출봉","theme":"kdrama","ren":"Jeju","rko":"제주","lat":33.4589,"lng":126.9408},"kdrama-gimnyeong-beach":{"en":"Gimnyeong Beach (Gimnyeong Seongsegi Beach)","ko":"김녕해변 (김녕성세기해변)","theme":"kdrama","ren":"Jeju","rko":"제주","lat":33.5577,"lng":126.7595},"kdrama-jeju-mokgwana":{"en":"Jeju Mokgwana (Jeju-mok Government Office)","ko":"제주목 관아","theme":"kdrama","ren":"Jeju","rko":"제주","lat":33.514,"lng":126.522},"kdrama-hallim-port":{"en":"Hallim Port (& Hallim Suhyup Auction Market)","ko":"한림항 (한림수협 위판장)","theme":"kdrama","ren":"Jeju","rko":"제주","lat":33.4125,"lng":126.2564},"kdrama-gapado-island":{"en":"Gapado Island","ko":"가파도","theme":"kdrama","ren":"Jeju","rko":"제주","lat":33.1701,"lng":126.2716},"kdrama-korean-stone-art-museum":{"en":"Korean Stone Art Museum","ko":"우리옛돌박물관","theme":"kdrama","ren":"Seoul","rko":"서울","lat":37.6008,"lng":126.9902},"kdrama-gwangtonggyo-bridge":{"en":"Gwangtonggyo Bridge, Cheonggyecheon","ko":"청계천 광통교","theme":"kdrama","ren":"Seoul","rko":"서울","lat":37.569,"lng":126.981},"kdrama-bokjeong-well":{"en":"Bokjeong Well, Bukchon","ko":"북촌 복정우물","theme":"kdrama","ren":"Seoul","rko":"서울","lat":37.5819,"lng":126.9821},"kdrama-noksapyeong-overpass":{"en":"Noksapyeong Overpass","ko":"녹사평 육교","theme":"kdrama","ren":"Seoul","rko":"서울","lat":37.535,"lng":126.9871},"kdrama-gyeongnidan-gil":{"en":"Gyeongnidan-gil (Itaewon)","ko":"경리단길","theme":"kdrama","ren":"Seoul","rko":"서울","lat":37.54,"lng":126.992},"kdrama-baekbeom-square":{"en":"Baekbeom Square, Namsan Park","ko":"남산공원 백범광장","theme":"kdrama","ren":"Seoul","rko":"서울","lat":37.5557,"lng":126.98},"kdrama-n-seoul-tower":{"en":"N Seoul Tower","ko":"N서울타워 (남산서울타워)","theme":"kdrama","ren":"Seoul","rko":"서울","lat":37.5512,"lng":126.9882},"kdrama-seoul-bam-danbam":{"en":"Seoul Bam (DanBam site, Itaewon Class)","ko":"단밤 촬영지 / 서울밤","theme":"kdrama","ren":"Seoul","rko":"서울","lat":37.5345,"lng":126.989},"kdrama-gamgodanggil-bukchon":{"en":"Gamgodang-gil & Bukchon Hanok Village","ko":"감고당길·북촌 한옥마을","theme":"kdrama","ren":"Seoul","rko":"서울","lat":37.578,"lng":126.9824},"kdrama-choongang-high-school":{"en":"Choong Ang High School","ko":"중앙고등학교","theme":"kdrama","ren":"Seoul","rko":"서울","lat":37.5842,"lng":126.9868},"kdrama-suwon-hwaseong":{"en":"Suwon Hwaseong Fortress (Hwahongmun Gate · Banghwasuryujeong · Yongyeon · Namporu)","ko":"수원화성 (화홍문·방화수류정·용연·남포루)","theme":"kdrama","ren":"Gyeonggi","rko":"경기","lat":37.2869,"lng":127.0166},"kdrama-haengnidan-street":{"en":"Haengnidan Street (Haengnidan-gil)","ko":"행리단길","theme":"kdrama","ren":"Gyeonggi","rko":"경기","lat":37.2857,"lng":127.0127},"kdrama-haenggung-mural-village":{"en":"Haenggung-dong Mural Village","ko":"행궁동 벽화마을","theme":"kdrama","ren":"Gyeonggi","rko":"경기","lat":37.2857,"lng":127.0166},"kdrama-cafe-mong-ted":{"en":"Cafe Mong Ted","ko":"몽테드 카페","theme":"kdrama","ren":"Gyeonggi","rko":"경기","lat":37.2848,"lng":127.0136},"kdrama-hwahongmun-gate":{"en":"Hwahongmun Gate (Suwon Hwaseong)","ko":"화홍문 (수원화성)","theme":"kdrama","ren":"Gyeonggi","rko":"경기","lat":37.28753,"lng":127.0176},"kdrama-banghwasuryujeong":{"en":"Banghwasuryujeong Pavilion (Yongyeon)","ko":"방화수류정","theme":"kdrama","ren":"Gyeonggi","rko":"경기","lat":37.28754,"lng":127.0181},"kdrama-nami-island":{"en":"Nami Island (Naminara Republic)","ko":"남이섬","theme":"kdrama","ren":"Gangwon","rko":"강원","lat":37.7917,"lng":127.5251},"kdrama-jumunjin-breakwater":{"en":"Jumunjin Breakwater, Yeongjin Beach (Goblin Breakwater)","ko":"강릉 주문진 영진해변 방사제 (도깨비 방파제)","theme":"kdrama","ren":"Gangwon","rko":"강원","lat":37.8798,"lng":128.8341},"kdrama-petite-france":{"en":"Petite France, Gapyeong","ko":"가평 쁘띠프랑스","theme":"kdrama","ren":"Gyeonggi","rko":"경기","lat":37.7151,"lng":127.4905},"kdrama-jeonju-hyanggyo":{"en":"Jeonju Hyanggyo (Jeonju Confucian School)","ko":"전주향교","theme":"kdrama","ren":"Jeonbuk","rko":"전북","lat":35.8127,"lng":127.1571},"kdrama-hapcheon-image-theme-park":{"en":"Hapcheon Image Theme Park","ko":"합천영상테마파크","theme":"kdrama","ren":"Gyeongnam","rko":"경남","lat":35.5489,"lng":128.0715},"kdrama-haeundae-bay101":{"en":"Haeundae Beach & The Bay 101, Busan","ko":"해운대해수욕장·더베이101","theme":"kdrama","ren":"Busan","rko":"부산","lat":35.1592,"lng":129.159}};
  function $(s, r) { return (r || document).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function lang() { return /^ko/i.test(html.lang || '') ? 'ko' : 'en'; }
  function t(en, ko) { return lang() === 'ko' ? ko : en; }
  function ga(n, p) { try { if (window.gaTrack) window.gaTrack(n, p || {}); } catch (e) {} }

  /* ---------- storage ---------- */
  function readSaved() {
    try {
      var v = JSON.parse(localStorage.getItem(SKEY) || '[]');
      return Array.isArray(v) ? v.filter(function (id) { return IDX[id]; }) : [];
    } catch (e) { return []; }
  }
  function writeSaved(a) { try { localStorage.setItem(SKEY, JSON.stringify(a)); } catch (e) {} }
  var saved = readSaved();
  var sharedApplied = 0;
  (function () {
    try {
      var q = new URLSearchParams(location.search).get('saved');
      if (!q) return;
      var ids = q.split(',').map(function (x) { return x.trim(); }).filter(function (id) { return IDX[id]; });
      if (!ids.length) return;
      ids.forEach(function (id) { if (saved.indexOf(id) < 0) saved.push(id); });
      writeSaved(saved); sharedApplied = ids.length;
      ga('korea_saved_link_open', { count: ids.length, page: PAGE, site_language: lang() });
    } catch (e) {}
  })();

  /* ---------- links ---------- */
  function langQ() { return lang() === 'ko' ? '?lang=ko' : ''; }
  function spotHref(id) {
    var s = IDX[id]; if (!s) return '#';
    var themePath = s.theme === 'bts' ? 'bts-pilgrimage/' : 'k-drama-locations/';
    var lq = langQ();
    if (PAGE === 'hub') return themePath + lq + '#' + id;
    var own = PAGE === 'bts' ? 'bts' : 'kdrama';
    if (s.theme === own) return (lang() === 'ko' ? '?lang=ko' : '') + '#' + id;
    return '../' + themePath + lq + '#' + id;
  }
  function absUrl(rel) { try { return new URL(rel, location.href).href; } catch (e) { return rel; } }
  function gmUrl(s) { return 'https://www.google.com/maps/search/?api=1&query=' + s.lat + ',' + s.lng; }

  /* ---------- labels (kept in sync with korea.js applyLang) ---------- */
  function labelHTML(en, ko, cls) {
    return '<span' + (cls ? ' class="' + cls + '"' : '') + ' data-en="' + esc(en) + '" data-ko="' + esc(ko) + '">' + esc(t(en, ko)) + '</span>';
  }
  function initLabels(root) {
    $$('[data-en][data-ko]', root || document).forEach(function (e) { e.__ko = e.getAttribute('data-ko'); });
  }
  function setLabel(el, en, ko) {
    el.setAttribute('data-en', en); el.setAttribute('data-ko', ko); el.__ko = ko;
    el.textContent = t(en, ko);
  }

  /* ---------- save buttons ---------- */
  function saveBtnHTML(id, extra) {
    var on = saved.indexOf(id) >= 0;
    return '<button type="button" class="ks-btn ks-btn-2 ks-btn-sm kgs-save' + (on ? ' on' : '') + (extra ? ' ' + extra : '') + '" data-ks-save="' + id + '" aria-pressed="' + (on ? 'true' : 'false') + '">' +
      '<span class="kgs-star" aria-hidden="true">' + (on ? '★' : '☆') + '</span> ' +
      '<span class="kgs-lbl" data-en="' + (on ? 'Saved' : 'Save') + '" data-ko="' + (on ? '저장됨' : '저장') + '">' + esc(on ? t('Saved', '저장됨') : t('Save', '저장')) + '</span></button>';
  }
  function shareBtnHTML(kind, attrs, extra) {
    return '<button type="button" class="ks-btn ks-btn-2 ks-btn-sm kgs-share' + (extra ? ' ' + extra : '') + '" data-ks-share="' + kind + '"' + (attrs || '') + '>' +
      '<span aria-hidden="true">↗</span> ' + labelHTML('Share', '공유') + '</button>';
  }
  function syncButtons() {
    $$('[data-ks-save]').forEach(function (b) {
      var id = b.getAttribute('data-ks-save'); var on = saved.indexOf(id) >= 0;
      b.classList.toggle('on', on);
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
      var st = b.querySelector('.kgs-star'); if (st) st.textContent = on ? '★' : '☆';
      var lb = b.querySelector('.kgs-lbl'); if (lb) setLabel(lb, on ? 'Saved' : 'Save', on ? '저장됨' : '저장');
      b.setAttribute('aria-label', on ? t('Remove from saved', '저장 목록에서 빼기') : t('Save to my list', '내 목록에 저장'));
    });
    var cnt = saved.length;
    $$('[data-ks-saved-n]').forEach(function (e) { e.textContent = '(' + cnt + ')'; });
    $$('[data-ks-saved-open]').forEach(function (e) { e.classList.toggle('has', cnt > 0); });
  }

  /* ---------- header ---------- */
  function injectHeader() {
    var top = $('.ks-top-in'); if (!top || top.querySelector('.kgs-tools')) return;
    var box = document.createElement('div'); box.className = 'kgs-tools';
    box.innerHTML =
      '<button type="button" class="kgs-toolbtn kgs-sharebtn" data-ks-share="page" aria-label="' + esc(t('Share this page', '이 페이지 공유')) + '"><span aria-hidden="true">↗</span> ' + labelHTML('Share', '공유', 'lbl') + '</button>' +
      '<button type="button" class="kgs-toolbtn kgs-savedbtn" data-ks-saved-open aria-haspopup="dialog" aria-controls="kgs-modal" aria-label="' + esc(t('My saved places', '내 저장 목록')) + '"><span aria-hidden="true">★</span> ' + labelHTML('Saved', '저장', 'lbl') + ' <span class="kgs-n" data-ks-saved-n>(0)</span></button>';
    var langBox = top.querySelector('.ks-lang');
    top.insertBefore(box, langBox || null);
    initLabels(box);
    if (!document.querySelector('.kgs-fab')) {
      var fab = document.createElement('button');
      fab.type = 'button'; fab.className = 'kgs-fab kgs-toolbtn kgs-savedbtn';
      fab.setAttribute('data-ks-saved-open', ''); fab.setAttribute('aria-haspopup', 'dialog'); fab.setAttribute('aria-controls', 'kgs-modal');
      fab.setAttribute('aria-label', t('My saved places', '내 저장 목록'));
      fab.innerHTML = '<span aria-hidden="true">★</span> ' + labelHTML('Saved', '저장', 'lbl') + ' <span class="kgs-n" data-ks-saved-n>(0)</span>';
      document.body.appendChild(fab); initLabels(fab);
    }
  }

  /* ---------- cards & courses ---------- */
  function injectCards() {
    $$('.ks-card[data-id]').forEach(function (card) {
      var id = card.getAttribute('data-id'); if (!IDX[id]) return;
      var act = card.querySelector('.ks-actions');
      if (act && !act.querySelector('[data-ks-save]')) act.insertAdjacentHTML('afterbegin', saveBtnHTML(id));
      var h = card.querySelector('h3');
      var shareRow = card.querySelector('.ks-actions');
      if (shareRow && !shareRow.querySelector('[data-ks-share="spot"]')) shareRow.insertAdjacentHTML('beforeend', shareBtnHTML('spot', ' data-ks-spot="' + id + '"'));
    });
  }
  function injectCourses() {
    $$('.ks-course[id]').forEach(function (c) {
      var row = c.querySelector('.row'); if (!row || row.querySelector('[data-ks-share="course"]')) return;
      row.insertAdjacentHTML('beforeend', shareBtnHTML('course', ' data-ks-course="' + c.id + '"'));
    });
  }

  /* ---------- map popups (Leaflet) ---------- */
  function popupSpotId(pop) {
    var b = pop.querySelector('[data-goto]');
    if (b && IDX[b.getAttribute('data-goto')]) return b.getAttribute('data-goto');
    var a = pop.querySelector('a.pgoto');
    if (a) { var m = (a.getAttribute('href') || '').match(/#([a-z0-9-]+)/); if (m && IDX[m[1]]) return m[1]; }
    return null;
  }
  function augmentPopup(pop) {
    if (!pop || pop.getAttribute('data-kgs') === '1') return;
    var id = popupSpotId(pop); if (!id) return;
    pop.setAttribute('data-kgs', '1');
    var act = '<div class="kgs-pop-actions">' + saveBtnHTML(id, 'kgs-popbtn') + shareBtnHTML('spot', ' data-ks-spot="' + id + '"', 'kgs-popbtn') + '</div>';
    var links = pop.querySelector('.plinks');
    if (links) links.insertAdjacentHTML('afterend', act); else pop.insertAdjacentHTML('beforeend', act);
    initLabels(pop);
  }
  if (window.MutationObserver) {
    var mo = new MutationObserver(function (muts) {
      muts.forEach(function (m) {
        Array.prototype.forEach.call(m.addedNodes, function (n) {
          if (!n || n.nodeType !== 1) return;
          if (n.classList && n.classList.contains('ks-pop')) augmentPopup(n);
          else if (n.querySelectorAll) Array.prototype.forEach.call(n.querySelectorAll('.ks-pop'), augmentPopup);
        });
      });
    });
    mo.observe(document.body, { childList: true, subtree: true });
  }

  /* ---------- toast ---------- */
  var toast = document.createElement('div');
  toast.className = 'kgs-toast'; toast.id = 'kgs-toast'; toast.hidden = true;
  toast.setAttribute('role', 'status'); toast.setAttribute('aria-live', 'polite');
  document.body.appendChild(toast);
  var toastTimer = null;
  function hideToast() { toast.hidden = true; clearTimeout(toastTimer); }
  function showToast(msg, url) {
    var x = '', wa = '';
    if (url) {
      x = 'https://twitter.com/intent/tweet?text=' + encodeURIComponent(msg) + '&url=' + encodeURIComponent(url);
      wa = 'https://wa.me/?text=' + encodeURIComponent(msg + ' ' + url);
    }
    toast.innerHTML = '<div class="kgs-trow"><span class="kgs-tmsg">' + esc(msg) + '</span>' +
      (url ? '<span class="kgs-tacts"><a href="' + x + '" target="_blank" rel="noopener noreferrer" data-ga="korea_share_x">X</a><a href="' + wa + '" target="_blank" rel="noopener noreferrer" data-ga="korea_share_whatsapp">WhatsApp</a></span>' : '') +
      '<button type="button" class="kgs-tx" data-ks-toast-close aria-label="' + esc(t('Close', '닫기')) + '">✕</button></div>' +
      (url ? '<div class="kgs-turl">' + esc(url) + '</div>' : '');
    toast.hidden = false;
    clearTimeout(toastTimer); toastTimer = setTimeout(hideToast, 9000);
  }

  /* ---------- clipboard + share ---------- */
  function copyText(txt, done, fail) {
    function fb() {
      try {
        var ta = document.createElement('textarea'); ta.value = txt; ta.setAttribute('readonly', '');
        ta.style.position = 'fixed'; ta.style.left = '-9999px'; ta.style.top = '0';
        document.body.appendChild(ta); ta.select(); ta.setSelectionRange(0, txt.length);
        var ok = document.execCommand('copy'); document.body.removeChild(ta);
        if (ok) done(); else fail && fail();
      } catch (e) { fail && fail(e); }
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(txt).then(done, fb);
    } else fb();
  }
  function doShare(kind, opt) {
    var url = shareUtm(opt.url, kind), text = opt.text || opt.title || document.title;
    ga('korea_share', { placement: kind, spot_id: opt.spot || '', course: opt.course || '', site_language: lang() });
    var msg = opt.msg || t('Link copied — share it anywhere', '링크를 복사했어요 — 어디든 공유해 보세요');
    function copied() { showToast(msg, url); }
    function manual() { showToast(t('Copy this link', '이 링크를 복사해 주세요'), url); }
    if (navigator.share) {
      navigator.share({ title: opt.title || document.title, text: text, url: url }).then(function () {
        showToast(t('Shared — link copied too', '공유했어요 — 링크도 복사해 둘게요'), url);
        copyText(url, function () {}, function () {});
      }).catch(function (err) {
        if (err && err.name === 'AbortError') return;
        copyText(url, copied, manual);
      });
    } else {
      copyText(url, copied, manual);
    }
  }
  function listUrl() {
    var u = new URL(location.href); u.hash = '';
    var q = [];
    if (lang() === 'ko') q.push('lang=ko');
    q.push('saved=' + saved.join(','));
    q.push('utm_source=travel_guide', 'utm_medium=share', 'utm_campaign=korea_saved_list');
    u.search = '?' + q.join('&');
    return u.href;
  }
  function shareUtm(u, kind) {
    try {
      var x = new URL(u, location.href);
      if (!x.searchParams.has('utm_source')) {
        x.searchParams.set('utm_source', 'travel_guide');
        x.searchParams.set('utm_medium', 'share');
        x.searchParams.set('utm_campaign', 'korea_' + (kind || 'share'));
      }
      return x.href;
    } catch (e) { return u; }
  }

  /* ---------- saved drawer ---------- */
  var modal = document.createElement('div');
  modal.className = 'kgs-modal'; modal.id = 'kgs-modal'; modal.hidden = true;
  modal.setAttribute('role', 'dialog'); modal.setAttribute('aria-modal', 'true'); modal.setAttribute('aria-labelledby', 'kgs-title');
  document.body.appendChild(modal);
  var lastFocus = null;

  function renderModal() {
    var ko = lang() === 'ko';
    var items = saved.map(function (id) {
      var s = IDX[id]; if (!s) return '';
      var nm = ko ? s.ko : s.en;
      var region = ko ? s.rko : s.ren;
      var badge = s.theme === 'bts' ? 'BTS' : (ko ? 'K-드라마' : 'K-Drama');
      return '<li class="kgs-item" data-id="' + id + '">' +
        '<span class="kgs-badge ' + s.theme + '">' + badge + '</span>' +
        '<div class="kgs-main"><a class="kgs-name" href="' + esc(spotHref(id)) + '">' + esc(nm) + '</a>' +
        '<small>' + esc(region) + ' · ' + esc(ko ? '카드 보기' : 'View details') + '</small></div>' +
        '<div class="kgs-acts">' +
          '<a class="kgs-gm" href="' + esc(gmUrl(s)) + '" target="_blank" rel="noopener noreferrer" data-ga="korea_saved_gmaps">Google Maps ↗</a>' +
          '<button type="button" class="kgs-rm" data-ks-remove="' + id + '" aria-label="' + esc(ko ? nm + ' 빼기' : 'Remove ' + nm) + '">✕</button>' +
        '</div></li>';
    }).join('');
    modal.innerHTML =
      '<div class="kgs-backdrop" data-ks-saved-close></div>' +
      '<div class="kgs-panel" role="document">' +
        '<div class="kgs-head"><h2 id="kgs-title">' + (ko ? '내 저장 목록' : 'My saved places') + ' <span class="kgs-cnt">' + saved.length + '</span></h2>' +
        '<button type="button" class="kgs-x" data-ks-saved-close aria-label="' + (ko ? '닫기' : 'Close') + '">✕</button></div>' +
        '<p class="kgs-sub">' + (ko ? '로그인 없이 이 기기에 저장됩니다. 목록 링크를 복사해 친구에게 그대로 보내 보세요.' : 'Saved on this device — no login needed. Copy your list link and send it to a friend as-is.') + '</p>' +
        (sharedApplied ? '<p class="kgs-shared">' + (ko ? '공유 링크에서 ' + sharedApplied + '곳을 불러왔어요.' : 'Loaded ' + sharedApplied + (sharedApplied === 1 ? ' place' : ' places') + ' from a shared link.') + '</p>' : '') +
        (saved.length ? '<ul class="kgs-list">' + items + '</ul>' :
          '<div class="kgs-empty"><b>' + (ko ? '아직 저장한 곳이 없어요' : 'Nothing saved yet') + '</b><p>' + (ko ? '스팟 카드나 지도 팝업의 ☆ 저장을 누르면 여기에 모입니다.' : 'Tap ☆ Save on any spot card or map popup and it will show up here.') + '</p></div>') +
        '<div class="kgs-foot">' +
          '<button type="button" class="ks-btn ks-btn-sm kgs-copy" data-ks-copy-list' + (saved.length ? '' : ' disabled') + '>' + (ko ? '내 리스트 링크 복사' : 'Copy my list link') + '</button>' +
          (saved.length ? '<button type="button" class="ks-btn ks-btn-2 ks-btn-sm" data-ks-share-list>' + (ko ? '목록 공유' : 'Share list') + '</button>' : '') +
          (saved.length ? '<button type="button" class="kgs-clear" data-ks-clear>' + (ko ? '모두 지우기' : 'Clear all') + '</button>' : '') +
        '</div>' +
        '<p class="kgs-note">' + (ko ? '친구가 링크를 열면 같은 목록이 바로 뜹니다.' : 'When a friend opens your link, the same list opens right away.') + '</p>' +
      '</div>';
  }
  function openModal() {
    lastFocus = document.activeElement;
    renderModal(); modal.hidden = false;
    html.classList.add('kgs-lock');
    var x = modal.querySelector('.kgs-x'); if (x) try { x.focus(); } catch (e) {}
    ga('korea_saved_open', { count: saved.length, page: PAGE, site_language: lang() });
  }
  function closeModal() {
    modal.hidden = true; html.classList.remove('kgs-lock');
    if (lastFocus && lastFocus.focus) try { lastFocus.focus(); } catch (e) {}
  }
  function modalOpen() { return !modal.hidden; }

  /* ---------- click handling ---------- */
  document.addEventListener('click', function (e) {
    var tg = e.target;
    if (!tg || !tg.closest) return;
    var tx = tg.closest('[data-ks-toast-close]');
    if (tx) { hideToast(); return; }
    var sv = tg.closest('[data-ks-save]');
    if (sv) {
      e.preventDefault();
      var id = sv.getAttribute('data-ks-save'); if (!IDX[id]) return;
      var i = saved.indexOf(id);
      if (i >= 0) saved.splice(i, 1); else saved.unshift(id);
      writeSaved(saved);
      ga('korea_save_toggle', { spot_id: id, action: i >= 0 ? 'remove' : 'add', count: saved.length, page: PAGE, site_language: lang() });
      syncButtons(); if (modalOpen()) renderModal();
      return;
    }
    var rm = tg.closest('[data-ks-remove]');
    if (rm) {
      e.preventDefault();
      var rid = rm.getAttribute('data-ks-remove');
      var j = saved.indexOf(rid); if (j >= 0) saved.splice(j, 1);
      writeSaved(saved); ga('korea_save_toggle', { spot_id: rid, action: 'remove', count: saved.length, page: PAGE, site_language: lang() });
      syncButtons(); renderModal();
      return;
    }
    var op = tg.closest('[data-ks-saved-open]');
    if (op) { e.preventDefault(); openModal(); return; }
    var cl = tg.closest('[data-ks-saved-close]');
    if (cl) { e.preventDefault(); closeModal(); return; }
    var cp = tg.closest('[data-ks-copy-list]');
    if (cp) {
      e.preventDefault();
      if (!saved.length) return;
      var u = listUrl();
      copyText(u, function () {
        showToast(t('List link copied (' + saved.length + (saved.length === 1 ? ' place' : ' places') + ')', '목록 링크를 복사했어요 (' + saved.length + '곳)'), u);
        ga('korea_saved_copy_link', { count: saved.length, page: PAGE, site_language: lang() });
        var old = cp.textContent; cp.textContent = t('Copied ✓', '복사됨 ✓');
        setTimeout(function () { cp.textContent = old; }, 2200);
      }, function () { showToast(t('Copy this link', '이 링크를 복사해 주세요'), u); });
      return;
    }
    var sl = tg.closest('[data-ks-share-list]');
    if (sl) {
      e.preventDefault();
      doShare('list', { url: listUrl(), title: document.title, text: (lang() === 'ko' ? '내 Korea Special 저장 목록' : 'My Korea Special saved list') + ' (' + saved.length + ')', msg: t('Link copied — share your list', '링크를 복사했어요 — 목록을 공유해 보세요') });
      return;
    }
    var cr = tg.closest('[data-ks-clear]');
    if (cr) {
      e.preventDefault();
      saved = []; writeSaved(saved);
      ga('korea_saved_clear', { page: PAGE, site_language: lang() });
      syncButtons(); renderModal();
      return;
    }
    var sh = tg.closest('[data-ks-share]');
    if (sh) {
      e.preventDefault();
      var kind = sh.getAttribute('data-ks-share');
      var base = location.href.split('#')[0];
      if (kind === 'page') {
        doShare('page', { url: base, title: document.title, text: document.title, msg: t('Page link copied — share it', '페이지 링크를 복사했어요 — 공유해 보세요') });
      } else if (kind === 'course') {
        var cid = sh.getAttribute('data-ks-course');
        var cEl = document.getElementById(cid);
        var h3 = cEl ? cEl.querySelector('h3') : null;
        var ct = h3 ? h3.textContent.replace(/\s+/g, ' ').trim() : document.title;
        doShare('course', { url: base + '#' + cid, title: ct, text: ct + ' — Korea Special', course: cid, msg: t('Course link copied — share it', '코스 링크를 복사했어요 — 공유해 보세요') });
      } else if (kind === 'spot') {
        var sid = sh.getAttribute('data-ks-spot'); var s = IDX[sid];
        var nm = s ? (lang() === 'ko' ? s.ko : s.en) : document.title;
        doShare('spot', { url: absUrl(spotHref(sid)), title: nm, text: nm + ' — Korea Special', spot: sid, msg: t('Spot link copied — share it', '스팟 링크를 복사했어요 — 공유해 보세요') });
      }
      return;
    }
  });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && modalOpen()) { closeModal(); } });

  /* ---------- init ---------- */
  injectHeader();
  injectCards();
  injectCourses();
  syncButtons();
  if (sharedApplied) openModal();
  if (window.KS && window.KS.refresh) {
    var orig = window.KS.refresh;
    window.KS.refresh = function () {
      orig.apply(this, arguments);
      initLabels(document);
      syncButtons();
      if (modalOpen()) renderModal();
    };
  }
})();
