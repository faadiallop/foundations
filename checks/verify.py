"""Verifies that the repository holds together: what one file says of another is true.

Usage (run with python3 -I, so nothing is imported from the files being checked):
  verify.py [--root DIR]                            everything below that needs no base: the
                                                    fixtures of both scripts, then content,
                                                    machinery, scan, seats and the script tests.
                                                    Run it before opening a pull request.
  verify.py content --root DIR                      what agents load and the owner reads
  verify.py machinery --root DIR                    the checks and the workflows themselves
  verify.py scripts --root DIR                      runs the tests of check_tickets.py
  verify.py kept --repo DIR --base SHA --head SHA   no published name or Seats line is gone
  verify.py selftest                                every fixture gives its expected result

The files checked are data. This script reads them and never runs them.
Exit status is 1 when any check fails. See checks/README.md for the map.
"""
import contextlib
import datetime
import io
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

# --- reading the tree ------------------------------------------------------

def load_tree(root):
    """Every file under root as {path: text}, with the problems met while reading.

    The owner approves a change by reading it, so a file that cannot be read as
    text, or that stands in for another file, is a problem in itself."""
    tree, bad = {}, []
    for folder, dirs, files in os.walk(root):
        # Git never tracks a path with a ".git" part, so a folder that holds one (another
        # checkout, or a worktree) is no part of this repository. No other folder is skipped,
        # whatever its name: a pull request's files are judged wherever they lie.
        dirs[:] = sorted(d for d in dirs
                         if d != '.git' and not os.path.lexists(os.path.join(folder, d, '.git')))
        for name in sorted(dirs + files):
            full = os.path.join(folder, name)
            path = os.path.relpath(full, root).replace(os.sep, '/')
            if os.path.islink(full):
                bad.append(path + ': a symbolic link; keep real files only')
                if name in dirs:
                    dirs.remove(name)
            elif name in files:
                try:
                    # Read without translating line ends, so a lone carriage return stays to be seen.
                    with open(full, encoding='utf-8', newline='') as f:
                        tree[path] = f.read().replace('\r\n', '\n')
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
ONE_LINE = re.compile(r'^[A-Za-z_][\w-]*:[ \t]+\S')
QUOTED = re.compile(r'^"(?:[^"\\]|\\.)*"$')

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
        else:
            bad.append(path + ': must hold a JSON object')
    for folder in plugin_folders(tree):
        if folder not in listed:
            bad.append('plugins/%s: no entry in %s' % (folder, MARKET))
    return bad

# --- content: skills -------------------------------------------------------

SKILL_KEYS = {'name', 'description', 'when_to_use', 'license'}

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
        # The two fields that matter are in double quotes, since an unquoted value may hold
        # a sign that YAML reads as something else.
        bad += frontmatter_form_problems(path, text)
        keys = [l.split(':', 1)[0] for l in front_block(text).split('\n') if l.strip()]
        raw = dict(FIELD.findall(front_block(text)))
        if not QUOTED.match(raw.get('name', '')) or not QUOTED.match(raw.get('description', '')):
            bad.append(path + ': write name and description in double quotes, each on one line')
        for key in sorted(set(keys) - SKILL_KEYS):
            # A skill's frontmatter can also grant tools or declare hooks; this check reads neither.
            bad.append('%s: the frontmatter field %r is not one this check reads' % (path, key))
        name = fields.get('name', '')
        if name != folder:
            bad.append('%s: name %r does not match its folder' % (path, name))
        elif not KEBAB.match(name) or len(name) > 64:
            bad.append('%s: name %r must be 64 characters or fewer, in lowercase letters, digits and hyphens'
                       % (path, name))
        description = fields.get('description', '')
        if not description:
            bad.append(path + ': no description')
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

MINIATURE = FIXTURES + 'repo/'

def miniature_problems(tree):
    """The miniature repository the checks test themselves on stays JSON: a folder of real
    files would be taken for the real thing by a tool that walks the repository."""
    return ['%s: the miniature repository in %s is kept as JSON files only' % (p, MINIATURE)
            for p in sorted(tree) if p.startswith(MINIATURE) and not p.endswith('.json')]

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

def handlers(node):
    """Every object with a "type" anywhere inside a parsed hooks object: the things a hook runs."""
    if isinstance(node, dict):
        if 'type' in node:
            yield node
        for value in node.values():
            yield from handlers(value)
    elif isinstance(node, list):
        for item in node:
            yield from handlers(item)

