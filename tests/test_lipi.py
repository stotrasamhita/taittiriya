"""Golden transliterations: every Vedic hard case, in every script.

Run: python3 -m unittest discover tests"""
import unittest
from tt.lipi import to, plain

# ꣳ with svara, ꣴ, dirgha svarita, svara after visarga, र्‌ह, avagraha, ॐ
HARD = 'ॐ पुरु॑ष ए॒वेदꣳ सर्वम्᳚। अतो॒ ज्यायाꣴ॑श्च॒ पूरु॑षः। बर्‌हि॒षा सो᳚ऽग्नये॑ प्रत्यु॑ष्ट॒ꣳ॒ रक्षः॑॥'

GOLD = {
    'dv': HARD,
    'te': 'ఓం పురు॑ష ఏ॒వేదꣳ సర్వమ్᳚। అతో॒ జ్యాయాꣴ॑శ్చ॒ పూరు॑షః। బర్‌హి॒షా సో᳚ఽగ్నయే॑ ప్రత్యు॑ష్ట॒ꣳ॒ రక్షః॑॥',
    'kn': 'ಓಂ ಪುರು॑ಷ ಏ॒ವೇದꣳ ಸರ್ವಮ್᳚। ಅತೋ॒ ಜ್ಯಾಯಾꣴ॑ಶ್ಚ॒ ಪೂರು॑ಷಃ। ಬರ್‌ಹಿ॒ಷಾ ಸೋ᳚ಽಗ್ನಯೇ॑ ಪ್ರತ್ಯು॑ಷ್ಟ॒ꣳ॒ ರಕ್ಷಃ॑॥',
    'ml': 'ഓം പുരു॑ഷ ഏ॒വേദꣳ സര്വമ്᳚। അതോ॒ ജ്യായാꣴ॑ശ്ച॒ പൂരു॑ഷഃ। ബര്‌ഹി॒ഷാ സോ᳚ഽഗ്നയേ॑ പ്രത്യു॑ഷ്ട॒ꣳ॒ രക്ഷഃ॑॥',
    'tg': 'ഓം പുരു॑ഷ ഏ॒വേദꣳ സര്വമ്᳚। അതോ॒ ജ്യായാꣴ॑ശ്ച॒ പൂരു॑ഷഃ। ബര്‌ഹി॒ഷാ സോ᳚ഽഗ്നയേ॑ പ്രത്യു॑ഷ്ട॒ꣳ॒ രക്ഷഃ॑॥',
    # svarita = candra above, dirgha svarita = single stroke, Grantha Vedic anusvaras
    'gr': '𑍐 𑌪𑍁𑌰𑍁᳴𑌷 𑌏॒𑌵𑍇𑌦𑍞 𑌸𑌰𑍍𑌵𑌮𑍍॑। 𑌅𑌤𑍋॒ 𑌜𑍍𑌯𑌾𑌯𑌾𑍟᳴𑌶𑍍𑌚॒ 𑌪𑍂𑌰𑍁᳴𑌷𑌃। 𑌬𑌰𑍍‌𑌹𑌿॒𑌷𑌾 𑌸𑍋॑𑌽𑌗𑍍𑌨𑌯𑍇᳴ 𑌪𑍍𑌰𑌤𑍍𑌯𑍁᳴𑌷𑍍𑌟॒𑍞॒ 𑌰𑌕𑍍𑌷᳴𑌃॥',
}


class Lipi(unittest.TestCase):
    def test_gold(self):
        for code, want in GOLD.items():
            self.assertEqual(to(code, HARD), want, code)

    def test_tamil(self):
        t = to('ta', 'दे॒वो वः॑ भ॒द्रं कर्णे॑भिः स्थि॒रैः ॐ ऋ॒तम्')
        self.assertIn('ௐ', t)
        self.assertIn('தே॒³வோ', t)      # svara on the letter, then the digit
        self.assertIn('வ॑ஃ', t)         # svara before the visarga
        self.assertIn('ஸ்தி॒²ரை', t)    # digit after the vowel sign
        self.assertIn('ப॒⁴த்³ரம்', t)   # anusvara printed plain, no ²
        self.assertNotIn('ரு²', to('ta', 'ऋ॒तम्'))

    def test_grantha_visarga_and_akshara(self):
        from tt.lipi import GR_AKSHARA
        self.assertTrue(to('gr', 'वः॑').endswith('\u1cf4\U00011303'))   # svara before the visarga
        m = GR_AKSHARA.search(to('gr', 'श्रेष्ठ॑'))
        self.assertEqual(m.group(1), to('gr', 'ष्ठ'))                  # the whole conjunct
        m = GR_AKSHARA.search(to('gr', 'त्वा॑'))
        self.assertEqual((m.group(1), m.group(2)), (to('gr', 'त्व'), to('gr', 'ा')))

    def test_every_mark_survives(self):
        for code in ('te', 'kn', 'ml', 'tg', 'ta'):
            out = to(code, HARD)
            for m in '॒॑᳚':
                self.assertEqual(out.count(m), HARD.count(m), (code, m))

    def test_plain(self):
        self.assertEqual(plain(to('gr', 'पुरु॑ष ए॒व सर्वम्᳚')), plain(to('gr', 'पुरुष एव सर्वम्')))


if __name__ == '__main__':
    unittest.main()
