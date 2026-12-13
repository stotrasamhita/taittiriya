"""Display options: anusvāra junctions (tt/junction.py)."""
import os, unittest
from tt.junction import parasavarna as P, join_consonants as JC
from tt.lipi import to

# what the conversion must give, and what it must leave alone
CASES = [
    ('तेषां॒ तद्भा॑ग॒धेयं॒', 'तेषा॒न्तद्भा॑ग॒धेयं॒'),
    ('सं भ॑रति', 'सम्भ॑रति'),
    ('यं कामं॑ का॒मय॑ते॒', 'यङ्काम॑ङ्का॒मय॑ते॒'),
    ('ए॒वं वेद', 'ए॒वव्ँवेद'),
    ('इ॒मं य॒ज्ञं', 'इ॒मय्ँय॒ज्ञं'),
    ('तं लो॒कं', 'तल्ँलो॒कं'),
    ('व्र॒जं ग॑च्छ', 'व्र॒जङ्ग॑च्छ'),
    ('यं द्वि॒ष्मः', 'यन्द्वि॒ष्मः'),
    ('तं मा', 'तम्मा'),
    ('तं नय', 'तन्नय'),
]
SAME = ['संव॑थ्स॒रः', 'तꣳ सर्वं॑', 'अ॒हꣳ हि', 'तं॒ ॥', 'स॒त्यं॑ ऋ॒तम्', 'वयꣳ स्या॑म', 'यं॒ शं']


# a space after a word-final consonant is closed up; nothing else moves
JOIN = [
    ('प॒क्रम्या॑तिष्ठ॒त् ते॑ऽमन्यन्त', 'प॒क्रम्या॑तिष्ठ॒त्ते॑ऽमन्यन्त'),
    ('यो᳚ऽस्मान् द्वेष्टि', 'यो᳚ऽस्मान्द्वेष्टि'),
    ('ग॒च्छन् दे॒वान्', 'ग॒च्छन्दे॒वान्'),
    ('त्रि॒ष्टुप् त्वा॒', 'त्रि॒ष्टुप्त्वा॒'),
    ('ब्रह्मा(३)न् त्वꣳ', 'ब्रह्मा(३)न्त्वꣳ'),
]
JOIN_SAME = ['तद् घृ॒तम्', 'परा॒ङ्॒ विष्व॑ङ्', 'ए॒तान् होमा॑न्', 'अ॒स्मान् विश्वा', 'वि॒द्वान् येभि॑', 'स्का॒न्॒ वस॑', 'तेषां॒ तद्भा॑ग॒धेयं॒', 'वि॒राड् ॥', 'अ॒स्मान् ऋ॒षयः', 'वा॒क् (३)', 'त॒त् इति']


class Junction(unittest.TestCase):
    def test_join(self):
        for a, b in JOIN:
            self.assertEqual(JC(a), b, a)
        for a in JOIN_SAME:
            self.assertEqual(JC(a), a, a)

    def test_cases(self):
        for a, b in CASES:
            self.assertEqual(P(a), b, a)

    def test_same(self):
        for a in SAME:
            self.assertEqual(P(a), a, a)

    def test_fonts(self):
        """The joined forms shape cleanly in the self-hosted fonts."""
        try:
            from tests.test_fonts import shape, FONTS
            import uharfbuzz  # noqa
        except ImportError:
            self.skipTest('uharfbuzz')
        text = ' '.join(b for _, b in CASES)
        for file, code in (('NotoSerifGrantha.woff2', 'gr'), ('AgastyaSerifVedic.woff2', 'tg')):
            self.assertEqual(shape(os.path.join(FONTS, file), to(code, text)), (0, 0), file)


if __name__ == '__main__':
    unittest.main()