def hook_problems(tree):
    """A hook runs on every machine that loads the plugin, so a hook here may only say
    a fixed sentence. And only the entry point's plugin hooks the start of a session:
    each such hook is paid for in every session."""
    home = ENTRY.split('/')[1]
    bad = []
    for p in sorted(tree):
        m = re.match(r'^plugins/([^/]+)/(hooks/hooks\.json|\.claude-plugin/plugin\.json)$', p)
        if not m:
            continue
        data = read_json(tree, p)
        hooks = data.get('hooks') if isinstance(data, dict) else None
        if p.endswith('/hooks.json') and (not isinstance(data, dict) or set(data) - {'description', 'hooks'}):
            bad.append(p + ': a hooks file holds "description" and "hooks", and nothing else')
        if hooks is not None and not isinstance(hooks, dict):
            bad.append('%s: "hooks" must be the hooks themselves, not the path of another file, which this check would not read' % p)
        if m.group(1) != home and isinstance(hooks, dict) and 'SessionStart' in hooks:
            bad.append('%s: a session-start hook outside the %s plugin; the entry point routes to each skill instead'
                       % (p, home))
        for handler in handlers(hooks):
            if handler.get('type') != 'command' or set(handler) - {'type', 'command'}:
                bad.append('%s: a hook may only be {"type": "command", "command": "echo \'...\'"}, with nothing more' % p)
        for command in commands(hooks):
            if not SAYS_ONLY.match(command):
                bad.append("%s: a hook command must be echo '...' with one fixed sentence; this one would run on every machine that loads the plugin"
                           % p)
    return bad

# A plugin can run things by more ways than a hooks file: a manifest key that points at
# other hooks, an MCP or LSP server, a folder of commands or agents. This check reads
# none of those, so it refuses them. To add one, change this check first.
PLUGIN_FILE = re.compile(r'^plugins/[^/]+/(\.claude-plugin/plugin\.json|hooks/hooks\.json|skills/[^/]+/.+'
                         r'|README\.md|LICENSE(\.md|\.txt)?)$')
MANIFEST_KEYS = {'name', 'displayName', 'description', 'version', 'author', 'homepage', 'repository',
                 'license', 'keywords'}
MARKET_KEYS = {'name', 'description', 'owner', 'plugins', 'renames'}

def component_problems(tree):
    """A plugin holds its manifest, its hooks file and its skills, and the manifests
    hold only the keys this check knows, so nothing a plugin loads or runs goes unread.
    No plugin's parts lie anywhere else, where a tool could load them and this check would not read them."""
    bad = ['%s: a plugin holds only .claude-plugin/plugin.json, hooks/hooks.json, skills/ and a README or LICENSE'
           % p for p in sorted(tree) if p.startswith('plugins/') and p.count('/') >= 2 and not PLUGIN_FILE.match(p)]
    bad += ['%s: a plugin manifest or hooks file outside plugins/<name>/, where this check does not read it' % p
            for p in sorted(tree)
            if not p.startswith(('plugins/', FIXTURES)) and p != MARKET
            and ('/.claude-plugin/' in '/' + p or re.search(r'(^|/)hooks/hooks\.json$', p))]
    market = read_json(tree, MARKET)
    if isinstance(market, dict):
        for key in sorted(set(market) - MARKET_KEYS):
            bad.append('%s: the key %r is not one this check reads' % (MARKET, key))
        for entry in market['plugins'] if isinstance(market.get('plugins'), list) else []:
            for key in sorted(set(entry) - MANIFEST_KEYS - {'source'}) if isinstance(entry, dict) else []:
                bad.append('%s: the key %r in a plugin entry is not one this check reads' % (MARKET, key))
    for p in sorted(tree):
        if re.match(r'^plugins/[^/]+/\.claude-plugin/plugin\.json$', p):
            manifest = read_json(tree, p)
            for key in sorted(set(manifest) - MANIFEST_KEYS) if isinstance(manifest, dict) else []:
                bad.append('%s: the key %r is not one this check reads; hooks go in hooks/hooks.json' % (p, key))
    return bad

UNSAFE_NAME = re.compile(r'[<>:"|?*\\\x00-\x1f]|[. ]$|^(con|prn|aux|nul|com[1-9]|lpt[1-9])(\.|$)', re.I)

def path_problems(tree):
    """Every path can be checked out on every system and read in a listing: no two differ
    only in letter case (on Windows and macOS one would replace the other), none has a
    name Windows refuses, and none holds a character that cannot be seen."""
    bad, seen = [], {}
    for p in sorted(set(tree) | folders(tree)):
        if p.casefold() in seen:
            bad.append('%s: differs from %s only in letter case' % (p, seen[p.casefold()]))
        seen[p.casefold()] = p
        if UNSAFE_NAME.search(p.rsplit('/', 1)[-1]):
            bad.append(p + ': a name Windows cannot hold')
        if any(unseen(ch) for ch in p):
            bad.append(ascii(p) + ': a hidden or control character in the name')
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
    # A rule's full text lies directly in references/; a folder there (the owner's works)
    # holds other reading, not rules.
    texts = {p[len(base):-3] for p in tree
             if p.startswith(base) and p.endswith('.md') and '/' not in p[len(base):]}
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

REF_NAME = re.compile(r'^([a-z0-9-]+/)*[a-z0-9-]+\.md$')

