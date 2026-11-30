"""A small scanner for the vedamantra-book TeX: turns a file into a flat list of
events (text, line and paragraph breaks, headings, anuvaka ends, verses...).

It knows only the macros these files use. Anything else is dropped with its
braces kept as text, and listed by `unknown` so the build can report it."""
import re
from collections import Counter

ZWNJ = '‌'
DEVA_DIGITS = '०१२३४५६७८९'

# macro -> (number of mandatory args, has optional [arg])
DROP0 = {'clearpage', 'newpage', 'pagebreak', 'medskip', 'smallskip', 'bigskip', 'noindent',
         'scriptsize', 'small', 'normalsize', 'large', 'Large', 'LARGE', 'footnotesize', 'tiny',
         'nopagebreak', 'centering', 'kandaend', 'resetShloka', 'clearemptydoublepage', 'ShlokaStrut',
         'par', 'relax', 'hfill', 'vfill', 'allowbreak', 'quad', 'qquad', 'blank', 'nextShloka',
         'begingroup', 'endgroup', 'selectfont', 'oldparskip', 'bfseries', 'itshape',
         'maketitle', 'tableofcontents'}
DROP1 = {'setcounter': 2, 'addtocounter': 2, 'refstepcounter': 1, 'stepcounter': 1, 'label': 1,
         'vspace': 1, 'hspace': 1, 'phantom': 1, 'vphantom': 1, 'setlength': 2, 'addtolength': 2,
         'pagenumbering': 1, 'setmainfont': 1, 'fontspec': 1, 'fontsize': 2, 'thispagestyle': 1,
         'pagestyle': 1, 'markboth': 2, 'newcounter': 1, 'renewcommand': 2, 'arabic': 1,
         'parskip': 0, 'title': 1, 'devanumber': 1, 'input': 1, 'raisebox': 1,
         'date': 1, 'definecolor': 3, 'pagecolor': 1, 'color': 1, 'footnote': 1, 'let': 2}
KEEP1 = {'textbf': 'b', 'uwave': 'u', 'emph': 'i', 'textit': 'i', 'mbox': '', 'makebox': '',
         'ul': 'u', 'underline': 'u', 'hyperref': '', 'text': ''}
VERSE = {'onelineshloka': 1, 'twolineshloka': 2, 'threelineshloka': 3, 'THREElineshloka': 3,
         'fourlineshloka': 4, 'fourlineindentedshloka': 4, 'annotwolineshloka': 3,
         'annofourlineindentedshloka': 5}
CITE = {'ts': ('तैत्तिरीयसंहितायाम्', ['काण्डम्', 'प्रपाठकः', 'अनुवाकः', 'पञ्चादयः']),
        'tb': ('तैत्तिरीयब्राह्मणे', ['अष्टकम्', 'प्रपाठकः', 'अनुवाकः', 'पञ्चादयः']),
        'ta': ('तैत्तिरीयारण्यके', ['प्रपाठकः', 'अनुवाकः', 'पञ्चादयः'])}


def strip_comments(src):
    """Drop % comments, but keep `%1.2.3.4` lines as reference markers."""
    out = []
    for line in src.replace('\r\n', '\n').split('\n'):
        m = re.match(r'^\s*%\s*(\d+(?:\.\d+){1,4})\s*$', line)
        if m:
            out.append('\\tref{%s}' % m.group(1))
            continue
        # an unescaped % starts a comment
        line = re.sub(r'(?<!\\)%.*$', '', line)
        out.append(line)
    return '\n'.join(out)


