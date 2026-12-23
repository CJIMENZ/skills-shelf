#!/usr/bin/env python3
"""Read every score sheet, print ranking, judge spread and disagreements.
  tally.py JOB_FOLDER   (reads JOB_FOLDER/sheets and KEY.json, writes JOB_FOLDER/tally.json) [--equal] [--md] [--prefix S]
Score = weighted mean of the ten lines, x10 (0 to 100). Spread = highest judge total minus lowest."""
import json,glob,sys,os,statistics as st,itertools
a=sys.argv[1:]; H=next((x for x in a if os.path.isdir(x)),'.'); K=os.path.dirname(os.path.abspath(__file__))
LINES=['hook','one_idea','payoff','cheap','low_risk','true','series','rewatch','title','fresh']
W=json.load(open(K+'/weights.json')) if '--equal' not in a else {k:1 for k in LINES}
pre=a[a.index('--prefix')+1] if '--prefix' in a else ''
d=H+'/sheets'
key=json.load(open(H+'/KEY.json')) if os.path.exists(H+'/KEY.json') else {}
S={};bad=[]
for f in sorted(glob.glob(d+'/%s*.json'%pre)):
    try:
        j=json.load(open(f)); v={k:j[k][0] for k in LINES}
        assert all(isinstance(x,(int,float)) and 0<=x<=10 for x in v.values()),'score out of range'
        assert all(str(j[k][1]).strip() for k in LINES),'missing evidence'
        S.setdefault(os.path.basename(f).split('-')[0],[]).append((v,j))
    except Exception as e: bad.append((os.path.basename(f),repr(e)[:90]))
tot=lambda v:10*sum(W[k]*v[k] for k in LINES)/sum(W.values())
R=[]
for s,js in S.items():
    T=[tot(v) for v,_ in js]; m={k:st.mean(v[k] for v,_ in js) for k in LINES}
    fl=[(k,[v[k] for v,_ in js]) for k in LINES if max(v[k] for v,_ in js)-min(v[k] for v,_ in js)>=3]
    R.append(dict(s=s,n=len(js),score=st.mean(T),spread=max(T)-min(T),T=T,m=m,flags=fl,yes=sum(str(j['watch_to_end']).lower().startswith('y') for _,j in js),leave=[j['leave_at_second'] for _,j in js]))
R.sort(key=lambda r:-r['score'])
print('rank script score spread  judges          stay  flags (lines where judges differ by 3+) | title')
for i,r in enumerate(R,1):
    print(f"{i:>3}  {r['s']:<5} {r['score']:5.1f} {r['spread']:5.1f}   {'/'.join('%.0f'%x for x in r['T']):<14} {r['yes']}/{r['n']}   {'; '.join(k+' '+'/'.join(map(str,x)) for k,x in r['flags']) or '-'} | {key.get(r['s'],{}).get('title','')[:46]}"+('' if r['n']==3 else f"  ONLY {r['n']} SHEETS"))
if R:
    print('\nmean spread %.1f | widest %.1f | scripts with a flag %d of %d'%(st.mean(r['spread'] for r in R),max(r['spread'] for r in R),sum(bool(r['flags']) for r in R),len(R)))
    print('line means:',' '.join(f"{k} {st.mean(r['m'][k] for r in R):.1f}" for k in LINES))
    print('mean gap between judges, per line:',' '.join(f"{k} {st.mean(max(v[k] for v,_ in js)-min(v[k] for v,_ in js) for js in S.values()):.1f}" for k in LINES))
    # reliability: ICC(1,k) = how far the 3-judge average can be trusted (1 = fully, 0 = noise)
    full=[r for r in R if r['n']==3]
    if len(full)>2:
        g=st.mean(x for r in full for x in r['T']); n=len(full); msb=3*sum((st.mean(r['T'])-g)**2 for r in full)/(n-1); msw=sum((x-st.mean(r['T']))**2 for r in full for x in r['T'])/(2*n)
        print('trust in the 3-judge average (ICC) %.2f | typical error of a score +/- %.1f'%((msb-msw)/msb if msb else 0,(msw/3)**.5))
for b in bad: print('BAD SHEET',b)
json.dump(R,open(H+'/tally.json','w'),indent=1)
