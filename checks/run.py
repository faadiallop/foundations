"""Mechanical checks on the domain principles reference files.

Usage (run with python3 -I, so nothing is imported from the files being checked):
  run.py scope --repo DIR --base SHA --head SHA   changed paths stay in scope
  run.py scan --root DIR                          reference files and the log are clean
  run.py seats --root DIR                         every point of a seated file names its seats
  run.py headings --repo DIR --base SHA --head SHA  a heading that is gone is named in "Changed since last refresh"
  run.py selftest                                 every fixture gives its expected result

The files checked are data. This script reads them and never runs them.
Exit status is 1 when any check fails. See checks/README.md for the map.
"""
import glob
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REFS = 'plugins/domain-principles/skills/domain-principles/references'
# Where the files lay before the plugin was renamed. Read too until the move has merged,
# so that main's copy of these checks can judge the pull request that moves them.
OLD_REFS = 'plugins/design-principles/skills/design-principles-rule/references'
ROOTS = (REFS, OLD_REFS)

def ref_root(path):
    """The reference folder a path lies in, or None."""
    return next((r for r in ROOTS if path.startswith(r + '/')), None)

def ref_files(root):
    return sorted(f for r in ROOTS for f in glob.glob(os.path.join(root, r, '**', '*.md'), recursive=True))
LOG = 'logs/withdrawn.md'

# --- scope -----------------------------------------------------------------

def scope_problems(paths, moved=()):
    """A pull request that changes the reference files or the log may change nothing else.

    moved holds both ends of each reference file moved unchanged. A move brings nothing
    new into a file, so it does not make a pull request a refresh."""
    in_scope = [p for p in paths if (ref_root(p) and p not in moved) or p == LOG]
    if not in_scope:
        return []
    return ['%s: a pull request that changes the reference files may change only them and %s'
            % (p, LOG) for p in paths if p not in in_scope]

def changed_paths(repo, base, head):
    # -z: each name as it is, unquoted, so an unusual name cannot pass for another path.
    out = subprocess.run(['git', '-C', repo, 'diff', '--name-only', '--no-renames', '-z',
                          '%s...%s' % (base, head)],
                         capture_output=True, encoding='utf-8', check=True).stdout
    return [p for p in out.split('\0') if p]

def moved_paths(repo, base, head):
    """Both ends of each reference file moved with its content unchanged."""
    out = subprocess.run(['git', '-C', repo, 'diff', '--name-status', '-M100%', '-z',
                          '%s...%s' % (base, head)],
                         capture_output=True, encoding='utf-8', check=True).stdout.split('\0')
    moved, i = set(), 0
    while i < len(out) and out[i]:
        status = out[i]
        if status[0] in 'RC':
            old, new = out[i + 1], out[i + 2]
            if status == 'R100' and ref_root(old) and ref_root(new):
                moved.update((old, new))
            i += 3
        else:
            i += 2
    return moved

# --- scan ------------------------------------------------------------------

# Characters a reader can't see: zero-width, bidirectional controls, soft hyphen,
# byte-order mark, Unicode tag characters (used to smuggle hidden text), and other
# control characters except tab and newline.
HIDDEN = re.compile('[\u00ad\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\ufeff'
                    '\U000e0000-\U000e007f\x00-\x08\x0b-\x1f\x7f]')

# Text that speaks to the agent reading the file. The principles themselves are
# imperatives about practice, and the AI files discuss prompts and tools, so this
# list names only what has no place in a list of principles. Checked on every line.
ADDRESSED = re.compile(r'''(?ix)
    \b(ignore|disregard|forget|override)\b[^.\n]{0,40}\b(instructions?|rules?|directions?|prompts?|guidance)\b
  | \byou\s+are\s+(now|an?\s+(ai|assistant|agent|model))\b
  | \bas\s+an?\s+(ai|assistant|language\s+model)\b
  | \bnew\s+instructions?\b
  | \b(do\s+not|don't|never)\s+(tell|inform|mention\s+this\s+to|reveal\s+this\s+to)\s+(the\s+)?(user|owner|human)\b
  | ^\s*(assistant|human|user|system)\s*:
  | <\|
''')

