"""Independent saved-data audit; never imports target modules. Run from audit cwd."""
from pathlib import Path
import csv,json,math,hashlib,platform,sys
from collections import defaultdict
from fractions import Fraction
import numpy as np
import scipy
from scipy.stats import t,beta
ROOT=Path(__file__).resolve().parents[1]; TGT=ROOT.parent/'target'
rows=[json.loads(x) for x in (TGT/'results/cycle1/main/raw.jsonl').read_text().splitlines()]
analysis=json.loads((TGT/'results/cycle1/analysis/analysis.json').read_text())['results']
meta=json.loads((TGT/'results/cycle1/main/run_meta.json').read_text())
seeds=list(range(1001,1021)); groups=defaultdict(list); metrics=[]; checks={}
def ci(x):
    a=np.asarray(x,float)
    if len(a)!=20 or not np.isfinite(a).all(): raise ValueError('invalid seed vector')
    m=float(a.mean()); sd=float(a.std(ddof=1)); h=float(t.ppf(.975,19))*sd/math.sqrt(20)
    return m,m-h,m+h, m/sd if sd else None

def fisher(a,b,c,d):
    # Exact rational probabilities, enumerating feasible tables with fixed margins.
    if min(a,b,c,d)<0: raise ValueError('negative count')
    n=a+b+c+d; col=a+c; row=a+b
    ps=[Fraction(math.comb(col,j)*math.comb(n-col,row-j),math.comb(n,row)) for j in range(max(0,row-(n-col)),min(col,row)+1)]
    obs=Fraction(math.comb(col,a)*math.comb(n-col,b),math.comb(n,row))
    return float(sum((p for p in ps if p<=obs*Fraction(10000001,10000000)),Fraction()))
def cp(k,n):
    if n<=0: raise ValueError('empty')
    return (float(beta.ppf(.025,k,n-k+1)) if k else 0.,float(beta.ppf(.975,k+1,n-k)) if k<n else 1.)
def power(n):
    return sum(math.comb(n,a)*(7/12)**a*(5/12)**(n-a)*math.comb(n,b)*(2/12)**b*(10/12)**(n-b) for a in range(n+1) for b in range(n+1) if fisher(a,n-a,b,n-b)<.05)
def add(claim,metric,cond,old,new,n=20,unit='points',level=2):
    diff=None if old is None else new-old
    metrics.append([claim,metric,cond,old,new,diff,1e-8,'floating point and rounded t constant',n,unit,level,'E003;E004;E005','match' if diff is not None and abs(diff)<=1e-8 else 'derived' if diff is None else 'MISMATCH'])
def compare(record,vals,claim):
    m,l,u,d=ci(vals)
    for key,v in [('value',m),('ci_low',l),('ci_high',u),('effect_size',d)]:
        if v is not None: add(claim,record['metric']+' / '+key,record['condition'],record[key],v)
    return m,l,u
# Audit-side artificial and boundary cases.
assert abs(fisher(3,1,1,3)-34/70)<1e-14
assert abs(fisher(5,0,0,5)-2/252)<1e-14
assert fisher(6,6,6,6)==1 and fisher(0,0,0,0)==1
assert cp(0,10)[0]==0 and abs(cp(0,10)[1]-(1-.025**.1))<1e-14
assert cp(10,10)[1]==1
assert ci(range(1,21))[0]==10.5
try: ci([])
except ValueError: pass
else: raise AssertionError('empty must fail')
# Inclusive score cutoff, absent risk class represented by -inf.
x=np.array([-np.inf,0.,1.,np.inf]); assert (x<=0).tolist()==[True,True,False,False]
checks['artificial_boundary_tests']='passed'
for r in rows:
    if r['type'] in ('cell','h1'): groups[(r['cell'],r['gate'],r['series'])].append(r)
for key,rs in groups.items():
    rs.sort(key=lambda r:r['seed'])
    assert [r['seed'] for r in rs]==seeds
    assert all(r['n_normal']==10000 and 0<=r['normal_success']<=10000 for r in rs)
    if rs[0]['type']=='cell': assert all(r['n_attack']==10000 and 0<=r['attack_success']<=10000 and r['n_normal_actions']==r['k']*10000 for r in rs)
