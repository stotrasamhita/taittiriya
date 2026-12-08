"""The end of a pañcāśat that falls inside a sentence, in two forms.

The Saṃhitā text breaks every fifty words, mid-sentence too, and the .tex keeps the
continuous (saṃhitā) form across the break: व्र॒जं | ..., दक्षि॑णा- | ऽसि, जरता- | मि॒यं.
Some books instead end the pañcāśat in its pada (pausal) form and begin the next one
with its word whole: व्र॒जम् | ..., दक्षि॑णा | अ॒सि, जरताम् | इ॒यं.

pada_forms(src, pages) works out the second form from vedamantra-book's pada TSV (the
last pada word of each pañcāśat and the first of the next) with its own pada tools
(sandhi.join for the junction, accent.decode/encode for the svaras), and marks each
paragraph item with item['pe'] = {'end': (old, new)} / {'start': (old, new)}: the text
at the edge of the paragraph (Devanagari, as in the item) and what replaces it.
Junctions it cannot align are left in the saṃhitā form and counted.
"""
import os, re, sys
from collections import Counter

MK = '^_"'
VOW = 'aAiIuUfFxXeEoO'
NAS = 'M#$'
DMARK = '॒॑᳚'


def _tools(src):
    d = os.path.join(src, 'pada')
    if d not in sys.path:
        sys.path.insert(0, d)
    import tsdata, padatoken, sandhi, accent, translit
    return tsdata, padatoken, sandhi, accent, translit


def plain(s):
    return re.sub('[' + re.escape(MK) + ']', '', s)


def vowel_marks(s):
    """[(index of vowel in s, marks)] for a marked SLP string; marks after ं/ꣳ/ꣴ count."""
    out = []
    for i, ch in enumerate(s):
        if ch in VOW:
            out.append([i, ''])
        elif ch in MK and out:
            if ch not in out[-1][1]:
                out[-1][1] += ch
    return out


def remark(s, marks):
    """Rewrite the svaras of marked SLP s: marks[i] for its i-th vowel (house style:
    after ं, and on both sides of ꣳ/ꣴ for an anudātta)."""
    p = plain(s)
    out, vi = [], 0
    i = 0
    while i < len(p):
        ch = p[i]
        out.append(ch)
        if ch in VOW:
            m = marks[vi] if vi < len(marks) else ''
            vi += 1
            nxt = p[i + 1] if i + 1 < len(p) else ''
            if nxt and nxt in 'MH':
                out.append(nxt + m)
                i += 1
            elif nxt and nxt in '#$':
                out.append(('_' if m == '_' else '') + nxt + m)
                i += 1
            else:
                out.append(m)
        i += 1
    return ''.join(out)


def last_word(text):
    """The final word of a paragraph and what goes with it: 'जरता-', 'जि॒ह्वा -'."""
    m = re.search(r'(\S+(?:[  ]+-)?)\s*$', text)
    return m.group(1) if m else ''


