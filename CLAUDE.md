# Taittirīya site: notes for Claude

The site at stotrasamhita.github.io/taittiriya/, built from vedamantra-book. README.md
has the layout and the svara rules per script. The editor is Karthik Raman.

## Rules

- **The text lives in vedamantra-book.** Never edit it here. A reading error goes there as a
  .tex fix (through the proofreader's round workflow if it is more than a slip).
- **Scripts:** Devanagari, Telugu, Kannada, Malayalam, Grantha, Tamil-Grantha for everything.
  Plain Tamil only for Rudram, Camakam and Puruṣa Sūktam (`TAMIL` in `tt/corpus.py`): the aim is
  to bring Tamil readers to the lossless Tamil-Grantha. **No IAST**, anywhere (the editor, 2026-11-29).
- **ꣳ ꣴ** stay as signs in every script except Grantha, which has its own letters (U+1135E/F).
- **Grantha svaras** follow Grantha Yajurveda books: svarita = candra above U+1CF4, dīrgha svarita
  = single stroke U+0951, anudātta = bar below. Confirmed on the editor's Grantha TA sample. The svara
  goes before the visarga, and is drawn centred over the whole conjunct (the editor, 2026-11-29; see README).
- **Tamil-Grantha** is Malayalam code points drawn by Agastya Serif. Copying its text gives Malayalam.
- Every change to `tt/lipi.py` needs a case in `tests/test_lipi.py`; the font test must stay at
  zero dotted circles and zero missing glyphs.
- After changing a patched font, run `python3 fonts/build_fonts.py` and commit the woff2 files.
- The "why an Indian script" note is the main site's `/about/lipis/` page (stotrasamhita.github.io
  repo, `hugo/content/lipis.md`); this site links to it and has its own `/lipi/` table of letters.

- **Closed circulation** (the editor, 2026-11-30): no link from the main StotraSamhita site, and every page
  carries `noindex, nofollow`. Do not add the site to the main site's menus, sitemaps or About page.

## Working

- Build: `python3 build.py --src ../vedamantra-book --out public --base /taittiriya/` (under a minute).
  Local look: `--base /`, then `python3 -m http.server -d public`.
- Tests: `python3 -m unittest discover tests`.
- Unknown TeX macros are printed by the build. Add them to `tt/tex.py` (drop, keep, or a handler).
- Commit and push only with the editor's OK. Identity: `git -c user.name="Karthik Raman"
  -c user.email=karthikraman@users.noreply.github.com`. Never put the editor's email anywhere.
- Pages source must be "GitHub Actions" in the repo settings.

## Open items (2026-11-29)

- Brāhmaṇa pañcāśats carry no %K.P.A.N number of their own; their ॥n॥ ends come from the .tex text.
- Āraṇyaka 8–9 (Brahmānanda, Bhṛgu Vallī) have no `\anuvakamend`; their `॥N॥\ip` ends are read as anuvāka
  ends (`ends_from_numbers` in `tt/corpus.py`). Adding `\anuvakamend` in the .tex would be cleaner.
- The sūkta sources (`MANTRAS` in `tt/corpus.py`) are filled only where certain; the rest are blank.
- Grantha: the centring hack (README) to be checked against print by the editor.
- Corrections reported from the site arrive as issues labelled `correction` in vedamantra-book
  (`static/js/report.js`); a display problem among them belongs here.
- Text at full width (2026-12-12): no margin column; the Saṃhitā pañcāśat number (title = its reference) and the पद button end the text.
- Settings (2026-12-08): pañcāśat ends in pada form (`tt/pancasat.py`, 1459 of 1517 mid-sentence ends; the
  58 left need the pada tools to align them) and anusvāra junctions in parasavarṇa (`tt/junction.py`). Both
  are display options; the source spelling stays the default. Pada pāṭha of the Saṃhitā from the pada TSV
  (`tt/pada.py`): a page of its own per Saṃhitā page (`pada/`, 2026-12-12; no longer a setting) and the पद button
  per pañcāśat (`pada.html`); compound members ऽ or hyphen (setting `pj`). The correction button does not yet work inside the padas. The build needs vedamantra-book's `pada/` and
  `kandas-pada/` (in the workflow's sparse checkout).
- अभ्यासः Phase 1 done (2026-12-05). Later phases, not started: spaced repetition and progress; कुत्र (where),
  anuvāka-summary questions, teacher links; ordering and svara drills.
