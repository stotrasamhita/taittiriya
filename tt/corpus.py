"""The catalogue of the site and the page model built from the TeX events."""
import sys, os, re
from .tex import scan, deva_to_int

PDF = 'https://github.com/stotrasamhita/vedamantra-book/raw/master/'

# Sukta and mantra pages: slug, file, English name, group, where it stands in the sakha.
MANTRAS = [
    # group: suktas (the mantra book's own order)
    ('laghu-nyasa', 'LaghuNyasah', 'Laghu Nyāsa', 'sukta', ''),
    ('rudra-prashna', 'RudraPrashnah', 'Rudra Praśna (Śrī Rudram)', 'sukta', 'TS 4.5'),
    ('chamaka-prashna', 'ChamakaPrashnah', 'Camaka Praśna', 'sukta', 'TS 4.7'),
    ('purusha-suktam', 'PurushaSuktam', 'Puruṣa Sūktam', 'sukta', 'TA 3.12–13'),
    ('narayana-suktam', 'NarayanaSuktam', 'Nārāyaṇa Sūktam', 'sukta', 'TA 10'),
    ('vishnu-suktam', 'VishnuSuktam', 'Viṣṇu Sūktam', 'sukta', ''),
    ('bhu-suktam', 'BhuSuktam', 'Bhū Sūktam', 'sukta', ''),
    ('durga-suktam', 'DurgaSuktam', 'Durgā Sūktam', 'sukta', 'TA 10'),
    ('shri-suktam', 'ShriSuktam', 'Śrī Sūktam', 'sukta', 'khila'),
    ('medha-suktam', 'MedhaSuktam', 'Medhā Sūktam', 'sukta', 'TA 10'),
    ('rudra-suktam', 'RudraSuktam', 'Rudra Sūktam', 'sukta', ''),
    ('varuna-suktam', 'VarunaSuktam', 'Varuṇa Sūktam', 'sukta', ''),
    ('brahma-suktam', 'BrahmaSuktam', 'Brahma Sūktam', 'sukta', ''),
    ('bhagya-suktam', 'BhagyaSuktam', 'Bhāgya Sūktam', 'sukta', ''),
    ('pavamana-suktam', 'PavamanaSuktam', 'Pavamāna Sūktam', 'sukta', ''),
    ('ayushya-suktam', 'AyushyaSuktam', 'Āyuṣya Sūktam', 'sukta', ''),
    ('navagraha-suktam', 'NavagrahaSuktam', 'Navagraha Sūktam', 'sukta', ''),
    ('nakshatra-suktam', 'NakshatraSuktam', 'Nakṣatra Sūktam', 'sukta', 'TB 3.1'),
    ('ganapati-atharvashirsham', 'Ganapatyatharvashirsham', 'Gaṇapati Atharvaśīrṣam', 'sukta', ''),
    ('mrtyunjaya-japa', 'MrtyunjayaJapaMantrah', 'Mṛtyuñjaya Japa Mantras', 'sukta', ''),
    ('maha-nyasa', 'MahaNyasah', 'Mahā Nyāsa', 'sukta', ''),
    ('rudra-pada-patha', 'RudraPadaPatha', 'Rudra Pada-pāṭha', 'sukta', 'TS 4.5'),
    ('mantra-pushpam', 'MantraPushpam', 'Mantra Puṣpam', 'sukta', 'TA 1.22'),
    ('dasha-shantayah', 'DashaShantayah', 'Daśa Śāntayaḥ', 'sukta', ''),
    ('aghamarshana-suktam', 'AghamarshanaSuktam', 'Aghamarṣaṇa Sūktam', 'sukta', ''),
    ('trisuparna', 'TrisuparnaMantrah', 'Trisuparṇa Mantras', 'sukta', 'TA 10'),
    ('ghosha-shanti', 'GhoshaShanti', 'Ghoṣa Śānti', 'sukta', ''),
    ('shanti-panchakam', 'ShantiPanchakam', 'Śānti Pañcakam', 'sukta', ''),
    ('udaka-shanti', 'UdakaShanti', 'Udaka Śānti', 'sukta', ''),
    # group: daily rites
    ('sandhyavandanam', 'Sandhyavandanam', 'Sandhyāvandanam', 'nitya', ''),
    ('sandhyavandana-mantrah', 'SandhyavandanaMantrah', 'Sandhyāvandana Mantras', 'nitya', ''),
    ('sandhyopasthana-mantrah', 'SandhyopasthanaMantrah', 'Sandhyopasthāna Mantras', 'nitya', ''),
    ('sandhyavandana-prayoga', 'SandhyavandanaPrayoga', 'Sandhyāvandana Prayoga', 'nitya', ''),
    ('brahmayajna', 'Brahmayajna', 'Brahmayajña', 'nitya', ''),
    ('aupasanam', 'Aupasanam', 'Aupāsanam', 'nitya', ''),
    ('samidadhanam', 'Samidadhanam', 'Samidādhānam', 'nitya', ''),
    ('vaishvadeva', 'VaishvadevaMantrah', 'Vaiśvadeva Mantras', 'nitya', ''),
    ('yajur-upakarma', 'YajurUpakarma', 'Yajur Upākarma', 'nitya', ''),
    # group: homas and other rites
    ('jayadi-homa', 'JayadiHomah', 'Jayādi Homa', 'homa', ''),
    ('kushmanda-homa', 'KushmandaHomaMantrah', 'Kūṣmāṇḍa Homa Mantras', 'homa', ''),
    ('mrtyunjaya-homa', 'MrtyunjayaHomaMantrah', 'Mṛtyuñjaya Homa Mantras', 'homa', ''),
    ('pratisara-bandhana', 'PratisaraBandhanaMantrah', 'Pratisara Bandhana Mantras', 'homa', ''),
    ('ashirvada', 'AshirvadaMantrah', 'Āśīrvāda Mantras', 'homa', ''),
    ('abhishravana', 'AbhishravanaMantrah', 'Abhiśravaṇa Mantras', 'homa', ''),
    ('kriminashana', 'KriminashanaMantrah', 'Krimināśana Mantras', 'homa', ''),
    ('shiva-puja', 'shiva-puja-with-basic-mahanyasa', 'Śiva Pūjā with Mahānyāsa', 'homa', ''),
]
GROUPS = [('sukta', 'Sūktas and praśnas'), ('nitya', 'Daily rites'), ('homa', 'Homas and other rites')]
# Plain Tamil is offered for these three only; the rest is in Tamil-Grantha.
TAMIL = {'rudra-prashna', 'chamaka-prashna', 'purusha-suktam'}