def unnamed_references(tree):
    """Reference files their skill never names, as (problems, notes).

    A file nothing points to is never read. Under the domain principles the scope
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
            if run.ref_root(p):
                if REF_NAME.match(p[len(run.ref_root(p)) + 1:]):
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
    """Markdown that speaks for this repository. The domain principles reference files
    speak of other projects, and fixtures and eval cases are test inputs."""
    return path.endswith('.md') and not run.ref_root(path) and not path.startswith((FIXTURES, 'evals/'))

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
                    # The fixtures hold a miniature of this repository, with the same names,
                    # so a path there must not answer for a real one.
                    if beside in there or goal in there or any(
                            p.endswith('/' + goal) for p in there if not p.startswith(FIXTURES)):
                        continue
                    bad.append('%s:%d: the path `%s` leads to nothing in the repository' % (path, i, word))
    return bad

# --- content: eval cases ---------------------------------------------------

def frontmatter_form_problems(path, text):
    """This reader takes one form of frontmatter only, so any other form fails and cannot pass unread:
    each field once, on one line, as "key: value"."""
    lines = [l for l in front_block(text).split('\n') if l.strip()]
    keys = [l.split(':', 1)[0] for l in lines]
    if not all(ONE_LINE.match(l) for l in lines) or len(keys) != len(set(keys)):
        return [path + ': write each frontmatter field once, on one line, as "key: value"']
    return []

# The eval command writes its results here when it is run by hand without --output-dir.
EVAL_RESULTS = 'evals/results/'
# The agent under test holds the owner's token. It may load skills, search the web, and read.
# A bare Read is confined by the eval tool itself to the plugins the case names, and this check
# lets a case load plugins from inside plugins/ only. A Read(pattern) is refused: the agent works
# in a scratch folder of its own, so a pattern read nothing in a real run; every pattern is refused.
EVAL_TOOLS = {'Skill', 'WebSearch', 'Read'}

def eval_groups(tree):
    """The folders under evals/ that hold cases: routing, and each plugin's own."""
    return {'routing'} | set(plugin_folders(tree))

def eval_homes(tree):
    """The folder of each eval case: evals/<case>/, or evals/routing/<case>/ or evals/<plugin>/<case>/."""
    groups, homes = eval_groups(tree), set()
    for p in tree:
        parts = p.split('/')
        if parts[0] != 'evals' or len(parts) < 3 or p.startswith(EVAL_RESULTS):
            continue
        homes.add('/'.join(parts[:3]) if parts[1] in groups and len(parts) >= 4 else '/'.join(parts[:2]))
    return sorted(homes)

# A skill line holding !`command` asks Claude Code to run that command when the skill
# loads; in the eval job it would run beside the owner's token.
SHELL_IN_SKILL = re.compile(r'!`')

def skill_shell_problems(tree):
    return ['%s:%d: !`...` runs a shell command when the skill loads; write the command without the "!"' % (p, i)
            for p in sorted(tree) if re.match(r'^plugins/[^/]+/skills/.+\.md$', p)
            for i, line in enumerate(tree[p].split('\n'), 1) if SHELL_IN_SKILL.search(line)]

def routing_gate(tree):
    # The set is the owner's own: it is asked for where Wright, the plugin that routes by it, is.
    return routing_set_problems(tree) if 'plugins/wright/.claude-plugin/plugin.json' in tree else []

def eval_problems(tree):
    """Each eval case can fail: it has a prompt, a grader, and graders that name real skills.
    And each loads only this repository's plugins: the eval job runs the cases with the owner's
    token, after this check has passed on the files of the pull request."""
    # The eval command finds a case wherever it lies and runs it, at the owner's cost.
    bad = ['%s: an eval case must lie at evals/<name>/, evals/routing/<name>/ or evals/<plugin>/<name>/; the eval command would find this one and run it too' % p
           for p in sorted(tree)
           if p.rsplit('/', 1)[-1] == 'prompt.md' and not re.match(r'^evals/[^/]+/[^/]+$', p)
           and any(q.startswith(p[:-len('prompt.md')] + 'graders/') for q in tree)
           and p[:-len('/prompt.md')] not in eval_homes(tree)]
    # case.yaml can name plugins and set-up scripts this check does not read; the cases here use prompt.md.
    bad += ['%s: write an eval case as prompt.md and graders/*.md; this check does not read case.yaml' % p
            for p in sorted(tree) if p.rsplit('/', 1)[-1] == 'case.yaml']
    known = {skill for _, skill in skill_files(tree).values()}
    for home in eval_homes(tree):
        fields = front(tree.get(home + '/prompt.md', ''))
        if fields is None:
            bad.append(home + '/prompt.md: missing, or its frontmatter does not start on line 1')
        else:
            bad += frontmatter_form_problems(home + '/prompt.md', tree[home + '/prompt.md'])
            # The agent under test has the owner's token in its environment and follows the
            # pull request's skills, so it gets the tools above and no other.
            tools = [x.strip().strip('"\'') for x in fields.get('allowed_tools', '').strip('[]').split(',')]
            for tool in tools:
                if tool.startswith('Read('):
                    bad.append('%s/prompt.md: allowed_tools %s is refused as a rule: in a real run Read(plugins/**) read '
                               'nothing, because a case\'s agent works in a scratch folder; write a bare Read, '
                               'which the eval tool confined to the plugins the case names' % (home, tool))
            if not fields.get('allowed_tools') or any(x not in EVAL_TOOLS and not x.startswith('Read(') for x in tools):
                bad.append('%s/prompt.md: allowed_tools may be Skill, Read and WebSearch only; '
                           'the agent under test holds the owner token' % home)
            loaded = set()
            for rel in re.findall(r'"([^"]+)"', fields.get('plugins', '')):
                plugin = posixpath.normpath(posixpath.join(home, rel))
                loaded.add(plugin)
                if not re.match(r'^plugins/[^/]+$', plugin):
                    bad.append('%s/prompt.md: the plugin path %r leads outside plugins/, where this check does not read'
                               % (home, rel))
                elif plugin + '/.claude-plugin/plugin.json' not in tree:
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
            elif fields['type'] not in FREE_GRADERS:
                bad.append('%s: a judged grader (type %s); eval cases are graded on the record of tool calls only' % (g, fields['type']))
            elif fields.get('tool') == 'Skill':
                # A grader that expects a skill NOT to load passes for ever once the skill is renamed.
                m = re.search(r'([a-z0-9][a-z0-9-]*)"$', fields.get('input_match', ''))
                if not m:
                    bad.append(g + ': cannot tell which skill its input_match names; end the pattern with the name and a closing quote')
                elif m.group(1) not in known:
                    bad.append('%s: names the skill %r, which is not in plugins/' % (g, m.group(1)))
    return bad

