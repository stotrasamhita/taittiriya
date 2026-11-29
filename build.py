#!/usr/bin/env python3
"""Builds the Taittiriya site from a vedamantra-book checkout.

    python3 build.py --src ../vedamantra-book --out public [--base /taittiriya/] [--no-search]
"""
import argparse, asyncio, json, os, re, shutil, sys, time
from tt.corpus import load, GROUPS, ARANYAKA, VALLI, KATHAKA
from tt.lipi import to, plain, SCRIPTS, ORDER
from tt.render import R, SECTIONS, e, to_deva, GR_PDF

HERE = os.path.dirname(os.path.abspath(__file__))
TA_PATHS = {'', 'suktani', 'search'}


def write(out, rel, text):
    p = os.path.join(out, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        f.write(text)


def source_file(page):
    fixed = {'samhita': 'kandas/TaittiriyaSamhita-Kandas.tex', 'brahmanam': 'ashtakas/TaittiriyaBrahmanam-Ashtakams.tex',
             'kathakam': 'aranyakas/Kathaka.tex'}
    if page.section in fixed:
        return fixed[page.section]
    name = page.pdf.rsplit('/', 1)[-1].replace('.pdf', '.tex')
    return ('aranyakas/' if page.section == 'aranyakam' else 'mantras/') + name


def home(r, S):
    c = r.c
    cards = []
    counts = {
        'samhita': ('7 kāṇḍas · 44 praśnas · %d anuvākas' % sum(1 for p in S['samhita'] for a in p.anuvakas() if a['n'])),
        'brahmanam': ('3 aṣṭakas · 25 praśnas · %d anuvākas' % sum(1 for p in S['brahmanam'] for a in p.anuvakas() if a['n'])),
        'aranyakam': ('10 praśnas, with the Taittirīya and Mahānārāyaṇa Upaniṣads'),
        'kathakam': ('TB 3.10–3.12 · 3 praśnas · 30 anuvākas'),
        'suktani': ('%d sūktas, praśnas and rites' % len(S['mantra'])),
    }
    for s, en, dev in SECTIONS:
        if c == 'ta' and s != 'suktani':
            continue
        sub = counts[s] if c != 'ta' else 'Rudram, Camakam and Puruṣa Sūktam'
        cards.append('<a class="card" href="%s"><span class="cd s-text">%s</span><span class="ce">%s</span><span class="cc">%s</span></a>'
                     % (r.url(s), r.t(dev), en, sub))
    if c == 'ta':
        lead = ('<p class="lede">Rudram, Camakam and the Puruṣa Sūktam in Tamil script. The whole corpus is in '
                '<a href="%s">Tamil-Grantha</a>, which keeps every sound of the Sanskrit: Tamil letters, with Grantha letters '
                'for the sounds Tamil does not write. <a href="%s">Why</a>.</p>' % (r.url('', 'tg'), r.lipis))
    else:
        lead = ('<p class="lede">The Taittirīya śākhā of the Kṛṣṇa Yajurveda: Saṃhitā, Brāhmaṇa, Āraṇyaka and Kāṭhaka, '
                'with the sūktas and daily mantras, svaras marked throughout. Read it in Devanagari, Telugu, Kannada, '
                'Malayalam, Grantha or Tamil-Grantha.</p>')
    sample = 'इ॒षे त्वो॒र्जे त्वा॑ वा॒यवः॑ स्थ'
    body = ('<div class="hero"><div class="wrap"><p class="kick">Kṛṣṇa Yajurveda · Taittirīya śākhā</p>'
            '<h1 class="s-text">%s</h1><p class="first s-text">%s</p>%s</div></div>'
            '<div class="wrap home"><div class="cards">%s</div>'
            '<div class="homebar">%s</div>'
            '<div class="offline" data-sec="*"></div>%s'
            '<div class="scripts"><h2>Scripts</h2><p>Every page exists in each script; the choice is kept. '
            'Plain Tamil is offered only for three texts, to encourage the lossless Tamil-Grantha. '
            '<a href="%slipi/">How the svaras are written in each script</a>.</p><div class="chips">%s</div></div></div>'
            ) % (r.t('तैत्तिरीयम्'), r.t(sample), lead, ''.join(cards),
                 ('<p class="books">Grantha books (PDF): ' + ' · '.join(
                     '%s <a href="%s%s.pdf">%s</a>' % (n, GR_PDF, f, lab) for n, f, lab in (
                         ('Saṃhitā', 'SamhitaBook-print', 'A5'), ('', 'SamhitaBook-kindle', 'Kindle'), ('Brāhmaṇa', 'BrahmanamBook-print', 'A5'),
                         ('', 'BrahmanamBook-kindle', 'Kindle'), ('Āraṇyaka', 'AraNyakabook-print', 'A5'),
                         ('', 'AraNyakabook-kindle', 'Kindle'), ('Mantras', 'vedamantrabook', 'A5'),
                         ('', 'vedamantrabook-kindle', 'Kindle'))) + '</p>') if c == 'gr' else '',
                 r.tools().replace('class="bar"', 'class="bar mini"') if c != 'ta' else '',
                 r.base, ''.join('<a class="chip s-%s" href="%s">%s</a>' % (k, r.url('', k), e(SCRIPTS[k][1])) for k in ORDER))
    return r.page('Taittirīya · %s' % SCRIPTS[c][2], '', body, cls='is-home')


def toc_samhita(r, pages, sec, unit):
    groups = {}
    for p in pages:
        groups.setdefault(p.parts[0], []).append(p)
    out = ''
    names = {'samhita': 'काण्डम्', 'brahmanam': 'अष्टकम्'}
    for k, ps in groups.items():
        rows = ''.join('<li><a href="%s"><span class="pn2">%d.%d</span><span class="pt s-text">%s</span>'
                       '<span class="pw s-text">%s</span><span class="pc">%d</span></a></li>'
                       % (r.url(p.path), p.parts[0], p.parts[1], r.t(p.title), r.t(r.first_words(p.anuvakas()[0], 4)) if p.anuvakas() else '',
                          sum(1 for a in p.anuvakas() if a['n'])) for p in ps)
        out += '<section class="grp"><h2><span class="s-text">%s</span> <span class="gn">%s %d</span></h2><ol class="plist">%s</ol></section>' % (
            r.t('%s %s' % (names[sec], to_deva(k))), unit, k, rows)
    return out


def section_index(r, S, sec):
    en = dict((s, n) for s, n, _ in SECTIONS)[sec]
    dev = dict((s, d) for s, _, d in SECTIONS)[sec]
    head = '<div class="crumbs">%s</div><h1 class="s-text">%s</h1><p class="sub">%s</p>' % (
        r.crumbs(('Taittirīya', ''), (en, None)), r.t(dev), en)
    if sec in ('samhita', 'brahmanam'):
        lst = toc_samhita(r, S[sec], sec, 'Kāṇḍa' if sec == 'samhita' else 'Aṣṭaka')
        intro = ('<p class="lede">Each praśna is one page, its anuvākas numbered, the pañcāśats (sets of fifty words) '
                 'in the margin. The count at the right is the number of anuvākas.</p>' if sec == 'samhita' else
                 '<p class="lede">Aṣṭakas 1–3 to praśna 3.9. Praśnas 3.10–3.12 are the <a href="%s">Kāṭhaka</a>. '
                 'Praśnas 3.7–3.9 hold the Acchidra and Aśvamedha portions.</p>' % r.url('kathakam'))
    elif sec in ('aranyakam', 'kathakam'):
        pages = S[sec]
        rows = ''.join('<li><a href="%s"><span class="pn2">%d</span><span class="pt s-text">%s</span><span class="pw">%s</span>'
                       '<span class="pc">%s</span></a></li>' % (
                           r.url(p.path), p.parts[0], r.t(p.title), e(p.en.split(': ', 1)[-1]),
                           sum(1 for a in p.anuvakas() if a['n']) or '') for p in pages)
        lst = '<ol class="plist">%s</ol>' % rows
        intro = ('<p class="lede">Praśnas 7–9 are the Taittirīya Upaniṣad (Śīkṣā, Brahmānanda and Bhṛgu Vallīs), '
                 'praśna 10 the Mahānārāyaṇa Upaniṣad. Praśnas 1–2 are recited with the <a href="%s">Kāṭhaka</a>.</p>' % r.url('kathakam')
                 if sec == 'aranyakam' else
                 '<p class="lede">The Kāṭhaka is Brāhmaṇa 3.10–3.12, the three cayanas. In recitation it goes with '
                 '<a href="%s">Āraṇyaka 1 and 2</a>.</p>' % r.url('aranyakam'))
    else:
        lst = ''
        for g, gname in GROUPS:
            ps = [p for p in S['mantra'] if p.group == g and (r.c != 'ta' or p.tamil)]
            if not ps:
                continue
            lst += '<section class="grp"><h2>%s</h2><ul class="mlist">%s</ul></section>' % (gname, ''.join(
                '<li><a href="%s"><span class="pt s-text">%s</span><span class="pw">%s</span>%s</a></li>' % (
                    r.url(p.path), r.t(p.title), e(p.en), ('<span class="pc">%s</span>' % e(p.cite)) if p.cite else '') for p in ps))
        intro = ('<p class="lede">Sūktas and praśnas from the Saṃhitā and Āraṇyaka, with the daily rites and homa mantras, '
                 'as in the mantra book.</p>' if r.c != 'ta' else
                 '<p class="lede">The rest of the sūktas are in <a href="%s">Tamil-Grantha</a>.</p>' % r.url('suktani', 'tg'))
    books = {'samhita': [('SamhitaBook-print', 'A5'), ('SamhitaBook-kindle', 'Kindle')],
             'brahmanam': [('BrahmanamBook-print', 'A5'), ('BrahmanamBook-kindle', 'Kindle')],
             'aranyakam': [('AraNyakabook-print', 'A5'), ('AraNyakabook-kindle', 'Kindle')],
             'kathakam': [('AraNyakabook-print', 'A5'), ('AraNyakabook-kindle', 'Kindle')],
             'suktani': [('vedamantrabook', 'A5'), ('vedamantrabook-kindle', 'Kindle')]}
    whole = ''
    if r.c == 'gr':
        whole = '<p class="books">The whole %s in Grantha (PDF): %s</p>' % (
            {'kathakam': 'Āraṇyaka with the Kāṭhaka', 'suktani': 'mantra book'}.get(sec, en),
            ' · '.join('<a href="%s%s.pdf">%s</a>' % (GR_PDF, f, lab) for f, lab in books[sec]))
    body = '<div class="wrap narrow">%s%s%s<div class="offline" data-sec="%s"></div>%s</div>' % (head, intro, whole, sec, lst)
    return r.page('%s · Taittirīya' % en, sec, body, on=sec)


def search_page(r):
    body = ('<div class="wrap narrow"><h1>Search</h1><p class="lede">Type in %s; svaras are not needed.%s</p>'
            '<div id="search"></div></div>'
            '<link href="%spagefind/pagefind-ui.css" rel="stylesheet"><script src="%spagefind/pagefind-ui.js"></script>'
            '<script>addEventListener("DOMContentLoaded",function(){new PagefindUI({element:"#search",baseUrl:%s,showSubResults:false,'
            'showImages:false,translations:{placeholder:"%s"},processResult:function(r){'
            'r.url=r.url.replace("/_s/","/").replace(/\\/a(\\d+)\\.html$/,"/#a$1").replace(/\\/x\\d+\\.html$/,"/");'
            'return r}})})</script>') % (
        SCRIPTS[r.c][2], ' Tamil without the small digits.' if r.c == 'ta' else '',
        r.base, r.base, json.dumps(r.base), e(to(r.c, 'इ॒षे त्वो॒र्जे त्वा').replace('॒', '').replace('॑', '')))
    return r.page('Search · Taittirīya', 'search', body)


SAMPLE = 'स॒हस्र॑शीर्षा॒ पुरु॑षः। अतो॒ ज्यायाꣴ॑श्च॒ पूरु॑षः। पुरु॑ष ए॒वेदꣳ सर्वम्᳚।'
VARGA = ['क ख ग घ ङ', 'च छ ज झ ञ', 'ट ठ ड ढ ण', 'त थ द ध न', 'प फ ब भ म', 'श ष स ह ळ', 'ऋ ॠ ऌ अं अः']


def lipis_page(base):
    """/about/lipis/: why read Sanskrit in an Indian script (content/lipis.md,
    a paraphrase of StotraSamhita's two notes on IAST and on Tamil + Grantha)."""
    import markdown
    r = R(base, 'dv')
    md = open(os.path.join(HERE, 'content', 'lipis.md'), encoding='utf-8').read().replace('BASE', base)
    body = '<div class="wrap narrow prose">%s</div>' % markdown.markdown(md)
    return (r.head('Why read Sanskrit in an Indian script · Taittirīya', '',
                   'Why Sanskrit should be read in an Indian script rather than in Latin letters, and why Tamil readers should use Tamil + Grantha.')
            + '<body class="s-dv">' + r.mast() + '<main id="main">' + body + '</main>' + r.foot())


def lipi_page(base):
    r = R(base, 'dv')
    rows = ''.join('<tr><th>%s<br><small>%s</small></th><td class="s-%s" lang="%s">%s</td><td>%s</td></tr>' % (
        e(SCRIPTS[k][2]), e(SCRIPTS[k][1]), k, SCRIPTS[k][3], e(to(k, SAMPLE)), NOTES[k]) for k in ORDER)
    varga = ''.join('<tr><td class="s-dv">%s</td><td class="s-tg">%s</td><td class="s-ta">%s</td></tr>' % (
        e(v), e(to('tg', v)), e(to('ta', v))) for v in VARGA)
    fonts = ''.join('<style>@font-face{font-family:"%s";src:url(%sstatic/fonts/%s) format("woff2")}</style>' % (f, base, n)
                    for f, n in (('Agastya Serif Vedic', 'AgastyaSerifVedic.woff2'), ('Vedic Tamil Serif', 'VedicTamilSerif.woff2'),
                                 ('Grantha Serif Whole', 'NotoSerifGrantha.woff2')))
    fams = 'Noto+Serif+Devanagari:wght@400;600&family=Noto+Serif+Telugu&family=Noto+Serif+Kannada&family=Noto+Serif+Malayalam&family=Noto+Serif+Grantha&family=Noto+Serif+Tamil&family=Hanken+Grotesk:wght@400;500;600;700'
    body = ('<div class="wrap narrow"><h1>Scripts and svaras</h1>'
            '<p class="lede">Sanskrit recitation depends on exact sound, so this site uses only Indian scripts that write every sound '
            'of Sanskrit with its own letter. There is no Latin (IAST) version. StotraSamhita\'s note '
            '<a href="%s">Why read Sanskrit in an Indian script</a> gives the reasons.</p>'
            '<h2>One line in each script</h2><div class="tablewrap"><table class="lipi"><thead><tr><th>Script</th><th>Text</th><th>How the svaras are written</th></tr></thead><tbody>%s</tbody></table></div>'
            '<h2>Tamil-Grantha: the letters to learn</h2>'
            '<p>Tamil writes five stops (க ச ட த ப) for Sanskrit\'s twenty, and no letters for ṛ, ḷ, anusvāra or visarga. '
            'Small digits (க² க³ க⁴) stand in for the rest, and in practice they are read past: கோ³பால becomes கோபால. '
            'Tamil-Grantha keeps Tamil\'s own letters and adds Grantha letters for the missing sounds, the way ஜ ஷ ஸ ஹ are '
            'already used. Learning these few letters is far easier than learning a whole new script.</p>'
            '<div class="tablewrap"><table class="varga"><thead><tr><th>Devanagari</th><th>Tamil-Grantha</th><th>Tamil with digits</th></tr></thead><tbody>%s</tbody></table></div>'
            '<p class="small">Tamil-Grantha is drawn by Agastya Serif (Vinodh Rajan, SIL Open Font License), which shows the text '
            'stored in Malayalam code points as Tamil and Grantha letters. Copying the text gives Malayalam.</p>'
            '</div>') % (r.lipis, rows, varga)
    head = r.head('Scripts and svaras · Taittirīya', '', 'How the svaras are written in each script on the Taittirīya site.')
    head = head.replace('</head>', fonts + '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=%s&display=swap"></head>' % fams)
    return head + '<body class="s-dv">' + r.mast() + '<main id="main">' + body + '</main>' + r.foot()


NOTES = {
    'dv': 'anudātta <i class="mk s-dv">क॒</i> bar below · svarita <i class="mk s-dv">क॑</i> stroke above · dīrgha svarita <i class="mk s-dv">क᳚</i> double stroke · Vedic anusvāras <i class="mk s-dv">ꣳ ꣴ</i>',
    'te': 'as in Devanagari; Vedic anusvāras kept as signs',
    'kn': 'as in Devanagari; Vedic anusvāras kept as signs',
    'ml': 'as in Devanagari; Vedic anusvāras kept as signs',
    'gr': 'svarita as a candra above <i class="mk s-gr">𑌕᳴</i>, dīrgha svarita as a single stroke <i class="mk s-gr">𑌕॑</i>, anudātta bar below, Grantha\'s own Vedic anusvāras <i class="mk s-gr">𑍞 𑍟</i>, as in Grantha Yajurveda books',
    'tg': 'as in Devanagari; Tamil letters with Grantha letters for the other sounds',
    'ta': 'as in Devanagari; the svara on the letter, before the digit. Rudram, Camakam and Puruṣa Sūktam only',
}


def records(S, code, base):
    """Search records: one per anuvaka, svaras taken out."""
    out = []
    for sec in ('samhita', 'brahmanam', 'kathakam', 'aranyakam', 'mantra'):
        for p in S[sec]:
            if code == 'ta' and not getattr(p, 'tamil', False):
                continue
            for a in p.anuvakas():
                lines = [''.join(t for _, t in l) for it in a['items'] if it['k'] in ('p', 'verse') for l in it['lines']]
                txt = plain(to(code, ' '.join(lines)))
                if code == 'ta':
                    txt = re.sub('[²³⁴]', '', txt)
                if not txt.strip():
                    continue
                anchor = ('#a%d' % a['n']) if a.get('n') else ''
                title = to(code, p.title) + (' · %d' % a['n'] if a.get('n') else '')
                out.append(dict(url='%s%s/%s/%s' % (base, code, p.path, anchor), content=txt,
                                meta={'title': '%s — %s' % (p.en + (' · anuvāka %d' % a['n'] if a.get('n') else ''), title)}))
    return out


def search_index(S, out, base):
    """Pagefind over a throwaway tree of svara-free anuvakas, one file each
    (`_s/<code>/<path>/<n>.html`); the search page maps results back to the
    real page and anchor. The tree is deleted after indexing."""
    import subprocess
    tmp = os.path.join(out, '_s')
    for code in ORDER:
        for i, rec in enumerate(records(S, code, base)):
            url, anchor = rec['url'].split('#') if '#' in rec['url'] else (rec['url'], '')
            rel = url[len(base):].strip('/')
            name = (anchor if anchor else 'x%d' % i) + '.html'
            write(tmp, rel + '/' + name, '<!doctype html><html lang="%s"><head><meta charset="utf-8"><title>%s</title></head>'
                  '<body><main data-pagefind-body><h1 data-pagefind-meta="title">%s</h1><p>%s</p></main></body></html>'
                  % (SCRIPTS[code][3], e(rec['meta']['title']), e(rec['meta']['title']), e(rec['content'])))
    subprocess.run([sys.executable, '-m', 'pagefind', '--site', tmp, '--output-path', os.path.join(out, 'pagefind'),
                    '--quiet'], check=True)
    shutil.rmtree(tmp)


def app(out, base, codes):
    """Installable app: manifest, service worker, and per script the list of
    pages a reader can save for offline use (offline.json)."""
    import hashlib
    names = {'samhita': 'Saṃhitā', 'brahmanam': 'Brāhmaṇa', 'aranyakam': 'Āraṇyaka', 'kathakam': 'Kāṭhaka', 'suktani': 'Sūktas & mantras'}
    for code in codes:
        root = os.path.join(out, code)
        secs = {}
        for sec in names:
            d = os.path.join(root, sec)
            if not os.path.isdir(d) or (code == 'ta' and sec != 'suktani'):
                continue
            urls, size = [], 0
            for dp, _, fs in os.walk(d):
                if 'index.html' in fs:
                    rel = os.path.relpath(dp, out).replace(os.sep, '/')
                    urls.append(base + rel + '/')
                    size += os.path.getsize(os.path.join(dp, 'index.html'))
            secs[sec] = {'name': names[sec], 'urls': sorted(urls), 'bytes': size}
        write(out, '%s/offline.json' % code, json.dumps({'home': base + code + '/', 'sections': secs}, ensure_ascii=False))
    write(out, 'manifest.webmanifest', json.dumps({
        'name': 'Taittirīya', 'short_name': 'Taittirīya',
        'description': 'The Taittirīya Saṃhitā, Brāhmaṇa and Āraṇyaka with svaras, in six scripts.',
        'start_url': base, 'scope': base, 'display': 'standalone',
        'background_color': '#FCFAF7', 'theme_color': '#4B1D52', 'lang': 'sa',
        'icons': [{'src': base + 'static/icons/icon-192.png', 'sizes': '192x192', 'type': 'image/png', 'purpose': 'any maskable'},
                  {'src': base + 'static/icons/icon-512.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'any maskable'}],
    }, ensure_ascii=False, indent=1))
    write(out, 'offline/index.html', R(base, 'dv').page('Offline · Taittirīya', '', '<div class="wrap narrow"><h1>Not saved for offline reading</h1>'
          '<p class="lede">You are offline, and this page has not been saved on this device. Pages you have opened before still work. '
          'When you are online again, open a section and use <b>Read offline</b> to keep the whole section.</p>'
          '<p><a href="%s">Go to the contents</a></p></div>' % base))
    core = [base + 'offline/', base + 'static/css/site.css', base + 'static/js/reader.js', base + 'manifest.webmanifest',
            base + 'static/icons/icon-192.png'] + [base + 'static/fonts/' + f for f in sorted(os.listdir(os.path.join(out, 'static', 'fonts')))]
    h = hashlib.sha1()
    for f in ('static/css/site.css', 'static/js/reader.js'):
        h.update(open(os.path.join(out, f), 'rb').read())
    sw = open(os.path.join(HERE, 'static', 'js', 'sw.template.js'), encoding='utf-8').read()
    sw = sw.replace('__VERSION__', h.hexdigest()[:10]).replace('__BASE__', base).replace('__CORE__', json.dumps(core))
    write(out, 'sw.js', sw)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', default=os.path.join(HERE, '..', 'vedamantra-book'))
    ap.add_argument('--out', default=os.path.join(HERE, 'public'))
    ap.add_argument('--base', default='/taittiriya/')
    ap.add_argument('--no-search', action='store_true')
    ap.add_argument('--scripts', default=','.join(ORDER))
    a = ap.parse_args()
    t0 = time.time()
    S, unknown = load(a.src)
    for f, u in unknown.items():
        print('unknown macros in %s: %s' % (f, u), file=sys.stderr)
    if os.path.isdir(a.out):
        shutil.rmtree(a.out)
    shutil.copytree(os.path.join(HERE, 'static'), os.path.join(a.out, 'static'))
    shutil.copy(os.path.join(HERE, 'static', 'favicon.png'), os.path.join(a.out, 'favicon.png'))
    ta_paths = set(TA_PATHS) | {p.path for p in S['mantra'] if p.tamil}
    has_tamil = lambda path: path.strip('/') in ta_paths
    n = 0
    for code in a.scripts.split(','):
        r = R(a.base, code, has_tamil)
        write(a.out, '%s/index.html' % code, home(r, S)); n += 1
        write(a.out, '%s/search/index.html' % code, search_page(r)); n += 1
        for sec in ('samhita', 'brahmanam', 'aranyakam', 'kathakam', 'suktani'):
            if code == 'ta' and sec != 'suktani':
                continue
            write(a.out, '%s/%s/index.html' % (code, sec), section_index(r, S, sec)); n += 1
        for sec, label in (('samhita', 'Saṃhitā'), ('brahmanam', 'Brāhmaṇa'), ('kathakam', 'Kāṭhaka'), ('aranyakam', 'Āraṇyaka'), ('mantra', 'Sūktas & mantras')):
            for p in S[sec]:
                if code == 'ta' and not getattr(p, 'tamil', False):
                    continue
                secpath = 'suktani' if sec == 'mantra' else sec
                crumbs = r.crumbs(('Taittirīya', ''), (label, secpath), (p.en.split(':')[0], None))
                write(a.out, '%s/%s/index.html' % (code, p.path), r.text_page(p, crumbs, source_file(p))); n += 1
    write(a.out, 'lipi/index.html', lipi_page(a.base)); n += 1
    write(a.out, 'about/lipis/index.html', lipis_page(a.base)); n += 1
    root = home(R(a.base, 'dv', has_tamil), S).replace(
        '<script>window.TT=', '<script>try{var c=localStorage.getItem("tt-script")||{devanagari:"dv",telugu:"te",kannada:"kn",'
        'malayalam:"ml",grantha:"gr",tamil:"tg"}[localStorage.getItem("stotra-script")];if(c&&c!=="dv")location.replace(%s+c+"/")}catch(e){}'
        '</script><link rel="canonical" href="%sdv/"><script>window.TT=' % (json.dumps(a.base), a.base), 1)
    write(a.out, 'index.html', root)
    write(a.out, '404.html', R(a.base, 'dv', has_tamil).page('Not found · Taittirīya', '', '<div class="wrap narrow"><h1>Not found</h1>'
          '<p class="lede">That page is not here. Start from the <a href="%sdv/">contents</a>, or <a href="%sdv/search/">search</a>.</p></div>'
          % (a.base, a.base)))
    if not a.no_search:
        search_index(S, a.out, a.base)
    app(a.out, a.base, a.scripts.split(','))
    size = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(a.out) for f in fs)
    print('%d pages, %.1f MB, %.0f s' % (n, size / 1e6, time.time() - t0))


if __name__ == '__main__':
    main()