ARANYAKA = [  # file, praśna numbers it holds, name
    ('ArunaPrashnah', [1], 'Aruṇa Praśna'),
    ('SahaVai', [2], 'Saha vai'),
    ('Chittissruk', [3], 'Cittiḥ sruk'),
    ('NamoVache', [4], 'Namo vāce'),
    ('DevaVai', [5], 'Devā vai'),
    ('PareyuvaMsam', [6], 'Pareyuvāṃsam'),
    ('Taittiriyopanishat', [7, 8, 9], 'Taittirīya Upaniṣad'),
    ('Mahanarayanopanishat', [10], 'Mahānārāyaṇa Upaniṣad'),
]
VALLI = {7: 'Śīkṣā Vallī', 8: 'Brahmānanda Vallī', 9: 'Bhṛgu Vallī'}
KATHAKA = ['Sāvitra-cayana', 'Nāciketa-cayana', 'Cāturhotra-cayana']


class Page:
    def __init__(self, section, parts, title, en, pdf='', note=''):
        self.section, self.parts, self.title, self.en, self.pdf, self.note = section, parts, title, en, pdf, note
        self.sub = ''          # the book's own heading line (\dnsub before the text)
        self.blocks = []       # see Builder
        self.cite = ''         # where in the sakha (suktas)
        self.prev = self.next = None
        self.tex = ''          # the source file in vedamantra-book

    @property
    def path(self):
        return '/'.join([self.section] + [str(p) for p in self.parts])

    def anuvakas(self):
        return [b for b in self.blocks if b['k'] == 'anu']


PNUM = re.compile(r'\s*\(([०-९]+)\)\s*$')