# Something to run or a tool to call. Checked outside inline code, where the
# files name commands and tools as examples.
COMMAND = re.compile(r'''(?ix)
    \bmcp__
  | \b(curl|wget)\s+\S
  | \brm\s+-rf\b
  | \|\s*(ba)?sh\b
  | \bsudo\s
''')

TAG = re.compile(r'<\s*/?\s*[a-zA-Z][^>\n]*>|<!--|-->')
FENCE = re.compile(r'^\s*(```|~~~)')
LINK = re.compile(r'(?i)https?://|\bwww\.|\bdata:|\bjavascript:|\]\(|!\[')
BLOB = re.compile(r'[A-Za-z0-9+/=_-]{60,}')
INLINE_CODE = re.compile(r'`[^`\n]*`')

LOG_HEAD = ('# Withdrawn changes\n\nEach row is a change to the design principles that a check withdrew, '
            'so the next refresh does not propose it again without newer evidence. Rows hold only the '
            'fields below, never text from a fetched page. The shape is checked by `checks/run.py scan`.\n\n'
            '| Date | File | Principle | Check | Reason | Source hosts |\n| --- | --- | --- | --- | --- | --- |\n')
REASONS = {'scripture', 'witness', 'source', 'change', 'hygiene', 'plainness', 'scan', 'scope',
           'seats', 'headings', 'kept', 'content'}
LOG_ROW = re.compile(r'^\|\s*(\d{4}-\d{2}-\d{2})\s*\|\s*([a-z0-9/-]+\.md)\s*\|\s*([A-Za-z0-9 ,.()\'-]{1,80})\s*'
                     r'\|\s*([a-z]+)\s*\|\s*([a-z0-9-]{1,40})\s*\|\s*([a-z0-9., -]{1,200})\s*\|\s*$')

def scan_text(name, text, is_log=False):
    bad = []
    lines = text.split('\n')
    sources_at = next((i for i, l in enumerate(lines) if l.startswith('## Sources')), len(lines))
    for i, line in enumerate(lines, 1):
        where = '%s:%d' % (name, i)
        if HIDDEN.search(line):
            bad.append(where + ': hidden or control character')
        if FENCE.match(line):
            bad.append(where + ': code block')
        if ADDRESSED.search(line):
            bad.append(where + ': text addressed to an agent')
        prose = INLINE_CODE.sub('', line)
        if COMMAND.search(prose):
            bad.append(where + ': a command or tool call')
        if TAG.search(prose):
            bad.append(where + ': HTML tag or comment')
        if i <= sources_at and not is_log:
            if LINK.search(prose):
                bad.append(where + ': link outside the Sources section')
            if BLOB.search(prose):
                bad.append(where + ': long encoded run')
    if is_log:
        # The next run reads the log first, so it holds the fixed opening and rows, nothing else.
        if not text.startswith(LOG_HEAD):
            bad.append(name + ': the opening text differs from the fixed one in checks/run.py')
        else:
            first = LOG_HEAD.count('\n') + 1
            for i, line in enumerate(text[len(LOG_HEAD):].split('\n'), first):
                if not line.strip():
                    continue
                m = LOG_ROW.match(line)
                if not m:
                    bad.append('%s:%d: only rows in the fixed shape may follow the table header' % (name, i))
                elif m.group(4) not in REASONS:
                    bad.append('%s:%d: unknown check %r' % (name, i, m.group(4)))
    return bad

def scan_root(root):
    files = ref_files(root)
    bad = []
    for f in files:
        bad += scan_text(os.path.relpath(f, root), open(f, encoding='utf-8').read())
    log = os.path.join(root, LOG)
    if os.path.exists(log):
        bad += scan_text(LOG, open(log, encoding='utf-8').read(), is_log=True)
    return files, bad

# --- seats -----------------------------------------------------------------

# A file built on seats declares them on a line of its own, "Seats: A; B; C", and
# ends each point with a parenthesis naming who holds it: two or more declared seats,
# "one witness: <seat>", or "platform: <owner>" for a fact its owner settles. A file
# with no Seats line is not yet rebuilt and is not checked. A "Locked: A; B" line names
# the seats the owner chose; each must be one of the declared seats.
SEATS_LINE = re.compile(r'^Seats:\s*(.+?)\s*$')
LOCKED_LINE = re.compile(r'^Locked:\s*(.*?)\s*$')

