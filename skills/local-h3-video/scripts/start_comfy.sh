#!/bin/sh
# Start the MiniMax H3 ComfyUI in the background on port 8288, if it is not already up.
# COMFY_ROOT defaults to ~/ComfyUI-h3. Log: $COMFY_ROOT/comfy.log
COMFY="${COMFY_ROOT:-$HOME/ComfyUI-h3}"
PORT="${COMFY_PORT:-8288}"
if curl -s -o /dev/null "http://127.0.0.1:$PORT/system_stats"; then
  echo "ComfyUI already running on $PORT"; exit 0
fi
[ -x "$COMFY/venv/bin/python" ] || { echo "No ComfyUI venv at $COMFY"; exit 1; }
cd "$COMFY" || exit 1
ASFP8_INT8_EXT=1 nohup ./venv/bin/python main.py --port "$PORT" \
  --reserve-vram 10 --cache-none --disable-smart-memory > "$COMFY/comfy.log" 2>&1 &
i=0
while [ $i -lt 60 ]; do
  curl -s -o /dev/null "http://127.0.0.1:$PORT/system_stats" && { echo "ComfyUI up on http://127.0.0.1:$PORT"; exit 0; }
  sleep 2; i=$((i+1))
done
echo "ComfyUI did not come up; see $COMFY/comfy.log"; exit 1
