"""Verifies that the repository holds together: what one file says of another is true.

Usage (run with python3 -I, so nothing is imported from the files being checked):
  verify.py [--root DIR]                            everything below that needs no base: the
                                                    fixtures of both scripts, then content,
                                                    machinery, scan and seats on the tree.
                                                    Run it before opening a pull request.
  verify.py content --root DIR                      what agents load and the owner reads
  verify.py machinery --root DIR                    the checks and the workflows themselves
  verify.py kept --repo DIR --base SHA --head SHA   no published name or Seats line is gone
  verify.py selftest                                every fixture gives its expected result

The files checked are data. This script reads them and never runs them.
Exit status is 1 when any check fails. See checks/README.md for the map.
"""
import datetime
import json
import os
import posixpath
import re
import subprocess
import sys
import tempfile
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
# -I leaves this folder off the import path. run.py, beside this file, is the one import;
# it is the trusted copy of the checks, never a file from the tree being checked.
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import run  # noqa: E402

MARKET = '.claude-plugin/marketplace.json'
ENTRY = 'plugins/thought-and-word/skills/thought-and-word-rules/SKILL.md'
FIXTURES = 'checks/fixtures/'
MACHINERY = ('checks/', '.github/')
SKIP_DIRS = {'.git', 'node_modules', '__pycache__'}

# --- reading the tree ------------------------------------------------------

def load_tree(root):
    """Every file under root as {path: text}, with the problems met while reading.

    The owner approves a change by reading it, so a file that cannot be read as
    text, or that stands in for another file, is a problem in itself."""
    tree, bad = {}, []
    for folder, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for name in sorted(dirs + files):
            full = os.path.join(folder, name)
            path = os.path.relpath(full, root).replace(os.sep, '/')
            if os.path.islink(full):
                bad.append(path + ': a symbolic link; keep real files only')
                if name in dirs:
                    dirs.remove(name)
            elif name in files:
                try:
                    with open(full, encoding='utf-8') as f:
                        tree[path] = f.read()
                except UnicodeDecodeError:
                    bad.append(path + ': not UTF-8 text')
    return tree, bad

def folders(tree):
    out = set()
    for p in tree:
        while '/' in p:
            p = p.rsplit('/', 1)[0]
            out.add(p)
    return out

def read_json(tree, path):
    try:
        return json.loads(tree[path])
    except (KeyError, ValueError):
        return None

FRONT = re.compile(r'\A---\n(.*?)\n---(\n|\Z)', re.S)
FIELD = re.compile(r'^([A-Za-z_][\w-]*):[ \t]*(.*?)[ \t]*$', re.M)
ONE_LINE = re.compile(r'^[A-Za-z_][\w-]*:[ \t]*\S')

def front_block(text):
    """The text between a file's opening "---" on line 1 and its closing "---", or None."""
    m = FRONT.match(text)
    return m.group(1) if m else None

def front(text):
    """A file's frontmatter as {field: value}, or None when it does not start on line 1.

    Reads one-line fields only, which is all this repository uses. A value written
    over several lines reads as empty or as its block sign, and the caller refuses it."""
    block = front_block(text)
    if block is None:
        return None
    out = {}
    for key, value in FIELD.findall(block):
        if len(value) > 1 and value[0] == value[-1] and value[0] in '"\'':
            value = value[1:-1]
        out[key] = value
    return out

def plugin_folders(tree):
    return sorted({p.split('/')[1] for p in tree if p.startswith('plugins/') and p.count('/') >= 2})

SKILL_FILE = re.compile(r'^plugins/([^/]+)/skills/([^/]+)/SKILL\.md$')

def skill_files(tree):
    """{path of SKILL.md: (plugin, skill)}"""
    return {p: SKILL_FILE.match(p).groups() for p in sorted(tree) if SKILL_FILE.match(p)}

def cells(line):
    return [c.strip() for c in line.strip().strip('|').split('|')]

# --- content: manifests ----------------------------------------------------

KEBAB = re.compile(r'^[a-z0-9]+(-[a-z0-9]+)*$')

def json_problems(tree):
    bad = []
    for p in sorted(tree):
        if p.endswith('.json'):
            try:
                json.loads(tree[p])
            except ValueError as e:
                bad.append('%s: not valid JSON (%s)' % (p, e))
    return bad

