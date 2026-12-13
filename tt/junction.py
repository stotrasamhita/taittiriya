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


# A word ending in a consonant (virāma, with any svaras after it) before a word beginning
# with one is written joined in the saṃhitā (अतिष्ठ॒त्ते॑, यो᳚ऽस्मान्द्वेष्टि). The .tex sometimes
# leaves a space there for TeX's line breaking (अतिष्ठ॒त् ते॑): the reading text closes it up,
# always (the editor, 2026-12-12). A future setting could part every such junction instead.
CONS_SPACE = re.compile('([क-ह]्[' + MARKS + ']*)[  ]+(?=[क-ह])')


# Pairs the .tex keeps apart on purpose, so the join leaves them (the editor, 2026-12-13). Counted
# over the Saṃhitā against its pada, spaced / joined: न् य 162/0, न् व 63/8, न् ह 28/1, द् घ 16/0
# (द्घ reads badly in most fonts), ङ् + any 13/3. Every other pair is mostly joined (त् त 168/513,
# त् प 46/504, न् प 28/159 ...): there the space is TeX's line breaking.
APART = {'न': 'यवह', 'द': 'घ', 'ङ': None}          # None: before any consonant


def join_consonants(text):
    def sub(m):
        last, nxt = m.group(1)[0], text[m.end()]
        if last in APART and (APART[last] is None or nxt in APART[last]):
            return m.group(0)
        return m.group(1)
    return CONS_SPACE.sub(sub, text)