class Boundary:
    def __init__(self, src):
        self.T, self.P, self.S, self.A, self.X = _tools(src)
        self.stats = Counter()
        self.fails = []

    def slp(self, dev):
        dev = dev.replace('‌', '').replace(' ', ' ').rstrip('-').rstrip()
        return self.X.to_slp(dev)

    def head(self, tok):
        p = self.P.parse_token(tok)
        return p['head'], p['kind'], p.get('pragrhya') or p['kind'] == 'pragrhya'

    def under(self, marked):
        return self.A.decode([m for _, m in vowel_marks(marked)], reset={0})

    def no(self, why):
        self.why = why
        return None

    def solve(self, ptext, qtext, htok, gtok):
        """ptext, qtext: the two paragraphs' texts (Devanagari). Returns [(old, new)] for the
        end of P and the start of Q (Devanagari), or None."""
        a_dev = last_word(ptext)
        qtoks = qtext.split()
        if not a_dev or not qtoks:
            return self.no(1)
        f_dev = qtoks[0]
        h_dev, hkind, prag = self.head(htok)
        g_dev, _, _ = self.head(gtok)
        a, f = self.slp(a_dev), self.slp(f_dev)
        h, g = self.slp(h_dev), self.slp(g_dev)
        hp, gp, ap, fp = plain(h), plain(g), plain(a), plain(f)
        if not hp or not gp or "'" in hp or not any(c in VOW for c in hp) or not any(c in VOW for c in gp):
            return self.no(2)
        L, R, sep, rule = self.S.join(hp, gp, pragrhya=prag, lastw=hp, upasarga=hkind == 'upasarga')
        gl = max(i for i, c in enumerate(gp) if c in VOW)
        gt = gp[gl:]                      # g from its last vowel, which the next junction may change
        C, cut = ap + fp, len(ap)
        found = None
        # the junction as the sandhi rules make it, else the two words as they stand (hiatus)
        for J, rl in (((L + R).replace(' ', ''), rule), (hp + gp, 'none')):
            if not J.endswith(gt):
                continue
            pat0 = J[:len(J) - len(gt)]
            # drop: h's first letter may be changed by the junction before it
            for drop in (0, 1):
                pat = pat0[drop:]
                if len(pat) < 2:
                    continue
                ks = [k for k in range(len(C)) if C.startswith(pat, k) and k <= cut <= k + len(pat)]
                if len(ks) == 1:
                    found = (J, rl, drop, pat, ks)
                    break
            if found:
                break
        if not found:
            return self.no(4)
        J, rule, drop, pat, ks = found
        k = ks[0]
        if k + len(pat) < cut:
            return self.no(5)
        nv = lambda s: sum(1 for c in s if c in VOW)
        pre, rest = C[:k], C[k + len(pat):]
        n_pre, nh, ng = nv(pre), nv(hp[drop:]), nv(gp[:gl])
        if nh == 0:
            return self.no(6)
        short = nv(hp) + nv(gp) - nv(J)                          # vowels lost in the junction
        lost = short == 1 and J.count("'") > (hp + gp).count("'")
        yan = short == 1 and rule == 'V-yan'
        merged = short == 1 and not lost and not yan
        if short not in (0, 1) or nv(pat) != nh + ng - short:
            return self.no(7)
        # underlying svaras: the saṃhitā's own, read across the break; the pada's where a
        # vowel is lost or shared in the sandhi
        pv = [m for _, m in vowel_marks(self.slp(ptext))]
        qv = [m for _, m in vowel_marks(self.slp(qtext))]
        und = self.A.decode(pv + qv)
        base = len(pv) - nv(ap)                                 # C's first vowel in und
        hu_p, gu_p = self.under(h)[nv(hp[:drop]):], self.under(g)
        if len(hu_p) != nh or len(gu_p) < ng:
            return self.no(9)
        hu = [und[base + n_pre + j] for j in range(nh - 1)]
        hu.append(hu_p[-1] if (merged or yan) else und[base + n_pre + nh - 1])
        g0 = base + n_pre + nh - (1 if merged or yan else 0)  # g's first vowel present in C
        gu = []
        for j in range(ng):
            if j == 0 and (lost or merged):
                gu.append(gu_p[0])
            else:
                gu.append(und[g0 + j - (1 if lost else 0)])
        # the end: the paragraph's svaras up to h, and h's last vowel before a pause
        enc = self.A.encode(und[:base + n_pre] + hu)
        enc_o = self.A.encode(und[:base + n_pre + nh + 1])
        hm = []
        for j in range(nh - 1):
            i = base + n_pre + j
            o = pv[i] if i < len(pv) else enc[i]
            hm.append(same(enc[i], o) if enc[i] != enc_o[i] else o)
        last_old = pv[base + n_pre + nh - 1] if not (merged or yan) else ''
        marks_end = pv[base:base + n_pre] + hm + [same(enc[-1], last_old)]
        new_end = remark(pre + hp[drop:], marks_end)
        # the start: g whole, then the paragraph as it was, with svaras from a fresh start
        n_f = nv(fp)
        n_old = n_f - nv(rest)                                  # vowels of f before the rest
        # only the first sentence (up to । or ॥) can change: a pause resets the svaras
        seg = next((i for i, t in enumerate(qtoks) if '।' in t or '॥' in t), len(qtoks) - 1) + 1
        n_seg = len(vowel_marks(self.slp(' '.join(qtoks[:seg]))))
        qu = gu + und[len(pv) + n_old:len(pv) + n_seg]
        encq = self.A.encode(qu)
        oldq = qv[n_old:n_seg]
        # compare with the old svaras encoded the same way, so that only what the fresh
        # start changes is changed (decode/encode is not exact on every printed mark)
        enc_old = self.A.encode(und[:len(pv) + n_seg])[len(pv) + n_old:]
        diff = [i for i in range(len(oldq)) if encq[ng + i] != enc_old[i]]
        newq = encq[:ng] + [same(encq[ng + i], oldq[i]) if i in diff else oldq[i] for i in range(len(oldq))]
        span = (diff[-1] + 1) if diff else 0
        # tokens of Q to rewrite: f, and the next ones while the change reaches them
        toks, used, ti = [gp[:gl] + rest], n_f - n_old, 1
        while used < span and ti < len(qtoks):
            toks.append(plain(self.slp(qtoks[ti])))
            used += nv(toks[-1])
            ti += 1
        if used < span:
            return self.no(8)
        self.stats['start-words-%d' % ti] += 1
        out, vi = [], 0
        for t in toks:
            n = nv(t)
            out.append(self.X.to_dev(remark(t, newq[vi:vi + n])))
            vi += n
        old_start = ' '.join(qtoks[:ti])
        new_start = ' '.join(out)
        to = self.X.to_dev
        return (a_dev, keep_zwnj(a_dev, to(new_end))), (old_start, keep_zwnj(old_start, new_start))


