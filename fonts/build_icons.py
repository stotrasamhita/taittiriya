"""The app icons (static/icons/; the favicon is a separate ॐ): तै in Noto Serif Devanagari on the
brand colour, its ink centred in the square. 'any maskable' in the manifest, so the letter
stays well inside the central 80% circle. Run: python3 fonts/build_icons.py"""
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.join(HERE, '..', 'static')
BG, FG = (75, 29, 82), (247, 227, 181)
FONT = '/usr/share/fonts/truetype/noto/NotoSerifDevanagari-Medium.ttf'
TEXT, HEIGHT = 'तै', 0.56          # ink height as a share of the side


def icon(side, scale=4):
    big = side * scale
    f = ImageFont.truetype(FONT, big, layout_engine=ImageFont.Layout.RAQM)
    l, t, r, b = f.getbbox(TEXT)
    glyph = Image.new('L', (r - l + 20, b - t + 20), 0)
    ImageDraw.Draw(glyph).text((10 - l, 10 - t), TEXT, font=f, fill=255)
    glyph = glyph.crop(glyph.getbbox())                 # the ink itself
    k = big * HEIGHT / glyph.height
    glyph = glyph.resize((round(glyph.width * k), round(glyph.height * k)), Image.LANCZOS)
    out = Image.new('RGB', (big, big), BG)
    x, y = (big - glyph.width) // 2, (big - glyph.height) // 2
    out.paste(Image.new('RGB', glyph.size, FG), (x, y), glyph)
    return out.resize((side, side), Image.LANCZOS)


for side, path in ((512, 'icons/icon-512.png'), (192, 'icons/icon-192.png'),
                   (180, 'icons/apple-touch-icon.png')):
    icon(side).save(os.path.join(STATIC, path), optimize=True)
    print(path)