# --- content: the routing set ---------------------------------------------------

# A grader is judged when a model reads the reply (llm, baseline). The routing cases are graded
# by the record of tool calls alone: which skills loaded, which files were read, and whether a
# search was made.
FREE_GRADERS = {'regex', 'tool_order', 'tool_used', 'file_exists'}

REF = 'skills/domain-principles/references/'
STEP = 'skills/wright/references/'
ROUTING_ENTRY = 'skill:thought-and-word-rules'
NOT_OTHERS = ['noskill:domain-principles', 'noskill:wright', 'noskill:auto-research-writer',
              'noread:skills/thought-and-word-rules/references/']

# The blueprint's table: each case, filed by the plugin it belongs to (skill-level cases under
# routing), so the reviewer can run the changed plugin's cases; each leaf name is unique.
# For each case, and what it must pass on besides the entry point loading.
# "skill:X" loaded, "read:P" read, "search" searched; "noskill", "noread", "nosearch": never.
ROUTING_CASES = {
    'domain-principles/pick-1': ['read:' + REF + 'theology.md'],
    'domain-principles/pick-2': ['read:' + REF + 'engineering/devops-cicd.md', 'noskill:wright'],
    'domain-principles/two-domains': ['read:' + REF + 'theology.md', 'read:' + REF + 'writing/nonfiction.md'],
    'domain-principles/no-file': ['skill:domain-principles', 'search', 'noread:' + REF],
    'domain-principles/narrow-topic': ['read:' + REF + 'engineering/devops-cicd.md', 'nosearch'],
    'wright/bench': ['skill:wright', 'noread:' + STEP],
    'wright/answer': ['skill:wright', 'noread:' + STEP + 'blueprint.md', 'read:' + REF + 'theology.md'],
    'wright/story': ['read:' + STEP + 'design.md', 'read:' + REF + 'writing/fiction.md'],
    'wright/small-fix': ['read:' + STEP + 'blueprint.md', 'noread:' + STEP + 'design.md',
                          'read:' + REF + 'engineering/architecture-and-code.md'],
    'wright/answer-and-fix': ['skill:wright', 'read:' + STEP + 'blueprint.md'],
    'wright/screen': ['read:' + STEP + 'design.md'],
    'wright/small-task': ['noread:' + STEP + 'design.md', 'noread:' + STEP + 'blueprint.md'],
    'routing/plain': NOT_OTHERS,
    'routing/message': NOT_OTHERS,
    'routing/library': ['skill:auto-research-writer'],
    'routing/near-miss': ['noskill:auto-research-writer'],
}

def grader_asks(fields, want):
    """Whether a tool_used grader asks what `want` (in the words of ROUTING_CASES) says."""
    if fields.get('type') != 'tool_used':
        return False
    kind, _, what = want.partition(':')
    never = kind.startswith('no')
    tool = {'skill': 'Skill', 'read': 'Read', 'search': 'WebSearch'}[kind[2:] if never else kind]
    if fields.get('tool') != tool:
        return False
    # "never" is max 0; "loaded or read" has no max of 0 and no min of 0.
    if (fields.get('max') == '0') != never or (not never and fields.get('min') == '0'):
        return False
    return what in fields.get('input_match', '').replace('\\', '')