class Scanner:
    def __init__(self, src, macros=None):
        self.s = src
        self.i = 0
        self.ev = []
        self.unknown = Counter()
        self.macros = dict(macros or {})

    # --- low-level reading ---
    def peek(self):
        return self.s[self.i] if self.i < len(self.s) else ''

    def skip_ws(self, newlines=True):
        while self.i < len(self.s) and self.s[self.i] in (' \t\n' if newlines else ' \t'):
            self.i += 1

    def group(self):
        """Read a {...} group (or a single token) and return its raw text."""
        self.skip_ws()
        if self.peek() != '{':
            if self.peek() == '\\':
                m = re.match(r'\\([A-Za-z]+|.)', self.s[self.i:])
                self.i += m.end()
                return m.group(0)
            c = self.peek()
            self.i += 1
            return c
        depth, start = 0, self.i
        while self.i < len(self.s):
            c = self.s[self.i]
            if c == '\\':
                self.i += 2
                continue
            if c == '{':
                depth += 1
            elif c == '}':
                depth -= 1
                if depth == 0:
                    self.i += 1
                    return self.s[start + 1:self.i - 1]
            self.i += 1
        return self.s[start + 1:]

    def braced(self, most):
        """Up to `most` {...} arguments, stopping at the first that is missing."""
        out = []
        while len(out) < most:
            save = self.i
            self.skip_ws()
            if self.peek() != '{':
                self.i = save
                break
            out.append(self.group())
        return out

    def optional(self):
        save = self.i
        self.skip_ws(newlines=False)
        if self.peek() != '[':
            self.i = save
            return None
        depth, start = 0, self.i
        while self.i < len(self.s):
            c = self.s[self.i]
            if c == '{':
                depth += 1
            elif c == '}':
                depth -= 1
            elif c == ']' and depth == 0:
                self.i += 1
                return self.s[start + 1:self.i - 1]
            self.i += 1
        return None

    def star(self):
        if self.peek() == '*':
            self.i += 1
            return True
        return False

    # --- events ---
    def emit(self, kind, **kw):
        self.ev.append(dict(k=kind, **kw))

    def text(self, t):
        if t:
            self.emit('t', t=t)

    def sub(self, raw):
        """Scan a macro argument on its own and return its events."""
        sc = Scanner(raw, self.macros)
        sc.run()
        self.unknown.update(sc.unknown)
        return sc.ev

    def inline(self, raw):
        """An argument as plain text, line breaks turned into spaces."""
        return ''.join(e.get('t', ' ') if e['k'] in ('t', 'nl') else '' for e in self.sub(raw)).strip()

    # --- the main loop ---
    def run(self):
        buf = []
        flush = lambda: (self.text(''.join(buf)), buf.clear())
        while self.i < len(self.s):
            c = self.s[self.i]
            if c == '\\':
                flush()
                self.command()
                continue
            if c == '\n':
                flush()
                j = self.i + 1
                while j < len(self.s) and self.s[j] in ' \t':
                    j += 1
                if j < len(self.s) and self.s[j] == '\n':
                    self.emit('par')
                    while self.i < len(self.s) and self.s[self.i] in ' \t\n':
                        self.i += 1
                    continue
                self.emit('nl')
                self.i += 1
                continue
            if c in '{}':
                self.i += 1
                continue
            if c == '~':
                buf.append(' ')
                self.i += 1
                continue
            if c == '$':
                self.i += 1
                continue
            buf.append(c)
            self.i += 1
        flush()
        return self.ev

    def command(self):
        m = re.match(r'\\([A-Za-z]+|.)', self.s[self.i:], re.S)
        if not m:
            self.i += 1
            return
        self.i += m.end()
        name = m.group(1)
        if name == '-':
            return
        if name == '\\':
            self.optional()
            self.emit('nl')
            return
        if name in (' ', ','):
            self.text(' ')
            return
        if name in ('&', '%', '#', '_', '{', '}'):
            self.text(name)
            return
        if name == 'char':
            m2 = re.match(r'\s*"([0-9A-Fa-f]+)|\s*(\d+)', self.s[self.i:])
            if m2:
                self.i += m2.end()
                cp = int(m2.group(1), 16) if m2.group(1) else int(m2.group(2))
                if not 0xE000 <= cp <= 0xF8FF:
                    self.text(chr(cp))
            return
        if name in self.macros:
            n, body = self.macros[name]
            args = [self.group() for _ in range(n)]
            for k, a in enumerate(args, 1):
                body = body.replace('#%d' % k, a)
            self.s = self.s[:self.i] + body + self.s[self.i:]
            return
        if name in ('newcommand', 'renewcommand', 'providecommand'):
            nm = self.group().strip().lstrip('\\')
            n = self.optional()
            body = self.group()
            if name != 'renewcommand' or nm not in ('sectionmark', 'chaptermark'):
                self.macros[nm] = (int(n) if n else 0, body)
            return
        if name == 'ip':
            self.emit('ip')
            return
        if name == 'tref':
            self.emit('ref', ref=self.group())
            return
        if name in ('chapt', 'sect', 'dnsub', 'uvacha', 'section', 'chapter', 'subsection'):
            self.star()
            self.optional()
            kind = {'chapter': 'chapt', 'section': 'sect', 'subsection': 'dnsub'}.get(name, name)
            self.emit(kind, t=self.inline(self.group()))
            return
        if name == 'anuvakamend':
            opt = self.optional()
            self.emit('end', t=self.inline(opt) if opt else '')
            return
        if name == 'prashnaend':
            args = [self.inline(a) for a in self.braced(5)]
            self.emit('pend', lines=[a for a in args if a])
            return
        if name in VERSE:
            self.star()
            args = [self.inline(a) for a in self.braced(VERSE[name])]
            if name.startswith('anno'):
                self.emit('note', t=args[0])
                args = args[1:]
            self.emit('verse', lines=args)
            return
        if name in CITE:
            head, labels = CITE[name]
            args = [self.inline(a) for a in self.braced(len(labels))]
            parts = ['%s - %s' % (l, a) for l, a in zip(labels, args) if a]
            self.emit('cite', t='(%s %s)' % (head, ' / '.join(parts)))
            return
        if name in ('closesection', 'closesub', 'closesectionlink', 'EightFlowerPetal'):
            self.emit('orn')
            return
        if name == 'centerline':
            self.emit('center', ev=self.sub(self.group()))
            return
        if name == 'begin':
            env = self.group()
            if env in ('itemize', 'enumerate', 'description'):
                self.emit('list')
            elif env == 'center':
                self.emit('par')
            return
        if name == 'end':
            env = self.group()
            if env in ('itemize', 'enumerate', 'description'):
                self.emit('endlist')
            else:
                self.emit('par')
            return
        if name == 'item':
            self.optional()
            self.emit('item')
            return
        if name in KEEP1:
            self.optional()
            self.optional()   # \makebox[w][pos]{...}
            inner = self.group()
            if name in ('mbox', 'makebox') and not inner.strip():
                self.text(ZWNJ)
                return
            if name == 'hyperref':
                inner = self.group()
            tag = KEEP1[name]
            self.emit('open', tag=tag) if tag else None
            self.ev.extend(self.sub(inner))
            self.emit('close', tag=tag) if tag else None
            return
        if name in ('linebreak', 'newline'):
            self.optional()
            self.emit('nl')
            return
        if name == 'ur':  # undefined in the book; read as र् apart, like र्\mbox{}ष
            self.text('र्' + ZWNJ)
            return
        if name == 'ldots':
            self.text('…')
            return
        if name == '\n':
            self.text(' ')
            return
        if name == 'dot':
            self.text('·')
            return
        if name in ('lbrack', 'rbrack'):
            self.text('[' if name == 'lbrack' else ']')
            return
        if name in DROP0:
            self.optional()   # \nopagebreak[4], \pagebreak[0]
            return
        if name in DROP1:
            self.star()
            self.optional()
            for _ in range(DROP1[name]):
                self.group()
            return
        self.unknown[name] += 1


def scan(src):
    sc = Scanner(strip_comments(src))
    sc.run()
    return sc.ev, sc.unknown


def deva_to_int(s):
    return int(''.join(str(DEVA_DIGITS.index(c)) if c in DEVA_DIGITS else c for c in s))
