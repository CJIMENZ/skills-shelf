#!/usr/bin/env python3
"""What is writing to the disks right now? macOS, read-only, no admin rights.
Samples each program's bytes written, and the disks' own counters, then prints the biggest writers.
Programs of other users and the system cannot be read, so the listed total is lower than the disk total.

  what_is_writing.py [--seconds 60] [--step 5] [--json OUT]
"""
import argparse,ctypes,time,json,subprocess,plistlib,sys,os
lib=ctypes.CDLL('/usr/lib/libproc.dylib')
SELF=os.getpid()
def pids():
    n=lib.proc_listallpids(None,0); a=(ctypes.c_int*(n+500))()
    n=lib.proc_listallpids(a,ctypes.sizeof(a)); return a[:n]
def ru(p):
    b=ctypes.create_string_buffer(1024)
    if lib.proc_pid_rusage(p,4,b)!=0: return None
    v=(ctypes.c_uint64*40).from_buffer(b,16)
    return v[8],v[17],v[27]
def name(p):
    b=ctypes.create_string_buffer(4096); lib.proc_pidpath(p,b,4096); return b.value.decode('utf8','replace')
def disks():
    x=plistlib.loads(subprocess.run(['ioreg','-a','-r','-c','IOBlockStorageDriver','-l'],capture_output=True).stdout)
    out={}
    def bsd(n):
        if n.get('BSD Name'): return n['BSD Name']
        for c in n.get('IORegistryEntryChildren',[]):
            r=bsd(c)
            if r: return r
    for d in x:
        s=d.get('Statistics',{}); out[bsd(d) or '?']=(s.get('Bytes (Read)'),s.get('Bytes (Write)'))
    return out
ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('--seconds',type=int,default=60);ap.add_argument('--step',type=int,default=5);ap.add_argument('--json')
o=ap.parse_args();dur,step,outf=o.seconds,max(1,o.step),o.json
first={};last={};names={};t0=time.time();d0=disks();denied=set();born=set();n=0
while True:
    for p in pids():
        if p==SELF: continue
        r=ru(p)
        if r is None: denied.add(p); continue
        k=(p,r[0])
        if k not in first:
            first[k]=(r[1],r[2]) if n==0 else (0,0)   # started inside window: count from zero
            if n: born.add(k)
            names[k]=name(p)
        last[k]=(r[1],r[2])
    n+=1
    if time.time()-t0>=dur: break
    time.sleep(step)
t1=time.time();d1=disks()
rows=[dict(pid=k[0],path=names[k],written=last[k][0]-first[k][0],logical=last[k][1]-first[k][1],born=k in born) for k in last]
rows.sort(key=lambda r:-r['written'])
out=dict(start=t0,seconds=t1-t0,samples=n,denied=len(denied),disks={k:(d1[k][0]-d0[k][0],d1[k][1]-d0[k][1]) for k in d1 if k in d0 and d1[k][0] is not None and d0[k][0] is not None},rows=rows)
if outf: json.dump(out,open(outf,'w'))
print(f"{out['seconds']:.0f} s, {out['denied']} programs not readable")
for k,(r,w) in sorted(out['disks'].items()): print(f"disk {k}: read {r/2**20:.0f} MiB, written {w/2**20:.0f} MiB ({w/2**30/out['seconds']*3600:.1f} GiB an hour)")
for r in rows[:15]:
    if r['written']>0: print(f"{r['written']/2**20:9.1f} MiB  pid {r['pid']}  {r['path']}")
