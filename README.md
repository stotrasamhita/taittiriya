# Taittirīya

The Taittirīya śākhā of the Kṛṣṇa Yajurveda, with svaras, as a website:
**https://stotrasamhita.github.io/taittiriya/**

| Section | Pages | Anuvākas |
|---|---|---|
| Saṃhitā | 7 kāṇḍas, 44 praśnas | 650 |
| Brāhmaṇa | 3 aṣṭakas, 25 praśnas (TB 1.1–3.9) | 290 |
| Kāṭhaka | TB 3.10–3.12 | 30 |
| Āraṇyaka | 10 praśnas, with the Taittirīya and Mahānārāyaṇa Upaniṣads | 230 |
| Sūktas and mantras | 46 pages: sūktas, praśnas, daily rites, homas | |

Every page is built in six scripts: Devanagari, Telugu, Kannada, Malayalam,
Grantha and Tamil-Grantha. Plain Tamil is built for Rudram, Camakam and the
Puruṣa Sūktam only, to encourage the lossless Tamil-Grantha. There is no Latin
(IAST) version. See [Why read Sanskrit in an Indian script](https://stotrasamhita.github.io/about/lipis/).

The text is **not** kept here. It is read from
[vedamantra-book](https://github.com/stotrasamhita/vedamantra-book) at build
time; corrections go there.

## Build

```
pip install -r requirements.txt
python3 build.py --src ../vedamantra-book --out public --base /taittiriya/
python3 -m unittest discover tests
```

A full build takes under a minute and writes about 820 pages. For a local
look, build with `--base /` and serve `public/` (`python3 -m http.server -d public`).
`--no-search` skips the search index.

The GitHub workflow builds and deploys on every push to `main`, daily, and by
hand. In the repo settings, Pages must use **GitHub Actions** as its source.

## How it works

| File | What it does |
|---|---|
| `tt/tex.py` | Scans the vedamantra-book TeX into events: text, line and paragraph breaks, headings, `%1.1.1.1` references, anuvāka ends (`\anuvakamend`), praśna ends, verses, citations. File-local `\newcommand`s are expanded. |
| `tt/corpus.py` | The catalogue (sections, sūkta list, groups, sources) and the page model: anuvākas, pañcāśats with their numbers, closing summaries. |
| `tt/lipi.py` | Devanagari to each script, keeping every Vedic mark. The rules per script are below. |
| `tt/render.py`, `build.py` | The HTML, one tree per script (`/dv/ /te/ /kn/ /ml/ /gr/ /tg/ /ta/`), the section indexes, the scripts page and the search index (Pagefind, built from svara-free text so a search needs no svaras). |
| `tt/pancasat.py` | The pada form of a pañcāśat end that falls mid-sentence, and the start of the next pañcāśat with its word whole, from vedamantra-book's pada TSV and its own `pada/` tools (`sandhi.join` for the junction, `accent.decode/encode` for the svaras). Junctions it cannot align stay in the saṃhitā form; the build prints the count. |
| `tt/junction.py` | Anusvāra between words in the parasavarṇa form (तेषां॒ तद् → तेषा॒न्तद्, सं भ॑रति → सम्भ॑रति, इ॒मं लो॒कम् → इ॒मल्ँलो॒कम्). Tests in `tests/test_junction.py`. |
| `static/` | CSS, the reader script (script picker, settings, go to a reference) and the two patched fonts. |
| `fonts/build_fonts.py` | Makes the patched fonts. Run by hand; the outputs are committed. |

## The app

The site installs as an app (a Progressive Web App): "Install app" in the
masthead on Chrome, Edge and Android; on iPhone and iPad, Share → Add to Home
Screen. It then opens in its own window with its own icon.

It also works offline. Every page read is kept on the device; each section's
contents page (and the home page) has **Read offline** buttons that save a
whole section in the current script (the Saṃhitā is about 3 MB, everything
about 8 MB per script). Pages not saved show a short offline note.

`build.py` writes `manifest.webmanifest`, `sw.js` (from
`static/js/sw.template.js`, versioned by the CSS and JS it serves) and a
`<script>/offline.json` list of pages per section. Pages are fetched network
first, so corrections appear as soon as the reader is online.

## Settings

`/<script>/settings/` keeps the reader's choices in localStorage (`tt-prefs`): script, theme (auto, light,
dark), text size, svaras, numbers, line by line, and two ways of writing the text that books differ on:

- **End of a pañcāśat inside a sentence** (`pe`): the saṃhitā form as in the .tex (दक्षि॑णा- | ऽसि), or the
  pada form (दक्षि॑णा | अ॒सि॒). Both are in every page (`.pe-s`, `.pe-p`); the class `pp` on `<html>` picks one.
- **Anusvāra between words** (`anus`): as in the .tex, or parasavarṇa. Every text page has a copy of its text
  in that form beside it (`ps.html`), which reader.js swaps in.

- **Pada pāṭha of the Saṃhitā**: each Saṃhitā page has a page of its own, `pada/` beside it (पदपाठः in the
  bar over the text), anuvāka by anuvāka; each pañcāśat's number there leads back to it in the saṃhitā. One
  pañcāśat's padas also open under it with the पद button at its end (`pada.html` beside the page, fetched by
  reader.js when first wanted). The padas come from the pada TSV (`tt/pada.py`): a vākya per line, words
  parted by ।. Compound members (`pj`): ऽ as in printed pada pāṭhas (the default), or a hyphen; both are in
  the page (`.av .ag`, `.av .hy`) and the class `ph` on `<html>` picks one. Offline, the pada pages are saved
  as their own section.
