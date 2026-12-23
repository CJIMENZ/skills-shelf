#!/bin/bash
# stills_for_review.sh - stills every N seconds and around each scene cut,
# plus phone-width (390 px) copies, for a reviewer that cannot play video.
#
# Usage:
#   stills_for_review.sh VIDEO OUTDIR [--every SECONDS] [--scene THRESHOLD]
#                        [--around FRAMES] [--width PX] [--no-cuts]
#                        [--max-stills N] [--max-cuts N]
#
# Reads VIDEO only. Writes only into OUTDIR, which must not exist yet or must
# be empty (it never overwrites). No network, no deletes. Needs ffmpeg and
# ffprobe on PATH.
#
#   --every SECONDS   Gap between timed stills. Default 1.
#   --scene THRESHOLD ffmpeg scene-change score that counts as a cut, 0 to 1.
#                     Default 0.30. Lower finds more cuts.
#   --around FRAMES   Frames kept either side of each cut. Default 2
#                     (so 5 stills per cut).
#   --width PX        Width of the phone-size copies. Default 390.
#   --no-cuts         Skip scene-cut detection.
#   --max-stills N    Refuse if the timed pass would exceed N stills. Default 600.
#   --max-cuts N      Keep only the first N cuts. Default 60.
#
# Output:
#   OUTDIR/every/t_0007.50s.jpg         full-size still at that time
#   OUTDIR/every-390/t_0007.50s.jpg     the same still at phone width
#   OUTDIR/cuts/cut_0010.208s_m2.jpg .. _p2.jpg   frames before (m), at (0), after (p) a cut
#   OUTDIR/cuts-390/...                 the same at phone width
#   OUTDIR/INDEX.txt                    file facts, SHA-256, cut times, counts
#
# What this is not: stills are not a viewing pass and say nothing about sound,
# pacing, lip sync or motion. A 390 px still is a size simulation, not a phone.
# For loudness, black and freeze checks use a video preflight tool; for a
# phone check, watch the file on a real phone.
#
# Exit code: 0 done, 2 bad arguments or missing tool, 3 OUTDIR not empty,
# 4 ffmpeg failed.

set -u

usage() { awk 'NR>1 && /^#/{sub(/^# ?/,"");print;next} NR>1{exit}' "$0"; }

EVERY=1; SCENE=0.30; AROUND=2; WIDTH=390; CUTS=1; MAXSTILLS=600; MAXCUTS=60
VIDEO=""; OUT=""
while [ $# -gt 0 ]; do
  case "$1" in
    -h|--help) usage; exit 0 ;;
    --every) EVERY="${2:-}"; shift 2 ;;
    --scene) SCENE="${2:-}"; shift 2 ;;
    --around) AROUND="${2:-}"; shift 2 ;;
    --width) WIDTH="${2:-}"; shift 2 ;;
    --max-stills) MAXSTILLS="${2:-}"; shift 2 ;;
    --max-cuts) MAXCUTS="${2:-}"; shift 2 ;;
    --no-cuts) CUTS=0; shift ;;
    --*) echo "unknown option: $1" >&2; exit 2 ;;
    *) if [ -z "$VIDEO" ]; then VIDEO="$1"; elif [ -z "$OUT" ]; then OUT="$1"; else echo "too many arguments" >&2; exit 2; fi; shift ;;
  esac
done

[ -n "$VIDEO" ] && [ -n "$OUT" ] || { echo "usage: stills_for_review.sh VIDEO OUTDIR [options]   (--help for all)" >&2; exit 2; }
[ -f "$VIDEO" ] || { echo "not a file: $VIDEO" >&2; exit 2; }
command -v ffmpeg >/dev/null 2>&1 && command -v ffprobe >/dev/null 2>&1 || { echo "ffmpeg and ffprobe are required" >&2; exit 2; }
for v in "$EVERY" "$SCENE"; do
  echo "$v" | grep -Eq '^[0-9]+(\.[0-9]+)?$' || { echo "not a number: $v" >&2; exit 2; }
done
for v in "$AROUND" "$WIDTH" "$MAXSTILLS" "$MAXCUTS"; do
  echo "$v" | grep -Eq '^[0-9]+$' || { echo "not a whole number: $v" >&2; exit 2; }
done
awk "BEGIN{exit !($EVERY > 0)}" || { echo "--every must be above 0" >&2; exit 2; }

if [ -e "$OUT" ]; then
  [ -d "$OUT" ] || { echo "OUTDIR exists and is not a folder: $OUT" >&2; exit 3; }
  [ -z "$(ls -A "$OUT" 2>/dev/null)" ] || { echo "OUTDIR is not empty; choose a new folder (nothing is overwritten): $OUT" >&2; exit 3; }
fi

DUR=$(ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 "$VIDEO" 2>/dev/null)
FPS_RAW=$(ffprobe -v error -select_streams v:0 -show_entries stream=avg_frame_rate -of default=nw=1:nk=1 "$VIDEO" 2>/dev/null)
WH=$(ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0:s=x "$VIDEO" 2>/dev/null)
[ -n "$DUR" ] && [ -n "$FPS_RAW" ] && [ -n "$WH" ] || { echo "ffprobe found no video stream in: $VIDEO" >&2; exit 4; }
FPS=$(awk -v r="$FPS_RAW" 'BEGIN{n=split(r,a,"/"); if(n==2 && a[2]>0) printf "%.6f", a[1]/a[2]; else printf "%.6f", r}')
awk "BEGIN{exit !($FPS > 0)}" || { echo "could not read the frame rate" >&2; exit 4; }

