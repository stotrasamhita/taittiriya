#!/usr/bin/env python3
"""Builds the Taittiriya site from a vedamantra-book checkout.

    python3 build.py --src ../vedamantra-book --out public [--base /taittiriya/] [--no-search]
"""
import argparse, asyncio, json, os, re, shutil, sys, time
from tt.corpus import load, GROUPS, ARANYAKA, VALLI, KATHAKA
from tt.lipi import to, plain, SCRIPTS, ORDER
from tt import abhyasa
from tt.junction import join_consonants
from tt.render import R, SECTIONS, e, to_deva, GR_PDF, SEC_SK, cite_sk

HERE = os.path.dirname(os.path.abspath(__file__))
TA_PATHS = {'', 'suktani', 'search', 'settings', 'about'}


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


GROUPS_SK = {'sukta': 'सूक्तानि प्रश्नाश्च', 'nitya': 'नित्यकर्माणि', 'homa': 'होमाः इतराणि च'}
BOOKS = {'samhita': [('SamhitaBook-print', 'A5'), ('SamhitaBook-kindle', 'Kindle')],
         'brahmanam': [('BrahmanamBook-print', 'A5'), ('BrahmanamBook-kindle', 'Kindle')],
         'aranyakam': [('AraNyakabook-print', 'A5'), ('AraNyakabook-kindle', 'Kindle')],
         'kathakam': [('AraNyakabook-print', 'A5'), ('AraNyakabook-kindle', 'Kindle')],
         'suktani': [('vedamantrabook', 'A5'), ('vedamantrabook-kindle', 'Kindle')]}


def anu_count(pages):
    return sum(1 for p in pages for a in p.anuvakas() if a['n'])


def books_line(r, secs):
    """Grantha PDF books, all in the page's script."""
    parts = []
    for sec in secs:
        links = ' '.join('<a href="%s%s.pdf">%s</a>' % (GR_PDF, f, lab) for f, lab in BOOKS[sec])
        parts.append('%s (%s)' % (r.t(SEC_SK[sec] if sec != 'suktani' else 'मन्त्राः'), links))
    return '<p class="books s-text">PDF: %s</p>' % ' · '.join(parts)


def home(r, S):
    c = r.c
    d = to_deva
    counts = {
        'samhita': 'काण्डाः ७ · प्रश्नाः ४४ · अनुवाकाः %s' % d(anu_count(S['samhita'])),
        'brahmanam': 'अष्टकानि ३ · प्रश्नाः २५ · अनुवाकाः %s' % d(anu_count(S['brahmanam'])),
        'aranyakam': 'प्रश्नाः १० · अनुवाकाः %s' % d(anu_count(S['aranyakam'])),
        'kathakam': 'प्रश्नाः ३ · अनुवाकाः %s' % d(anu_count(S['kathakam'])),
        'suktani': 'सूक्तानि मन्त्राश्च %s' % d(len(S['mantra'])),
    }
    cards = []
    for s, en, dev in SECTIONS:
        if c == 'ta' and s != 'suktani':
            continue
        sub = counts[s] if c != 'ta' else 'रुद्रः चमकः पुरुषसूक्तम्'
        cards.append('<a class="card" href="%s"><span class="cd s-text">%s</span><span class="cc s-text">%s</span></a>'
                     % (r.url(s), r.t(dev), r.t(sub)))
    if c == 'ta':
        lead = ('<p class="lede">ருத்ரம், சமகம், புருஷ ஸூக்தம் மட்டும் தமிழ் லிபியில். மற்ற அனைத்தும் '
                '<a href="%s">தமிழ்+க்ரந்தம்</a> லிபியில். <a href="%s">ஏன்?</a></p>' % (r.url('', 'tg'), r.lipis))
    else:
        lead = '<p class="lede s-text">%s</p>' % r.t('संहिता ब्राह्मणम् आरण्यकं काठकं सूक्तानि च · स्वरसहितम्')
    sample = 'इ॒षे त्वो॒र्जे त्वा॑ वा॒यवः॑ स्थ'
    body = ('<div class="hero"><div class="wrap"><p class="kick s-text">%s</p>'
            '<h1 class="s-text">%s</h1><p class="first s-text">%s</p>%s</div></div>'
            '<div class="wrap home"><div class="cards">%s</div>'
            '<div class="homebar">%s</div>'
            '<div class="offline" data-sec="*"></div>%s'
            '<div class="scripts"><h2 class="s-text">%s</h2><div class="chips">%s</div>'
            '<p class="s-text"><a href="%slipi/">%s</a></p></div></div>'
            ) % (r.t('कृष्णयजुर्वेदः · तैत्तिरीयशाखा'), r.t('तैत्तिरीयम्'), r.t(sample), lead, ''.join(cards),
                 r.tools().replace('class="bar"', 'class="bar mini"') if c != 'ta' else '',
                 books_line(r, ['samhita', 'brahmanam', 'aranyakam', 'suktani']) if c == 'gr' else '',
                 r.t('लिपयः'), ''.join('<a class="chip s-%s" href="%s">%s</a>' % (k, r.url('', k), e(SCRIPTS[k][1])) for k in ORDER),
                 r.base, r.t('लिपिषु स्वराः'))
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
        out += '<section class="grp"><h2><span class="s-text">%s</span></h2><ol class="plist">%s</ol></section>' % (
            r.t('%s %s' % (names[sec], to_deva(k))), rows)
    return out


