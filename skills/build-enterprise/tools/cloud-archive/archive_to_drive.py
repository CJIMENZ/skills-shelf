#!/usr/bin/env python3
# Stream a folder as tar into fixed-size parts, one at a time, into a synced folder.
# Resumable; never deletes sources. Exit codes: 3 upload timeout, 4 source changed on resume,
# 5 free-space timeout, 6 evict failed, 7 size changed after evict,
# 2 bad arguments or --name is not a plain folder name, 8 the destination holds files this run did not write (never overwritten).
# Usage: archive_to_drive.py --src-parent DIR --name FOLDER --dest SYNCED_DIR --workdir DIR
#        [--evict-bin PATH] [--part-gib 2] [--floor-gib 10]
import sys, os, json, hashlib, subprocess, time, shutil, argparse
ap=argparse.ArgumentParser()
ap.add_argument("--src-parent",required=True); ap.add_argument("--name",required=True)
ap.add_argument("--dest",required=True); ap.add_argument("--workdir",required=True)
ap.add_argument("--evict-bin",default=None); ap.add_argument("--part-gib",type=int,default=2)
ap.add_argument("--floor-gib",type=int,default=10)
a=ap.parse_args()
P=a.src_parent; W=a.workdir; D=a.dest; os.makedirs(W,exist_ok=True)
EVICT=a.evict_bin or os.path.join(os.path.dirname(os.path.abspath(__file__)),"evict")
GiB=1024**3; PART=a.part_gib*GiB; HARD=a.floor_gib*GiB; NEED_BEFORE=HARD+PART+1*GiB
name=a.name
if name in ("",".","..") or "/" in name or name[0] in "-@" or not os.path.isdir(os.path.join(P,name)): ap.error("--name must be a folder directly inside --src-parent, and not start with - or @")
dst=f"{D}/{name}"; os.makedirs(dst,exist_ok=True)
pj=f"{W}/{name}.progress.json"
def log(m): print(time.strftime("%H:%M:%S"),m,flush=True)
def free(): s=os.statvfs("/System/Volumes/Data"); return s.f_bavail*s.f_frsize
def ev(p):
    o=subprocess.run(["fileproviderctl","evaluate",p],capture_output=True,text=True).stdout
    return ("isUploaded = 1;" in o) and ("isUploading = 0;" in o) and ("isTrashed = 0;" in o) and ("hasUnresolvedConflicts = 0;" in o)
def blocks(p): return os.stat(p).st_blocks
def wait_up(p,t0,evict=False):
    ok=0
    while True:
        if ev(p): ok+=1
        else: ok=0
        if ok>=2: break
        time.sleep(5)
        if time.time()-t0>7200: log("TIMEOUT waiting for upload"); sys.exit(3)
    secs=time.time()-t0
    if evict:
        r=subprocess.run([EVICT,p],capture_output=True,text=True)
        te=time.time()
        while blocks(p)*512>0.01*os.path.getsize(p):
            time.sleep(3)
            if int(time.time()-te)%30<3: subprocess.run([EVICT,p],capture_output=True)
            if time.time()-te>120:
                log(f"EVICT FAILED blocks={blocks(p)}"); sys.exit(6)
    return secs
st=json.load(open(pj)) if os.path.exists(pj) else {"parts":[],"done":False}
def save(): json.dump(st,open(pj+".tmp","w"),indent=1); os.replace(pj+".tmp",pj)
if st["done"]: log("already done"); sys.exit(0)
if not st["parts"] and not st.get("writing") and [x for x in os.listdir(dst) if x!=".DS_Store"]:
    log(f"REFUSED: {dst} already holds files and there is no progress for them in {W}. Use another name"); sys.exit(8)
errf=open(f"{W}/{name}.tar.stderr","wb")
tar=subprocess.Popen(["tar","-cf","-","-C",P,name],stdout=subprocess.PIPE,stderr=errf)
whole=hashlib.md5(); idx=0; total=0; eof=False
def read_exact(n):
    buf=[];got=0
    while got<n:
        b=tar.stdout.read(min(8<<20,n-got))
        if not b: break
        buf.append(b); got+=len(b)
    return buf,got