def manifest_problems(tree):
    """The marketplace lists every plugin folder, and each entry matches its plugin.json."""
    market = read_json(tree, MARKET)
    if not isinstance(market, dict) or not isinstance(market.get('plugins'), list):
        return [MARKET + ': missing, or without a "plugins" list']
    bad, listed = [], []
    for entry in market['plugins']:
        name = entry.get('name') if isinstance(entry, dict) else None
        if not isinstance(name, str) or not KEBAB.match(name):
            bad.append('%s: an entry has no name in lowercase letters, digits and hyphens: %r' % (MARKET, name))
            continue
        if name in listed:
            bad.append('%s: the plugin %r is listed twice' % (MARKET, name))
        listed.append(name)
        if not entry.get('description'):
            bad.append('%s: the plugin %r has no description' % (MARKET, name))
        if entry.get('source') != './plugins/' + name:
            bad.append('%s: the source of %r must be "./plugins/%s", the folder named after it'
                       % (MARKET, name, name))
        path = 'plugins/%s/.claude-plugin/plugin.json' % name
        manifest = read_json(tree, path)
        if path not in tree:
            bad.append('%s: missing, though %s lists the plugin' % (path, MARKET))
        elif isinstance(manifest, dict):
            if manifest.get('name') != name:
                bad.append('%s: its name %r does not match its marketplace entry %r'
                           % (path, manifest.get('name'), name))
            if not manifest.get('description'):
                bad.append(path + ': no description')
    for folder in plugin_folders(tree):
        if folder not in listed:
            bad.append('plugins/%s: no entry in %s' % (folder, MARKET))
    return bad

# --- content: skills -------------------------------------------------------

def skill_problems(tree):
    """Each skill's frontmatter loads: it starts on line 1, names its folder, and fits the limits."""
    bad = []
    skills = skill_files(tree)
    for d in sorted(folders(tree)):
        if re.match(r'^plugins/[^/]+/skills/[^/]+$', d) and d + '/SKILL.md' not in skills:
            bad.append(d + ': a skill folder with no SKILL.md')
    for path, (_, folder) in skills.items():
        text = tree[path]
        fields = front(text)
        if fields is None:
            bad.append(path + ': frontmatter must start on line 1 and be closed by "---"')
            continue
        # This reader takes one form only, so any other form fails here and cannot pass unread.
        lines = [l for l in front_block(text).split('\n') if l.strip()]
        keys = [l.split(':', 1)[0] for l in lines]
        if not all(ONE_LINE.match(l) for l in lines) or len(keys) != len(set(keys)):
            bad.append(path + ': write each frontmatter field once, on one line, as "key: value"')
        name = fields.get('name', '')
        if name != folder:
            bad.append('%s: name %r does not match its folder' % (path, name))
        elif not KEBAB.match(name) or len(name) > 64:
            bad.append('%s: name %r must be 64 characters or fewer, in lowercase letters, digits and hyphens'
                       % (path, name))
        description = fields.get('description', '')
        if description in ('', '|', '>', '|-', '>-', '|+', '>+'):
            bad.append(path + ': no description on one line')
        elif len(description) > 1024:
            bad.append('%s: description is %d characters, over 1024' % (path, len(description)))
        if text.count('\n') >= 500:
            bad.append('%s: %d lines; a skill file stays under 500' % (path, text.count('\n')))
    return bad

def forbidden_problems(tree):
    """Agents load a file of these names as instructions, wherever it lies."""
    return ['%s: a plugin may not hold a file of this name, in any letter case; agents load it as instructions'
            % p for p in sorted(tree)
            if p.startswith('plugins/') and p.rsplit('/', 1)[-1].lower() in ('agents.md', 'claude.md')]

SAYS_ONLY = re.compile(r"^echo '[^']*'$")

def commands(node):
    """Every "command" string anywhere inside a parsed hooks file."""
    if isinstance(node, dict):
        for key, value in node.items():
            if key == 'command' and isinstance(value, str):
                yield value
            else:
                yield from commands(value)
    elif isinstance(node, list):
        for item in node:
            yield from commands(item)

