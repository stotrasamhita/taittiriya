"""The self-hosted fonts must shape every hard case with no dotted circle and
no missing glyph. Needs uharfbuzz."""
import io, os, unittest
from fontTools.ttLib import TTFont
from tt.lipi import to
from tests.test_lipi import HARD

FONTS = os.path.join(os.path.dirname(__file__), '..', 'static', 'fonts')


def shape(path, text):
    import uharfbuzz as hb
    f = TTFont(path)
    f.flavor = None
    buf = io.BytesIO()
    f.save(buf)
    font = hb.Font(hb.Face(buf.getvalue()))
    b = hb.Buffer()
    b.add_str(text)
    b.guess_segment_properties()
    hb.shape(font, b)
    dotted = f.getBestCmap().get(0x25CC)
    dotted = f.getGlyphID(dotted) if dotted else -1
    gids = [i.codepoint for i in b.glyph_infos]
    return gids.count(0), gids.count(dotted)


class Fonts(unittest.TestCase):
    def check(self, file, code):
        # spacing characters that come from the Latin fallback face are left out:
        # no svara attaches to them (lipi.py puts it on the letter first)
        text = to(code, HARD)
        for c in '॥।()²³⁴':
            text = text.replace(c, '')
        notdef, dotted = shape(os.path.join(FONTS, file), text)
        self.assertEqual((notdef, dotted), (0, 0), file)

    def test_tamil(self):
        self.check('VedicTamilSerif.woff2', 'ta')

    def test_grantha(self):
        # plain (uncentred) Grantha as R.t gives it: an anudatta goes after the visarga,
        # र् with an anudatta, and र् kept apart by ZWNJ (र्\mbox{}ह)
        from tt.render import R
        text = R('/', 'gr').t(HARD + ' शान्ति॒ः त॒पः॒ ब॒र्॒हिः वर्‌षि॑ष्ठ')
        for c in '॥।()':
            text = text.replace(c, '')
        notdef, dotted = shape(os.path.join(FONTS, 'NotoSerifGrantha.woff2'), text)
        self.assertEqual((notdef, dotted), (0, 0))

    def test_tamil_grantha(self):
        self.check('AgastyaSerifVedic.woff2', 'tg')


if __name__ == '__main__':
    unittest.main()
