#!/usr/bin/env python3
"""Offline test of storage_collector.py and serve.py with made-up receipts in a temporary folder.
Starts a server on a free local port for a second and stops it. Real lanes are not read.

  selftest.py                 run the checks
  selftest.py --demo FOLDER   also leave the made-up site in FOLDER (must not exist), to look at the pages
"""
import http.client, json, os, shutil, subprocess, sys, tempfile, threading, time
T = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(os.path.dirname(T), "assets"); sys.path.insert(0, T); sys.dont_write_bytecode = True
import serve
if len(sys.argv) > 1 and (sys.argv[1] != "--demo" or len(sys.argv) != 3): print(__doc__); sys.exit(0 if sys.argv[1] in ("-h", "--help") else 2)
demo = sys.argv[2] if len(sys.argv) == 3 else None
if demo and os.path.exists(demo): sys.exit("the demo folder exists already")
top = os.path.realpath(tempfile.mkdtemp(prefix="dash-selftest-")); site, job = top + "/site", top + "/job"; os.mkdir(job)
def ok(name, c, more=""):
    print(("PASS  " if c else "FAIL  ") + name)
    if not c: print(more); raise SystemExit(1)
def run(*a): return subprocess.run([sys.executable, T + "/storage_collector.py", "--site", site, *a], capture_output=True, text=True)
G = 2**30; now = time.time(); utc = lambda t: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))
try:
    with open(job + "/queue-1.csv", "w") as f: f.write("ssd_relative_path,size_bytes,drive_destination_folder_id\n" + "".join(f"films/clip {i}.mov,{(12 - i) * G},FAKE\n" for i in range(10)))
    with open(job + "/receipts.jsonl", "w") as f:
        for i in range(4): f.write(json.dumps(dict(ssd_relative_path=f"films/clip {i}.mov", size_bytes=(12 - i) * G, result="VERIFIED", started_utc=utc(now - 3000 + i * 600), written_utc=utc(now - 2500 + i * 600), seconds=500, mib_per_s=24.0)) + "\n")
        f.write(json.dumps(dict(ssd_relative_path="films/<b>clip 4.mov", size_bytes=G, result="UPLOAD_FAILED", written_utc=utc(now - 60))) + "\n")
    with open(job + "/delete-receipts.jsonl", "w") as f:
        for i in range(3): f.write(json.dumps(dict(relative_path=f"films/clip {i}.mov", size_bytes=(12 - i) * G, result="DELETED", written_utc=utc(now - 2400 + i * 600))) + "\n")
    p = run("--once"); ok("asks for --init first", p.returncode == 2 and "--init" in p.stderr, p.stderr)
    p = run("--init", "--mac-job", job); ok("site is made", p.returncode == 0 and sorted(os.listdir(site)) == ["bar.js", "dashboard.json", "pages.json", "storage.html"], p.stdout + p.stderr)
    ok("a second --init changes nothing", run("--init", "--mac-job", job).returncode != 0)
    p = run("--once"); d = json.load(open(site + "/progress.json")); m = d["lanes"][0]
    ok("counts match the receipts", (m["uploaded_files"], m["deleted_files"], m["left_files"], m["uploaded_waiting_for_delete_files"]) == (4, 3, 6, 1) and m["uploaded_gib"] == 42 and m["freed_gib"] == 33 and not d["errors"], json.dumps(d, indent=1)[:3000] + p.stderr)
    ok("an SSD that was never named raises no alarm", not d["ssd"]["configured"] and not any("SSD" in n for n in d["notices"]))
    ev = open(site + "/events.js").read(); ok("history lists every file, with names made safe", ev.count('"sent"') == 4 and ev.count('"deleted"') == 3 and "<b>" not in ev, ev)
    for n in ("house.css", "house.js"): shutil.copy(f"{A}/{n}", site)
    shutil.copy(A + "/starter.html", site + "/example.html")
    json.dump([{"name": "Storage", "href": "storage.html"}, {"name": "Example", "href": "example.html"}], open(site + "/pages.json", "w"))
    pts = [[round(now) - 3600 + i * 60, 20 + i % 9 * 3 + i / 4] for i in range(60)]
    json.dump(dict(title="Example", updated_epoch=round(now), stale_after_seconds=86400, alerts=[], cards=[
        dict(type="ring", title="Done", value=42, of=75, **{"from": 10}, color="drive", facts=[["42", "done"], ["33", "left"]]), dict(type="number", title="Speed", value=24, unit="MiB/s", points=pts, color="ssd"),
        dict(type="line", title="Free space", points=pts, unit="GiB", color="mac", wide=True), dict(type="bars", title="Per hour", points=pts[::6], unit="files", color="drive"),
        dict(type="list", title="Next", color="ssd", rows=[dict(name=f"clip {i}.mov", value=12 - i, label=f"{12 - i} GiB") for i in range(5)])]), open(site + "/example.json", "w"))
    if demo:
        rows = [dict(t=round(now) - 3600 + i * 60, ssd_free=None, mac_free=100 + i / 3, up=i * .7, up_live=i * .7, freed=i / 2, mib_s=20, mac_w=30, mac_wt=1000 + i * 2) for i in range(60)]
        open(site + "/history.jsonl", "w").write("".join(json.dumps(r) + "\n" for r in rows)); shutil.copytree(site, demo)
    open(site + "/.secret.json", "w").write("{}"); os.symlink("/etc/hosts", site + "/link.json"); os.mkdir(site + "/sub"); open(site + "/sub/x.json", "w").write("{}")
    s = serve.make(site, 0); threading.Thread(target=s.serve_forever, daemon=True).start()
    def get(path, method="GET", **h):
        c = http.client.HTTPConnection("127.0.0.1", s.server_port, timeout=5); c.request(method, path, headers={"Host": f"127.0.0.1:{s.server_port}", **h}); r = c.getresponse().status; c.close(); return r
    ok("pages and data are served on this computer only", s.server_address[0] == "127.0.0.1" and all(get("/" + n) == 200 for n in ("storage.html", "progress.json", "events.js", "bar.js", "pages.json", "example.html", "example.json", "house.css", "house.js")))
    ok("settings, dot files, links, folders and outside paths are refused", all(get(x) == 404 for x in ("/dashboard.json", "/.secret.json", "/link.json", "/sub/x.json", "/../job/receipts.jsonl", "/%2e%2e/job/receipts.jsonl", "/")))
    ok("other sites and writes are refused", get("/progress.json", Host="evil.example") == 403 and get("/progress.json", **{"Sec-Fetch-Site": "cross-site"}) == 403 and get("/progress.json", "POST") == 501)
    s.shutdown(); s.server_close()
    print("SELFTEST PASSED")
finally: shutil.rmtree(top)