def hook_problems(tree):
    """A hook runs a command on every machine that loads the plugin, so a hook here may
    only say a fixed sentence. And only the entry point's plugin hooks the start of a
    session: each such hook is paid for in every session."""
    home = ENTRY.split('/')[1]
    bad = []
    for p in sorted(tree):
        m = re.match(r'^plugins/([^/]+)/(hooks/hooks\.json|\.claude-plugin/plugin\.json)$', p)
        if not m:
            continue
        data = read_json(tree, p)
        hooks = data.get('hooks') if isinstance(data, dict) else None
        if m.group(1) != home and isinstance(hooks, dict) and 'SessionStart' in hooks:
            bad.append('%s: a session-start hook outside the %s plugin; the entry point routes to each skill instead'
                       % (p, home))
        for command in commands(hooks):
            if not SAYS_ONLY.match(command):
                bad.append("%s: a hook command must be echo '...' with one fixed sentence; this one would run on every machine that loads the plugin"
                           % p)
    return bad

UNSAFE_NAME = re.compile(r'[<>:"|?*\\\x00-\x1f]|[. ]$|^(con|prn|aux|nul|com[1-9]|lpt[1-9])(\.|$)', re.I)

def path_problems(tree):
    """Every path can be checked out on every system: no two differ only in letter case
    (on Windows and macOS one would replace the other), and none has a name Windows refuses."""
    bad, seen = [], {}
    for p in sorted(set(tree) | folders(tree)):
        if p.casefold() in seen:
            bad.append('%s: differs from %s only in letter case' % (p, seen[p.casefold()]))
        seen[p.casefold()] = p
        if UNSAFE_NAME.search(p.rsplit('/', 1)[-1]):
            bad.append(p + ': a name Windows cannot hold')
    return bad

# --- content: the tables that name the plugins and skills --------------------

README_ROW = re.compile(r'^\[`([a-z0-9-]+)`\]\(plugins/([a-z0-9-]+)/?\)$')

def readme_problems(tree):
    """The README's table has a row for each plugin, and each row names the plugin's skills."""
    if 'README.md' not in tree:
        return ['README.md: missing']
    rows = {}
    for i, line in enumerate(tree['README.md'].split('\n'), 1):
        if line.startswith('|'):
            m = README_ROW.match(cells(line)[0])
            if m:
                rows[m.group(1)] = (i, cells(line), m.group(2))
    bad = []
    skills = skill_files(tree)
    for plugin in plugin_folders(tree):
        if plugin not in rows:
            bad.append('README.md: the plugins table has no row for %r' % plugin)
            continue
        i, row, _ = rows[plugin]
        for path, (owner, skill) in skills.items():
            if owner == plugin and (len(row) < 2 or '`%s`' % skill not in row[1]):
                bad.append('README.md:%d: the row for %r does not name its skill %r' % (i, plugin, skill))
    for plugin, (i, _, target) in sorted(rows.items()):
        if plugin not in plugin_folders(tree):
            bad.append('README.md:%d: the plugins table names %r, which is not in plugins/' % (i, plugin))
        elif target != plugin:
            bad.append('README.md:%d: the row for %r links to plugins/%s' % (i, plugin, target))
    return bad

def routing_problems(tree):
    """The entry point's table sends each kind of work to a skill that exists, and misses none."""
    if ENTRY not in tree:
        return [ENTRY + ': the always-on entry point is missing']
    bad, routed = [], set()
    for i, line in enumerate(tree[ENTRY].split('\n'), 1):
        row = cells(line) if line.startswith('|') else []
        if len(row) < 3:
            continue
        skill = re.match(r'^`([a-z0-9-]+)`$', row[1])
        folder = re.match(r'^`(plugins/[\w./-]+?)/?`$', row[2])
        if not (skill and folder):
            continue
        routed.add(skill.group(1))
        if folder.group(1) + '/SKILL.md' not in tree:
            bad.append('%s:%d: the row for %r names a folder with no SKILL.md' % (ENTRY, i, skill.group(1)))
        elif folder.group(1).rsplit('/', 1)[-1] != skill.group(1):
            bad.append('%s:%d: the row names the skill %r and the folder of another' % (ENTRY, i, skill.group(1)))
    for path, (_, skill) in skill_files(tree).items():
        if path != ENTRY and skill not in routed:
            bad.append('%s: the routing table has no row for the skill %r' % (ENTRY, skill))
    return bad