while not eof:
    bufs,n=read_exact(PART)
    if n==0: break
    if n<PART: eof=True
    h=hashlib.md5()
    for b in bufs: h.update(b); whole.update(b)
    total+=n; pn=f"{name}.tar.part-{idx:04d}"; pp=f"{dst}/{pn}"
    if idx<len(st["parts"]):
        r=st["parts"][idx]
        if r["md5"]!=h.hexdigest() or r["bytes"]!=n: log(f"RESUME MISMATCH part {idx}: source changed"); tar.kill(); sys.exit(4)
        log(f"skip {pn} (already uploaded)"); idx+=1; continue
    t0=time.time()
    while free()<NEED_BEFORE:
        log(f"waiting for free space: {free()/GiB:.1f} GiB"); time.sleep(20)
        if time.time()-t0>7200: log("TIMEOUT free space"); tar.kill(); sys.exit(5)
    mine=st.get("writing")==pn  # a part this run began and did not finish may be written again; nothing else
    try: f=open(pp,"wb" if mine else "xb")
    except FileExistsError: log(f"REFUSED: {pn} already exists and is not from this run"); tar.kill(); sys.exit(8)
    st["writing"]=pn; save()
    with f:
        for b in bufs: f.write(b)
    bufs=None
    wt=time.time(); secs=wait_up(pp,wt,evict=True)
    if os.path.getsize(pp)!=n: log("SIZE CHANGED after evict"); sys.exit(7)
    st["parts"].append({"name":pn,"bytes":n,"md5":h.hexdigest(),"upload_secs":round(secs,1),"free_gib_after":round(free()/GiB,1)}); st.pop("writing",None); save()
    log(f"{pn} {n} bytes md5 {h.hexdigest()} uploaded in {secs:.0f}s free {free()/GiB:.1f} GiB"); idx+=1
rc=tar.wait(); errf.close()
errtxt=open(f"{W}/{name}.tar.stderr","rb").read().decode(errors="replace").strip()
st["tar_rc"]=rc; st["total_bytes"]=total; st["stream_md5"]=whole.hexdigest()
# file list
fl=f"{W}/{name}.FILELIST.txt"
# no shell anywhere: names are passed as separate arguments, so a quote, ; or $( ) in one is only text
with open(fl,"wb") as out, subprocess.Popen(["find",name,"-print0"],cwd=P,stdout=subprocess.PIPE) as fp:
    subprocess.run(["xargs","-0","stat","-f","%Sp %z %Sm %N"],cwd=P,stdin=fp.stdout,stdout=out)
with open(fl,"rb") as f: nl=f.read().count(b"\n")
nf=subprocess.run(["find",name],cwd=P,capture_output=True).stdout.count(b"\n")
issues=[]
if rc!=0: issues.append(f"tar exit code {rc}")
if errtxt: issues.append("tar stderr:\n"+errtxt)
if sum(p["bytes"] for p in st["parts"])!=total: issues.append("part size sum != stream size")
if nl!=nf: issues.append(f"FILELIST lines {nl} != find count {nf}")
if issues: open(f"{W}/{name}.ISSUES.txt","w").write("\n".join(issues)+"\n"); log("ISSUES recorded")
mf=f"{W}/{name}.MANIFEST.txt"
with open(mf,"w") as f:
    f.write(f"source: {name}\n")
    for p in st["parts"]: f.write(f"{p['name']}\t{p['bytes']}\t{p['md5']}\n")
    f.write(f"parts: {len(st['parts'])}\ntotal_bytes: {total}\nwhole_tar_stream_md5: {whole.hexdigest()}\nfilelist_lines: {nl}\nfind_count: {nf}\ntar_rc: {rc}\nissues: {'YES' if issues else 'none'}\n")
for fn in (mf,fl):
    shutil.copy(fn,f"{dst}/{os.path.basename(fn)}"); wait_up(f"{dst}/{os.path.basename(fn)}",time.time())
st["done"]=True; save(); log(f"DONE total {total} issues={bool(issues)}")
