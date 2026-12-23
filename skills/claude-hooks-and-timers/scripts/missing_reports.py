#!/usr/bin/env python3
"""List workers that left no saved report. Reads file names and times only, never contents.
  missing_reports.py REPORT_FOLDER SESSION_SUBAGENTS_FOLDER
Counts workers last active since the first saved report. One still working is listed too."""
import sys, os, re, glob, time

if len(sys.argv) != 3 or not all(os.path.isdir(a) for a in sys.argv[1:]):
    sys.exit(__doc__)
saved = glob.glob(os.path.join(sys.argv[1], '*_*.md'))
if not saved:
    sys.exit('No saved reports at all: the hook has not worked yet.')
start = min(os.path.getmtime(p) for p in saved)
names = ' '.join(os.path.basename(p) for p in saved)
seen = missing = 0
for p in sorted(glob.glob(os.path.join(sys.argv[2], 'agent-*.jsonl')), key=os.path.getmtime):
    who = re.sub(r'[^A-Za-z0-9-]', '', os.path.basename(p)[6:-6])[:40]
    if os.path.getmtime(p) < start - 60:
        continue
    seen += 1
    if f'_{who}_' not in names:
        missing += 1
        print('no report:', who, 'last active', time.strftime('%Y-%m-%d %H:%M', time.localtime(os.path.getmtime(p))))
print(f'{seen} workers seen, {missing} without a saved report')