def section_index(r, S, sec):
    dev = SEC_SK[sec]
    head = '<div class="crumbs s-text">%s</div><h1 class="s-text">%s</h1>' % (r.crumbs(('तैत्तिरीयम्', ''), (dev, None)), r.t(dev))
    if sec in ('samhita', 'brahmanam'):
        lst = toc_samhita(r, S[sec], sec, '')
    elif sec in ('aranyakam', 'kathakam'):
        rows = ''.join('<li><a href="%s"><span class="pn2">%d</span><span class="pt s-text">%s</span><span class="pw"></span>'
                       '<span class="pc">%s</span></a></li>' % (
                           r.url(p.path), p.parts[0], r.t(p.title), sum(1 for a in p.anuvakas() if a['n']) or '') for p in S[sec])
        lst = '<ol class="plist">%s</ol>' % rows
    else:
        lst = ''
        for g, _ in GROUPS:
            ps = [p for p in S['mantra'] if p.group == g and (r.c != 'ta' or p.tamil)]
            if not ps:
                continue
            lst += '<section class="grp"><h2 class="s-text">%s</h2><ul class="mlist">%s</ul></section>' % (r.t(GROUPS_SK[g]), ''.join(
                '<li><a href="%s"><span class="pt s-text">%s</span><span class="pw"></span>%s</a></li>' % (
                    r.url(p.path), r.t(p.title), ('<span class="pc s-text">%s</span>' % r.t(cite_sk(p.cite))) if cite_sk(p.cite) else '')
                for p in ps))
    intro = ''
    if r.c == 'ta':
        intro = ('<p class="lede">மற்ற ஸூக்தங்கள் <a href="%s">தமிழ்+க்ரந்தம்</a> லிபியில்.</p>' % r.url('suktani', 'tg'))
    whole = books_line(r, [sec]) if r.c == 'gr' else ''
    body = '<div class="wrap narrow">%s%s%s<div class="offline" data-sec="%s"></div>%s</div>' % (head, intro, whole, sec, lst)
    return r.page('%s · Taittirīya' % dict((s_, n) for s_, n, _ in SECTIONS)[sec], sec, body, on=sec)


AB_UI = {'first': 'प्रथमा पङ्क्तिः', 'askFirst': 'अनुवद', 'where': 'स्थानम्', 'alsoOk': 'अन्यत्रापि (सम्यक्)',
         'all': 'सर्वे', 'anu': 'अनुवाकाः', 'cont': 'आदिः', 'next': 'अनन्तरम्', 'knot': 'ग्रन्थिः',
         'askCont': 'अनुवद', 'askNext': 'अनन्तरं पञ्चाशतं वद', 'askKnot': 'अत्र किम् अनन्तरम्?',
         'reveal': 'दर्शय', 'good': 'सम्यक्', 'hes': 'संशयः', 'bad': 'न', 'also': 'अन्यत्र',
         'done': 'फलम्', 'again': 'पुनः', 'change': 'अन्यत् चिनु', 'review': 'पुनरभ्यासाय',
         'none': 'प्रश्नाः न लब्धाः', 'loading': 'आनीयते', 'digits': '०१२३४५६७८९'}