NUMBERED = re.compile(r'^\d+\. \*\*')

def rule_problems(tree):
    """Each rule of the entry point has both its working form (a "#### name" heading) and
    its full text, and the two number as many rules. Agents work from the short form,
    so a rule on one side only is live at once. Whether the two agree in sense needs a reader."""
    if ENTRY not in tree:
        return []
    base = ENTRY.rsplit('/', 1)[0] + '/references/'
    forms, at, name = {}, {}, None
    for i, line in enumerate(tree[ENTRY].split('\n'), 1):
        m = re.match(r'^#### ([a-z0-9-]+)', line)
        if m:
            name = m.group(1)
            forms[name], at[name] = 0, i
        elif line.startswith('#'):
            name = None
        elif name and NUMBERED.match(line):
            forms[name] += 1
    texts = {p[len(base):-3] for p in tree if p.startswith(base) and p.endswith('.md')}
    bad = ['%s:%d: the rule %r has a working form and no full text at references/%s.md' % (ENTRY, at[name], name, name)
           for name in sorted(forms) if name not in texts]
    bad += ['%s%s.md: the rule has a full text and no working form (a "#### %s" heading) in SKILL.md'
            % (base, name, name) for name in sorted(texts - set(forms))]
    for name in sorted(texts & set(forms)):
        full = sum(1 for l in tree[base + name + '.md'].split('\n') if NUMBERED.match(l))
        if full != forms[name]:
            bad.append('%s:%d: the working form of %r numbers %d rules and its full text %d'
                       % (ENTRY, at[name], name, forms[name], full))
    return bad

def unnamed_references(tree):
    """Reference files their skill never names, as (problems, notes).

    A file nothing points to is never read. Under the design principles the scope
    check makes a new file and its row arrive in two pull requests, so there it is
    a note, not a failure."""
    bad, notes = [], []
    for path in skill_files(tree):
        home = path.rsplit('/', 1)[0]
        text = tree[path]
        for p in sorted(tree):
            if not (p.startswith(home + '/references/') and p.endswith('.md')):
                continue
            rel = p[len(home) + 1:]
            stem = rel.rsplit('/', 1)[-1][:-3]
            if '`%s`' % rel in text or re.search(r'^#### %s\b' % re.escape(stem), text, re.M):
                continue
            if p.startswith(run.REFS + '/'):
                notes.append('note: %s has no row in its SKILL.md yet; add it in a pull request of its own' % p)
            else:
                bad.append('%s: its SKILL.md never names it (`%s`), so it is never read' % (p, rel))
    return bad, notes

# --- content: pointers -----------------------------------------------------

LINK = re.compile(r'\]\(([^)\s]+)\)')
TICK = re.compile(r'`([^`\n]+)`')
PATHISH = re.compile(r'^[\w.@-]+(/[\w.@-]+)*/?$')
POINTS_AT = ('.md', '.json', '.yml', '.yaml', '.py')

def is_doc(path):
    """Markdown that speaks for this repository. The design principles reference files
    speak of other projects, and fixtures and eval cases are test inputs."""
    return path.endswith('.md') and not path.startswith((run.REFS + '/', FIXTURES, 'evals/'))

def own_urls(tree):
    """A pattern for web links to this repository's own files on main, built from the
    repository address in the plugin manifests; None when no manifest gives one."""
    homes = set()
    for p in tree:
        if re.match(r'^plugins/[^/]+/\.claude-plugin/plugin\.json$', p):
            manifest = read_json(tree, p)
            if isinstance(manifest, dict) and isinstance(manifest.get('repository'), str):
                homes.add(re.escape(manifest['repository'].rstrip('/')))
    if not homes:
        return None
    return re.compile(r'(?:%s)/(?:blob|tree)/main/([\w.@/-]+)' % '|'.join(sorted(homes)))

