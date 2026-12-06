/* अभ्यासः: practice for reciting by heart.
   The reader picks one or more ranges (a division, optionally a praśna and an
   anuvāka range) and question types. Each question shows a prompt; the reader
   recites, reveals the answer and marks it (सम्यक् / संशयः / न).

   Question types
   - प्रथमा पङ्क्तिः (first line): the first line of an anuvāka (by default) or
     of any pañcāśat (the first pāda
     of a verse, else six words); recite the rest. When other pañcāśats open
     with the same line, the prompt names the anuvāka and how many share the
     line, and the reveal shows every continuation (any of them is right).
   - आदिः (continue): the shortest opening of a pañcāśat that is unique in the
     comparison set (at least 3 words); recite the rest.
   - अनन्तरम् (next): the shortest unique ending of a pañcāśat; recite the
     opening of the next one.
   - ग्रन्थिः (knot): a run of 5 words that recurs in other pañcāśats, with the
     words before it; say what follows here. The reveal lists the other places
     and how each continues.
   The comparison set is the picked range, or (stricter) the whole text it
   belongs to: the Saṃhitā, the Brāhmaṇa, or the Āraṇyaka with the Kāṭhaka.

   Data: abhyasa/data/<div>.json (words without svaras, for matching) and
   abhyasa/<code>/<div>.json (the same words to show), from tt/abhyasa.py. */