def abhyasa_page(r, index):
    """अभ्यासः: practice for reciting by heart (static/js/abhyasa.js). Not linked from
    the menus; reached by its address."""
    T = r.t
    idx = [{'div': d['div'], 'label': to(r.c, d['label']),
            'prasnas': [{'path': p['path'], 'title': to(r.c, '%s · %s' % (to_deva(p['n']), p['title']))} for p in d['prasnas']]}
           for d in index]
    ui = {k: to(r.c, v) for k, v in AB_UI.items()}
    types = ''.join('<label class="tog s-text"><input type="checkbox" name="type" value="%s"%s> %s</label>' % (
        v, ' checked', T(AB_UI[v])) + (' <select id="ab-fl" class="s-text"><option value="a">%s</option><option value="p">%s</option></select>' % (
            T('अनुवाकस्य'), T('पञ्चाशतः')) if v == 'first' else '') for v in ('first', 'cont', 'next', 'knot'))
    body = ('<div class="wrap narrow ab"><h1 class="s-text">%s</h1>'
            '<section id="ab-setup"><form id="ab-form">'
            '<div id="ab-rows"></div><button type="button" id="ab-add" class="ab-small" aria-label="Add a range">+</button>'
            '<div class="ab-opts">%s</div>'
            '<div class="ab-opts">'
            '<label class="tog s-text"><input type="checkbox" id="ab-so"> %s</label>'
            '<label class="tog s-text"><input type="checkbox" id="ab-sk"> %s</label></div>'
            '<div class="ab-opts"><label class="tog s-text">%s <select id="ab-count">'
            '<option value="10">%s</option><option value="20">%s</option><option value="0">%s</option></select></label>'
            '<button class="ab-go s-text">%s</button> <span id="ab-status" class="s-text"></span></div>'
            '</form></section>'
            '<section id="ab-play" hidden><div id="ab-card" class="ab-card"></div>'
            '<p class="ab-foot"><button type="button" id="ab-stop" class="ab-small s-text">%s</button></p></section></div>'
            '<script>window.ABHYASA=%s</script><script src="%sstatic/js/abhyasa.js" defer></script>') % (
        T('अभ्यासः'), types, T('आरम्भः सर्वस्मिन् पाठे अद्वितीयः'), T('ग्रन्थयः सर्वस्मात् पाठात्'),
        T('प्रश्नाः'), T('१०'), T('२०'), T('अनन्ताः'), T('आरभस्व'), T('समापय'),
        json.dumps({'index': idx, 'ui': ui}, ensure_ascii=False), r.base)
    return r.page('Abhyāsa · Taittirīya', 'abhyasa', body, cls='is-abhyasa')


def search_page(r):
    T = lambda d: json.dumps(to(r.c, d), ensure_ascii=False)
    tr = ('{placeholder:%s,clear_search:%s,load_more:%s,search_label:%s,zero_results:%s,many_results:%s,one_result:%s,'
          'searching:%s,alt_search:%s,search_suggestion:%s,filters_label:%s}') % (
        T('अन्वेषणम्'), T('मार्जय'), T('अधिकानि'), T('अन्वेषणम्'), T('[SEARCH_TERM] न लब्धम्'),
        T('[COUNT] फलानि'), T('एकं फलम्'), T('अन्विष्यते'), T('[DIFFERENT_TERM] इत्यस्य फलानि'),
        T('अन्यत् पदं प्रयतस्व'), T('विभागाः'))
    hint = r.t('स्वराः न आवश्यकाः') if r.c != 'ta' else 'சிறு எண்கள் இல்லாமல் தட்டச்சு செய்யவும்'
    body = ('<div class="wrap narrow"><h1 class="s-text">%s</h1><p class="lede s-text">%s</p>'
            '<div id="search"></div></div>'
            '<link href="%spagefind/pagefind-ui.css" rel="stylesheet"><script src="%spagefind/pagefind-ui.js"></script>'
            '<script>addEventListener("DOMContentLoaded",function(){new PagefindUI({element:"#search",baseUrl:%s,showSubResults:false,'
            'showImages:false,translations:%s,processResult:function(r){'
            'r.url=r.url.replace("/_s/","/").replace(/\\/a(\\d+)\\.html$/,"/#a$1").replace(/\\/x\\d+\\.html$/,"/");'
            'return r}})})</script>') % (r.t('अन्वेषणम्'), hint, r.base, r.base, json.dumps(r.base), tr)
    return r.page('Search · Taittirīya', 'search', body, on='search')