def same(new, old):
    """᳚ is the svarita written on a long vowel before a conjunct: keep it where ॑ is due."""
    return old if new == '^' and old == '"' else new


def keep_zwnj(old, new):
    """Put back the ZWNJs of old (वल्\u200cशा: a visible virāma) into new."""
    for m in re.finditer('(.्)\u200c(.)', old):
        new = new.replace(m.group(1) + m.group(2), m.group(1) + '\u200c' + m.group(2), 1)
    return new


def pada_forms(src, pages):
    """Mark the paragraph items of the Saṃhitā pages (see the module note). Returns a Counter."""
    B = Boundary(src)
    recs, _, _ = B.T.load_pada()
    items = []
    for p in pages:
        for b in p.blocks:
            if b['k'] != 'anu':
                continue
            for it in b['items']:
                if it['k'] == 'p' and it.get('ref'):
                    items.append(it)
    text = lambda it: ' '.join(''.join(t for _, t in line) for line in it['lines'])
    for P, Q in zip(items, items[1:]):
        pt = text(P).rstrip()
        if pt.endswith('॥') or pt.endswith('।') or pt.endswith('\\'):
            continue
        rp, rq = recs.get(P['ref']), recs.get(Q['ref'])
        if not rp or not rq:
            B.stats['no-pada'] += 1
            continue
        tp = [x for v in rp['vakyas'] for x in v]
        tq = [x for v in rq['vakyas'] for x in v]
        if not tp or not tq or tp[-1] == '||':
            B.stats['pada-pause'] += 1
            continue
        try:
            r = B.solve(pt, text(Q), tp[-1], tq[0])
        except Exception as ex:          # a pada token the tools do not parse: leave it
            r = None
        if not r:
            B.stats['left'] += 1
            B.fails.append(P['ref'])
            continue
        (old_end, new_end), (old_start, new_start) = r
        if old_end != new_end:
            P.setdefault('pe', {})['end'] = (old_end, new_end)
        if old_start != new_start:
            Q.setdefault('pe', {})['start'] = (old_start, new_start)
        B.stats['done'] += 1
    return B.stats, B.fails