class Builder:
    """Events -> blocks. A page's blocks are headings and anuvaka groups; a group
    holds paragraphs (lists of lines; a line is a list of (tag, text) runs),
    verses, notes, and closes with the anuvaka-end summary."""

    def __init__(self, page, ts_refs=False):
        self.page, self.ts_refs = page, ts_refs
        self.anu = None
        self.n = 0
        self.par, self.line, self.tags = [], [], []
        self.ref = None

    def group(self):
        if self.anu is None:
            self.n += 1
            self.anu = {'k': 'anu', 'n': self.n, 'ref': None, 'items': []}
            self.page.blocks.append(self.anu)
        return self.anu

    def end_line(self):
        if any(t.strip() for _, t in self.line):
            self.par.append(self.line)
        self.line = []

    def end_par(self):
        self.end_line()
        if self.par:
            item = {'k': 'p', 'lines': self.par, 'ref': self.ref, 'num': None}
            last = self.par[-1]
            tag, txt = last[-1]
            m = PNUM.search(txt)
            if m:
                item['num'] = deva_to_int(m.group(1))
                last[-1] = (tag, txt[:m.start()].rstrip())
            self.group()['items'].append(item)
            self.ref = None
        self.par = []

    def feed(self, ev):
        k = ev['k']
        if k == 't':
            t = ev['t']
            if not self.line:
                t = t.lstrip()
            if t:
                self.line.append(('/'.join(self.tags), t))
        elif k == 'nl':
            self.end_line()
        elif k == 'par':
            self.end_par()
        elif k == 'open':
            self.tags.append(ev['tag'])
        elif k == 'close':
            if self.tags:
                self.tags.pop()
        elif k == 'ref':
            self.end_par()
            self.ref = ev['ref']
            g = self.group()
            if g['ref'] is None:
                g['ref'] = '.'.join(ev['ref'].split('.')[:3])
        elif k == 'end':
            self.end_par()
            g = self.group()
            g['end'] = ev['t']
            self.anu = None
        elif k == 'pend':
            self.end_par()
            self.close_group()
            self.page.blocks.append({'k': 'pend', 'lines': ev['lines']})
        elif k in ('dnsub', 'uvacha'):
            self.end_par()
            if not self.page.sub and not self.page.blocks:
                self.page.sub = ev['t']
            else:
                self.group()['items'].append({'k': 'h', 't': ev['t']})
        elif k in ('sect', 'chapt'):
            self.end_par()
            self.close_group()
            self.page.blocks.append({'k': 'h', 't': ev['t']})
        elif k == 'verse':
            self.end_par()
            self.group()['items'].append({'k': 'verse', 'lines': [[('', l)] for l in ev['lines'] if l]})
        elif k in ('note', 'cite'):
            self.end_par()
            self.group()['items'].append({'k': 'note', 't': ev['t']})
        elif k == 'center':
            self.end_par()
            txt = ''.join(e.get('t', ' ') for e in ev['ev'] if e['k'] in ('t', 'nl')).strip()
            if txt:
                self.group()['items'].append({'k': 'center', 't': txt})
        elif k == 'orn':
            self.end_par()
            self.group()['items'].append({'k': 'orn'})
        elif k in ('item', 'list', 'endlist'):
            self.end_par()

    def close_group(self):
        """An open group without an anuvaka end (a prelude or a whole sukta)."""
        if self.anu is not None and 'end' not in self.anu:
            self.anu['open'] = True
        self.anu = None

    def finish(self):
        self.end_par()
        self.close_group()
        self.page.blocks = [b for b in self.page.blocks if b['k'] != 'anu' or b['items'] or b.get('end')]
        n = 0
        for b in self.page.blocks:
            if b['k'] == 'anu':
                if 'end' in b:
                    n += 1
                    b['n'] = n
                else:
                    b['n'] = None
        # A page whose only group never ended is not divided into anuvakas.
        anus = self.page.anuvakas()
        if len(anus) == 1 and 'end' not in anus[0]:
            anus[0]['plain'] = True


def ends_from_numbers(evs):
    """A praśna with no \\anuvakamend (Brahmānanda and Bhṛgu Vallī) closes each
    anuvāka with ॥N॥\\ip instead: read those as the anuvāka ends."""
    if any(e['k'] == 'end' for e in evs):
        return evs
    out = []
    for e in evs:
        if e['k'] == 'ip':
            prev = next((x for x in reversed(out) if x['k'] == 't' and x['t'].strip()), None)
            if prev and re.search(r'॥\s*[०-९]+\s*॥\s*$', prev['t']):
                out.append({'k': 'end', 't': ''})
                continue
        out.append(e)
    return out


def split(events, level):
    """Split events at \\chapt / \\sect. Returns [(chapt, sect, events)]."""
    out, chapt, cur = [], None, None
    for e in events:
        if e['k'] == 'chapt':
            chapt = e['t']
            continue
        if e['k'] == 'sect' and level == 'sect':
            cur = [chapt, e['t'], []]
            out.append(cur)
            continue
        if cur is None:
            cur = [chapt, None, []]
            out.append(cur)
        cur[2].append(e)
    return [c for c in out if c[1] is not None or any(e['k'] == 't' and e['t'].strip() for e in c[2])]


def build_page(page, events, ts_refs=False):
    b = Builder(page, ts_refs)
    for e in events:
        b.feed(e)
    b.finish()
    return page