def pe_example(S):
    """A pañcāśat end in both forms for the settings page: (saṃhitā, pada), Devanagari."""
    items = [it for p in S['samhita'] for b in p.blocks if b['k'] == 'anu' for it in b['items'] if it['k'] == 'p']
    for P, Q in zip(items, items[1:]):
        if P.get('ref') == '1.2.4.1' and 'end' in P.get('pe', {}) and 'start' in Q.get('pe', {}):
            pt = ' '.join(''.join(t for _, t in l) for l in P['lines']).split()[-3:]
            qt = ' '.join(''.join(t for _, t in l) for l in Q['lines']).split()[:2]
            (oe, ne), (os_, ns) = P['pe']['end'], Q['pe']['start']
            sep = ' (%s) ' % to_deva(P['num'] or 1)
            sam = ' '.join(pt) + sep + ' '.join(qt)
            pad = sam.replace(oe + sep + os_, ne + sep + ns, 1)
            return sam, pad
    return 'दक्षि॑णा- (९) ऽसि', 'दक्षि॑णा (९) अ॒सि॒'


def settings_page(r, S):
    """Settings: script, theme, text size, svaras, numbers, lines, the two ways of
    writing the text (pañcāśat ends, anusvāra junctions), the pada pāṭha's compound mark and spacing. Kept in localStorage tt-prefs
    by reader.js; every reading page follows them."""
    from tt.junction import parasavarna
    T = r.t_text
    sam, pad = pe_example(S)
    jx = 'तेषां॒ तद्भा॑ग॒धेयं॑ · सं भ॑रति · इ॒मं लो॒कम्'
    def seg(name, opts):
        return '<div class="seg" role="radiogroup" data-k="%s">%s</div>' % (name, ''.join(
            '<label><input type="radio" name="%s" value="%s"> <span>%s</span></label>' % (name, v, lab) for v, lab in opts))
    def row(title, ctl, note='', ex=''):
        return ('<div class="srow"><div class="sl"><h2>%s</h2>%s</div><div class="sc">%s</div>%s</div>'
                % (title, '<p>%s</p>' % note if note else '', ctl, ex))
    def pick(name, rows):
        return '<div class="opts" role="radiogroup" data-k="%s">%s</div>' % (name, ''.join(
            '<label class="opt"><input type="radio" name="%s" value="%s"><span class="ot">%s</span>'
            '<span class="ox s-text">%s</span></label>' % (name, v, lab, ex) for v, lab, ex in rows))
    scripts = ''.join('<a class="chip s-%s%s" href="%s">%s</a>' % (
        k, ' on' if k == r.c else '', r.url('settings', k), e(SCRIPTS[k][1])) for k in ORDER)
    tog = lambda k, lab: '<label class="tog big"><input type="checkbox" data-k="%s"> %s</label>' % (k, lab)
    body = ('<div class="wrap narrow settings"><h1>Settings</h1>'
            '<p class="lede">Kept on this device and used on every page. Nothing is sent anywhere.</p>'
            + row('Script', '<div class="chips">%s</div>' % scripts,
                  'Every page in each script. <a href="%slipi/">The letters and svaras</a> · <a href="%s">why an Indian script</a>.' % (r.base, r.lipis))
            + row('Theme', seg('theme', [('', 'Auto'), ('light', 'Light'), ('dark', 'Dark')]))
            + row('Text size', '<input type="range" data-k="size" min="16" max="34" value="21" aria-label="Text size">',
                  ex='<p class="sample s-text">%s</p>' % T('इ॒षे त्वो॒र्जे त्वा॑ वा॒यवः॑ स्थ'))
            + row('Spacing', seg('sp', [('c', 'Compact'), ('', 'Cozy'), ('r', 'Comfortable')]),
                  'Between the lines and the pañcāśats, in the saṃhitā and the pada pāṭha.',
                  ex='<p class="sample s-text">%s<br>%s</p>' % (T('इ॒षे त्वो॒र्जे त्वा॑ वा॒यवः॑ स्थो॒पा॒यवः॑ स्थ दे॒वो वः॑'), T('स॒वि॒ता प्रार्प॑यतु॒ श्रेष्ठ॑तमाय॒ कर्म॑णे')))
            + row('Reading', '<div class="togs">%s%s%s</div>' % (
                tog('svara', 'Svaras'), tog('num', 'Numbers of pañcāśats and verses'), tog('lines', 'Line by line')))
            + row('End of a pañcāśat inside a sentence',
                  pick('pe', [('s', 'Saṃhitā form: the text runs on into the next pañcāśat', T(sam)),
                              ('p', 'Pada form: the last word in pause, the next pañcāśat begins with its word whole', T(pad))]),
                  'The Saṃhitā is divided every fifty words, often mid-sentence. Books print the break both ways. '
                  'The pada form is worked out from the pada pāṭha; where it cannot be, the saṃhitā form stays.')
            + row('Compound members in the pada pāṭha',
                  pick('pj', [('', 'Avagraha, as in printed pada pāṭhas', T('दे॒वऽय॒ज्यायै॑')),
                              ('h', 'Hyphen', T('दे॒व') + '-' + T('य॒ज्यायै॑'))]),
                  'The pada pāṭha of each Saṃhitā page is on a page of its own: पदपाठः in the bar over the text. '
                  'One pañcāśat\'s padas also open under it with the पद button at its end.')
            + row('Anusvāra between words',
                  pick('anus', [('a', 'Anusvāra, the words apart (as in the source)', T(jx)),
                                ('p', 'The nasal of the next letter, the words joined; anunāsika before य ल व', T(parasavarna(jx)))]),
                  'Devanagari books mostly print the first, Grantha books the second. Inside a word, and before श ष स ह र, nothing changes.')
            + row('Offline', '<div class="offline" data-sec="*"></div><button class="install inline" id="install2" hidden>Install the app</button>',
                  'Keep pages on this device to read without a connection.')
            + '<p class="reset"><button type="button" id="s-reset">Reset all settings</button></p></div>')
    return r.page('Settings · Taittirīya', 'settings', body, on='settings', cls='is-settings')


