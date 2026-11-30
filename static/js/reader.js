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
  var inst = document.getElementById('install'), deferred = null;
  window.addEventListener('beforeinstallprompt', function (ev) { ev.preventDefault(); deferred = ev; if (inst) inst.hidden = false; });
  if (inst) inst.addEventListener('click', function () { if (!deferred) return; deferred.prompt(); deferred.userChoice.then(function () { inst.hidden = true; deferred = null; }); });
  window.addEventListener('appinstalled', function () { if (inst) inst.hidden = true; });
  var boxes = document.querySelectorAll('.offline');
  if (boxes.length && 'serviceWorker' in navigator && window.caches) {
    fetch(TT.base + TT.code + '/offline.json').then(function (r) { return r.json(); }).then(function (data) {
      boxes.forEach(function (box) {
        var want = box.dataset.sec, keys = want === '*' ? Object.keys(data.sections) : [want];
        var mb = function (b) { return (b / 1e6).toFixed(1) + ' MB'; };
        var items = keys.filter(function (k) { return data.sections[k]; }).map(function (k) { return [k, data.sections[k]]; });
        if (!items.length) return;
        if (want === '*') {
          var all = { name: 'Everything', urls: [], bytes: 0 };
          items.forEach(function (it) { all.urls = all.urls.concat(it[1].urls); all.bytes += it[1].bytes; });
          items.push(['all', all]);
        }
        box.innerHTML = '<span class="ol">Read offline:</span> ' + items.map(function (it) {
          return '<button type="button" data-k="' + it[0] + '">' + it[1].name + ' <small>' + it[1].urls.length + ' pages · ' + mb(it[1].bytes) + '</small></button>';
        }).join(' ') + ' <span class="st" role="status"></span>';
        var st = box.querySelector('.st'), byKey = {}; items.forEach(function (it) { byKey[it[0]] = it[1]; });
        box.addEventListener('click', function (ev) {
          var b = ev.target.closest('button'); if (!b) return;
          var sec = byKey[b.dataset.k], urls = [data.home].concat(sec.urls);
          navigator.serviceWorker.ready.then(function (reg) {
            var ch = new MessageChannel();
            ch.port1.onmessage = function (m) {
              var d = m.data; st.textContent = d.done < d.total ? 'Saving ' + d.done + ' / ' + d.total + '…'
                : 'Saved ' + (d.total - d.failed) + ' pages for offline reading' + (d.failed ? ' (' + d.failed + ' failed; try again)' : '.');
            };
            st.textContent = 'Saving…';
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

  // reading options
  var prefs = {}; try { prefs = JSON.parse(get('tt-prefs', '{}')) || {}; } catch (e) {}
  var MARKS = /[॒॑᳚᳴]/g, saved = null;
  function svaras(on) {
    var root = document.querySelector('.txt'); if (!root) return;
    if (!on) {
      saved = [];
      var w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT), n;
      while ((n = w.nextNode())) { if (MARKS.test(n.nodeValue)) { saved.push([n, n.nodeValue]); n.nodeValue = n.nodeValue.replace(MARKS, ''); } MARKS.lastIndex = 0; }
    } else if (saved) { saved.forEach(function (p) { p[0].nodeValue = p[1]; }); saved = null; }
  }
  function apply() {
    document.body.classList.toggle('nonum', prefs.num === false);
    document.body.classList.toggle('flow', prefs.lines === false);
    if (prefs.size) doc.style.setProperty('--fs', prefs.size + 'px');
    svaras(prefs.svara !== false);
    document.body.classList.toggle('nosv', prefs.svara === false);
  }
  function bind(id, key, prop) {
    var el = document.getElementById(id); if (!el) return;
    if (prop === 'checked') el.checked = prefs[key] !== false; else if (prefs[key]) el.value = prefs[key];
    el.addEventListener(prop === 'checked' ? 'change' : 'input', function () {
      prefs[key] = prop === 'checked' ? el.checked : +el.value; set('tt-prefs', JSON.stringify(prefs)); apply();
    });
  }
  bind('o-svara', 'svara', 'checked'); bind('o-num', 'num', 'checked'); bind('o-lines', 'lines', 'checked'); bind('o-size', 'size', 'value');
  apply();

  // go to a reference: "TS 1.2.3", "TB 2.1.4", "TA 10.1", or bare numbers (3 = TS, 2 = TA)
  var form = document.querySelector('.goto');
  if (form) form.addEventListener('submit', function (ev) {
    ev.preventDefault();
    var q = form.querySelector('input').value.trim().toLowerCase(), m = q.match(/^(ts|tb|ta|k)?\s*([\d.\s]+)$/);
    if (!m) { form.querySelector('input').setCustomValidity('Try TS 1.2.3, TB 2.1.4 or TA 10.1'); form.reportValidity(); return; }
    var n = m[2].split(/[.\s]+/).filter(Boolean).map(Number), kind = m[1] || (n.length === 2 ? 'ta' : 'ts'), url;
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
