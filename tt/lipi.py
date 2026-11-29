"""Devanagari -> the site's scripts, keeping every Vedic mark.

Plain Sanscript copies the svara marks into every script unchanged. That is
right for Telugu, Kannada and Malayalam, but not for:

* Grantha, whose Yajurveda books mark the svarita with a candra above
  (U+1CF4), the dirgha svarita with a single stroke (U+0951) and the Vedic
  anusvaras with Grantha's own letters (U+1135E/F);
* Tamil (superscript digits for the sounds Tamil lacks), where the svara must
  sit on the letter, before the digit, and the digit after the vowel sign;
* Tamil-Grantha, which is written in Malayalam code points and drawn as
  Tamil + Grantha letters by the Agastya Serif font.
"""
import re
from indic_transliteration import sanscript

SV = {'॑': '', '॒': '', '᳚': ''}
BACK = {'': '॑', '': '॒', '': '᳚'}
BACK_GRANTHA = {'': '᳴', '': '॒', '': '॑'}
MARKS = '[-]'
SVARA_RE = re.compile('[॒॑᳚᳴]')

# code -> (Sanscript scheme, name in its own script, English name, html lang)
SCRIPTS = {
    'dv': (None, 'देवनागरी', 'Devanagari', 'sa'),
    'te': ('telugu', 'తెలుగు', 'Telugu', 'sa-Telu'),
    'kn': ('kannada', 'ಕನ್ನಡ', 'Kannada', 'sa-Knda'),
    'ml': ('malayalam', 'മലയാളം', 'Malayalam', 'sa-Mlym'),
    'gr': ('grantha', '𑌗𑍍𑌰𑌨𑍍𑌥', 'Grantha', 'sa-Gran'),
    'tg': ('malayalam', 'தமிழ்+க்ரந்தம்', 'Tamil-Grantha', 'sa-x-tamilgrantha'),
    'ta': ('tamil_superscripted', 'தமிழ்', 'Tamil', 'sa-Taml'),
}
ORDER = ['dv', 'te', 'kn', 'ml', 'gr', 'tg', 'ta']
# What the main site's script picker stores -> our code. A reader who chose
# Tamil there is offered the lossless Tamil-Grantha here.
FROM_MAIN = {'devanagari': 'dv', 'telugu': 'te', 'kannada': 'kn', 'malayalam': 'ml',
             'grantha': 'gr', 'tamil': 'tg', 'iast': 'dv'}

_cache = {}


def to(code, dev):
    if code == 'dv' or not dev:
        return dev
    key = (code, dev)
    if key in _cache:
        return _cache[key]
    scheme = SCRIPTS[code][0]
    s = ''.join(SV.get(c, c) for c in dev)
    if code == 'gr':
        s = s.replace('ꣴ', '').replace('ꣳ', '')
    if code == 'ta':
        s = s.replace('॥', '').replace('।', '')
    s = sanscript.transliterate(s, sanscript.DEVANAGARI, scheme)
    if code == 'ta':
        # Sanscript marks anusvara (ம்²) and vocalic r/l (ரு²) with ², like an
        # aspirate; Tamil Vedic books print them plain.
        s = re.sub('(ம்|ரு|ரூ|லு|லூ)²', r'\1', s)
        # digit after the vowel sign or virama (த²ி -> தி²), the svara before the
        # digit and before the visarga (so it sits on the letter)
        s = re.sub('([²³⁴])([ா-்ௗ]+)', r'\2\1', s)
        for _ in range(2):
            s = re.sub('([²³⁴]+)(%s+)' % MARKS, r'\2\1', s)
            s = re.sub('(ஃ)(%s+)' % MARKS, r'\2\1', s)
        s = s.replace('', '।').replace('', '॥')
    if code == 'gr':
        s = s.replace('', '\U0001135e').replace('', '\U0001135f')
        # the svara sits on the letter, before the visarga (वः॑ -> 𑌵॑𑌃)
        s = re.sub('(\U00011303)(%s+)' % MARKS, r'\2\1', s)
        table = BACK_GRANTHA
    else:
        table = BACK
    s = re.sub(MARKS, lambda m: table[m.group(0)], s)
    _cache[key] = s
    return s


def plain(text):
    """Text without svaras, for search."""
    return SVARA_RE.sub('', text).replace('‌', '')


# A Grantha akshara carrying svaras: the consonant cluster (or vowel / Vedic
# anusvara), its vowel signs, then the marks. render.py centres the marks over
# the cluster instead of leaving them on its last glyph.
GR_CONS = '[\U00011315-\U00011339]\U0001133c?'
GR_AKSHARA = re.compile(
    '((?:%s(?:\U0001134d\u200c?%s)*|[\U00011305-\U00011314\U0001135e\U0001135f]))'
    '([\U0001133e-\U0001134c\U00011357\U00011362\U00011363\U00011300-\U00011302]*)'
    '([\u0951\u0952\u1cf4]+)(\U00011303?)' % (GR_CONS, GR_CONS))
