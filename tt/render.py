"""HTML for every page, one tree per script."""
import html, json, re
from .lipi import to, SCRIPTS, ORDER, GR_AKSHARA
from .corpus import GROUPS

GF = 'https://fonts.googleapis.com/css2?family='
UI_FONT = 'Hanken+Grotesk:wght@400;500;600;700'
DEVA = 'Noto+Serif+Devanagari:wght@400;600'
FONTS = {  # Google families per script (the patched ones are self-hosted)
    'dv': [DEVA], 'te': ['Noto+Serif+Telugu', DEVA], 'kn': ['Noto+Serif+Kannada', DEVA],
    'ml': ['Noto+Serif+Malayalam', DEVA], 'gr': [DEVA],
    'tg': [DEVA], 'ta': ['Noto+Serif+Tamil', DEVA],
}
SELF = {'gr': ('Grantha Serif Whole', 'NotoSerifGrantha.woff2'), 'tg': ('Agastya Serif Vedic', 'AgastyaSerifVedic.woff2'), 'ta': ('Vedic Tamil Serif', 'VedicTamilSerif.woff2')}
SECTIONS = [('samhita', 'Saṃhitā', 'संहिता'), ('brahmanam', 'Brāhmaṇa', 'ब्राह्मणम्'),
            ('aranyakam', 'Āraṇyaka', 'आरण्यकम्'), ('kathakam', 'Kāṭhaka', 'काठकम्'),
            ('suktani', 'Sūktas & mantras', 'सूक्तानि')]
MAIN = 'https://stotrasamhita.github.io/'
REPO = 'https://github.com/stotrasamhita/vedamantra-book'
GR_PDF = 'https://github.com/stotrasamhita/vedamantra-book-grantha/releases/download/pdfs/'


SEC_SK = {'samhita': 'संहिता', 'brahmanam': 'ब्राह्मणम्', 'aranyakam': 'आरण्यकम्', 'kathakam': 'काठकम्', 'suktani': 'सूक्तानि'}
CITE_SK = {'TS': 'तैत्तिरीयसंहिता', 'TB': 'तैत्तिरीयब्राह्मणम्', 'TA': 'तैत्तिरीयारण्यकम्'}
# strings the reader script shows (offline saving), given per page in its script
UI = {'offline': 'अन्तर्जालं विना पठनाय', 'pages': 'पुटानि', 'saving': 'रक्ष्यते', 'saved': 'रक्षितानि',
      'failed': 'न रक्षितानि', 'all': 'सर्वम्', 'report': 'शोधनं सूचय'}


def sk_ref(page):
    """संहिता ६.२, आरण्यकम् ७ … (Devanagari; transliterated by the caller)."""
    if page.section == 'suktani':
        return page.title
    return '%s %s' % (SEC_SK[page.section], '.'.join(to_deva(p) for p in page.parts))


def cite_sk(cite):
    """'TS 4.5' -> 'तैत्तिरीयसंहिता ४.५'; 'khila' -> 'खिलम्'."""
    if cite == 'khila':
        return 'खिलम्'
    m = re.match(r'(TS|TB|TA)\s*(.*)', cite)
    if not m:
        return ''
    nums = re.sub(r'\d+', lambda d: to_deva(int(d.group(0))), m.group(2))
    return ('%s %s' % (CITE_SK[m.group(1)], nums)).strip()


def grantha_pdfs(page):
    """The Grantha PDFs of a page (vedamantra-book-grantha's 'pdfs' release):
    [(label, url)]. The Samhita has a Kindle edition only."""
    name = page.pdf.rsplit('/', 1)[-1][:-4]
    if page.section == 'samhita':
        return [('Kindle', GR_PDF + name + '-kindle.pdf')]
    return [('A5', GR_PDF + name + '.pdf'), ('Kindle', GR_PDF + name + '-kindle.pdf')]

e = html.escape
LATIN = re.compile(r'[A-Za-z][A-Za-z0-9 ,.;:\'’/&-]*[A-Za-z.)]?')
LATIN_SPLIT = re.compile(r'([A-Za-z][A-Za-z0-9 ,.;:\'’/&-]*[A-Za-z.]?)')


