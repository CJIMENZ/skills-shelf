#!/usr/bin/env python3
"""Queue one MiniMax H3 clip on the local ComfyUI (Apple Silicon) and wait for it.

Standard library only. Starts from assets/macmax_api.json (the MacMax workflow
exported in API format) and patches prompt, seed, size, duration and steps.

Examples:
  h3_render.py --prompt-file shot01.txt --tag shot01
  h3_render.py --prompt "A dog runs on a beach..." --aspect 16:9 --mp 0.4 --seconds 5
  h3_render.py --prompt-file shot02.txt --first-frame shot01_last.png --tag shot02
  h3_render.py --smoke          # 1 second, 2 steps: checks the pipeline, not quality
"""
import argparse, json, mimetypes, os, random, sys, time, urllib.error, urllib.request, uuid

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_API = os.path.join(HERE, "..", "assets", "macmax_api.json")
ASPECTS = {
    "1:1": "1:1 (Square)", "2:3": "2:3 (Portrait Photo)", "3:2": "3:2 (Photo)",
    "3:4": "3:4 (Portrait Standard)", "4:3": "4:3 (Standard)",
    "9:16": "9:16 (Portrait Widescreen)", "16:9": "16:9 (Widescreen)",
    "21:9": "21:9 (Ultrawide)",
}
# Node ids in macmax_api.json
N_PROMPT, N_SEED, N_STEPS, N_RES, N_SECONDS, N_I2V, N_SAVE = "144", "15", "9", "115", "111", "104", "92"


def http(server, path, data=None, headers=None, timeout=60):
    req = urllib.request.Request(f"http://{server}{path}", data=data, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def upload_image(server, path):
    """Upload an image to ComfyUI's input folder, never over another image; returns the stored name."""
    boundary = uuid.uuid4().hex
    name = os.path.basename(path)
    ctype = mimetypes.guess_type(name)[0] or "application/octet-stream"
    with open(path, "rb") as f:
        blob = f.read()
    body = (
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{name}\"\r\n"
        f"Content-Type: {ctype}\r\n\r\n"
    ).encode() + blob + (
        f"\r\n--{boundary}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\nfalse\r\n--{boundary}--\r\n"
    ).encode()
    out = http(server, "/upload/image", body, {"Content-Type": f"multipart/form-data; boundary={boundary}"})
    return os.path.join(out.get("subfolder", ""), out["name"]) if out.get("subfolder") else out["name"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--prompt")
    ap.add_argument("--prompt-file")
    ap.add_argument("--seconds", type=float, default=5.0)
    ap.add_argument("--aspect", default="9:16", choices=sorted(ASPECTS))
    ap.add_argument("--mp", type=float, default=0.2, help="megapixels: 0.2 = 352x608, 0.4 = 480x864 (portrait)")
    ap.add_argument("--steps", type=int, default=8)
    ap.add_argument("--seed", type=int, default=None, help="default: random")
    ap.add_argument("--first-frame", help="image to start from (image-to-video)")
    ap.add_argument("--last-frame", help="image to end on")
    ap.add_argument("--tag", default="clip", help="output file prefix")
    ap.add_argument("--smoke", action="store_true", help="1 second, 2 steps")
    ap.add_argument("--server", default="127.0.0.1:8288")
    ap.add_argument("--api-json", default=DEFAULT_API)
    ap.add_argument("--no-wait", action="store_true")
    a = ap.parse_args()

    g = json.load(open(a.api_json))
    if a.prompt_file:
        g[N_PROMPT]["inputs"]["value"] = open(a.prompt_file).read().strip()
    elif a.prompt:
        g[N_PROMPT]["inputs"]["value"] = a.prompt
    if a.smoke:
        a.seconds, a.steps, a.tag = 1.0, 2, "smoke"
    seed = a.seed if a.seed is not None else random.randrange(1, 2**31)
    g[N_SEED]["inputs"]["noise_seed"] = seed
    g[N_STEPS]["inputs"]["steps"] = a.steps
    g[N_RES]["inputs"]["aspect_ratio"] = ASPECTS[a.aspect]
    g[N_RES]["inputs"]["megapixels"] = a.mp
    g[N_SECONDS]["inputs"]["value"] = a.seconds
    g[N_SAVE]["inputs"]["filename_prefix"] = f"video/{a.tag}"

    try:
        http(a.server, "/system_stats")
    except (urllib.error.URLError, OSError):
        sys.exit(f"ComfyUI is not answering on {a.server}. Start it with scripts/start_comfy.sh")

    for arg, key, nid in ((a.first_frame, "first_frame", "9001"), (a.last_frame, "last_frame", "9002")):
        if arg:
            g[nid] = {"class_type": "LoadImage", "inputs": {"image": upload_image(a.server, arg)}}
            g[N_I2V]["inputs"][key] = [nid, 0]

    try:
        res = http(a.server, "/prompt", json.dumps({"prompt": g, "client_id": uuid.uuid4().hex}).encode(),
                   {"Content-Type": "application/json"})
    except urllib.error.HTTPError as e:
        sys.exit(f"ComfyUI rejected the graph: {e.read().decode()[:2000]}")
    pid = res["prompt_id"]
    print(f"queued {pid} seed={seed} {a.aspect} {a.mp}MP {a.seconds}s {a.steps} steps", flush=True)
    if a.no_wait:
        return

    t0 = time.time()
    while True:
        time.sleep(10)
        h = http(a.server, f"/history/{pid}")
        if pid in h:
            break
    entry = h[pid]
    status = entry.get("status", {})
    if status.get("status_str") != "success":
        sys.exit(f"render failed after {time.time()-t0:.0f}s: {json.dumps(status)[:2000]}")
    files = []
    for out in entry.get("outputs", {}).values():
        for items in out.values():
            if isinstance(items, list):
                for it in items:
                    if isinstance(it, dict) and str(it.get("filename", "")).endswith((".mp4", ".webm", ".mov")):
                        files.append(os.path.join(it.get("subfolder", ""), it["filename"]))
    print(f"done in {time.time()-t0:.0f}s (wall, including queue wait)")
    for f in files:
        print("output:", os.path.join("<ComfyUI>/output", f))


if __name__ == "__main__":
    main()
