"""Data for अभ्यासः, the practice page: every pañcāśat as a list of words.

For each division (Saṃhitā kāṇḍa 1–7, Brāhmaṇa aṣṭaka 1–3, Āraṇyaka, Kāṭhaka):

* abhyasa/data/<div>.json, script-independent: the units in reading order,
  each {id, p (page path), a (anuvāka), l (words in the first line: the first
  pāda of a verse, else 6), t (words, Devanagari without svaras,
  used for matching: unique openings, repeated runs)};
* abhyasa/<code>/<div>.json: the same words for display in that script
  (HTML, with svaras), aligned word for word with t.

The browser does the rest (abhyasa.js): it loads the divisions a reader picks,
finds the shortest unique opening of each unit and the runs of words that
recur in other units, and makes the questions.
"""
import json, os, re
from .lipi import to, plain
from .junction import join_consonants
from .render import R, to_deva

PUNCT = re.compile(r'[।॥\-–—\(\)\[\]०-९0-9,.;:!?]')


def match_form(tok):
    """A word as compared: no svaras, no punctuation, no numbers."""
    return PUNCT.sub('', plain(tok)).strip()


def unit_tokens(item):
    """Words of a paragraph; a word that is only punctuation (॥, a number)
    is joined to the word before it, so every word has a match form."""
    words = join_consonants(' '.join(''.join(t for _, t in l) for l in item['lines'])).split()
    out = []
    for w in words:
        if not match_form(w) and out:
            out[-1] += ' ' + w
        elif match_form(w):
            out.append(w)
    return out


def divisions(S):
    """[(div, label (Devanagari), section, [pages])]"""
    divs = []
    for k in range(1, 8):
        divs.append(('ts%d' % k, 'संहिता · काण्डम् %s' % to_deva(k), 'samhita', [p for p in S['samhita'] if p.parts[0] == k]))
    for k in range(1, 4):
        divs.append(('tb%d' % k, 'ब्राह्मणम् · अष्टकम् %s' % to_deva(k), 'brahmanam', [p for p in S['brahmanam'] if p.parts[0] == k]))
    divs.append(('ta', 'आरण्यकम्', 'aranyakam', S['aranyakam']))
    divs.append(('ka', 'काठकम्', 'kathakam', S['kathakam']))
    return divs


def units_of(pages):
    units = []
    for page in pages:
        for a in page.anuvakas():
            if not a.get('n'):
                continue
            k = 0
            for it in a['items']:
                if it['k'] != 'p':
                    continue
                toks = unit_tokens(it)
                if len(toks) < 4:
                    continue
                k += 1
                first = unit_tokens({'lines': it['lines'][:1]})
                fl = len(first) if len(it['lines']) > 1 and 3 <= len(first) <= 12 else min(6, len(toks) - 1)
                uid = it.get('ref') or '%s.%d.%d' % ('.'.join(str(x) for x in page.parts), a['n'], k)
                units.append({'id': uid, 'p': page.path, 'a': a['n'], 'l': fl, 'dev': toks})
    return units


def write_all(S, out, base, codes):
    """Writes the data files; returns the picker index (per division: its
    prasnas with their anuvaka counts)."""
    index = []
    for div, label, sec, pages in divisions(S):
        units = units_of(pages)
        os.makedirs(os.path.join(out, 'abhyasa', 'data'), exist_ok=True)
        with open(os.path.join(out, 'abhyasa', 'data', div + '.json'), 'w', encoding='utf-8') as f:
            json.dump({'div': div, 'units': [{'id': u['id'], 'p': u['p'], 'a': u['a'], 'l': u['l'],
                                              't': [match_form(w) for w in u['dev']]} for u in units]},
                      f, ensure_ascii=False, separators=(',', ':'))
        for code in codes:
            r = R(base, code)
            os.makedirs(os.path.join(out, 'abhyasa', code), exist_ok=True)
            with open(os.path.join(out, 'abhyasa', code, div + '.json'), 'w', encoding='utf-8') as f:
                json.dump([[r.t_text(w) for w in u['dev']] for u in units], f, ensure_ascii=False, separators=(',', ':'))
        prasnas = []
        for page in pages:
            prasnas.append({'path': page.path, 'n': page.parts[-1], 'title': page.title,
                            'anu': sum(1 for a in page.anuvakas() if a.get('n'))})
        index.append({'div': div, 'label': label, 'sec': sec, 'prasnas': prasnas, 'units': len(units)})
    return index