class R:
    def __init__(self, base, code, has_tamil=lambda path: False):
        self.base, self.c = base, code
        self.has_tamil = has_tamil
        self.lipis = base + 'about/lipis/'

    def t(self, dev):
        return e(to(self.c, dev))

    def t_text(self, dev):
        """Running text. In Grantha each akshara with svaras is wrapped so the
        marks can be centred over the whole conjunct: the real marks stay in
        the text (hidden, so copying and search keep them) and CSS draws them
        again from data-a (above) / data-b (below)."""
        out = to(self.c, dev)
        if self.c != 'gr':
            return e(out)
        def wrap(m):
            marks = m.group(3)
            cls = ['cj']
            if '\u1cf4' in marks:
                cls.append('sv-s')      # svarita: cup above
            if '\u0951' in marks:
                cls.append('sv-d')      # dirgha svarita: stroke above
            if '\u0952' in marks:
                cls.append('sv-a')      # anudatta: bar below
            # the visarga goes inside the akshara, before the hidden marks, so it is
            # shaped with its letter
            return '<span class="ak"><span class="%s">%s</span>%s%s<span class="sv">%s</span></span>' % (
                ' '.join(cls), m.group(1), m.group(2), m.group(4), marks)
        def akshara_html(word):
            parts, last = [], 0
            for m in GR_AKSHARA.finditer(word):
                parts.append(e(word[last:m.start()]))
                parts.append(wrap(m))
                last = m.end()
            parts.append(e(word[last:]))
            return ''.join(parts)
        # each word is one unbreakable unit: the akshara spans must not open
        # line breaks inside a word
        return ''.join(tok if not tok.strip() else
                       ('<span class="w">%s</span>' % akshara_html(tok) if GR_AKSHARA.search(tok) else e(tok))
                       for tok in re.split(r'(\s+)', out))

    def url(self, path='', code=None):
        return '%s%s/%s' % (self.base, code or self.c, (path.strip('/') + '/') if path else '')

    # --- the frame ---
    def head(self, title, path, desc=''):
        c = self.c
        fams = '&family='.join(FONTS[c] + [UI_FONT])
        selfhost = ''
        if c in SELF:
            fam, file = SELF[c]
            selfhost = ('<link rel="preload" href="%sstatic/fonts/%s" as="font" type="font/woff2" crossorigin>'
                        '<style>@font-face{font-family:"%s";src:url(%sstatic/fonts/%s) format("woff2");font-display:block}</style>'
                        % (self.base, file, fam, self.base, file))
        alts = ''.join('<link rel="alternate" hreflang="%s" href="%s">' % (SCRIPTS[k][3], self.url(path, k))
                       for k in ORDER if k != 'ta' or self.has_tamil(path))
        return ('<!doctype html><html lang="%s" data-script="%s"><head><meta charset="utf-8">'
                '<meta name="viewport" content="width=device-width, initial-scale=1">'
                '<meta name="robots" content="noindex, nofollow">'   # closed circulation (the editor, 2026-11-30)
                '<title>%s</title><meta name="description" content="%s">'
                '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
                '<link rel="stylesheet" href="%s%s&display=swap">%s%s'
                '<link rel="stylesheet" href="%sstatic/css/site.css"><link rel="icon" href="%sfavicon.png">'
                '<link rel="manifest" href="%smanifest.webmanifest"><meta name="theme-color" content="#4B1D52">'
                '<link rel="apple-touch-icon" href="%sstatic/icons/apple-touch-icon.png">'
                '<meta name="apple-mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="Taittirīya">'
                '<script>window.TT={base:%s,code:%s,tamil:%s,ui:%s};try{var s=localStorage.getItem("tt-prefs");if(s)document.documentElement.dataset.prefs=s}catch(e){}</script>'
                '</head>' % (SCRIPTS[c][3], c, e(title), e(desc or 'The Taittirīya Saṃhitā, Brāhmaṇa and Āraṇyaka with svaras, in six scripts.'),
                             GF, fams, selfhost, alts, self.base, self.base, self.base, self.base,
                             json.dumps(self.base), json.dumps(c), 'true' if self.has_tamil(path) else 'false',
                             json.dumps({k: to(c, v) for k, v in UI.items()}, ensure_ascii=False)))

    def mast(self, on=''):
        nav = ''.join('<a href="%s"%s>%s</a>' % (self.url(s), ' class="on"' if s == on else '', en) for s, en, _ in SECTIONS)
        opts = ''.join('<option value="%s"%s>%s</option>' % (k, ' selected' if k == self.c else '', e(SCRIPTS[k][1]))
                       for k in ORDER)
        return ('<a class="skip" href="#main">Skip to the text</a>'
                '<header class="mast"><div class="wrap">'
                '<a class="brand" href="%s"><span class="d s-text">%s</span><span class="l">Taittirīya</span></a>'
                '<nav class="nav" aria-label="Sections">%s<a href="%s">Search</a></nav>'
                '<button class="install" id="install" hidden>Install app</button>'
                '<label class="pick"><span class="vh">Script</span><select id="script" data-notr>%s</select></label>'
                '</div></header>' % (self.url(), self.t('तैत्तिरीयम्'), nav, self.url('search'), opts))

    def foot(self, src=''):
        links = [(REPO + ('/blob/master/' + src if src else ''), 'मूलम्'), (self.base + 'lipi/', 'लिपयः स्वराश्च'),
                 (self.lipis, 'किमर्थं भारतीयलिपिः'), (MAIN, 'स्तोत्रसंहिता')]
        return ('<footer class="foot"><div class="wrap"><p>%s</p></div></footer>'
                '<script src="%sstatic/js/reader.js" defer></script></body></html>'
                % (' · '.join('<a href="%s">%s</a>' % (u, self.t(l)) for u, l in links), self.base))

    def page(self, title, path, body, on='', src='', desc='', cls='', tex=''):
        return (self.head(title, path, desc) + '<body class="s-%s %s">' % (self.c, cls) + self.mast(on)
                + self.tamil_note() + '<main id="main" data-sec="%s"%s>' % (on, ' data-tex="%s"' % tex if tex else '') + body + '</main>'
                + ('<script src="%sstatic/js/report.js" defer></script>' % self.base if tex else '') + self.foot(src))

    def tamil_note(self):
        if self.c == 'ta':
            return ('<div class="banner"><div class="wrap">தமிழ் லிபியில் சிறு எண்கள் (க² க³ க⁴) எளிதில் விடுபடும். '
                    'ஒவ்வொரு ஒலிக்கும் எழுத்துள்ள <a href="%s">தமிழ்+க்ரந்தம்</a> லிபியில் படிக்கவும். '
                    '<a href="%s">ஏன்?</a></div></div>' % (self.url('', 'tg'), self.lipis))
        return ''

    def tools(self, numbers=True, sec=''):
        ph = '१०.१' if sec in ('aranyakam', 'kathakam') else '१.२.३'
        return ('<div class="bar" role="group" aria-label="Reading options">'
                '<label class="tog"><input type="checkbox" id="o-svara" checked> %s</label>'
                + ('<label class="tog"><input type="checkbox" id="o-num" checked> %s</label>' % self.t('सङ्ख्याः') if numbers else '') +
                '<label class="tog"><input type="checkbox" id="o-lines" checked> %s</label>'
                '<label class="tog">%s <input type="range" id="o-size" min="16" max="34" value="21" aria-label="Text size"></label>'
                '<form class="goto" role="search"><label class="vh" for="goto">Go to a reference</label>'
                '<input id="goto" placeholder="%s" autocomplete="off" inputmode="decimal"><button aria-label="Go">→</button></form>'
                '</div>') % (self.t('स्वराः'), self.t('पङ्क्तिशः'), self.t('अक्षरमानम्'), self.t(ph))

    # --- text ---
    def runs(self, line):
        out = []
        for tag, txt in line:
            # Latin text (stage directions such as "(touch right cheek…)") in the UI face
            t = ''.join('<span class="en">%s</span>' % e(part) if LATIN.fullmatch(part) else self.t_text(part)
                        for part in LATIN_SPLIT.split(txt) if part)
            for tg in [x for x in tag.split('/') if x]:
                t = '<%s>%s</%s>' % (tg, t, tg)
            out.append(t)
        return '<span class="l">%s</span>' % ''.join(out)

    def item(self, it):
        k = it['k']
        if k == 'p':
            lines = ' '.join(self.runs(l) for l in it['lines'])
            ref = it.get('ref')
            num, cls = '', 'pan nn'
            if it.get('num') or ref:
                cls = 'pan'
                num = '<div class="n">%s%s</div>' % (it['num'] or '', '<small>%s</small>' % ref if ref else '')
            rid = ' id="r%s"' % ref.replace('.', '-') if ref else ''
            return '<div class="%s"%s>%s<p>%s</p></div>' % (cls, rid, num, lines)
        if k == 'verse':
            return '<p class="verse">%s</p>' % ' '.join(self.runs(l) for l in it['lines'])
        if k == 'h':
            return '<h3>%s</h3>' % self.t(it['t'])
        if k == 'note':
            return '<p class="cite">%s</p>' % self.t(it['t'])
        if k == 'center':
            return '<p class="center">%s</p>' % self.t(it['t'])
        if k == 'orn':
            return '<div class="orn" aria-hidden="true">✿ ✿ ✿</div>'
        return ''

    def anuvaka(self, a, page):
        n = a.get('n')
        items = ''.join(self.item(i) for i in a['items'])
        if a.get('plain'):
            return '<section class="anu plain">%s</section>' % items
        head = end = ''
        aid = ''
        if n:
            aid = ' id="a%d"' % n
            ref = a.get('ref') or '%s.%d' % ('.'.join(str(p) for p in page.parts), n)
            head = ('<div class="anu-h"><a class="num" href="#a%d">%s</a><span class="lbl s-text">%s</span>'
                    '<button type="button" class="share" data-h="a%d" aria-label="Copy a link to anuvāka %s" title="%s">'
                    '<svg viewBox="0 0 24 24" width="14" height="14" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">'
                    '<path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/></svg>'
                    '<span class="ok">✓</span></button></div>') % (n, e(ref), self.t('अनुवाकः %s' % to_deva(n)), n, e(ref), self.t('सम्बन्धः'))
            summ = self.t(a['end']) if a.get('end') else ''
            # the number first, floated right, so a long summary never pushes it onto a line of its own
            end = '<div class="end"><span class="an">%s</span>%s</div>' % (
                self.t('॥%s॥' % to_deva(n)), '<span class="sm">%s</span>' % summ if summ else '')
        return '<section class="anu"%s>%s%s%s</section>' % (aid, head, items, end)

    def first_words(self, a, k=3):
        for it in a['items']:
            if it['k'] in ('p', 'verse') and it['lines']:
                words = ''.join(t for _, t in it['lines'][0]).split()
                return ' '.join(words[:k])
        return ''

    def text_page(self, page, crumbs, src):
        anus = page.anuvakas()
        numbered = [a for a in anus if a.get('n')]
        toc = ''
        if len(numbered) > 1:
            toc = ('<details class="toc" open><summary class="s-text">%s</summary><ol>%s</ol></details>' % (
                self.t('अनुवाकाः %s' % to_deva(len(numbered))), ''.join('<li><a href="#a%d"><span class="tn">%d</span> <span class="tw">%s</span></a></li>'
                                      % (a['n'], a['n'], self.t(self.first_words(a))) for a in numbered)))
        blocks = ''
        for b in page.blocks:
            if b['k'] == 'anu':
                blocks += self.anuvaka(b, page)
            elif b['k'] == 'h':
                blocks += '<h2 class="sh">%s</h2>' % self.t(b['t'])
            elif b['k'] == 'pend':
                blocks += '<div class="pend">%s</div>' % ''.join('<p>%s</p>' % self.t(l) for l in b['lines'])
        lab = lambda q: self.t(sk_ref(q) if q.section == 'suktani' else '%s · %s' % (sk_ref(q), q.title))
        nav = '<nav class="pn" aria-label="Previous and next">%s%s</nav>' % (
            ('<a class="prev s-text" href="%s"><small>←</small>%s</a>' % (self.url(page.prev.path), lab(page.prev))) if page.prev else '<span></span>',
            ('<a class="next s-text" href="%s"><small>→</small>%s</a>' % (self.url(page.next.path), lab(page.next))) if page.next else '')
        cite = cite_sk(getattr(page, 'cite', '') or '')
        cite = '<p class="where s-text">%s</p>' % self.t(cite) if cite else ''
        if crumbs is None:
            crumbs = self.crumbs(('तैत्तिरीयम्', ''), (SEC_SK[page.section], page.section),
                                 (sk_ref(page) if page.section != 'suktani' else page.title, None))
        pdfs = [(l, u) for l, u in grantha_pdfs(page)] if self.c == 'gr' else []
        pdfs.append(('देवनागरी', page.pdf))
        body = ('<div class="wrap layout"><aside class="rail">%s</aside><article class="col">'
                '<div class="crumbs s-text">%s</div><h1 class="s-text">%s</h1>%s%s%s'
                '<div class="txt s-text">%s</div>%s'
                '<p class="pdf s-text">%s</p></article></div>') % (
            toc, crumbs, self.t(page.title), ('<p class="sub s-text">%s</p>' % self.t(page.sub)) if page.sub else '',
            cite, self.tools(sec=page.section), blocks, nav,
            # the one English line besides the navigation bar (the editor's choice); देवनागरी stays in Devanagari
            'PDF: ' + ' · '.join('<a href="%s"%s>%s</a>' % (u, ' class="dv-name"' if l == 'देवनागरी' else '', e(l)) for l, u in pdfs))
        return self.page('%s · %s' % (to(self.c, page.title), page.en), page.path, body,
                         on=page.section if page.section != 'suktani' else 'suktani', src=src, tex=page.tex,
                         desc='%s, with svaras, in %s.' % (page.en, SCRIPTS[self.c][2]))

    def crumbs(self, *items):
        """Breadcrumbs from Devanagari names, shown in the page's script."""
        return ''.join('<a href="%s">%s</a>' % (self.url(p), self.t(n)) if p is not None else '<span>%s</span>' % self.t(n)
                       for n, p in items)


def to_deva(n):
    return ''.join('०१२३४५६७८९'[int(d)] for d in str(n))
