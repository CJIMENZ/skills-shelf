#!/bin/sh
# Report whether the Mac has room to render. Slow renders here have come from memory
# pressure, so check before queuing anything long.
echo "RAM GB: $(( $(sysctl -n hw.memsize) / 1073741824 ))"
echo "Swap: $(sysctl -n vm.swapusage)"
memory_pressure 2>/dev/null | tail -1
echo "Largest processes:"
ps -axo rss,comm | sort -nr | head -8 | awk '{printf "  %.1f GB  %s\n", $1/1048576, $2}'
echo "GPU-heavy apps running (quit these before a render):"
pgrep -fl "LTX Desktop.app/Contents/MacOS|Draw Things|ollama (serve|runner)" | cut -c1-120 || true