- **Spacing** (`sp`): compact, cozy (the default), comfortable. One factor `--sp` (classes `spc`/`spr` on `<html>`)
  scales the line height and the gaps between pañcāśats, in the saṃhitā and the pada pāṭha.
- **Compact padas**: `--lhp` per script, the least line height at which one pada line's svaras keep clear
  of the next (measured from the rendered ink of 1289 pada lines per script, 2026-12-13).
- **Dandas** (`.dn` in the running text, `.pd`/`.pv` in the padas) come from the Devanagari font, much taller
  than Telugu or Malayalam letters: `--dk`/`--dy` per script size them to the letters, on the baseline. In the
  padas the । follows its word closely (.065em) with a space after it.
- **App icons**: `python3 fonts/build_icons.py` draws तै centred on the brand colour (`static/icons/`).
- **Grantha outside the running text** (`R.t`: centred lines, headings): the marks are not centred there, and an
  anudatta goes after the visarga, the order Noto Serif Grantha shapes (before it, a dotted circle). Centred
  lines (`center` items) now go through `t_text` like the rest of the text.

The tabs (Read, Search, Settings, About) sit in the masthead on wide screens and at the foot on phones.
A correction reported while either option is on says so in the issue.

## Svaras in each script

| Script | Svaras | Vedic anusvāra (ꣳ ꣴ) | Font |
|---|---|---|---|
| Devanagari | anudātta ॒ below, svarita ॑ above, dīrgha svarita ᳚ | signs | Noto Serif Devanagari |
| Telugu, Kannada, Malayalam | as in Devanagari | kept as signs | Noto Serif (Telugu / Kannada / Malayalam); the signs come from the Devanagari font |
| Grantha | svarita = candra above (U+1CF4), dīrgha svarita = single stroke (U+0951), anudātta below, as in Grantha Yajurveda books; the svara goes before the visarga, and is drawn centred over the whole conjunct | Grantha letters U+1135E/F | Noto Serif Grantha, self-hosted as one file |
| Tamil-Grantha | as in Devanagari | signs | Agastya Serif (Vinodh Rajan), patched with ꣴ. The text is stored in Malayalam code points and drawn as Tamil + Grantha letters |
| Tamil (3 texts) | as in Devanagari; the svara goes on the letter, before the superscript digit and before the visarga | signs | Noto Serif Tamil, patched with the svaras and mark anchors (no Google Tamil font has svaras) |

**Grantha svaras are drawn, as in Grantha books.** HarfBuzz attaches a mark to one glyph, and Noto's marks are small, so `render.py` wraps each Grantha akṣara that carries svaras: the real marks stay in the text at size 0 (copying and search keep them), and CSS draws a cup above for the svarita, a stroke for the dīrgha svarita, and a bar under 75% of the conjunct for the anudātta, all centred on the conjunct. `reader.js` measures each conjunct's ink (canvas `measureText`) and puts the cup just above it and the bar just below its deepest letter, so a bar never cuts a stacked consonant.

Tamil prints anusvāra as plain ம் and ṛ as plain ரு, as Tamil Vedic books do.

## Fonts

Both patched fonts are under the SIL Open Font License and renamed as it
requires: **Vedic Tamil Serif** (from Noto Serif Tamil) and **Agastya Serif
Vedic** (from Agastya Serif, `fonts/src/AgastyaSerif.otf`). The other fonts
load from Google Fonts.

## अभ्यासः (practice)

`/<code>/abhyasa/` (not linked from the menus). The reader picks one or more ranges (a division:
Saṃhitā kāṇḍa, Brāhmaṇa aṣṭaka, Āraṇyaka, Kāṭhaka; optionally a praśna and anuvāka range) and
question types, then marks each answer after revealing it (सम्यक् / संशयः / न):

- प्रथमा पङ्क्तिः: the first line of an anuvāka (default) or, by a switch, of any pañcāśat (the first pāda of a verse, else six words); recite the
  rest. When other pañcāśats open with the same line, the prompt names the anuvāka and how many share
  it, and the reveal lists every continuation (any is right), with the first differing word marked.
- आदिः: the shortest unique opening of a pañcāśat (at least 3 words); recite the rest.
- अनन्तरम्: the unique ending of a pañcāśat; recite the opening of the next.
- ग्रन्थिः: a 5-word run that recurs in other pañcāśats; say what follows here. The reveal lists the
  other places, with the first word where each differs marked.

Uniqueness and knots are judged in the picked range; two switches judge them over the whole text
(Saṃhitā, Brāhmaṇa, or Āraṇyaka with Kāṭhaka). Data: `tt/abhyasa.py` writes `abhyasa/data/<div>.json`
(words without svaras, for matching) and `abhyasa/<code>/<div>.json` (the same words to show);
`static/js/abhyasa.js` makes the questions. No Tamil version (Tamil has only three texts).

## शोधनं सूचय (reporting a correction)

On every text page, selecting a word (or a few) shows a button under the selection. It opens a new
issue in vedamantra-book, where the text lives (label `correction`) with the selection in Devanagari (the same words are taken from
the Devanagari page, so it works from any script), a few words of context, the pañcāśat or anuvāka with
a link, the `.tex` file in vedamantra-book and the reader's script; the reader writes the correction.
The reader needs a GitHub account; nothing is sent until they submit the issue. `static/js/report.js`.
A display problem (a script or svara drawn wrong) is moved to this repo.
