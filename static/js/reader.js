/* Script picker, reading options (svaras, numbers, lines, size), go-to-reference
   and the anuvaka list's current place. Choices are kept in localStorage. */
(function () {
  var TT = window.TT || { base: '/', code: 'dv', tamil: false };
  var doc = document.documentElement;
  function get(k, d) { try { var v = localStorage.getItem(k); return v === null ? d : v; } catch (e) { return d; } }
  function set(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }

  // script picker: the same page in another script
  var sel = document.getElementById('script');
  if (sel) sel.addEventListener('change', function () {
    var to = sel.value, rest = location.pathname.slice(TT.base.length).replace(/^[a-z]{2}\//, '');
    if (location.pathname.indexOf(TT.base) !== 0 || location.pathname === TT.base) rest = '';
    if (to === 'ta' && !TT.tamil) rest = '';
    if (/^lipi\//.test(rest)) rest = '';
    set('tt-script', to);
    location.href = TT.base + to + '/' + rest + location.hash;
  });
  if (TT.code) set('tt-script', TT.code);

  // the app: service worker, install button, save for offline
  if ('serviceWorker' in navigator) navigator.serviceWorker.register(TT.base + 'sw.js', { scope: TT.base }).catch(function () {});
  var inst = document.getElementById('install'), inst2 = document.getElementById('install2'), deferred = null;
  window.addEventListener('beforeinstallprompt', function (ev) { ev.preventDefault(); deferred = ev; if (inst) inst.hidden = false; if (inst2) inst2.hidden = false; });
  [inst, inst2].forEach(function (b) { if (b) b.addEventListener('click', function () { if (!deferred) return; deferred.prompt(); deferred.userChoice.then(function () { [inst, inst2].forEach(function (x) { if (x) x.hidden = true; }); deferred = null; }); }); });
  window.addEventListener('appinstalled', function () { [inst, inst2].forEach(function (x) { if (x) x.hidden = true; }); });
  var boxes = document.querySelectorAll('.offline');
  if (boxes.length && 'serviceWorker' in navigator && window.caches) {
    fetch(TT.base + TT.code + '/offline.json').then(function (r) { return r.json(); }).then(function (data) {
      boxes.forEach(function (box) {
        var want = box.dataset.sec, keys = want === '*' ? Object.keys(data.sections) : [want];
        var U = TT.ui || {}, mb = function (b) { return (b / 1e6).toFixed(1) + ' MB'; };
        var items = keys.filter(function (k) { return data.sections[k]; }).map(function (k) { return [k, data.sections[k]]; });
        if (!items.length) return;
        if (want === '*') {
          var all = { name: U.all || '∗', urls: [], bytes: 0 };
          items.forEach(function (it) { all.urls = all.urls.concat(it[1].urls); all.bytes += it[1].bytes; });
          items.push(['all', all]);
        }
        box.innerHTML = '<span class="ol s-text">' + (U.offline || '') + ':</span> ' + items.map(function (it) {
          return '<button type="button" class="s-text" data-k="' + it[0] + '">' + it[1].name + ' <small>' + it[1].urls.length + ' ' + (U.pages || '') + ' · ' + mb(it[1].bytes) + '</small></button>';
        }).join(' ') + ' <span class="st" role="status"></span>';
        var st = box.querySelector('.st'), byKey = {}; items.forEach(function (it) { byKey[it[0]] = it[1]; });
        box.addEventListener('click', function (ev) {
          var b = ev.target.closest('button'); if (!b) return;
          var sec = byKey[b.dataset.k], urls = [data.home].concat(sec.urls);
          if (prefs.anus === 'p') urls = urls.concat(sec.urls.map(function (u) { return u + 'ps.html'; }));
          if (prefs.pada) urls = urls.concat(sec.urls.filter(function (u) { return /\/samhita\/\d/.test(u); }).map(function (u) { return u + 'pada.html'; }));
          navigator.serviceWorker.ready.then(function (reg) {
            var ch = new MessageChannel();
            ch.port1.onmessage = function (m) {
              var d = m.data; st.textContent = d.done < d.total ? (U.saving || '') + ' ' + d.done + ' / ' + d.total + '…'
                : '✓ ' + (U.saved || '') + ' ' + (d.total - d.failed) + (d.failed ? ' · ' + (U.failed || '') + ' ' + d.failed : '');
            };
            st.textContent = (U.saving || '') + '…';
            reg.active.postMessage({ type: 'save', urls: urls }, [ch.port2]);
          });
        });
      });
    }).catch(function () {});
  }

  // Grantha svaras: place the drawn cup / stroke just above each conjunct's ink
  // and the anudatta bar just below its deepest letter (render.py, site.css)
  function placeGrantha() {
    var els = document.querySelectorAll('.s-gr .txt .cj');
    if (!els.length) return;
    var cv = document.createElement('canvas').getContext('2d'), memo = {};
    var fam = getComputedStyle(els[0]).fontFamily;
    cv.font = '100px ' + fam;
    var M = cv.measureText('x'), A = M.fontBoundingBoxAscent / 100, D = M.fontBoundingBoxDescent / 100;
    if (!A) return;
    els.forEach(function (el) {
      var t = el.textContent, m = memo[t] || (memo[t] = cv.measureText(t));
      var ink = m.actualBoundingBoxAscent / 100, deep = m.actualBoundingBoxDescent / 100;
      if (el.classList.contains('sv-a')) {
        var y = A + Math.max(deep, 0) + .09;            // bar top, from the content-box top
        el.style.setProperty('--by', y.toFixed(3) + 'em');
        el.style.setProperty('--pb', Math.max(0, y + .06 - A - D).toFixed(3) + 'em');
      }
      if (el.classList.contains('sv-s') || el.classList.contains('sv-d'))
        el.style.setProperty('--ct', (A - ink - .5).toFixed(3) + 'em');
    });
  }
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(placeGrantha); else placeGrantha();
  window.ttPlaceGrantha = function () { if (document.fonts && document.fonts.ready) document.fonts.ready.then(placeGrantha); else placeGrantha(); };

  // a shareable link for each anuvaka
  document.addEventListener('click', function (ev) {
    var b = ev.target.closest && ev.target.closest('.share'); if (!b) return;
    var url = location.href.split('#')[0] + '#' + b.dataset.h;
    try { history.replaceState(null, '', '#' + b.dataset.h); } catch (e) {}
    var done = function () { b.classList.add('done'); setTimeout(function () { b.classList.remove('done'); }, 1600); };
    if (navigator.share && matchMedia('(pointer: coarse)').matches) {
      navigator.share({ title: document.title, url: url }).catch(function () {});
    } else if (navigator.clipboard) {
      navigator.clipboard.writeText(url).then(done, function () { location.hash = b.dataset.h; });
    } else { location.hash = b.dataset.h; }
  });

  // reading options, kept in tt-prefs: theme, size, svara, num, lines, pe (pañcāśat ends:
  // s saṃhitā / p pada), anus (anusvāra junctions: a anusvāra / p parasavarṇa)
  var prefs = {}; try { prefs = JSON.parse(get('tt-prefs', '{}')) || {}; } catch (e) {}
  var MARKS = /[॒॑᳚᳴]/g, saved = null;
  function svaras(on) {
    var root = document.querySelector('.txt'); if (!root) return;
    if (!on) {
      saved = [];
      var w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT), n;
      while ((n = w.nextNode())) { if (MARKS.test(n.nodeValue)) { saved.push([n, n.nodeValue]); n.nodeValue = n.nodeValue.replace(MARKS, ''); } MARKS.lastIndex = 0; }
    } else if (saved) { saved.forEach(function (p) { p[0].nodeValue = p[1]; }); saved = null; }
  }
  // the parasavarṇa copy of the text (ps.html beside the page), swapped in place
  var txt = document.querySelector('.txt[data-ps]'), orig = null, psOn = false;
  function junctions(want) {
    if (!txt || want === psOn) return Promise.resolve();
    psOn = want;
    var put = function (html) {
      svaras(true);
      txt.innerHTML = html;
      if (prefs.svara === false) svaras(false);
      if (window.ttPlaceGrantha) window.ttPlaceGrantha();
      if (location.hash) { var t = document.getElementById(location.hash.slice(1)); if (t) t.scrollIntoView(); }
      document.dispatchEvent(new Event('tt-text'));
    };
    if (!want) { if (orig !== null) put(orig); return Promise.resolve(); }
    if (orig === null) { svaras(true); orig = txt.innerHTML; if (prefs.svara === false) svaras(false); }
    return fetch(location.pathname.replace(/[^/]*$/, '') + txt.dataset.ps).then(function (r) {
      if (!r.ok) throw r; return r.text();
    }).then(function (html) { if (psOn) put(html); }).catch(function () { psOn = false; doc.classList.remove('ps'); });
  }
  // the pada pāṭha (pada.html beside a Saṃhitā page): under each pañcāśat, all or one by one
  var padaHtml = null, padaWait = null;
  function padaLoad() {
    if (!txt || !txt.dataset.pada) return Promise.reject();
    if (padaHtml !== null) return Promise.resolve(padaHtml);
    if (!padaWait) padaWait = fetch(location.pathname.replace(/[^/]*$/, '') + txt.dataset.pada).then(function (r) {
      if (!r.ok) throw r; return r.text(); }).then(function (h) { padaHtml = h; return h; });
    return padaWait;
  }
  function padaPut(only) {   // put the padas in place: every pañcāśat, or the one given
    return padaLoad().then(function (h) {
      var box = document.createElement('div'); box.innerHTML = h;
      var n = 0;
      box.querySelectorAll('.pada').forEach(function (d) {
        var pan = document.getElementById(d.dataset.r);
        if (!pan || pan.querySelector('.pada') || (only && pan !== only)) return;
        if (prefs.svara === false) d.innerHTML = d.innerHTML.replace(MARKS, '');
        pan.appendChild(d); n++;
      });
      if (n && window.ttPlaceGrantha) window.ttPlaceGrantha();
    });
  }
  function padaButtons() {
    if (!txt || !txt.dataset.pada) return;
    // the पद button goes after the pañcāśat's number, at the end of its text
    txt.querySelectorAll('.pan[id]').forEach(function (pan) {
      if (pan.querySelector('.pb')) return;
      var at = pan.querySelector('.pnum'); if (!at) return;
      var b = document.createElement('button');
      b.type = 'button'; b.className = 'pb s-text'; b.textContent = (TT.ui && TT.ui.pada) || 'पद';
      b.setAttribute('aria-label', 'Show the padas of this pañcāśat'); b.setAttribute('aria-expanded', 'false');
      at.after(b);
    });
  }
  if (txt && txt.dataset.pada) {
    txt.addEventListener('click', function (ev) {
      var b = ev.target.closest && ev.target.closest('.pb'); if (!b) return;
      var pan = b.closest('.pan'), open = !pan.classList.contains('po');
      pan.classList.toggle('po', open); b.setAttribute('aria-expanded', open);
      if (open) padaPut(pan).catch(function () {});
    });
    document.addEventListener('tt-text', function () {   // the text was swapped: buttons and padas again
      padaButtons();
      if (prefs.pada) padaPut().catch(function () {});
      else txt.querySelectorAll('.pan.po').forEach(function (p) { padaPut(p).catch(function () {}); });
    });
    padaButtons();
  }
  function apply() {
    if (txt) txt.querySelectorAll('.pada').forEach(function (d) { d.remove(); });   // put back below, svaras as chosen
    document.body.classList.toggle('nonum', prefs.num === false);
    document.body.classList.toggle('flow', prefs.lines === false);
    if (prefs.size) doc.style.setProperty('--fs', prefs.size + 'px'); else doc.style.removeProperty('--fs');
    if (prefs.theme) doc.dataset.theme = prefs.theme; else delete doc.dataset.theme;
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.content = getComputedStyle(doc).getPropertyValue('--brand').trim() || '#4B1D52';
    doc.classList.toggle('pp', prefs.pe === 'p');
    doc.classList.toggle('ps', prefs.anus === 'p');
    svaras(prefs.svara !== false);
    document.body.classList.toggle('nosv', prefs.svara === false);
    junctions(prefs.anus === 'p');
    doc.classList.toggle('pdv', !!prefs.pada);
    doc.classList.toggle('pdo', prefs.pada === 'o');
    if (txt && txt.dataset.pada) {
      if (prefs.pada) padaPut().catch(function () {});
      else txt.querySelectorAll('.pan.po').forEach(function (p) { padaPut(p).catch(function () {}); });
    }
  }
  function save() { set('tt-prefs', JSON.stringify(prefs)); apply(); }
  // controls: the bar over the text (ids) and the settings page (data-k)
  function bind(el, key) {
    if (!el) return;
    if (el.type === 'checkbox' && key === 'pada') {
      el.checked = !!prefs.pada;
      el.addEventListener('change', function () { if (el.checked) prefs.pada = 'b'; else delete prefs.pada; save(); });
    } else if (el.type === 'checkbox') {
      el.checked = prefs[key] !== false;
      el.addEventListener('change', function () { prefs[key] = el.checked; save(); });
    } else if (el.type === 'range') {
      if (prefs[key]) el.value = prefs[key];
      el.addEventListener('input', function () { prefs[key] = +el.value; save(); });
    } else if (el.type === 'radio') {
      var dflt = { theme: '', pe: 's', anus: 'a', pada: '' }[key];
      el.checked = (prefs[key] === undefined ? dflt : prefs[key]) === el.value;
      el.addEventListener('change', function () { if (el.checked) { if (el.value === dflt) delete prefs[key]; else prefs[key] = el.value; save(); } });
    }
  }
  bind(document.getElementById('o-svara'), 'svara'); bind(document.getElementById('o-num'), 'num');
  bind(document.getElementById('o-lines'), 'lines'); bind(document.getElementById('o-size'), 'size');
  bind(document.getElementById('o-pada'), 'pada');
  document.querySelectorAll('[data-k]').forEach(function (box) {
    var key = box.dataset.k;
    if (box.tagName === 'INPUT') bind(box, key);
    else box.querySelectorAll('input').forEach(function (el) { bind(el, key); });
  });
  var reset = document.getElementById('s-reset');
  if (reset) reset.addEventListener('click', function () { prefs = {}; save(); location.reload(); });
  // the settings page's own preview of the size
  apply();
  window.addEventListener('storage', function (ev) {
    if (ev.key === 'tt-prefs') { try { prefs = JSON.parse(ev.newValue || '{}') || {}; } catch (e) { prefs = {}; } apply(); }
  });

  // go to a reference: "TS 1.2.3", "TB 2.1.4", "TA 10.1", or bare numbers (3 = TS, 2 = TA)
  var form = document.querySelector('.goto');
  if (form) form.addEventListener('submit', function (ev) {
    ev.preventDefault();
    // digits in any of the site's scripts (Devanagari, Tamil/Grantha, Telugu, Kannada, Malayalam)
    var q = form.querySelector('input').value.trim().toLowerCase()
      .replace(/[\u0966-\u096F\u0BE6-\u0BEF\u0C66-\u0C6F\u0CE6-\u0CEF\u0D66-\u0D6F]/g, function (c) { return String((c.charCodeAt(0) - 6) & 15); });
    var m = q.match(/^(ts|tb|ta|k)?\s*([\d.\s]+)$/);
    if (!m) { form.querySelector('input').setCustomValidity('?'); form.reportValidity(); return; }
    var here = { samhita: 'ts', brahmanam: 'tb', aranyakam: 'ta', kathakam: 'k' }[(document.getElementById('main') || {}).dataset ? document.getElementById('main').dataset.sec : ''];
    var n = m[2].split(/[.\s]+/).filter(Boolean).map(Number), kind = m[1] || here || (n.length === 2 ? 'ta' : 'ts'), url;
    var sec = { ts: 'samhita', tb: 'brahmanam', ta: 'aranyakam', k: 'kathakam' }[kind];
    if (kind === 'tb' && n[0] === 3 && n[1] >= 10) { sec = 'kathakam'; n = [n[1] - 9].concat(n.slice(2)); }
    var code = TT.code === 'ta' ? 'tg' : TT.code;
    if (sec === 'aranyakam' || sec === 'kathakam') url = TT.base + code + '/' + sec + '/' + n[0] + '/' + (n[1] ? '#a' + n[1] : '');
    else url = TT.base + code + '/' + sec + '/' + n[0] + '/' + (n[1] || 1) + '/' + (n[2] ? '#a' + n[2] : '');
    location.href = url;
  });
  var gi = document.getElementById('goto'); if (gi) gi.addEventListener('input', function () { gi.setCustomValidity(''); });

  // the anuvaka list follows the reader
  var links = document.querySelectorAll('.toc a');
  if (links.length && 'IntersectionObserver' in window) {
    var map = {}; links.forEach(function (a) { map[a.getAttribute('href').slice(1)] = a; });
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting && map[e.target.id]) { links.forEach(function (a) { a.classList.remove('here'); }); map[e.target.id].classList.add('here'); } });
    }, { rootMargin: '-20% 0px -70% 0px' });
    document.querySelectorAll('.anu[id]').forEach(function (s) { io.observe(s); });
  }
})();