def pointer_problems(tree):
    """A relative link, a path in backticks, or a web link to this repository's own
    file on main, leads to something in the repository."""
    there = set(tree) | folders(tree)
    own = own_urls(tree)
    bad = []
    for path in sorted(tree):
        if not is_doc(path):
            continue
        here = path.rsplit('/', 1)[0] if '/' in path else ''
        fenced = False
        for i, line in enumerate(tree[path].split('\n'), 1):
            # Checked inside code blocks too: the README's block is pasted into other repositories.
            for target in (own.findall(line) if own else []):
                if target.rstrip('/.') not in there:
                    bad.append('%s:%d: the web link to this repository\'s %s leads nowhere' % (path, i, target))
            if run.FENCE.match(line):
                fenced = not fenced
            if fenced:
                continue
            for target in LINK.findall(line):
                if re.match(r'^[a-zA-Z][a-zA-Z0-9+.-]*:', target) or target.startswith('#'):
                    continue
                goal = posixpath.normpath(posixpath.join(here, target.split('#')[0].split('?')[0]))
                if goal not in there:
                    bad.append('%s:%d: the link to %s leads nowhere' % (path, i, target))
            for quoted in TICK.findall(line):
                for word in quoted.split():
                    if '/' not in word or not PATHISH.match(word):
                        continue
                    if not (word.endswith('/') or word.endswith(POINTS_AT)):
                        continue
                    goal = posixpath.normpath(word)
                    beside = posixpath.normpath(posixpath.join(here, word))
                    if beside in there or goal in there or any(p.endswith('/' + goal) for p in there):
                        continue
                    bad.append('%s:%d: the path `%s` leads to nothing in the repository' % (path, i, word))
    return bad

# --- content: eval cases ---------------------------------------------------

def eval_problems(tree):
    """Each eval case can fail: it has a prompt, a grader, and graders that name real skills."""
    bad = []
    known = {skill for _, skill in skill_files(tree).values()}
    for case in sorted({p.split('/')[1] for p in tree if p.startswith('evals/') and p.count('/') >= 2}):
        home = 'evals/' + case
        fields = front(tree.get(home + '/prompt.md', ''))
        if fields is None:
            bad.append(home + '/prompt.md: missing, or its frontmatter does not start on line 1')
        else:
            loaded = set()
            for rel in re.findall(r'"([^"]+)"', fields.get('plugins', '')):
                plugin = posixpath.normpath(posixpath.join(home, rel))
                loaded.add(plugin)
                if plugin + '/.claude-plugin/plugin.json' not in tree:
                    bad.append('%s/prompt.md: the plugin path %r leads to no plugin' % (home, rel))
            for name in plugin_folders(tree):
                if 'plugins/' + name not in loaded:
                    bad.append('%s/prompt.md: does not load the plugin %r, so the case cannot show it loading wrongly'
                               % (home, name))
        graders = [p for p in sorted(tree) if p.startswith(home + '/graders/') and p.endswith('.md')]
        if not graders:
            bad.append(home + ': no grader, so the case would pass without testing anything')
        for g in graders:
            fields = front(tree[g])
            if not fields or not fields.get('type'):
                bad.append(g + ': a grader needs frontmatter, on line 1, with a type')
            elif fields.get('tool') == 'Skill':
                # A grader that expects a skill NOT to load passes for ever once the skill is renamed.
                m = re.search(r'([a-z0-9][a-z0-9-]*)"$', fields.get('input_match', ''))
                if not m:
                    bad.append(g + ': cannot tell which skill its input_match names; end the pattern with the name and a closing quote')
                elif m.group(1) not in known:
                    bad.append('%s: names the skill %r, which is not in plugins/' % (g, m.group(1)))
    return bad

# --- content: the shape of a design principles reference file ----------------

DATE = re.compile(r'^Last refreshed: (\d{4})-(\d{2})-(\d{2})$')
MAX_LINES = 150

