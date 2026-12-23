#!/usr/bin/env python3
"""Check a worker type file before launch, and prove what a launched worker really got. Reads only.
  worker_type.py check FILE.md [FILE.md ...]          exit 1 on any fault
  worker_type.py prove AGENT_ID [--phrase "words"]    AGENT_ID comes back from the launch; or  latest:TYPE  or  named:"launch description"
                                               several --phrase allowed; exit 0 only if every phrase shows the skill was loaded
prove never prints log text: only type, model, effort, tools, first context size and where the phrase first appears."""
import sys, os, re, json, glob
H = os.path.expanduser('~/.claude')
KNOWN = set('name description tools disallowedTools model permissionMode maxTurns autoCompactWindow skills mcpServers hooks memory background omitClaudeMd effort isolation color initialPrompt experimental'.split())
BG = set('Read Grep Glob LSP Bash PowerShell Edit Write NotebookEdit WebFetch WebSearch TodoWrite Skill ToolSearch EnterWorktree ExitWorktree Monitor TaskStop SendMessage Artifact ListPlugins ListSkills SearchPlugins SearchSkills REPL Agent'.split())

def front(t):
    """The simple YAML our type files use: 'key: value' and '- item' lists."""
    m = re.match(r'---\n(.*?)\n---\n(.*)', t, re.S)
    if not m: return None, ''
    h, key = {}, None
    for l in m[1].split('\n'):
        if re.match(r'\s*-\s+\S', l) and key:
            if not isinstance(h[key], list): h[key] = []
            h[key].append(l.split('-', 1)[1].strip().strip('"\''))
        elif re.match(r'[A-Za-z]\w*:', l):
            key, v = l.split(':', 1); h[key] = v.strip()
    return h, m[2]

def items(v): return v if isinstance(v, list) else [x.strip() for x in v.strip('[]').split(',') if x.strip()]

def check(p):
    h, body = front(open(p).read()); E, W = [], []
    if h is None: return ['line 1 must be --- and the front matter must close with ---'], [], ''
    n, d = h.get('name', ''), h.get('description', '')
    if not n or n.startswith('-') or ':' in n: E.append('name missing, starts with - or holds a colon')
    if not d: E.append('no description')
    if isinstance(d, str) and d[:1] not in '"\'' and (': ' in d or ' #' in d): E.append('description holds ": " or " #" without quotes')
    for k in set(h) - KNOWN: E.append(f'unknown field {k} (the app would ignore it silently)')
    tools = items(h.get('tools', ''))
    if not tools: W.append('no tools line: it inherits everything, connectors too')
    for t in tools:
        if not t.startswith('mcp__') and t.split('(')[0] not in BG: E.append(f'tool {t} is not kept by a background worker')
    if 'Bash' in tools and {'Grep', 'Glob'} & set(tools): W.append('Grep and Glob do nothing beside Bash on a Mac; search in the shell')
    if h.get('effort') and h['effort'] not in ('low', 'medium', 'high', 'xhigh', 'max'): E.append('effort must be low, medium, high, xhigh or max')
    sk, size = items(h.get('skills', '')), 0
    if len(sk) > 32: E.append('only the first 32 skills load')
    for s in sk:
        c = [f'{H}/skills/{s}/SKILL.md', os.path.join(os.path.dirname(os.path.abspath(p)), '../skills', s, 'SKILL.md')]
        f = next((x for x in c if os.path.exists(x)), None)
        if not f: E.append(f'skill {s} not found: the app would skip it with only a debug line'); continue
        t = open(f).read(); size += len(t)
        if re.search(r'^disable-model-invocation:\s*true', t.split('\n---', 1)[0], re.M): E.append(f'skill {s} blocks model use, so it cannot be preloaded')
        need = sorted({x for x in re.findall(r'\$\{?([A-Z][A-Z_]{3,})', t) + re.findall(r'\b([A-Z][A-Z_]{3,})=', t)} - {'HOME', 'PATH', 'ARGUMENTS'})
        if need: W.append(f'{s} uses {", ".join(need)}: put the skill folder ({os.path.dirname(f)}) in the body, and any value the skill does not set in the body or brief')
        if len(glob.glob(os.path.dirname(f) + '/*')) > 1 and 'Read' not in tools and 'Bash' not in tools and tools: W.append(f'{s} has extra files and this type cannot open them')
    return E, W, f'{n} | tools {len(tools) or "ALL"} | model {h.get("model", "from launch")} | effort {h.get("effort", "not set")} | {len(sk)} skills, about {size // 4} tokens | body about {len(body) // 4} tokens'

