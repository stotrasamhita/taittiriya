"""Anusvāra at word junctions, in two conventions.

vedamantra-book writes a word-final म् before a consonant as anusvāra, with the words
apart (तेषां॒ तद्भा॑ग॒धेयं॒, सं भ॑रति). Many books, Grantha ones above all, write the
nasal of the next consonant instead and join the words (तेषा॒न्तद्भा॑ग॒धेयं॒, सम्भ॑रति),
and before य ल व the nasalised doubled consonant (स॒य्ँयत्, ता॒ल्ँलो॒कान्).

parasavarna(text) turns the first convention into the second. Only junctions between
words change (anusvāra, its svara marks, a space, a consonant); anusvāra inside a word,
before ह श ष स र, and ꣳ ꣴ stay as they are.
"""
import re

MARKS = '॒॑᳚'                   # ॑ ॒ ᳚
NASAL = {}
for row, n in (('कखगघ', 'ङ'), ('चछजझ', 'ञ'), ('टठडढ', 'ण'), ('तथदध', 'न'), ('पफबभ', 'म')):
    for c in row:
        NASAL[c] = n
NASAL.update({'ङ': 'ङ', 'ञ': 'ञ', 'ण': 'ण', 'न': 'न', 'म': 'म'})
ANUNASIKA = set('यलव')

# a vowel sign or letter, then anusvāra, with svaras on either side of it, a space (not a
# line break), and the consonant that begins the next word
JUNCTION = re.compile('([' + MARKS + ']*)ं([' + MARKS + ']*)[  ]+(?=([क-ह]))')


def parasavarna(text):
    def sub(m):
        marks = m.group(1) + m.group(2)
        c = m.group(3)
        if c in NASAL:
            return marks + NASAL[c] + '्'
        if c in ANUNASIKA:
            return marks + c + '्ँ'
        return m.group(0)
    return JUNCTION.sub(sub, text)