def shape_problems(tree):
    """A reference file starts with its date, records what changed, ends with its
    sources and stays short. A file built on seats also has its cost section; the
    files not yet rebuilt were written before that section was asked of them."""
    bad = []
    for p in sorted(tree):
        if not p.startswith(run.REFS + '/'):
            continue
        if not re.match(r'^([a-z0-9-]+/)*[a-z0-9-]+\.md$', p[len(run.REFS) + 1:]):
            # scan, seats and headings read "*.md" only, so no other file may lie where they look.
            bad.append(p + ': only Markdown files named in lowercase letters, digits and hyphens may lie here')
            continue
        lines = tree[p].split('\n')
        m = DATE.match(lines[0])
        try:
            datetime.date(*map(int, m.groups()))
        except (AttributeError, ValueError):
            bad.append(p + ':1: must start with "Last refreshed: YYYY-MM-DD", a real date')
        heads = [l[3:].strip() for l in lines if l.startswith('## ')]
        if not any(h.startswith('Changed since last refresh') for h in heads):
            bad.append(p + ': no "Changed since last refresh" section')
        # The scan stops reading for links at the first "Sources" heading, so there is one, and it is last.
        if not heads or not heads[-1].startswith('Sources') or sum(h.startswith('Sources') for h in heads) != 1:
            bad.append(p + ': must end with its "Sources" section, and have only one')
        if tree[p].count('\n') > MAX_LINES:
            bad.append('%s: %d lines, over %d' % (p, tree[p].count('\n'), MAX_LINES))
        seated = any(run.SEATS_LINE.match(l) for l in lines)
        if seated and not any(h.startswith('Reducing cost without losing quality') for h in heads):
            bad.append(p + ': built on seats, and without its "Reducing cost without losing quality" section')
    return bad

# --- hidden characters -----------------------------------------------------

UNSEEN_KINDS = {'Cc', 'Cf', 'Co', 'Cs', 'Zl', 'Zp'}
FILLERS = {0x034F, 0x115F, 0x1160, 0x3164, 0xFFA0}

def unseen(ch):
    """True for a character its reader cannot see: a control other than tab; a format or
    private-use character (zero-width, direction marks); a line or paragraph separator;
    a tag character or variation selector; or a filler that shows as nothing.
    Unassigned characters are left out: which those are changes with the Python version."""
    if ' ' <= ch <= '~' or ch == '\t':
        return False
    cp = ord(ch)
    return (unicodedata.category(ch) in UNSEEN_KINDS or 0xFE00 <= cp <= 0xFE0F
            or 0xE0000 <= cp <= 0xE007F or 0xE0100 <= cp <= 0xE01EF or cp in FILLERS)

def hidden_problems(tree, machinery):
    """No file holds a character its reader cannot see: the owner approves a change by
    reading it. The fixtures hold such characters on purpose."""
    bad = []
    for p in sorted(tree):
        if p.startswith(FIXTURES) or p.startswith(MACHINERY) != machinery:
            continue
        for i, line in enumerate(tree[p].split('\n'), 1):
            found = sorted({'U+%04X' % ord(ch) for ch in line if unseen(ch)})
            if found:
                bad.append('%s:%d: hidden or control character (%s)' % (p, i, ', '.join(found)))
    return bad

# --- machinery: the workflows ------------------------------------------------

USES = re.compile(r'^\s*(?:-\s+)?uses:\s*([^\s#]+)')
PINNED = re.compile(r'^[\w.-]+/[\w./-]+@[0-9a-f]{40}$')
RUN = re.compile(r'^\s*(?:-\s+)?run:\s*(.*)$')

def workflow_problems(tree):
    """Each workflow states its permissions, pins the actions it runs to a commit,
    and passes values to its scripts through env, never by writing them into the script."""
    bad = []
    for p in sorted(tree):
        if not re.match(r'^\.github/workflows/[^/]+\.ya?ml$', p):
            continue
        lines = tree[p].split('\n')
        if not any(l.startswith('permissions:') for l in lines):
            bad.append(p + ': no top-level "permissions:"; state the least the workflow needs')
        script = None  # the column of a "run:" key while its script goes on
        for i, line in enumerate(lines, 1):
            m = USES.match(line)
            if m:
                action = m.group(1).strip('"\'')
                if not (action.startswith(('./', 'docker://')) or PINNED.match(action)):
                    bad.append('%s:%d: pin the action to a full commit SHA, with its version in a comment' % (p, i))
            if script is not None and line.strip() and len(line) - len(line.lstrip()) <= script:
                script = None
            if script is not None:
                if '${{' in line:
                    bad.append('%s:%d: an expression inside a run script; pass the value through env' % (p, i))
                continue
            m = RUN.match(line)
            if m:
                if m.group(1) in ('', '|', '>', '|-', '>-', '|+', '>+'):
                    script = line.index('run:')
                elif '${{' in m.group(1):
                    bad.append('%s:%d: an expression inside a run script; pass the value through env' % (p, i))
    return bad