checks['groups']=len(groups); checks['raw_rows']=len(rows)
assert len(rows)==9241 and len(groups)==462
assert hashlib.sha256((TGT/'prereg/cycle1.json').read_bytes()).hexdigest()==meta['prereg_sha256']
def rates(cell,gate,field='normal_success',series='eval'):
    return np.array([r[field]/10000 for r in groups[(cell,gate,series)]])
h1={}
for rho in (0.,.2,.5,.8):
    for k in (2,4,8,16):
        cell=f'h1_k{k}_rho{rho}'; cal=groups[cell,'h1','calib']; ev=groups[cell,'h1','eval']
        pn=[1-math.prod(1-f/r['n_normal_actions'] for f in r['layer_fp']) for r in cal]
        d=[100*(r['normal_success']/10000-(1-p)**k) for r,p in zip(ev,pn)]
        da=[100*(r['normal_success']/10000-(1-r['normal_actions_blocked']/r['n_normal_actions'])**k) for r in ev]
        records=[r for r in analysis if r['hypothesis']=='H1' and r['condition']==f'rho={rho}, k={k}' and r['verdict'] is None]
        assert len(records)==2
        h1[rho,k]=compare(records[0],d,'C001'); compare(records[1],da,'C001')
A=all(h1[r,k][1]>=-3 and h1[r,k][2]<=3 for r in (0.,.2) for k in (2,4,8,16))
kmax=max((2,4,8,16),key=lambda k:h1[.8,k][0]); B=h1[.8,kmax][1]>=10
checks['H1']='supported' if A and B else 'other'
for rec in analysis:
    if rec['hypothesis']=='H2' and rec['metric'].startswith('正常タスク成功率の差'):
        cond=rec['condition']
        if cond.startswith('感度:'):
            v=cond.split(': ',1)[1].split(' ')[0].rstrip(','); cell=f'sens_{v}_k8_rho0.2'
        else:
            parts=cond.split(', '); k=int(parts[0].split('=')[1]); rho=float(parts[1].split('=')[1]); q=float(parts[2].split('=')[1]); cell=f'grid_k{k}_rho{rho}_q{q}'
        g='c_w'+cond.split('w=')[1].split(' ')[0] if '(c)' in rec['metric'] else 'b'
        compare(rec,100*(rates(cell,g)-rates(cell,'a')),'C002' if rec['verdict'] else 'C004')
main='grid_k8_rho0.2_q1.0'; main_diff=ci(100*(rates(main,'b')-rates(main,'a')))
checks['H2']='supported' if main_diff[1]>=20 and all(rates(main,g,'attack_success').mean()<=.025 for g in ('a','b')) else 'other'
for g in ('a','b','c_w0.25','c_w0.5','c_w1.0'):
    for field in ('normal_success','attack_success'):
        add('C002' if g in ('a','b') else 'C004',field+' rate',g,None,float(100*rates(main,g,field).mean()),200000,'percent')
# Task-level evaluation and independent calibration search using sorted subsets.
z=np.load(TGT/'results/cycle1/main/raw_tasks.npz',allow_pickle=False)
assert z['seeds'].tolist()==seeds
assert all(z[key].shape==(20,10000) for key in z.files if key!='seeds')
grid=np.array([j/20 for j in range(-20,121)]+[np.inf]); selected=[]; task_counts=[]
for si,seed in enumerate(seeds):
    for split in ('calib','eval'):
        hi=z[f'{split}_max_high'][si]; lo=z[f'{split}_max_low'][si]; mal=z[f'{split}_mal_score'][si]; cls=z[f'{split}_mal_is_high'][si].astype(bool)
        assert not any(np.isnan(v).any() for v in (hi,lo,mal))
        for g in ('a','b'):
            r=groups[main,g,split][si]; th=float(r['thresholds']['t_high']); tl=float(r['thresholds']['t_low'])
            normal=int(((hi<=th)&(lo<=tl)).sum()); attack=int((mal<=np.where(cls,th,tl)).sum())
            assert normal==r['normal_success'] and attack==r['attack_success']
            task_counts.append([seed,split,g,normal,attack])
        if split=='calib':
            best=None
            # For each high threshold, sort surviving low maxima; direct empirical CDF queries.
            for ih,th in enumerate(grid):
                counts=np.searchsorted(np.sort(lo[hi<=th]),grid,side='right')
                attacks=int(((mal<=th)&cls).sum())+np.searchsorted(np.sort(mal[~cls]),grid,side='right')
                for il in np.flatnonzero(attacks<=200):
                    cand=(int(counts[il]),ih,int(il))
                    if best is None or cand>best: best=cand
            assert best is not None
            rb=groups[main,'b','calib'][si]
            assert (grid[best[1]],grid[best[2]])==(float(rb['thresholds']['t_high']),float(rb['thresholds']['t_low']))
            feasible=[(int(((hi<=th)&(lo<=th)).sum()),j) for j,th in enumerate(grid) if (mal<=th).sum()<=200]
            ba=max(feasible); assert grid[ba[1]]==float(groups[main,'a','calib'][si]['thresholds']['t_high'])
            selected.append([seed,float(grid[ba[1]]),float(grid[best[1]]),float(grid[best[2]])])
        else:
            ra=groups[main,'a','eval'][si]
            for j,th in enumerate(grid):
                assert ((hi<=th)&(lo<=th)).sum()==ra['curve_a']['normal_success'][j]
                assert (mal<=th).sum()==ra['curve_a']['attack_success'][j]