def prove(a, phrases):
    base = f'{H}/projects/*/*/subagents/'
    if a.startswith(('latest:', 'named:')):
        kind, v = a.split(':', 1); key = 'agentType' if kind == 'latest' else 'description'
        hits = [m for m in glob.glob(base + '*.meta.json') if json.load(open(m)).get(key) == v]
        if len(hits) > 1: print('note:', len(hits), 'logs match, reading the newest')
        hits = [max(hits, key=os.path.getmtime)[:-10] + '.jsonl'] if hits else []
    else: hits = glob.glob(f'{base}agent-{a.removeprefix("agent-")}.jsonl')
    if not hits: print('NO LOG for', a); return 1
    f = hits[0]; meta = json.load(open(f[:-6] + '.meta.json')) if os.path.exists(f[:-6] + '.meta.json') else {}
    want = [re.sub(r'\s+', ' ', x).strip() for x in phrases]; where = {}
    model, effort, tools, first, calls, touched, seen = set(), set(), None, None, 0, 0, False
    def words(x): return x if isinstance(x, str) else ' '.join(map(words, x.values() if isinstance(x, dict) else x)) if isinstance(x, (dict, list)) else ''
    for l in open(f):
        try: r = json.loads(l)
        except ValueError: continue
        if (r.get('toolLimits') or {}).get('tools'): tools = r['toolLimits']['tools']
        before = calls; kind = r.get('type')
        if kind == 'assistant':
            m = r['message']; seen = True; model.add(m.get('model')); effort.add(str(r.get('effort')))
            u = m.get('usage') or {}
            first = first or sum(u.get(k) or 0 for k in ('input_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens'))
            for b in m.get('content') or []:
                if isinstance(b, dict) and b.get('type') == 'tool_use':
                    calls += 1; touched += b['name'] == 'Skill' or 'SKILL.md' in json.dumps(b['input'])
        t = re.sub(r'\s+', ' ', words(r)) if want else ''
        for w in want:
            if w in where or w not in t: continue
            if not seen: where[w] = 'IN THE BRIEF, proves nothing' if kind == 'user' and not r.get('isMeta') else 'BEFORE THE FIRST ANSWER, preloaded'
            elif kind == 'assistant' and before == 0: where[w] = 'FIRST IN ITS OWN ANSWER with no tool used before it: it had the text, the log hides preloads'
            else: where[w] = 'ONLY LATER, not preloaded'
    print('type', meta.get('agentType'), '| model asked', meta.get('model'), '| model ran', *sorted(map(str, model)), '| effort', *sorted(effort))
    print('tools', ', '.join(tools) if tools else 'no list: inherited', '| first reading', first, 'tokens |', calls, 'tool calls,', touched, 'touched a skill')
    for w in want: print('phrase', repr(w[:50]), where.get(w, 'NOT FOUND in the log'))
    return 0 if all(where.get(w, '').startswith(('BEFORE', 'FIRST')) for w in want) else 1

if __name__ == '__main__':
    A = sys.argv[1:]
    if len(A) < 2 or A[0] not in ('check', 'prove'): sys.exit(__doc__)
    if A[0] == 'prove': sys.exit(prove(A[1], [A[i + 1] for i, x in enumerate(A[:-1]) if x == '--phrase']))
    bad = 0
    for p in A[1:]:
        E, W, s = check(p); bad += bool(E); print('FAULT' if E else 'ok   ', s or p, *['\n   fault: ' + e for e in E], *['\n   note: ' + w for w in W])
    sys.exit(bool(bad))