# --- the two groups ----------------------------------------------------------

def content_problems(tree):
    """What agents load and the owner reads. checks.yml runs main's copy of this on a
    pull request's files, so a pull request cannot change the measure it is judged by."""
    unnamed, notes = unnamed_references(tree)
    bad = (path_problems(tree) + json_problems(tree) + manifest_problems(tree) + skill_problems(tree)
           + forbidden_problems(tree) + hook_problems(tree) + readme_problems(tree) + routing_problems(tree) + rule_problems(tree) + unnamed
           + pointer_problems(tree) + eval_problems(tree) + shape_problems(tree)
           + hidden_problems(tree, machinery=False))
    return bad, notes

def machinery_problems(tree):
    """The checks and the workflows themselves. This runs from the pull request's own
    copy only: GitHub runs or ignores a pull request's workflow files by its own rules,
    and a branch cut before a change to them still carries the old ones."""
    return workflow_problems(tree) + hidden_problems(tree, machinery=True)

# --- kept: what was published stays --------------------------------------------

def names_in(paths):
    out = set()
    for p in paths:
        m = re.match(r'^plugins/([^/]+)/\.claude-plugin/plugin\.json$', p)
        if m:
            out.add(m.group(1))
        m = SKILL_FILE.match(p)
        if m:
            out.add('%s:%s' % m.groups())
    return out

def names_problems(old_paths, new_paths, renamed=()):
    """Plugin and skill names are permanent once published: a rename breaks installs.

    The one way out is the marketplace's own "renames" map, which moves installs of a
    former plugin name to its new one: a plugin named there may go, with its skills."""
    return ['%s: the name is gone; a published plugin or skill name is permanent, since a rename breaks installs'
            % n for n in sorted(names_in(old_paths) - names_in(new_paths)) if n.split(':')[0] not in renamed]

def seated(text):
    return any(run.SEATS_LINE.match(l) for l in text.split('\n'))

def seats_kept_problems(old, new):
    """A reference file built on seats stays so: without its "Seats:" line the seats
    check would stop reading it. old and new are {path: text}."""
    return ['%s: built on seats before this change, and without its "Seats:" line after it' % p
            for p in sorted(old) if p in new and seated(old[p]) and not seated(new[p])]

def git(repo, *args):
    return subprocess.run(('git', '-C', repo) + args, capture_output=True, encoding='utf-8', check=True).stdout

def kept_changes(repo, base, head):
    # Compared with where the branch left the base, so what the base gained since is not counted as gone.
    fork = git(repo, 'merge-base', base, head).strip()
    before = git(repo, 'ls-tree', '-r', '--name-only', fork).splitlines()
    after = git(repo, 'ls-tree', '-r', '--name-only', head).splitlines()
    try:
        renamed = json.loads(git(repo, 'show', '%s:%s' % (head, MARKET))).get('renames') or {}
    except (subprocess.CalledProcessError, ValueError, AttributeError):
        renamed = {}
    files = [p for p in before if p in after and p.startswith(run.REFS + '/') and p.endswith('.md')]
    old = {p: git(repo, 'show', '%s:%s' % (fork, p)) for p in files}
    new = {p: git(repo, 'show', '%s:%s' % (head, p)) for p in files}
    return names_problems(before, after, set(renamed)) + seats_kept_problems(old, new)

# --- selftest ----------------------------------------------------------------

