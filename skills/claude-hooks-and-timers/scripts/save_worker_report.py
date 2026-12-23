#!/usr/bin/env python3
"""Hook body: save each worker's report as one dated file. Claude Code sends the event as JSON on stdin.
  save_worker_report.py /absolute/folder
Put it on BOTH events; it does not save the same text twice for one worker:
  PostToolUse, matcher SubagentHandback   -> *_report.md  (auto mode)
  SubagentStop, no matcher                -> *_final.md   (other modes, forks, or closing text)
Always exits 0, so a fault never gets in a worker's way. Faults go to FAULTS.log in the folder."""
import sys, os, re, json, glob, hashlib, datetime

now = datetime.datetime.now()


def main(folder):
    e = json.load(sys.stdin)
    who = re.sub(r'[^A-Za-z0-9-]', '', str(e.get('agent_id') or 'unknown'))[:40]
    kind = re.sub(r'[^A-Za-z0-9-]', '-', str(e.get('agent_type') or 'unknown'))[:40]
    earlier = glob.glob(os.path.join(folder, f'*_{who}_*.md'))
    if e.get('hook_event_name') == 'SubagentStop':
        if not e.get('agent_type'):
            return  # one of Claude Code's own internal agents
        msg, label = e.get('last_assistant_message'), 'final'
        if not msg and earlier:
            return  # the report came earlier through SubagentHandback
    elif e.get('tool_name') == 'SubagentHandback':
        msg, label = (e.get('tool_input') or {}).get('message'), 'report'
    else:
        raise ValueError('wrong event: check the matcher')
    if not msg:
        raise ValueError(f'no report text from worker {who}')
    text = str(msg).rstrip() + '\n'
    tag = hashlib.sha256(text.encode()).hexdigest()[:8]
    if any(f'_{who}_{tag}_' in os.path.basename(p) for p in earlier):
        return
    path = os.path.join(folder, f"{now:%Y-%m-%d_%H%M%S}_{kind}_{who}_{tag}_{label}.md")
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w') as f:
        f.write(text)


folder = sys.argv[1] if len(sys.argv) == 2 else ''
try:
    if not os.path.isabs(folder):
        raise ValueError('give one absolute folder')
    os.makedirs(folder, mode=0o700, exist_ok=True)
    main(folder)
except Exception as err:
    line = f'{now:%Y-%m-%d %H:%M:%S} {type(err).__name__}: {err}'
    print(line, file=sys.stderr)
    try:
        with open(os.path.join(folder, 'FAULTS.log'), 'a') as f:
            f.write(line + '\n')
    except OSError:
        pass
sys.exit(0)