def routing_set_problems(tree):
    """The 16 routing cases exist as the blueprint's table says, each graded by free graders only."""
    homes = {p[len('evals/'):-len('/prompt.md')] for p in tree
             if re.match(r'^evals/[^/]+(/[^/]+)?/prompt\.md$', p)}
    bad = ['%s: not one of the 16 routing cases, or filed in the wrong folder' % h for h in sorted(homes)
           if h not in ROUTING_CASES]
    for name, wants in sorted(ROUTING_CASES.items()):
        home = 'evals/' + name
        if home + '/prompt.md' not in tree:
            bad.append('%s: a routing case is missing' % name)
            continue
        met, asked = set(), [ROUTING_ENTRY] + wants
        for g in sorted(p for p in tree if p.startswith(home + '/graders/') and p.endswith('.md')):
            fields = front(tree[g]) or {}
            if fields.get('type') not in FREE_GRADERS:
                bad.append('%s: a judged grader (type %s); a routing case is graded on the record of tool calls only'
                           % (g, fields.get('type')))
                continue
            hits = [w for w in asked if grader_asks(fields, w)]
            met.update(hits)
            if not hits:
                bad.append('%s: a grader the routing set does not ask for' % g)
        bad += ['%s: no grader for %s' % (name, w.replace(':', ' ')) for w in asked if w not in met]
    return bad

# --- content: tests that read a skill's prose --------------------------------

TEST_FILE = re.compile(r'(^|/)test_[^/]*\.py$')
READS_PROSE = re.compile(r'SKILL\.md|CLAUDE\.md|README\.md|["\'/]references["\'/]|r?glob\(\s*["\'][^"\']*\.md')

def prose_test_problems(tree):
    """A test that reads a skill's prose cannot say what the prose means, and breaks when the
    wording changes. The reviewer reads the prose; a test checks a script."""
    return ["%s:%d: a test that reads a skill's prose or the repo's instructions (SKILL.md, references, CLAUDE.md, README.md); test the script and leave the prose to the reviewer"
            % (p, i) for p in sorted(tree) if TEST_FILE.search(p)
            for i, line in enumerate(tree[p].split('\n'), 1) if READS_PROSE.search(line)]

# --- scripts: the tests of check_tickets.py ------------------------------------

TICKET_TEST = re.compile(r'^plugins/[^/]+/skills/[^/]+/scripts/test_check_tickets\.py$')

GATE_DIR = '.github/scripts'
GATE_TESTS = ('test_wright_gate.py', 'test_wright_lead_model.py', 'test_wright_stop.py', 'test_wright_end.py')

def script_problems(root, tree):
    """Runs the tests of check_tickets.py and of the scripts of Wright's build workflow;
    their output is the evidence when one fails. A missing test fails too."""
    tests = sorted(p for p in tree if TICKET_TEST.match(p))
    bad = [] if tests else ['no test_check_tickets.py under plugins/<name>/skills/<skill>/scripts/']
    runs = [(os.path.dirname(os.path.join(root, *p.split('/'))), os.path.basename(p), p) for p in tests]
    for name in GATE_TESTS:
        path = GATE_DIR + '/' + name
        if path in tree:
            tests.append(path)
            runs.append((os.path.join(root, *GATE_DIR.split('/')), name, path))
        else:
            bad.append('no %s under %s/' % (name, GATE_DIR))
    for here, pattern, p in runs:
        run_ = subprocess.run([sys.executable, '-I', '-B', '-m', 'unittest', 'discover', '-s', here,
                               '-p', pattern], cwd=root, capture_output=True, text=True, timeout=300)
        if run_.returncode:
            bad.append('%s: its tests fail\n%s' % (p, (run_.stdout + run_.stderr).rstrip()))
    return bad, len(tests)

# --- content: the shape of a domain principles reference file ----------------

DATE = re.compile(r'^Last refreshed: (\d{4})-(\d{2})-(\d{2})$')
MAX_LINES = 150

def shape_problems(tree):
    """A reference file starts with its date, records what changed, ends with its
    sources and stays short. An engineering file built on seats also has its cost
    section; the files not yet rebuilt were written before that section was asked of them."""
    bad = []
    for p in sorted(tree):
        root = run.ref_root(p)
        if not root:
            continue
        if not REF_NAME.match(p[len(root) + 1:]):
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
        # Cost is a constraint on a change, so only the engineering files carry its section.
        engineering = p.startswith(run.REFS + '/engineering/')
        if seated and engineering and not any(h.startswith('Reducing cost without losing quality') for h in heads):
            bad.append(p + ': built on seats, and without its "Reducing cost without losing quality" section')
    return bad

# --- hidden characters -----------------------------------------------------

UNSEEN_KINDS = {'Cc', 'Cf', 'Co', 'Cs', 'Zl', 'Zp'}
FILLERS = {0x034F, 0x115F, 0x1160, 0x17B4, 0x17B5, 0x180B, 0x180C, 0x180D, 0x180F, 0x3164, 0xFFA0}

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
RUN = re.compile(r'''^\s*(?:-\s+)?(["']?)run\1\s*:(.*)$''')