def selftest():
    fails = []
    fx = os.path.join(HERE, 'fixtures')
    good, bad = load_tree(os.path.join(fx, 'repo', 'good'))
    found = bad + content_problems(good)[0] + machinery_problems(good)
    if found or not good:
        fails.append('repo/good: expected pass, got %s' % (found or 'no files'))
    with open(os.path.join(fx, 'repo', 'cases.json'), encoding='utf-8') as f:
        cases = json.load(f)
    for c in cases:
        tree = dict(good)
        for path, text in c.get('set', {}).items():
            tree.pop(path, None)
            if text is not None:
                tree[path] = text
        for path, (old, new) in c.get('replace', {}).items():
            if old not in tree.get(path, ''):
                fails.append('repo %r: the case replaces text that %s does not hold' % (c['name'], path))
            tree[path] = tree.get(path, '').replace(old, new)
        for path, n in c.get('grow', {}).items():
            tree[path] = tree.get(path, '') + '- one more line\n' * n
        got = content_problems(tree)[0] + machinery_problems(tree)
        want = c['expect']
        if want is None and got:
            fails.append('repo %r: expected pass, got %s' % (c['name'], got))
        elif want is not None and not any(want in g for g in got):
            fails.append('repo %r: expected a problem saying %r, got %s' % (c['name'], want, got or 'pass'))
    with open(os.path.join(fx, 'kept.json'), encoding='utf-8') as f:
        kept = json.load(f)
    for c in kept['names']:
        got = 'fail' if names_problems(c['old'], c['new'], set(c.get('renames', []))) else 'pass'
        if got != c['expect']:
            fails.append('kept names %r: expected %s, got %s' % (c['name'], c['expect'], got))
    for c in kept['seats']:
        got = 'fail' if seats_kept_problems(c['old'], c['new']) else 'pass'
        if got != c['expect']:
            fails.append('kept seats %r: expected %s, got %s' % (c['name'], c['expect'], got))
    # Reading the tree: a file that is not text is refused, and so is a link where the system can make one.
    with tempfile.TemporaryDirectory() as tmp:
        with open(os.path.join(tmp, 'blob.md'), 'wb') as f:
            f.write(b'\xff\xfe\x00')
        with open(os.path.join(tmp, 'plain.md'), 'w', encoding='utf-8') as f:
            f.write('plain\n')
        want = ['blob.md: not UTF-8 text']
        try:
            os.symlink(os.path.join(tmp, 'plain.md'), os.path.join(tmp, 'link.md'))
            want.append('link.md: a symbolic link; keep real files only')
        except (OSError, NotImplementedError):
            pass
        tree, bad = load_tree(tmp)
        if bad != want or tree != {'plain.md': 'plain\n'}:
            fails.append('load_tree: expected %s and one file, got %s and %s' % (want, bad, sorted(tree)))
    return fails

# --- main --------------------------------------------------------------------

FLAGS = {'all': {'--root'}, 'content': {'--root'}, 'machinery': {'--root'},
         'kept': {'--repo', '--base', '--head'}, 'selftest': set()}

def report(name, bad, ok=None):
    print('\n'.join(bad) if bad else ok or name + ' ok')
    return bool(bad)

def main(argv):
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='backslashreplace')
    cmd = argv[0] if argv and not argv[0].startswith('--') else 'all'
    rest = argv[1:] if argv and not argv[0].startswith('--') else argv
    args = dict(zip(rest[0::2], rest[1::2]))
    # A flag this command does not take is an error, never a silent default.
    if cmd not in FLAGS or len(rest) % 2 or set(args) - FLAGS[cmd] or (cmd == 'kept' and set(args) != FLAGS[cmd]):
        print(__doc__)
        return 2
    if cmd == 'selftest':
        return int(report('selftest', selftest()))
    if cmd == 'kept':
        return int(report('kept', kept_changes(args['--repo'], args['--base'], args['--head'])))
    root = args.get('--root', os.path.dirname(HERE) if cmd == 'all' else '.')
    tree, unread = load_tree(root)
    if MARKET not in tree:
        print('%s: not found under %s; is this the repository root?' % (MARKET, root))
        return 1
    failed = False
    if cmd == 'all':
        failed |= report('fixtures', run.selftest() + selftest())
    if cmd in ('all', 'content'):
        bad, notes = content_problems(tree)
        failed |= report('content', unread + bad, 'content ok: %d files' % len(tree))
        if notes:
            print('\n'.join(notes))
    if cmd in ('all', 'machinery'):
        failed |= report('machinery', (unread if cmd == 'machinery' else []) + machinery_problems(tree))
    if cmd == 'all':
        files, bad = run.scan_root(root)
        failed |= report('scan', bad if files else ['no reference files found under ' + run.REFS],
                         'scan ok: %d files' % len(files))
        failed |= report('seats', run.seats_root(root))
    return int(failed)

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