NSTILLS=$(awk -v d="$DUR" -v e="$EVERY" 'BEGIN{printf "%d", int(d/e)+1}')
if [ "$NSTILLS" -gt "$MAXSTILLS" ]; then
  echo "that would be $NSTILLS timed stills (limit $MAXSTILLS). Raise --every or --max-stills." >&2; exit 2
fi

mkdir -p "$OUT/every" "$OUT/every-$WIDTH" || { echo "cannot create $OUT" >&2; exit 3; }

# one still at time T, full size plus phone width, into two files
grab() { # T fullpath phonepath
  ffmpeg -nostdin -v error -ss "$1" -i "$VIDEO" \
    -filter_complex "[0:v]split=2[a][b];[b]scale=${WIDTH}:-2:flags=lanczos[c]" \
    -map "[a]" -frames:v 1 -update 1 -q:v 2 "$2" \
    -map "[c]" -frames:v 1 -update 1 -q:v 2 "$3" </dev/null
}

made=0; failed=0
i=0
while [ "$i" -lt "$NSTILLS" ]; do
  T=$(awk -v i="$i" -v e="$EVERY" 'BEGIN{printf "%.3f", i*e}')
  # do not ask for a frame at or past the end
  if awk -v t="$T" -v d="$DUR" -v f="$FPS" 'BEGIN{exit !(t > d - 1.0/f)}'; then break; fi
  NAME=$(awk -v t="$T" 'BEGIN{printf "t_%07.2fs.jpg", t}')
  if grab "$T" "$OUT/every/$NAME" "$OUT/every-$WIDTH/$NAME" && [ -s "$OUT/every/$NAME" ]; then made=$((made+1)); else failed=$((failed+1)); fi
  i=$((i+1))
done

CUTLIST=""; ncuts=0; cutstills=0; found=0
if [ "$CUTS" -eq 1 ]; then
  mkdir -p "$OUT/cuts" "$OUT/cuts-$WIDTH"
  CUTLIST=$(ffmpeg -nostdin -v info -i "$VIDEO" -an -vf "select='gt(scene,${SCENE})',showinfo" -f null - 2>&1 </dev/null \
            | sed -n 's/.*pts_time:\([0-9.]*\).*/\1/p')
  found=$(printf '%s\n' "$CUTLIST" | grep -c .)
  CUTLIST=$(printf '%s\n' "$CUTLIST" | head -n "$MAXCUTS")
  for C in $CUTLIST; do
    ncuts=$((ncuts+1))
    k=$((0-AROUND))
    while [ "$k" -le "$AROUND" ]; do
      T=$(awk -v c="$C" -v k="$k" -v f="$FPS" 'BEGIN{t=c+k/f; if(t<0)t=0; printf "%.4f", t}')
      if [ "$k" -lt 0 ]; then TAG="m$((0-k))"; elif [ "$k" -eq 0 ]; then TAG="0"; else TAG="p$k"; fi
      NAME=$(awk -v c="$C" -v tag="$TAG" 'BEGIN{printf "cut_%08.3fs_%s.jpg", c, tag}')
      if awk -v t="$T" -v d="$DUR" -v f="$FPS" 'BEGIN{exit !(t <= d - 1.0/f)}'; then
        if grab "$T" "$OUT/cuts/$NAME" "$OUT/cuts-$WIDTH/$NAME" && [ -s "$OUT/cuts/$NAME" ]; then cutstills=$((cutstills+1)); else failed=$((failed+1)); fi
      fi
      k=$((k+1))
    done
  done
fi

SHA=$(shasum -a 256 "$VIDEO" | awk '{print $1}')
BYTES=$(stat -f %z "$VIDEO" 2>/dev/null || wc -c < "$VIDEO")
{
  echo "stills_for_review.sh index"
  echo "made: $(date '+%Y-%m-%d %H:%M:%S %Z')"
  echo "source: $VIDEO"
  echo "sha256: $SHA"
  echo "bytes: $BYTES"
  echo "video: $WH, $FPS fps, $DUR s"
  echo "audio streams: $(ffprobe -v error -select_streams a -show_entries stream=codec_name,channels,sample_rate -of csv=p=0 "$VIDEO" 2>/dev/null | tr '\n' ';')"
  echo "timed stills: $made (every $EVERY s) in every/ and every-$WIDTH/"
  if [ "$CUTS" -eq 1 ]; then
    echo "scene cuts at score > $SCENE: $ncuts; stills around cuts: $cutstills ($AROUND frames either side) in cuts/ and cuts-$WIDTH/"
    echo "cut times (s): $(echo $CUTLIST | tr '\n' ' ')"
    if [ "$found" -gt "$ncuts" ]; then
      echo "WARNING: $found cuts found, only the first $ncuts have stills. Later cuts are NOT covered; raise --max-cuts to $found."
    fi
  else
    echo "scene cuts: not checked (--no-cuts)"
  fi
  echo "failed extractions: $failed"
  echo
  echo "Limits: stills are not a viewing pass. They say nothing about sound, pacing, lip sync"
  echo "or motion. The $WIDTH px copies simulate phone size; they are not a phone. A scene score"
  echo "misses soft cuts and can flag fast motion as a cut. Nothing here accepts the cut."
} > "$OUT/INDEX.txt"

cat "$OUT/INDEX.txt"
[ "$failed" -eq 0 ] || exit 4
exit 0