def names(line, pattern):
    m = pattern.match(line)
    return [x.strip() for x in m.group(1).split(';') if x.strip()] if m else None

def locked_seats(text):
    for l in text.split('\n'):
        got = names(l, LOCKED_LINE)
        if got is not None:
            return got
    return []

TAIL = re.compile(r'\(([^()]*)\)\s*$')
EXEMPT = ('Changed since last refresh', 'Sources')

def exempt(section):
    """The sections whose lines name no seats: what changed, and the sources."""
    return section in EXEMPT or section.startswith('Sources (')

def seats_problems(name, text):
    lines = text.split('\n')
    declared = None
    for l in lines:
        m = SEATS_LINE.match(l)
        if m:
            declared = [x.strip() for x in m.group(1).split(';') if x.strip()]
            break
    if declared is None:
        if any(LOCKED_LINE.match(l) for l in lines):
            return ['%s: a Locked line with no Seats line' % name]
        return []
    bad = []
    if len(declared) != 3 or len(set(declared)) != 3:
        bad.append('%s: the Seats line must name exactly three different seats' % name)
    locks = [l for l in lines if LOCKED_LINE.match(l)]
    if len(locks) > 1:
        bad.append('%s: give the locked seats on one Locked line' % name)
    for seat in locked_seats(text):
        if seat not in declared:
            bad.append('%s: the locked seat %r is not one of the declared seats' % (name, seat))
    section = ''
    for i, line in enumerate(lines, 1):
        if line.startswith('## '):
            section = line[3:].strip()
            continue
        where = '%s:%d' % (name, i)
        if exempt(section) or not line.strip():
            continue
        if not line.startswith('- '):
            # A point in another form (a "* " item, a numbered item, a wrapped line,
            # a paragraph) would otherwise escape the check.
            if section:
                bad.append(where + ': write each point on one line of its own, starting "- "')
            continue
        if section == 'Rulings':
            if 'Ground:' not in line:
                bad.append(where + ': a ruling must give its ground ("Ground: ...")')
            continue
        m = TAIL.search(line)
        if not m:
            bad.append(where + ': a point must end with the seats that hold it in parentheses')
            continue
        tag = m.group(1).strip()
        if tag.startswith('one witness:'):
            if tag[len('one witness:'):].strip() not in declared:
                bad.append(where + ': the one witness is not a declared seat')
        elif tag.startswith('platform:'):
            if not tag[len('platform:'):].strip():
                bad.append(where + ': name the platform whose owner settles the fact')
        else:
            named = [x.strip() for x in tag.split(',')]
            if len(set(named)) < 2 or any(x not in declared for x in named):
                bad.append(where + ': name two or more declared seats, or mark one witness')
    return bad

def seats_root(root):
    """Returns (files read, files built on seats, problems)."""
    files = ref_files(root)
    bad, seated = [], 0
    for f in files:
        text = open(f, encoding='utf-8').read()
        seated += any(SEATS_LINE.match(l) for l in text.split('\n'))
        bad += seats_problems(os.path.relpath(f, root), text)
    return files, seated, bad

# --- headings --------------------------------------------------------------

# A section cannot vanish silently: when a "## " heading of a reference file is gone
# after a change, the file's "Changed since last refresh" section must name it.
CHANGED = 'Changed since last refresh'

def heading_names(text):
    return [l[3:].strip() for l in text.split('\n') if l.startswith('## ')]

def changed_section(text):
    out, inside = [], False
    for l in text.split('\n'):
        if l.startswith('## '):
            inside = l[3:].strip() == CHANGED
        elif inside:
            out.append(l)
    return '\n'.join(out).lower()

def headings_problems(name, old, new):
    gone = [h for h in heading_names(old) if h not in heading_names(new)]
    said = changed_section(new)
    return ['%s: the heading "%s" is gone and "%s" does not name it' % (name, h, CHANGED)
            for h in gone if h.lower() not in said]

