---
name: preflight
description: Run a read-only PASS/FAIL check of every tool, dependency and free disk space a job type needs before any worker is hired for it. Use when the user says "preflight", "check the environment", "are the tools installed", "before we start the build", or before the first worker of a new job type.
---

# Preflight

**Skip at 4 workers or fewer, and for stdlib-only jobs**: it found nothing in the recorded run. Use it when a tool might be missing.

## Why
Agents assume tools exist from documentation and memory. A tool is only known to work after it has been run once. Check first; brief second.

## Steps
1. List what the job type needs: binaries, versions, free disk, folders, services, sign-ins.
2. Write `scripts/preflight.sh <jobtype>`: read-only, no installs, no sudo, launches nothing heavy. One line per check: `PASS`, `FAIL -> <who fixes it>`, or `NOTE` for things a script cannot test (permission prompts, licences). Exit code = number of FAILs.
3. Run it before writing the brief. Paste its output into the brief.
4. Every FAIL that needs the user (install, sign-in, licence, download) goes on the one user-decisions page, sent once. Other tracks carry on.
5. Probe by running: for each new tool, do the smallest real action (render one frame, run one request, build one file) and read the output.
6. Write each tool failure once in `TOOL-LEDGER.md` as VERIFIED / FAILS BY DESIGN / WORKAROUND, with the log line. Point every later brief at it.

## Minimal script shape
```bash
#!/bin/bash
fails=0
check() { label=$1; fix=$2; shift 2; if "$@" >/dev/null 2>&1; then echo "PASS  $label"; else echo "FAIL  $label -> $fix"; fails=$((fails+1)); fi; }
check "python3" "user installs python3" command -v python3
# add one check line per tool the job needs, e.g. check "git" "user installs git" command -v git
need=${MIN_GB:-1}   # set MIN_GB to what your job needs
free=$(df -g . | awk 'NR==2{print $4}')
[ "${free:-0}" -ge "$need" ] && echo "PASS  disk ${free}G" || { echo "FAIL  disk ${free}G < ${need}G -> user frees space"; fails=$((fails+1)); }
echo "RESULT $fails FAIL"; exit $fails
```
(`df -g` is macOS; on Linux use `df -BG`.)

## Limits
A PASS means the tool is present, not that the job will succeed. Never delete files to make room; list candidates for the user.