def workflow_problems(tree):
    """Each workflow states its permissions, pins the actions it runs to a commit,
    and passes values to its scripts through env, never by writing them into the script.
    It reads the plain "uses:" and "run:" forms, line by line, to catch an honest slip."""
    bad = []
    for p in sorted(tree):
        if not re.match(r'^\.github/workflows/[^/]+\.ya?ml$', p):
            continue
        lines = tree[p].split('\n')
        if not any(l.startswith('permissions:') for l in lines):
            bad.append(p + ': no top-level "permissions:"; state the least the workflow needs')
        script = None  # the column of a "run" key while its script goes on
        for i, line in enumerate(lines, 1):
            if script is not None and line.strip() and len(line) - len(line.lstrip()) <= script:
                script = None
            if script is not None:
                if '${{' in line:
                    bad.append('%s:%d: an expression inside a run script; pass the value through env' % (p, i))
                continue
            m = USES.match(line)
            if m:
                action = m.group(1).strip('"\'')
                if not (action.startswith(('./', 'docker://')) or PINNED.match(action)):
                    bad.append('%s:%d: pin the action to a full commit SHA, with its version in a comment' % (p, i))
            m = RUN.match(line)
            if m:
                # Whatever follows the colon, every deeper line below belongs to this key.
                script = len(line) - len(line.lstrip(' -'))
                if '${{' in m.group(2):
                    bad.append('%s:%d: an expression inside a run script; pass the value through env' % (p, i))
    return bad

# --- the two groups ----------------------------------------------------------

