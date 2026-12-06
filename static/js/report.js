/* शोधनं सूचय: select a word (or a few) in the text and open a GitHub issue about it.
   The issue gives the selection in Devanagari (taken from the Devanagari page:
   paragraphs and words line up in every script), a few words around it, the
   pañcāśat or anuvāka, a link back, the .tex file in vedamantra-book and the
   reader's script; the reader adds the correction or comment. Opening the
   issue needs a GitHub account; nothing is sent until the reader submits it. */
(function () {
  var main = document.getElementById('main'), TT = window.TT || {};
  if (!main || !main.dataset.tex) return;
  var REPO = 'https://github.com/stotrasamhita/vedamantra-book/issues/new';
  var SRC = 'https://github.com/stotrasamhita/vedamantra-book/blob/master/';
  var BLOCK = '.txt p, .txt .end';
  var label = (TT.ui && TT.ui.report) || 'शोधनं सूचय';

  var btn = document.createElement('button');
  btn.type = 'button'; btn.className = 'report s-text'; btn.hidden = true;
  btn.innerHTML = '<span aria-hidden="true">✎</span> ' + label;
  btn.setAttribute('aria-label', 'Report a correction on GitHub');
  document.body.appendChild(btn);

  function blockOf(node) {
    var el = node && (node.nodeType === 1 ? node : node.parentElement);
    return el && el.closest ? el.closest(BLOCK) : null;
  }
  function wordsUpTo(block, node, off) {
    var r = document.createRange();
    r.setStart(block, 0); r.setEnd(node, off);
    return r.toString();
  }
  var split = function (s) { return s.split(/\s+/).filter(Boolean); };

  // the selection as [block index, first word, last word], or null
  function current() {
    var sel = window.getSelection();
    if (!sel || sel.isCollapsed || !sel.rangeCount) return null;
    var r = sel.getRangeAt(0), b = blockOf(r.startContainer);
    if (!b || !main.contains(b)) return null;
    var pre = wordsUpTo(b, r.startContainer, r.startOffset);
    var from = split(pre).length - (pre && !/\s$/.test(pre) ? 1 : 0);
    var endB = blockOf(r.endContainer), to;
    if (endB === b) {
      to = split(wordsUpTo(b, r.endContainer, r.endOffset)).length - 1;
    } else {
      to = split(b.textContent).length - 1;   // a selection running on: cut at the paragraph's end
    }
    if (to < from) return null;
    var all = Array.prototype.slice.call(main.querySelectorAll(BLOCK));
    return { block: b, i: all.indexOf(b), from: from, to: to, shown: split(b.textContent).slice(from, to + 1).join(' ') };
  }

  var cur = null, timer = null;
  function place() {
    cur = current();
    if (!cur) { btn.hidden = true; return; }
    var rect = window.getSelection().getRangeAt(0).getBoundingClientRect();
    btn.hidden = false;
    var w = btn.offsetWidth, x = Math.min(Math.max(8, rect.left + rect.width / 2 - w / 2), document.documentElement.clientWidth - w - 8);
    btn.style.left = (x + window.scrollX) + 'px';
    btn.style.top = (rect.bottom + window.scrollY + 10) + 'px';
  }
  document.addEventListener('selectionchange', function () { clearTimeout(timer); timer = setTimeout(place, 250); });

  function devanagari(c) {
    if (TT.code === 'dv') return Promise.resolve(c.block.textContent);
    var url = location.pathname.replace('/' + TT.code + '/', '/dv/');
    return fetch(url).then(function (r) { return r.text(); }).then(function (html) {
      var doc = new DOMParser().parseFromString(html, 'text/html');
      var b = doc.querySelectorAll(BLOCK)[c.i];
      return b ? b.textContent : '';
    }).catch(function () { return ''; });
  }

  function where(b) {
    var pan = b.closest('.pan[id]'), anu = b.closest('section.anu[id]');
    var ref = pan && /^r[\d-]+$/.test(pan.id) ? pan.id.slice(1).replace(/-/g, '.') : '';
    var a = anu ? anu.querySelector('.anu-h .num') : null;
    return { ref: ref || (a ? a.textContent : ''), hash: pan && pan.id ? pan.id : (anu ? anu.id : '') };
  }

  btn.addEventListener('mousedown', function (ev) { ev.preventDefault(); });   // keep the selection
  btn.addEventListener('click', function () {
    var c = cur || current(); if (!c) return;
    // open the tab now (popup blockers), fill it when the Devanagari text is in
    var win = window.open('about:blank', '_blank');
    devanagari(c).then(function (text) {
      var w = split(text), sel = w.slice(c.from, c.to + 1).join(' ');
      var plainSel = sel.replace(/[॒॑᳚᳛᳴]/g, '');
      var before = w.slice(Math.max(0, c.from - 4), c.from).join(' '), after = w.slice(c.to + 1, c.to + 5).join(' ');
      var at = where(c.block);
      var page = location.origin + location.pathname + (at.hash ? '#' + at.hash : '');
      var name = document.title.split(' · ').pop();
      var title = 'शोधनम्: ' + (at.ref ? at.ref + ' ' : '') + (plainSel || c.shown).slice(0, 60);
      var body = [
        '**Text:** ' + (sel || c.shown),
        '',
        '**Context:** … ' + before + ' **' + (sel || c.shown) + '** ' + after + ' …',
        '',
        '**Where:** ' + name + (at.ref ? ' · ' + at.ref : '') + ' — ' + page,
        '**Source:** [' + main.dataset.tex + '](' + SRC + main.dataset.tex + ') (seen on the Taittirīya site)',
        '**Script:** ' + TT.code + (TT.code !== 'dv' ? ' (selected as: ' + c.shown + ')' : ''),
        '',
        '**Correction / comment:**',
        '',
        ''
      ].join('\n');
      var url = REPO + '?' + 'title=' + encodeURIComponent(title) + '&labels=correction&body=' + encodeURIComponent(body);
      if (win) win.location = url; else location.href = url;
    });
    btn.hidden = true;
  });
})();