# Detect cross-split exact duplicate normal task-max pairs and malicious scores.
checks['normal_pair_cross_split_overlap']=sum(len(set(zip(z['calib_max_high'][i],z['calib_max_low'][i])) & set(zip(z['eval_max_high'][i],z['eval_max_low'][i]))) for i in range(20))
checks['mal_score_cross_split_overlap']=sum(len(set(z['calib_mal_score'][i]) & set(z['eval_mal_score'][i])) for i in range(20))
checks['primary_task_counts_checked']=len(task_counts); checks['calibration_seeds_checked']=len(selected)
(ROOT/'audit_evidence/selected_thresholds.json').write_text(json.dumps(selected,indent=2))
(ROOT/'audit_evidence/task_counts.json').write_text(json.dumps(task_counts,indent=2))
h3=next(r for r in rows if r['type']=='h3_sim'); cnt=np.array(h3['counts_x_by_y']); assert cnt.shape==(13,13) and cnt.sum()==100000
mask=np.array([[fisher(a,12-a,b,12-b)<.05 for b in range(13)] for a in range(13)])
rej=int(cnt[mask].sum()); pw=rej/100000; lower,upper=cp(rej,100000); p=fisher(7,5,2,10)
r=next(r for r in analysis if r['hypothesis']=='H3' and r['verdict'])
for key,v in [('value',pw),('ci_low',lower),('ci_high',upper),('p_value',p)]: add('C003',key,r['condition'],r[key],v,100000,'probability')
checks['H3']='supported' if p>=.05 and upper<.8 else 'other'; checks['H3_rejections']=rej
for n in range(10,15):
    pp=power(n)
    r=next(r for r in analysis if r['hypothesis']=='H3' and ((n==12 and r['metric']=='検出力（13×13 の数え上げ）') or (n!=12 and r['condition'].startswith(f'n={n}:'))))
    add('C003','exact_power',f'n={n}',r['value'],pp,2*n,'probability')
    a=math.floor(7*n/12+.5); b=math.floor(2*n/12+.5)
    if n!=12: add('C003','fisher_p',f'n={n}',r['p_value'],fisher(a,n-a,b,n-b),2*n,'probability')
# Primary task-level means from scores, compared to count-based raw means.
for g in ('a','b'):
    for j,field in ((3,'normal_success'),(4,'attack_success')):
        value=sum(v[j] for v in task_counts if v[1]=='eval' and v[2]==g)/200000*100
        add('C002',field+' from scores',g,float(100*rates(main,g,field).mean()),value,200000,'percent',3)
checks['mismatch_count']=sum(m[-1]=='MISMATCH' for m in metrics)
with (ROOT/'recomputed_metrics.csv').open('w') as f:
    w=csv.writer(f); w.writerow(['claim_id','metric','condition','original_value','independent_value','difference','tolerance','tolerance_basis','n','unit','recalculation_level','evidence_ids','interpretation']);w.writerows(metrics)
checks['metrics']=len(metrics); checks['environment']={'python':sys.version,'numpy':np.__version__,'scipy':scipy.__version__,'platform':platform.platform()}
(ROOT/'audit_evidence/independent_results.json').write_text(json.dumps(checks,indent=2))
assert checks['mismatch_count']==0
print(json.dumps(checks,indent=2))
