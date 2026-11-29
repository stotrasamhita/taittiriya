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
