#!/bin/bash
# disk_report.sh - free space on a volume and the largest folders under a root,
# with a time limit so it cannot hang on a huge tree.
#
# Usage:
#   disk_report.sh [ROOT] [--top N] [--time-limit SECONDS] [--per-item SECONDS]
#                  [--floor GIB] [--skip NAME ...]
#
# Read-only: prints to the screen, writes no file, deletes nothing, no network.
# It reads sizes (metadata) only and never opens a file's contents. Uses df,
# du, awk and sort, which ship with macOS.
#
#   ROOT              Folder to size. Default: your home folder.
#   --top N           Show the N largest items. Default 15.
#   --time-limit S    Stop sizing after S seconds overall. Default 60.
#   --per-item S      Give up on any single item after S seconds. Default 20.
#   --floor GIB       Also print PASS or FAIL: is free space at or above GIB?
#   --skip NAME       Do not size the item with this exact name (repeatable).
#
# Items that hit a limit are listed as "not sized" with the reason. They are
# never left out silently, so the list is honest about what it did not measure.
#
# Sizes are space on disk as du reports it. On APFS, cloned files share
# blocks, so removing a folder can free less than its listed size. For real
# reclaimable size use a tool that reports private (unshared) bytes.
#
# Exit code: 0 report printed (and floor met, if asked), 1 free space is under
# --floor, 2 bad arguments.

set -u

usage() { sed -n '2,28p' "$0" | sed 's/^# \{0,1\}//'; }

ROOT=""; TOP=15; LIMIT=60; PER=20; FLOOR=""; SKIPS=""
while [ $# -gt 0 ]; do
  case "$1" in
    -h|--help) usage; exit 0 ;;
    --top) TOP="${2:-}"; shift 2 ;;
    --time-limit) LIMIT="${2:-}"; shift 2 ;;
    --per-item) PER="${2:-}"; shift 2 ;;
    --floor) FLOOR="${2:-}"; shift 2 ;;
    --skip) SKIPS="$SKIPS
${2:-}"; shift 2 ;;
    --*) echo "unknown option: $1" >&2; exit 2 ;;
    *) if [ -z "$ROOT" ]; then ROOT="$1"; else echo "too many arguments" >&2; exit 2; fi; shift ;;
  esac
done
[ -n "$ROOT" ] || ROOT="$HOME"
[ -d "$ROOT" ] || { echo "not a folder: $ROOT" >&2; exit 2; }
for v in "$TOP" "$LIMIT" "$PER"; do
  echo "$v" | grep -Eq '^[0-9]+$' || { echo "not a whole number: $v" >&2; exit 2; }
done
if [ -n "$FLOOR" ]; then
  echo "$FLOOR" | grep -Eq '^[0-9]+(\.[0-9]+)?$' || { echo "--floor must be a number of GiB" >&2; exit 2; }
fi

# run a command, stop it after N seconds; prints the command's stdout
run_limited() { # SECONDS cmd...
  local secs="$1"; shift
  "$@" 2>/dev/null &
  local pid=$!
  ( sleep "$secs"; kill -TERM "$pid" 2>/dev/null ) >/dev/null 2>&1 &
  local wd=$!
  wait "$pid" 2>/dev/null
  local rc=$?
  pkill -P "$wd" 2>/dev/null
  kill "$wd" 2>/dev/null
  wait "$wd" 2>/dev/null
  return $rc
}

NOW=$(date '+%Y-%m-%d %H:%M:%S %Z')
echo "Disk report  $NOW"
echo "root: $ROOT"

# free space for the volume that holds ROOT
DF=$(df -k "$ROOT" | tail -1)
TOTAL_K=$(echo "$DF" | awk '{print $2}')
USED_K=$(echo "$DF" | awk '{print $3}')
FREE_K=$(echo "$DF" | awk '{print $4}')
MOUNT=$(echo "$DF" | awk '{for(i=9;i<=NF;i++) printf "%s%s", $i, (i<NF?" ":""); print ""}')
awk -v t="$TOTAL_K" -v u="$USED_K" -v f="$FREE_K" -v m="$MOUNT" 'BEGIN{
  g=1024*1024; printf "volume: %s   size %.1f GiB, used %.1f GiB, free %.1f GiB (%.0f%% free)\n", m, t/g, u/g, f/g, (t>0? 100*f/t : 0)}'
FLOOR_RC=0
if [ -n "$FLOOR" ]; then
  if awk -v f="$FREE_K" -v fl="$FLOOR" 'BEGIN{exit !(f/1048576 >= fl)}'; then
    echo "floor: PASS (free space is at or above $FLOOR GiB)"
  else
    echo "floor: FAIL (free space is under $FLOOR GiB)"; FLOOR_RC=1
  fi
fi
echo

START=$(date +%s)
RESULTS=""; UNSIZED=""; count=0; sized=0
# immediate children, including hidden ones
NL='
'
while IFS= read -r item; do
  [ -n "$item" ] || continue
  count=$((count+1))
  p="$ROOT/$item"
  if [ -n "$SKIPS" ] && echo "$SKIPS" | grep -Fxq -- "$item"; then
    UNSIZED="$UNSIZED$NL  $item   (skipped by --skip)"; continue
  fi
  [ -L "$p" ] && continue
  ELAPSED=$(( $(date +%s) - START ))
  LEFT=$(( LIMIT - ELAPSED ))
  if [ "$LEFT" -le 0 ]; then
    UNSIZED="$UNSIZED$NL  $item   (not sized: overall time limit of ${LIMIT}s reached)"; continue
  fi
  BUDGET=$PER; [ "$LEFT" -lt "$BUDGET" ] && BUDGET=$LEFT
  K=$(run_limited "$BUDGET" du -sk "$p" </dev/null | awk 'END{print $1}')
  if echo "$K" | grep -Eq '^[0-9]+$'; then
    RESULTS="$RESULTS$NL$K	$item"; sized=$((sized+1))
  else
    UNSIZED="$UNSIZED$NL  $item   (not sized: took longer than ${BUDGET}s, or unreadable)"
  fi
done < <(ls -A "$ROOT" 2>/dev/null)

echo "Largest items directly under root (space on disk), top $TOP of $sized sized:"
echo "$RESULTS" | sed '/^$/d' | sort -t '	' -k1,1nr | head -n "$TOP" | awk -F '\t' '{
  g=$1/1048576; if (g>=1) printf "  %8.1f GiB  %s\n", g, $2; else printf "  %8.1f MiB  %s\n", $1/1024, $2}'
TOTAL_SIZED=$(echo "$RESULTS" | sed '/^$/d' | awk -F '\t' '{s+=$1} END{printf "%.1f", s/1048576}')
echo "  sized items total: $TOTAL_SIZED GiB"
if [ -n "$(echo "$UNSIZED" | sed '/^$/d')" ]; then
  echo
  echo "Not sized (these may be large; the total above leaves them out):"
  echo "$UNSIZED" | sed '/^$/d'
fi
echo
echo "took $(( $(date +%s) - START ))s of a ${LIMIT}s limit; $count items seen. Read-only: nothing was changed."
exit $FLOOR_RC
