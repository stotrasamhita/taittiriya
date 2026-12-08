"""Display options: anusvāra junctions (tt/junction.py)."""
import os, unittest
from tt.junction import parasavarna as P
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


class Junction(unittest.TestCase):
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