(function () {
  var A = window.ABHYASA, TT = window.TT || {}, U = A.ui, $ = function (s) { return document.querySelector(s); };
  var TEXTS = { ts: ['ts1', 'ts2', 'ts3', 'ts4', 'ts5', 'ts6', 'ts7'], tb: ['tb1', 'tb2', 'tb3'], ta: ['ta', 'ka'], ka: ['ta', 'ka'] };
  var DIGITS = U.digits || '0123456789';
  var num = function (n) { return String(n).replace(/\d/g, function (d) { return DIGITS[+d]; }); };
  var cache = {};
  var KEY = 'tt-abhyasa';

  function get(k, d) { try { var v = localStorage.getItem(k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } }
  function set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
  var prefs = get('tt-prefs', {}) || {};

  function load(div) {
    if (cache[div]) return cache[div];
    cache[div] = Promise.all([
      fetch(TT.base + 'abhyasa/data/' + div + '.json').then(function (r) { return r.json(); }),
      fetch(TT.base + 'abhyasa/' + TT.code + '/' + div + '.json').then(function (r) { return r.json(); })
    ]).then(function (res) {
      var units = res[0].units;
      units.forEach(function (u, i) { u.w = res[1][i]; u.div = div; u.i = i; u.key = u.t.join(' '); });
      units.forEach(function (u, i) { var w = units[i - 1]; u.next = units[i + 1] || null; u.af = !w || w.p !== u.p || w.a !== u.a; });
      return units;
    });
    return cache[div];
  }

  // ---------- the picker ----------
  var form = $('#ab-form'), rows = $('#ab-rows');
  function divOptions(sel) {
    return A.index.map(function (d) { return '<option value="' + d.div + '"' + (d.div === sel ? ' selected' : '') + '>' + d.label + '</option>'; }).join('');
  }
  function prasnaOptions(div, sel) {
    var d = A.index.filter(function (x) { return x.div === div; })[0];
    return '<option value="">' + U.all + '</option>' + d.prasnas.map(function (p) {
      return '<option value="' + p.path + '"' + (p.path === sel ? ' selected' : '') + '>' + p.title + '</option>';
    }).join('');
  }
  function addRow(r) {
    r = r || { div: A.index[0].div, p: '', from: '', to: '' };
    var row = document.createElement('div');
    row.className = 'ab-row';
    row.innerHTML = '<select class="d s-text">' + divOptions(r.div) + '</select>'
      + '<select class="p s-text">' + prasnaOptions(r.div, r.p) + '</select>'
      + '<span class="anu s-text">' + U.anu + ' <input class="f" inputmode="numeric" size="3" value="' + (r.from || '') + '" placeholder="' + num(1) + '">'
      + '–<input class="t" inputmode="numeric" size="3" value="' + (r.to || '') + '" placeholder="…"></span>'
      + '<button type="button" class="x" aria-label="Remove">×</button>';
    row.querySelector('.d').addEventListener('change', function () {
      row.querySelector('.p').innerHTML = prasnaOptions(this.value, ''); showAnu();
    });
    var showAnu = function () { row.querySelector('.anu').hidden = !row.querySelector('.p').value; };
    row.querySelector('.p').addEventListener('change', showAnu);
    row.querySelector('.x').addEventListener('click', function () { if (rows.children.length > 1) row.remove(); });
    rows.appendChild(row);
    showAnu();
  }
  function digitsIn(s) {
    s = String(s || '').replace(/[०-९௦-௯౦-౯೦-೯൦-൯]/g, function (c) { return String((c.charCodeAt(0) - 6) & 15); });
    return parseInt(s, 10) || 0;
  }
  function readForm() {
    var rs = Array.prototype.map.call(rows.children, function (row) {
      return { div: row.querySelector('.d').value, p: row.querySelector('.p').value,
               from: digitsIn(row.querySelector('.f').value), to: digitsIn(row.querySelector('.t').value) };
    });
    var types = Array.prototype.filter.call(form.querySelectorAll('input[name=type]'), function (c) { return c.checked; }).map(function (c) { return c.value; });
    return { rows: rs, types: types.length ? types : ['first'], strictOpen: $('#ab-so').checked, strictKnot: $('#ab-sk').checked, firstOf: $('#ab-fl').value, count: +$('#ab-count').value };
  }
  var saved = get(KEY, null);
  (saved && saved.rows && saved.rows.length ? saved.rows : [null]).forEach(addRow);
  if (saved) {
    form.querySelectorAll('input[name=type]').forEach(function (c) { c.checked = saved.types.indexOf(c.value) >= 0; });
    $('#ab-so').checked = !!saved.strictOpen; if (saved.firstOf) $('#ab-fl').value = saved.firstOf; $('#ab-sk').checked = !!saved.strictKnot;
    if (saved.count !== undefined) $('#ab-count').value = String(saved.count);
  }
  $('#ab-add').addEventListener('click', function () { addRow(); });

  // ---------- the session ----------
  var S = null;
  form.addEventListener('submit', function (ev) {
    ev.preventDefault();
    var cfg = readForm(); set(KEY, cfg);
    $('#ab-status').textContent = U.loading + '…';
    var divs = {}, cmpDivs = {};
    cfg.rows.forEach(function (r) {
      divs[r.div] = 1;
      (TEXTS[r.div.replace(/\d+$/, '')] || [r.div]).forEach(function (d) { cmpDivs[d] = 1; });
    });
    var need = Object.keys(divs);
    if (cfg.strictOpen || cfg.strictKnot) need = need.concat(Object.keys(cmpDivs));
    Promise.all(need.filter(function (d, i) { return need.indexOf(d) === i; }).map(load)).then(function () {
      startSession(cfg, Object.keys(divs), Object.keys(cmpDivs));
    }).catch(function () { $('#ab-status').textContent = U.none; });
  });

  function startSession(cfg, divs, cmpDivs) {
    var scope = [];
    Promise.all(divs.map(load)).then(function (lists) {
      var byDiv = {}; divs.forEach(function (d, i) { byDiv[d] = lists[i]; });
      cfg.rows.forEach(function (r) {
        byDiv[r.div].forEach(function (u) {
          if (r.p && u.p !== r.p) return;
          if (r.p && r.from && u.a < r.from) return;
          if (r.p && r.to && u.a > r.to) return;
          if (scope.indexOf(u) < 0) scope.push(u);
        });
      });
      return Promise.all(cmpDivs.map(function (d) { return (cfg.strictOpen || cfg.strictKnot) ? load(d) : Promise.resolve([]); }));
    }).then(function (whole) {
      var all = [].concat.apply([], whole);
      if (!scope.length) { $('#ab-status').textContent = U.none; return; }
      S = { cfg: cfg, scope: scope, cmpOpen: cfg.strictOpen && all.length ? all : scope,
            cmpKnot: cfg.strictKnot && all.length ? all : scope, n: 0, results: [], used: {} };
      S.knots = knotIndex(S.cmpKnot, scope);
      S.anuFirst = scope.filter(function (u) { return u.af; });
      $('#ab-status').textContent = '';
      $('#ab-setup').hidden = true; $('#ab-play').hidden = false;
      next();
    });
  }

  // shortest unique opening / ending of u, against a set of units
  function uniqueLen(u, set, fromEnd) {
    var t = u.t, max = Math.min(t.length - 1, 14);
    for (var k = 3; k <= max; k++) {
      var probe = fromEnd ? t.slice(t.length - k).join(' ') : t.slice(0, k).join(' ');
      var clash = set.some(function (v) {
        if (v === u || v.t.length < k) return false;
        return (fromEnd ? v.t.slice(v.t.length - k) : v.t.slice(0, k)).join(' ') === probe;
      });
      if (!clash) return k;
    }
    return max;
  }

  // 5-word runs that recur in more than one unit, with an occurrence in scope
  function knotIndex(set, scope) {
    var idx = {}, inScope = new Set(scope);
    set.forEach(function (u) {
      for (var j = 0; j + 5 <= u.t.length; j++) {
        var g = u.t.slice(j, j + 5).join(' ');
        (idx[g] = idx[g] || []).push([u, j]);
      }
    });
    var out = [];
    Object.keys(idx).forEach(function (g) {
      var occ = idx[g], units = new Set(occ.map(function (o) { return o[0]; }));
      if (units.size < 2) return;
      occ.forEach(function (o) { if (inScope.has(o[0]) && o[1] + 5 < o[0].t.length) out.push({ g: g, at: o, occ: occ }); });
    });
    return out;
  }

  function pick(arr) { return arr[Math.floor(Math.random() * arr.length)]; }

  function makeQuestion() {
    var types = S.cfg.types.slice();
    for (var tries = 0; tries < 40; tries++) {
      var type = pick(types), u, q;
      if (type === 'knot') {
        if (!S.knots.length) { types = types.filter(function (x) { return x !== 'knot'; }); if (!types.length) return null; continue; }
        var k = pick(S.knots), key = 'k' + k.at[0].id + ':' + k.at[1];
        if (S.used[key]) continue;
        S.used[key] = 1;
        u = k.at[0]; var j = k.at[1];
        return { type: 'knot', u: u, prompt: [Math.max(0, j - 6), j + 5], answer: [j + 5, Math.min(u.t.length, j + 13)],
                 others: k.occ.filter(function (o) { return o[0] !== u; }) };
      }
      u = pick(type === 'first' && S.cfg.firstOf !== 'p' ? S.anuFirst : S.scope);
      if (!u) { types = types.filter(function (x) { return x !== type; }); if (!types.length) return null; continue; }
      if (type === 'next') {
        if (!u.next || S.used['n' + u.id]) continue;
        S.used['n' + u.id] = 1;
        var m = uniqueLen(u, S.cmpOpen, true), v = u.next, open = uniqueLen(v, S.cmpOpen, false);
        return { type: 'next', u: u, v: v, prompt: [u.t.length - m, u.t.length], answer: [0, Math.min(v.t.length, open + 6)] };
      }
      if (type === 'first') {
        if (S.used['f' + u.id]) continue;
        S.used['f' + u.id] = 1;
        var L = Math.max(1, Math.min(u.l || 6, u.t.length - 1)), head = u.t.slice(0, L).join(' ');
        var same = S.cmpOpen.filter(function (v) { return v !== u && (S.cfg.firstOf === 'p' || v.af) && v.t.length > L && v.t.slice(0, L).join(' ') === head; });
        return { type: 'first', u: u, prompt: [0, L], answer: [L, u.t.length], same: same };
      }
      if (S.used['c' + u.id]) continue;
      S.used['c' + u.id] = 1;
      var n = uniqueLen(u, S.cmpOpen, false);
      return { type: 'cont', u: u, prompt: [0, n], answer: [n, u.t.length] };
    }
    return null;
  }

  // ---------- showing a question ----------
  var MARKS = /[॒॑᳚᳴]/g;
  function words(u, a, b, hiFrom) {
    var w = u.w.slice(a, b).map(function (x, i) {
      if (prefs.svara === false) x = x.replace(MARKS, '');
      return hiFrom !== undefined && a + i === hiFrom ? '<mark>' + x + '</mark>' : x;
    });
    return w.join(' ');
  }
  function link(u) {
    var anchor = /^\d+\.\d+\.\d+\.\d+$/.test(u.id) && /^(samhita|brahmanam)\//.test(u.p) ? 'r' + u.id.replace(/\./g, '-') : 'a' + u.a;
    return '<a class="ref" href="' + TT.base + TT.code + '/' + u.p + '/#' + anchor + '" target="_blank" rel="noopener">' + num(u.id) + '</a>';
  }
  function place(u) { return num(u.id.split('.').slice(0, -1).join('.')); }
  var ASK = { first: 'askFirst', cont: 'askCont', next: 'askNext', knot: 'askKnot' };

  function next() {
    var total = S.cfg.count;
    if (total && S.n >= total) return summary();
    var q = makeQuestion();
    if (!q) return summary();
    S.q = q; S.n += 1;
    var card = $('#ab-card');
    card.innerHTML = '<div class="ab-top"><span class="ab-type s-text">' + U[q.type] + '</span><span class="ab-n">'
      + num(S.n) + (total ? ' / ' + num(total) : '') + '</span></div>'
      + '<p class="ab-ask s-text">' + U[ASK[q.type]] + '</p>'
      + '<div class="ab-prompt txt s-text">' + (q.type === 'knot' && q.prompt[0] > 0 ? '… ' : '') + words(q.u, q.prompt[0], q.prompt[1]) + ' …</div>'
      + (q.same && q.same.length ? '<p class="ab-where s-text">' + U.where + ': ' + place(q.u) + ' · ' + U.also + ' ' + num(q.same.length) + '</p>' : '')
      + '<div class="ab-answer" hidden></div>'
      + '<div class="ab-act"><button type="button" class="ab-reveal s-text">' + U.reveal + '</button></div>';
    card.querySelector('.ab-reveal').addEventListener('click', reveal);
    if (window.ttPlaceGrantha) window.ttPlaceGrantha();
  }

  function reveal() {
    var q = S.q, card = $('#ab-card'), ans = card.querySelector('.ab-answer'), html;
    if (q.type === 'next') {
      html = '<div class="txt s-text">' + words(q.v, q.answer[0], q.answer[1]) + ' …</div><p class="ab-where">' + link(q.u) + ' → ' + link(q.v) + '</p>';
    } else if (q.type === 'knot') {
      var mine = q.u.t.slice(q.answer[0], q.answer[1]);
      html = '<div class="txt s-text">' + words(q.u, q.answer[0], q.answer[1]) + ' …</div><p class="ab-where">' + link(q.u) + '</p>';
      if (q.others.length) {
        html += '<p class="ab-also s-text">' + U.also + ' (' + num(q.others.length) + '):</p><ul class="ab-others">' + q.others.slice(0, 12).map(function (o) {
          var v = o[0], j = o[1], end = Math.min(v.t.length, j + 13), diff;
          for (var i = j + 5; i < end; i++) { if (v.t[i] !== mine[i - j - 5]) { diff = i; break; } }
          return '<li>' + link(v) + ' <span class="txt s-text">' + words(v, j, end, diff) + ' …</span></li>';
        }).join('') + '</ul>';
      }
    } else {
      html = '<div class="txt s-text">' + words(q.u, q.answer[0], q.answer[1]) + '</div><p class="ab-where">' + link(q.u) + '</p>';
      if (q.same && q.same.length) {
        var L = q.prompt[1];
        html += '<p class="ab-also s-text">' + U.alsoOk + ':</p><ul class="ab-others">' + q.same.slice(0, 12).map(function (v) {
          var end = Math.min(v.t.length, L + 12), diff;
          for (var i = L; i < end; i++) { if (v.t[i] !== q.u.t[i]) { diff = i; break; } }
          return '<li>' + link(v) + ' <span class="txt s-text">' + words(v, 0, end, diff) + ' …</span></li>';
        }).join('') + '</ul>';
      }
    }
    ans.innerHTML = html; ans.hidden = false;
    card.querySelector('.ab-act').innerHTML = ['good', 'hes', 'bad'].map(function (g) {
      return '<button type="button" class="ab-mark ' + g + ' s-text" data-g="' + g + '">' + U[g] + '</button>';
    }).join('');
    card.querySelectorAll('.ab-mark').forEach(function (b) {
      b.addEventListener('click', function () { S.results.push({ q: S.q, g: b.dataset.g }); next(); });
    });
    if (window.ttPlaceGrantha) window.ttPlaceGrantha();
  }

  function summary() {
    var r = S.results, c = function (g) { return r.filter(function (x) { return x.g === g; }).length; };
    var weak = r.filter(function (x) { return x.g !== 'good'; });
    $('#ab-card').innerHTML = '<h2 class="s-text">' + U.done + '</h2><p class="ab-score s-text">'
      + U.good + ' ' + num(c('good')) + ' · ' + U.hes + ' ' + num(c('hes')) + ' · ' + U.bad + ' ' + num(c('bad')) + '</p>'
      + (weak.length ? '<p class="s-text">' + U.review + ':</p><ul class="ab-weak">' + weak.map(function (x) {
          return '<li>' + link(x.q.u) + ' <span class="s-text">' + U[x.q.type] + '</span> <span class="txt s-text">' + words(x.q.u, x.q.prompt[0], x.q.prompt[1]) + ' …</span></li>';
        }).join('') + '</ul>' : '')
      + '<div class="ab-act"><button type="button" id="ab-again" class="s-text">' + U.again + '</button>'
      + '<button type="button" id="ab-change" class="s-text">' + U.change + '</button></div>';
    $('#ab-again').addEventListener('click', function () { S.n = 0; S.results = []; S.used = {}; next(); });
    $('#ab-change').addEventListener('click', function () { $('#ab-play').hidden = true; $('#ab-setup').hidden = false; });
    if (window.ttPlaceGrantha) window.ttPlaceGrantha();
  }
  $('#ab-stop').addEventListener('click', function () { if (S) summary(); });
})();