def load(src):
    """All pages, by section, from a vedamantra-book checkout."""
    rd = lambda p: open(os.path.join(src, p), encoding='utf-8').read()
    unknown = {}
    def ev(p):
        e, u = scan(rd(p))
        if u:
            unknown[p] = dict(u)
        return e
    S = {'samhita': [], 'brahmanam': [], 'kathakam': [], 'aranyakam': [], 'mantra': []}

    kanda = 0; prev_chapt = None; p = 0
    for chapt, sect, evs in split(ev('kandas/TaittiriyaSamhita-Kandas.tex'), 'sect'):
        if chapt != prev_chapt:
            kanda += 1; p = 0; prev_chapt = chapt
        p += 1
        pg = Page('samhita', [kanda, p], sect, 'Saṃhitā %d.%d' % (kanda, p),
                  pdf=PDF + 'kandas-kindle-pdf/TaittiriyaSamhita-%d-%d.pdf' % (kanda, p))
        pg.tex = 'kandas/TaittiriyaSamhita-Kandas.tex'
        S['samhita'].append(build_page(pg, evs, True))
    # the pada form of pañcāśat ends that fall mid-sentence (a display option)
    try:
        from .pancasat import pada_forms
        stats, left = pada_forms(src, S['samhita'])
        print('pañcāśat ends: %d in pada form, %d left in saṃhitā form' % (stats['done'], stats['left']), file=sys.stderr)
    except Exception as ex:     # the pada tools changed: build without the option
        print('pañcāśat ends: not computed (%r)' % ex, file=sys.stderr)

    ashtaka = 0; prev_chapt = None
    for chapt, sect, evs in split(ev('ashtakas/TaittiriyaBrahmanam-Ashtakams.tex'), 'sect'):
        if chapt != prev_chapt:
            ashtaka += 1; p = 0; prev_chapt = chapt
        p += 1
        pg = Page('brahmanam', [ashtaka, p], sect, 'Brāhmaṇa %d.%d' % (ashtaka, p),
                  pdf=PDF + 'ashtakas-pdf/TaittiriyaBrahmanam-%d-%d.pdf' % (ashtaka, p))
        pg.tex = 'ashtakas/TaittiriyaBrahmanam-Ashtakams.tex'
        S['brahmanam'].append(build_page(pg, evs, True))

    for i, (chapt, sect, evs) in enumerate(split(ev('aranyakas/Kathaka.tex'), 'sect'), 1):
        pg = Page('kathakam', [i], sect, 'Kāṭhaka %d (TB 3.%d): %s' % (i, 9 + i, KATHAKA[i - 1]),
                  pdf=PDF + 'aranyakas-pdf/Kathaka.pdf')
        pg.tex = 'aranyakas/Kathaka.tex'
        S['kathakam'].append(build_page(pg, evs))

    for fname, nums, name in ARANYAKA:
        parts = split(ev('aranyakas/%s.tex' % fname), 'sect')
        for n, (chapt, sect, evs) in zip(nums, parts):
            evs = ends_from_numbers(evs)
            en = 'Āraṇyaka %d: %s' % (n, VALLI.get(n, name))
            pg = Page('aranyakam', [n], sect, en, pdf=PDF + 'aranyakas-pdf/%s.pdf' % fname)
            pg.tex = 'aranyakas/%s.tex' % fname
            S['aranyakam'].append(build_page(pg, evs))

    for slug, fname, en, grp, cite in MANTRAS:
        path = 'mantras/%s.tex' % fname
        if not os.path.exists(os.path.join(src, path)):
            continue
        evs = ev(path)
        title = next((e['t'] for e in evs if e['k'] in ('chapt', 'sect')), en)
        # the page title is the first heading; don't repeat it in the text
        for i, e in enumerate(evs):
            if e['k'] in ('chapt', 'sect') and e['t'] == title:
                del evs[i]
                break
        pg = Page('suktani', [slug], title, en, pdf=PDF + 'mantras-pdf/%s.pdf' % fname)
        pg.group, pg.cite, pg.tamil, pg.tex = grp, cite, slug in TAMIL, path
        S['mantra'].append(build_page(pg, evs))

    order = S['samhita'] + S['brahmanam'] + S['kathakam'] + S['aranyakam']
    for a, b in zip(order, order[1:]):
        if a.section == b.section:
            a.next, b.prev = b, a
    for a, b in zip(S['mantra'], S['mantra'][1:]):
        a.next, b.prev = b, a
    return S, unknown