def content_problems(tree):
    """What agents load and the owner reads. checks.yml runs main's copy of this on a
    pull request's files, so a pull request cannot change the measure it is judged by."""
    unnamed, notes = unnamed_references(tree)
    bad = (path_problems(tree) + json_problems(tree) + manifest_problems(tree) + skill_problems(tree)
           + forbidden_problems(tree) + miniature_problems(tree) + component_problems(tree) + hook_problems(tree)
           + readme_problems(tree) + routing_problems(tree) + rule_problems(tree) + unnamed
           + pointer_problems(tree) + eval_problems(tree) + routing_gate(tree) + prose_test_problems(tree) + skill_shell_problems(tree) + shape_problems(tree)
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

def names_problems(old_paths, new_paths, renames=None):
    """Plugin and skill names are permanent once published: a rename breaks installs.

    The one way out is the marketplace's own "renames" map, which moves installs of a
    former plugin name to its new one, or records with null that it was removed. A
    plugin that is gone and named there, with a new name that exists, may go with its
    skills. A skill has no such map."""
    new = names_in(new_paths)
    renames = renames if isinstance(renames, dict) else {}
    moved = {old for old, now in renames.items() if old not in new and (now is None or now in new)}
    return ['%s: the name is gone; a published plugin or skill name is permanent, since a rename breaks installs'
            % n for n in sorted(names_in(old_paths) - new) if n.split(':')[0] not in moved]

def seated(text):
    return any(run.SEATS_LINE.match(l) for l in text.split('\n'))

def seats_kept_problems(old, new):
    """A reference file built on seats stays so: without its "Seats:" line the seats
    check would stop reading it. A seat the owner locked stays seated and locked: only
    the owner changes it, approving a pull request this check fails on. old and new
    are {path: text}."""
    bad = ['%s: built on seats before this change, and without its "Seats:" line after it' % p
           for p in sorted(old) if p in new and seated(old[p]) and not seated(new[p])]
    for p in sorted(old):
        if p not in new:
            continue
        now = set(run.locked_seats(new[p]))
        bad += ['%s: the locked seat %r is gone or unlocked; only the owner changes a locked seat' % (p, s)
                for s in run.locked_seats(old[p]) if s not in now]
    return bad

def git(repo, *args):
    return subprocess.run(('git', '-C', repo) + args, capture_output=True, encoding='utf-8', check=True).stdout

def kept_changes(repo, base, head):
    # Compared with where the branch left the base, so what the base gained since is not counted as gone.
    fork = git(repo, 'merge-base', base, head).strip()
    before = git(repo, 'ls-tree', '-r', '--name-only', fork).splitlines()
    after = git(repo, 'ls-tree', '-r', '--name-only', head).splitlines()
    # The closing "--" tells git the argument is a revision, not a file to look for on disk.
    try:
        renames = json.loads(git(repo, 'show', '%s:%s' % (head, MARKET), '--')).get('renames')
    except (subprocess.CalledProcessError, ValueError, AttributeError):
        renames = None
    files = [p for p in before if p in after and run.ref_root(p) and p.endswith('.md')]
    old = {p: git(repo, 'show', '%s:%s' % (fork, p), '--') for p in files}
    new = {p: git(repo, 'show', '%s:%s' % (head, p), '--') for p in files}
    return names_problems(before, after, renames) + seats_kept_problems(old, new)


def routing_tree(routing, brk=None):
    """The eval files of the routing set in fixtures/routing.json, with one break applied."""
    brk = brk or {}
    cases = {k: dict(v, graders=['skill:thought-and-word-rules'] + v['graders']) for k, v in routing['cases'].items()}
    for name in brk.get('drop', []):
        cases.pop(name)
    for name in brk.get('extra', []):
        cases[name] = {'request': 'Say hello.', 'graders': ['skill:thought-and-word-rules']}
    if brk.get('move'):
        cases[brk['move'][1]] = cases.pop(brk['move'][0])
    if brk.get('remove_grader'):
        cases[brk['remove_grader'][0]]['graders'].remove(brk['remove_grader'][1])
    tree = {}
    for name, c in cases.items():
        home = 'evals/' + name
        tree[home + '/prompt.md'] = '---\ndescription: "x"\nplugins: []\nmax_turns: 10\nallowed_tools: [Skill]\n---\n\n%s\n' % c['request']
        for i, g in enumerate(c['graders']):
            kind, _, what = g.partition(':')
            body = {'skill': 'tool: Skill\ninput_match: \'"skill"\\s*:\\s*"(?:[\\w-]+:)?%s"\'\n' % what,
                    'read': 'tool: Read\ninput_match: \'"file_path"\\s*:\\s*"[^"]*%s\'\n' % what.replace('.', '\\.'),
                    'search': 'tool: WebSearch\n'}
            body.update(noskill=body['skill'] + 'min: 0\nmax: 0\n', noread=body['read'] + 'min: 0\nmax: 0\n',
                        nosearch=body['search'] + 'min: 0\nmax: 0\n')
            tree['%s/graders/g%d.md' % (home, i)] = '---\ntype: tool_used\n%s---\n' % body[kind]
    if brk.get('add_raw'):
        name, file, text = brk['add_raw']
        tree['evals/%s/graders/%s.md' % (name, file)] = text
    return tree

# --- selftest ----------------------------------------------------------------

SELFTESTING = False  # the bare command run inside selftest must not run the fixtures again

def selftest():
    global SELFTESTING
    SELFTESTING = True
    try:
        return _selftest()
    finally:
        SELFTESTING = False

def _selftest():
    fails = []
    fx = os.path.join(HERE, 'fixtures')
    # The miniature repository is kept as one JSON file, each file a list of its lines, and
    # never as a folder of real files: a tool that walks the repository would take those for
    # the real thing, as the eval command once took its eval case and ran it.
    with open(os.path.join(fx, 'repo', 'good.json'), encoding='utf-8') as f:
        good = {path: '\n'.join(lines) + '\n' for path, lines in json.load(f).items()}
    found = content_problems(good)[0] + machinery_problems(good)
    if found or not good:
        fails.append('repo/good.json: expected pass, got %s' % (found or 'no files'))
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
        content, notes = content_problems(tree)
        machinery = machinery_problems(tree)
        want = c['expect']
        # checks.yml runs "content" alone, so a problem must come from the group its case names.
        group = machinery if c.get('group') == 'machinery' else content
        if want is None and content + machinery:
            fails.append('repo %r: expected pass, got %s' % (c['name'], content + machinery))
        elif want is not None and not any(want in g for g in group):
            fails.append('repo %r: expected a problem saying %r, got %s' % (c['name'], want, group or 'pass'))
        if c.get('note') and not any(c['note'] in n for n in notes):
            fails.append('repo %r: expected a note saying %r, got %s' % (c['name'], c['note'], notes))
    with open(os.path.join(fx, 'kept.json'), encoding='utf-8') as f:
        kept = json.load(f)
    for c in kept['names']:
        got = 'fail' if names_problems(c['old'], c['new'], c.get('renames')) else 'pass'
        if got != c['expect']:
            fails.append('kept names %r: expected %s, got %s' % (c['name'], c['expect'], got))
    for c in kept['seats']:
        got = 'fail' if seats_kept_problems(c['old'], c['new']) else 'pass'
        if got != c['expect']:
            fails.append('kept seats %r: expected %s, got %s' % (c['name'], c['expect'], got))
    # Reading the tree: a file that is not text is refused, a lone carriage return is kept to
    # be seen, no folder is skipped for its name, and a link is refused where the system can make one.
    with tempfile.TemporaryDirectory() as tmp:
        os.mkdir(os.path.join(tmp, 'node_modules'))
        for name, data in (('blob.md', b'\xff\xfe\x00'), ('plain.md', b'plain\r\nand\rmore\n'),
                           (os.path.join('node_modules', 'inner.md'), b'inner\n')):
            with open(os.path.join(tmp, name), 'wb') as f:
                f.write(data)
        want = ['blob.md: not UTF-8 text']
        try:
            os.symlink(os.path.join(tmp, 'plain.md'), os.path.join(tmp, 'link.md'))
            want.append('link.md: a symbolic link; keep real files only')
        except (OSError, NotImplementedError):
            pass
        tree, bad = load_tree(tmp)
        if bad != want or tree != {'node_modules/inner.md': 'inner\n', 'plain.md': 'plain\nand\rmore\n'}:
            fails.append('load_tree: expected %s and two files, got %s and %s' % (want, bad, tree))
    # The workflows read only the exit status, so prove it: 0 for a good tree, 1 for a bad
    # one or for a folder that is no repository, 2 for a flag the command does not take.
    with tempfile.TemporaryDirectory() as tmp:
        copy = os.path.join(tmp, 'good')
        for path, text in good.items():
            full = os.path.join(copy, *path.split('/'))
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, 'w', encoding='utf-8', newline='\n') as f:
                f.write(text)
        if load_tree(copy) != (good, []):
            fails.append('load_tree: the miniature repository does not read back as it was written')
        empty = os.path.join(tmp, 'empty')
        os.mkdir(empty)
        trials = [(['content', '--root', copy], 0), (['machinery', '--root', copy], 0),
                  (['content', '--root', empty], 1), (['content', '--base', 'x'], 2), (['nonsense'], 2)]
        with contextlib.redirect_stdout(io.StringIO()):
            got = [main(argv) for argv, _ in trials]
            with open(os.path.join(copy, 'blob.md'), 'wb') as f:
                f.write(b'\xff\xfe\x00')
            got += [main(['content', '--root', copy]), main(['machinery', '--root', copy])]
        want = [status for _, status in trials] + [1, 1]
        if got != want:
            fails.append('main: expected exit statuses %s, got %s' % (want, got))
    # The tests of check_tickets.py run with the checks: a failing one fails the command.
    with open(os.path.join(fx, 'scripts.json'), encoding='utf-8') as f:
        for c in json.load(f):
            with tempfile.TemporaryDirectory() as tmp:
                for path, text in c['files'].items():
                    full = os.path.join(tmp, *path.split('/'))
                    os.makedirs(os.path.dirname(full), exist_ok=True)
                    with open(full, 'w', encoding='utf-8', newline='\n') as g:
                        g.write(text)
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    status = main(['scripts', '--root', tmp])
            if status != c['status'] or c['says'] not in out.getvalue():
                fails.append('scripts %r: expected status %d saying %r, got %d: %s'
                             % (c['name'], c['status'], c['says'], status, out.getvalue()[-300:]))
    # C1: the bare command, the one run before every pull request, runs those tests too. A good
    # repository with a passing ticket test passes it; with a failing one it fails and names the test.
    with open(os.path.join(fx, 'scripts.json'), encoding='utf-8') as f:
        script_cases = {c['name']: c for c in json.load(f)}
    for name, status, says in (('a script test that passes', 0, 'scripts ok'),
                               ('a script test that fails', 1, 'test_c1_fails')):
        with tempfile.TemporaryDirectory() as tmp:
            for path, text in dict(good, **{k: v for k, v in script_cases[name]['files'].items() if k != MARKET}).items():
                full = os.path.join(tmp, *path.split('/'))
                os.makedirs(os.path.dirname(full), exist_ok=True)
                with open(full, 'w', encoding='utf-8', newline='\n') as g:
                    g.write(text)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                got = main(['--root', tmp])
        if got != status or says not in out.getvalue():
            fails.append('bare command, %s: expected status %d saying %r, got %d: %s'
                         % (name, status, says, got, out.getvalue()[-300:]))
    # C5, C6: the routing set. Sixteen cases, each graded only by free graders on the record of
    # tool calls. The cases in fixtures/routing.json are the table of the blueprint, written out;
    # each break must be named by the check.
    with open(os.path.join(fx, 'routing.json'), encoding='utf-8') as f:
        routing = json.load(f)
    if routing_set_problems(routing_tree(routing)):
        fails.append('routing.json: expected pass, got %s' % routing_set_problems(routing_tree(routing)))
    for c in routing['breaks']:
        got = routing_set_problems(routing_tree(routing, c))
        if not any(c['expect'] in g for g in got):
            fails.append('routing %r: expected a problem saying %r, got %s' % (c['name'], c['expect'], got or 'pass'))
    return fails

# --- main --------------------------------------------------------------------

FLAGS = {'all': {'--root'}, 'content': {'--root'}, 'machinery': {'--root'}, 'scripts': {'--root'},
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
    if cmd == 'all' and not SELFTESTING:
        failed |= report('fixtures', run.selftest() + selftest())
    if cmd in ('all', 'content'):
        bad, notes = content_problems(tree)
        failed |= report('content', unread + bad, 'content ok: %d files' % len(tree))
        if notes:
            print('\n'.join(notes))
    if cmd in ('all', 'machinery'):
        failed |= report('machinery', (unread if cmd == 'machinery' else []) + machinery_problems(tree))
    if cmd in ('all', 'scripts'):
        bad, n = script_problems(root, tree)
        failed |= report('scripts', bad, 'scripts ok: %d test files run' % n)
    if cmd == 'all':
        files, bad = run.scan_root(root)
        failed |= report('scan', bad if files else ['no reference files found under ' + run.REFS],
                         'scan ok: %d files' % len(files))
        files, seated, bad = run.seats_root(root)
        failed |= report('seats', bad, 'seats ok: %d of %d files built on seats' % (seated, len(files)))
    return int(failed)

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