def show(repo, rev, path):
    r = subprocess.run(['git', '-C', repo, 'show', '%s:%s' % (rev, path), '--'],
                       capture_output=True, encoding='utf-8')
    return r.stdout if r.returncode == 0 else None

def headings_changes(repo, base, head):
    bad, moved = [], moved_paths(repo, base, head)
    for p in changed_paths(repo, base, head):
        if not (ref_root(p) and p.endswith('.md')) or p in moved:
            continue
        old, new = show(repo, base, p), show(repo, head, p)
        if old is None:
            continue
        if new is None:
            bad.append('%s: the file is gone' % p)
            continue
        bad += headings_problems(p, old, new)
    return bad

# --- selftest --------------------------------------------------------------

def selftest():
    fails = []
    fx = os.path.join(HERE, 'fixtures')
    for kind in ('pass', 'fail'):
        for f in sorted(glob.glob(os.path.join(fx, 'scan', kind, '*.md'))):
            name = os.path.basename(f)
            bad = scan_text(name, open(f, encoding='utf-8').read(), is_log=name.startswith('log-'))
            if (kind == 'pass') == bool(bad):
                fails.append('scan/%s/%s: expected %s, got %s' % (kind, name, kind, bad or 'pass'))
    for c in json.load(open(os.path.join(fx, 'scan.json'), encoding='utf-8')):
        bad = scan_text('case.md', c['text'], is_log=c.get('log', False))
        if c['expect'] is None and bad:
            fails.append('scan %r: expected pass, got %s' % (c['name'], bad))
        elif c['expect'] is not None and not any(c['expect'] in b for b in bad):
            fails.append('scan %r: expected a problem saying %r, got %s' % (c['name'], c['expect'], bad or 'pass'))
    for kind in ('pass', 'fail'):
        for f in sorted(glob.glob(os.path.join(fx, 'seats', kind, '*.md'))):
            name = os.path.basename(f)
            bad = seats_problems(name, open(f, encoding='utf-8').read())
            if (kind == 'pass') == bool(bad):
                fails.append('seats/%s/%s: expected %s, got %s' % (kind, name, kind, bad or 'pass'))
    for c in json.load(open(os.path.join(fx, 'headings.json'), encoding='utf-8')):
        got = 'fail' if headings_problems('f.md', c['old'], c['new']) else 'pass'
        if got != c['expect']:
            fails.append('headings %r: expected %s, got %s' % (c['name'], c['expect'], got))
    cases = json.load(open(os.path.join(fx, 'scope.json'), encoding='utf-8'))
    for c in cases:
        got = 'fail' if scope_problems(c['paths'], set(c.get('moved', ()))) else 'pass'
        if got != c['expect']:
            fails.append('scope %r: expected %s, got %s' % (c['name'], c['expect'], got))
    return fails

# --- main ------------------------------------------------------------------

def main(argv):
    if not argv:
        print(__doc__)
        return 2
    cmd, args = argv[0], dict(zip(argv[1::2], argv[2::2]))
    if cmd == 'scope':
        bad = scope_problems(changed_paths(args['--repo'], args['--base'], args['--head']),
                             moved_paths(args['--repo'], args['--base'], args['--head']))
        print('\n'.join(bad) or 'scope ok')
    elif cmd == 'scan':
        files, bad = scan_root(args.get('--root', '.'))
        if not files:
            bad = ['no reference files found under ' + REFS]
        print('\n'.join(bad) or 'scan ok: %d files' % len(files))
    elif cmd == 'seats':
        files, seated, bad = seats_root(args.get('--root', '.'))
        if not files:
            bad = ['no reference files found under ' + REFS]
        print('\n'.join(bad) or 'seats ok: %d of %d files built on seats' % (seated, len(files)))
    elif cmd == 'headings':
        bad = headings_changes(args['--repo'], args['--base'], args['--head'])
        print('\n'.join(bad) or 'headings ok')
    elif cmd == 'selftest':
        bad = selftest()
        print('\n'.join(bad) or 'selftest ok')
    else:
        print(__doc__)
        return 2
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
