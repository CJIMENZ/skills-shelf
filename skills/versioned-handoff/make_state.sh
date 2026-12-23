#!/bin/bash
# make_state.sh: generate STATE.md from real files.   Usage: bash make_state.sh sources.tsv > STATE.md
# sources.tsv, one line per fact, tab-separated:  label<TAB>file<TAB>grep -E pattern
# Prints the last line of the file that matches the pattern, or NOT FOUND. Read-only.
now=$(date +%H:%M)
echo "# STATE (generated $now)"
while IFS=$'\t' read -r label file pat; do
  [ -z "$label" ] && continue
  line=$(grep -E -- "$pat" "$file" 2>/dev/null | tail -1)
  echo "$label: ${line:-NOT FOUND} | source: $file | checked: $now"
done < "$1"
