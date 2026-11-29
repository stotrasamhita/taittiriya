"""Builds the two patched web fonts in static/fonts/. Run by hand after a change;
the outputs are committed. Needs fonttools + brotli, and network access to
fonts.googleapis.com for the Noto sources.

* VedicTamilSerif.woff2: Noto Serif Tamil + the svaras (॑ ॒ ᳚, outlines from Noto
  Serif Telugu) attached to every letter by a new mark-to-base lookup, + ꣳ ꣴ
  (from Noto Serif Devanagari). No Google Tamil font has svaras.
* AgastyaSerifVedic.woff2: Agastya Serif (Vinodh Rajan; Tamil-Grantha drawn on
  Malayalam code points) + ꣴ, which it lacks.

Both are under the SIL Open Font License; the patched fonts are renamed, as it
requires. Keep fonts/src/AgastyaSerif.otf as the source."""
import io, os, re, sys, urllib.request
from fontTools.ttLib import TTFont
from fontTools.otlLib import builder as ob
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.transformPen import TransformPen

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'static', 'fonts')
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36'


def google(family):
    """The woff2 subset of a Google font that holds its own script."""
    req = urllib.request.Request('https://fonts.googleapis.com/css2?family=' + family, headers={'User-Agent': UA})
    css = urllib.request.urlopen(req).read().decode()
    url = re.search(r'url\((https://fonts\.gstatic\.com[^)]+)\)', css).group(1)
    return TTFont(io.BytesIO(urllib.request.urlopen(url).read()))


def add_glyph(font, name, src, src_name, uni, mark=False, scale=1.0, dy=0, adv=None):
    pen = TTGlyphPen(None)
    src.getGlyphSet()[src_name].draw(TransformPen(pen, (scale, 0, 0, scale, 0, dy)))
    g = pen.glyph()
    font.setGlyphOrder(font.getGlyphOrder() + [name])
    font['glyf'][name] = g
    g.recalcBounds(font['glyf'])
    width = round(src['hmtx'][src_name][0] * scale) if adv is None else adv
    font['hmtx'][name] = (width, g.xMin if g.numberOfContours else 0)
    if 'gvar' in font:
        font['gvar'].variations[name] = []
    if 'vmtx' in font:
        font['vmtx'][name] = (font['head'].unitsPerEm, 0)
    for t in font['cmap'].tables:
        if t.isUnicode():
            t.cmap[uni] = name
    if 'GDEF' in font and font['GDEF'].table.GlyphClassDef:
        font['GDEF'].table.GlyphClassDef.classDefs[name] = 3 if mark else 1


def rename(font, family):
    for r in font['name'].names:
        if r.nameID in (1, 16):
            r.string = family
        elif r.nameID == 4:
            r.string = family + ' Regular'
        elif r.nameID == 6:
            r.string = family.replace(' ', '') + '-Regular'
    font.flavor = 'woff2'


def tamil():
    f, te, dv = google('Noto+Serif+Tamil'), google('Noto+Serif+Telugu'), google('Noto+Serif+Devanagari')
    tcm, dcm = te.getBestCmap(), dv.getBestCmap()
    for name, uni in (('udatta', 0x951), ('anudatta', 0x952), ('dsvarita', 0x1CDA)):
        add_glyph(f, name, te, tcm[uni], uni, mark=True)
    for name, uni in (('gum', 0xA8F3), ('ggum', 0xA8F4)):
        add_glyph(f, name, dv, dcm[uni], uni)
    add_glyph(f, 'colonvisarga', te, tcm[0x0C03], 0xA789)
    glyf, cd = f['glyf'], f['GDEF'].table.GlyphClassDef.classDefs
    # Telugu's svaras are drawn left of 0 with zero advance, centred near x=-286.
    marks = {'udatta': (0, ob.buildAnchor(-286, 560)), 'dsvarita': (0, ob.buildAnchor(-286, 560)),
             'anudatta': (1, ob.buildAnchor(-286, -90))}
    bases = {}
    for g in f.getGlyphOrder():
        if cd.get(g, 1) == 3 or g in marks:
            continue
        gl = glyf[g]
        if not gl.numberOfContours:
            continue
        gl.recalcBounds(glyf)
        cx = (gl.xMin + gl.xMax) // 2
        bases[g] = {0: ob.buildAnchor(cx, max(gl.yMax + 50, 600)), 1: ob.buildAnchor(cx, min(gl.yMin - 40, -60))}
    gpos = f['GPOS'].table
    gpos.LookupList.Lookup.append(ob.buildLookup([ob.buildMarkBasePosSubtable(marks, bases, f.getReverseGlyphMap())]))
    gpos.LookupList.LookupCount += 1
    idx = len(gpos.LookupList.Lookup) - 1
    for fr in gpos.FeatureList.FeatureRecord:
        if fr.FeatureTag == 'mark':
            fr.Feature.LookupListIndex.append(idx)
            fr.Feature.LookupCount += 1
    rename(f, 'Vedic Tamil Serif')
    f.save(os.path.join(OUT, 'VedicTamilSerif.woff2'))


def agastya():
    f = TTFont(os.path.join(HERE, 'src', 'AgastyaSerif.otf'))
    dv = google('Noto+Serif+Devanagari')
    dcm, acm = dv.getBestCmap(), f.getBestCmap()
    gs_a, gs_d = f.getGlyphSet(), dv.getGlyphSet()
    from fontTools.pens.boundsPen import BoundsPen
    def box(gs, n):
        p = BoundsPen(gs); gs[n].draw(p); return p.bounds
    a, d = box(gs_a, acm[0xA8F3]), box(gs_d, dcm[0xA8F3])
    scale = (a[3] - a[1]) / (d[3] - d[1])
    dy = a[1] - d[1] * scale
    add_glyph(f, 'ggum', dv, dcm[0xA8F4], 0xA8F4, scale=scale, dy=dy)
    rename(f, 'Agastya Serif Vedic')
    f.save(os.path.join(OUT, 'AgastyaSerifVedic.woff2'))


def grantha():
    """Noto Serif Grantha as one file (unchanged). Google serves it split by
    unicode-range, so the no-break space that carries the centred svaras
    (render.py) would come from another font and the marks would break."""
    f = google('Noto+Serif+Grantha')
    assert 0xA0 in f.getBestCmap() and 0x1CF4 in f.getBestCmap()
    f.flavor = 'woff2'
    f.save(os.path.join(OUT, 'NotoSerifGrantha.woff2'))


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    tamil()
    agastya()
    grantha()
    for n in sorted(os.listdir(OUT)):
        print(n, os.path.getsize(os.path.join(OUT, n)))