def about_page(r, S):
    T = r.t
    n_anu = anu_count(S['samhita']) + anu_count(S['brahmanam']) + anu_count(S['aranyakam']) + anu_count(S['kathakam'])
    body = ('<div class="wrap narrow about"><h1>About</h1>'
            '<p class="lede s-text">%s</p>'
            '<p>The Taittirīya Saṃhitā, Brāhmaṇa, Āraṇyaka and Kāṭhaka, with svaras, and the sūktas and mantras in daily use: '
            '%s anuvākas in all, in Devanagari, Telugu, Kannada, Malayalam, Grantha and Tamil-Grantha '
            '(Rudram, Camakam and Puruṣa Sūktam also in Tamil).</p>'
            '<h2>The text</h2>'
            '<p>Everything here is built from <a href="%s">vedamantra-book</a>, where the text is kept and corrected, '
            'and follows it within a day. The Saṃhitā is checked against its pada pāṭha word by word. '
            'The PDF of each page is linked at its foot.</p>'
            '<h2>How to read it</h2>'
            '<ul><li><a href="%s">Settings</a> choose the script, the theme, the size of the text, svaras and numbers, '
            'and two ways of writing the text that books differ on: the end of a pañcāśat inside a sentence '
            '(saṃhitā or pada form), and the anusvāra between words (anusvāra, or the nasal of the next letter).</li>'
            '<li>Go to a reference by typing it in the bar above the text: १.२.३ (Saṃhitā), TB 2.1.4, TA 10.1.</li>'
            '<li>The link button beside an anuvāka copies a link to it.</li>'
            '<li><a href="%slipi/">The letters and svaras</a> of each script.</li></ul>'
            '<h2>Corrections</h2>'
            '<p>Select a word in the text and press <b class="s-text">%s</b>: it opens an issue on GitHub with the place and the '
            'Devanagari text filled in, for you to add the correction. It needs a GitHub account.</p>'
            '<h2>As an app</h2>'
            '<p>The site installs as an app (from the browser menu, or the Install button where it appears) and keeps '
            'the pages you have read for use offline. In <a href="%s">Settings</a> you can save whole sections in advance.</p>'
            '<h2>Credits</h2>'
            '<p>Text and typesetting: the vedamantra-book project. Fonts: Noto Serif (Devanagari, Telugu, Kannada, Malayalam, '
            'Grantha) and Agastya Serif, adapted for Vedic svaras. Part of <a href="%s">StotraSamhita</a>.</p>'
            '</div>') % (T('कृष्णयजुर्वेदः · तैत्तिरीयशाखा'), to(r.c, to_deva(n_anu)) if r.c != 'ta' else n_anu,
                         'https://github.com/stotrasamhita/vedamantra-book', r.url('settings'), r.base,
                         T('शोधनं सूचय'), r.url('settings'), 'https://stotrasamhita.github.io/')
    return r.page('About · Taittirīya', 'about', body, on='about', cls='is-about')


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
                txt = plain(to(code, join_consonants(' '.join(lines))))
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
    names = SEC_SK
    for code in codes:
        root = os.path.join(out, code)
        secs = {}
        for sec in names:
            d = os.path.join(root, sec)
            if not os.path.isdir(d) or (code == 'ta' and sec != 'suktani'):
                continue
            got = {sec: ([], [0]), 'pada': ([], [0])}
            for dp, _, fs in os.walk(d):
                if 'index.html' in fs:
                    rel = os.path.relpath(dp, out).replace(os.sep, '/')
                    urls, size = got['pada' if rel.endswith('/pada') else sec]
                    urls.append(base + rel + '/')
                    size[0] += os.path.getsize(os.path.join(dp, 'index.html'))
            for k, (urls, size) in got.items():
                if urls:   # the Saṃhitā's pada pages are saved on their own
                    secs[k] = {'name': to(code, names[sec] if k == sec else 'पदपाठः'), 'urls': sorted(urls), 'bytes': size[0]}
        write(out, '%s/offline.json' % code, json.dumps({'home': base + code + '/', 'sections': secs}, ensure_ascii=False))
    write(out, 'manifest.webmanifest', json.dumps({
        'name': 'Taittirīya', 'short_name': 'Taittirīya',
        'description': 'The Taittirīya Saṃhitā, Brāhmaṇa and Āraṇyaka with svaras, in six scripts.',
        'start_url': base, 'scope': base, 'display': 'standalone',
        'background_color': '#FCFAF7', 'theme_color': '#4B1D52', 'lang': 'sa',
        'icons': [{'src': base + 'static/icons/icon-192.png', 'sizes': '192x192', 'type': 'image/png', 'purpose': 'any maskable'},
                  {'src': base + 'static/icons/icon-512.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'any maskable'}],
    }, ensure_ascii=False, indent=1))
    rr = R(base, 'dv')
    write(out, 'offline/index.html', rr.page('Offline · Taittirīya', '', '<div class="wrap narrow"><h1 class="s-text">%s</h1>'
          '<p class="lede s-text">%s</p><p class="s-text"><a href="%s">%s</a></p></div>' % (
              rr.t('अन्तर्जालं नास्ति'), rr.t('इदं पुटम् अस्मिन् यन्त्रे न रक्षितम्'), base, rr.t('तैत्तिरीयम्'))))
    core = [base + 'offline/', base + 'static/css/site.css', base + 'static/js/reader.js', base + 'static/js/report.js', base + 'manifest.webmanifest',
            base + 'static/icons/icon-192.png'] + [base + 'static/fonts/' + f for f in sorted(os.listdir(os.path.join(out, 'static', 'fonts')))]
    h = hashlib.sha1()
    for f in ('static/css/site.css', 'static/js/reader.js', 'static/js/report.js'):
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
    from tt import pada as padamod
    padas = padamod.load(a.src)
    for p in S['samhita']:
        p.has_pada = bool(padas)
    ta_paths = set(TA_PATHS) | {p.path for p in S['mantra'] if p.tamil}
    has_tamil = lambda path: path.strip('/') in ta_paths
    n = 0
    for code in a.scripts.split(','):
        r = R(a.base, code, has_tamil)
        write(a.out, '%s/index.html' % code, home(r, S)); n += 1
        write(a.out, '%s/search/index.html' % code, search_page(r)); n += 1
        write(a.out, '%s/settings/index.html' % code, settings_page(r, S)); n += 1
        write(a.out, '%s/about/index.html' % code, about_page(r, S)); n += 1
        for sec in ('samhita', 'brahmanam', 'aranyakam', 'kathakam', 'suktani'):
            if code == 'ta' and sec != 'suktani':
                continue
            write(a.out, '%s/%s/index.html' % (code, sec), section_index(r, S, sec)); n += 1
        for sec, label in (('samhita', 'Saṃhitā'), ('brahmanam', 'Brāhmaṇa'), ('kathakam', 'Kāṭhaka'), ('aranyakam', 'Āraṇyaka'), ('mantra', 'Sūktas & mantras')):
            for p in S[sec]:
                if code == 'ta' and not getattr(p, 'tamil', False):
                    continue
                secpath = 'suktani' if sec == 'mantra' else sec
                crumbs = None
                write(a.out, '%s/%s/index.html' % (code, p.path), r.text_page(p, crumbs, source_file(p))); n += 1
                # the same text with parasavarna at anusvara junctions, swapped in by reader.js
                r.jn = True
                write(a.out, '%s/%s/ps.html' % (code, p.path), r.blocks(p))
                r.jn = False
                if getattr(p, 'has_pada', False) and code != 'ta':
                    write(a.out, '%s/%s/pada.html' % (code, p.path), r.pada_blocks(p, padas))
                    write(a.out, '%s/%s/pada/index.html' % (code, p.path), r.pada_page(p, padas)); n += 1
    ab_index = abhyasa.write_all(S, a.out, a.base, [c for c in a.scripts.split(',') if c != 'ta'])
    for code in a.scripts.split(','):
        if code == 'ta':
            continue
        write(a.out, '%s/abhyasa/index.html' % code, abhyasa_page(R(a.base, code, has_tamil), ab_index)); n += 1
    write(a.out, 'lipi/index.html', lipi_page(a.base)); n += 1
    write(a.out, 'about/lipis/index.html', lipis_page(a.base)); n += 1
    root = home(R(a.base, 'dv', has_tamil), S).replace(
        '<script>window.TT=', '<script>try{var c=localStorage.getItem("tt-script")||{devanagari:"dv",telugu:"te",kannada:"kn",'
        'malayalam:"ml",grantha:"gr",tamil:"tg"}[localStorage.getItem("stotra-script")];if(c&&c!=="dv")location.replace(%s+c+"/")}catch(e){}'
        '</script><link rel="canonical" href="%sdv/"><script>window.TT=' % (json.dumps(a.base), a.base), 1)
    write(a.out, 'index.html', root)
    r404 = R(a.base, 'dv', has_tamil)
    write(a.out, '404.html', r404.page('Not found · Taittirīya', '', '<div class="wrap narrow"><h1 class="s-text">%s</h1>'
          '<p class="lede s-text"><a href="%sdv/">%s</a> · <a href="%sdv/search/">%s</a></p></div>'
          % (r404.t('पुटं न लब्धम्'), a.base, r404.t('तैत्तिरीयम्'), a.base, r404.t('अन्वेषणम्'))))
    if not a.no_search:
        search_index(S, a.out, a.base)
    app(a.out, a.base, a.scripts.split(','))
    size = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(a.out) for f in fs)
    print('%d pages, %.1f MB, %.0f s' % (n, size / 1e6, time.time() - t0))


if __name__ == '__main__':
    main()
