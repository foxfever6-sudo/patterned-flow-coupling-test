import csv, json, os
import numpy as np
from scipy import stats
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

BASE=os.path.join(os.path.dirname(__file__),'..'); RES=os.path.join(BASE,'results')
def load(name):
    with open(os.path.join(RES,name)) as f: return list(csv.DictReader(f))
on=load('online_trials.csv'); st=load('static_trials.csv')
for r in on: r['r2']=float(r['r2']); r['seed']=int(r['seed']); r['energy']=float(r['energy']); r['update_frac']=float(r['update_frac'])
for r in st:
    r['seed']=int(r['seed']); r['gain']=float(r['gain']); r['memory']=float(r['memory']); r['energy']=float(r['energy'])
    r['recovery']=float(r['recovery']) if r['recovery'] not in ('',None,'None') else None

def paired(cond_a, cond_b, benches):
    """mean R2 diff a-b pooled over benches, paired by seed (avg bench first)."""
    diffs=[]
    for seed in sorted({r['seed'] for r in on}):
        a=[r['r2'] for r in on if r['seed']==seed and r['cond']==cond_a and r['bench'] in benches]
        b=[r['r2'] for r in on if r['seed']==seed and r['cond']==cond_b and r['bench'] in benches]
        if a and b: diffs.append(np.mean(a)-np.mean(b))
    d=np.array(diffs); m=d.mean(); se=d.std(ddof=1)/np.sqrt(len(d))
    ci=(m-1.96*se,m+1.96*se); p=float(stats.ttest_1samp(d,0).pvalue)
    return dict(diff=float(m),ci=[float(ci[0]),float(ci[1])],p=p,n=len(d))

VOL=['B1_delay','B2_amp','B3_combined']; ALL=VOL+['B4_stationary']
conds=sorted({r['cond'] for r in on})
summary={}
for bench in ALL+['POOLED_VOL']:
    benches=VOL if bench=='POOLED_VOL' else [bench]
    summary[bench]={}
    for c in conds:
        vals=[]
        for seed in sorted({r['seed'] for r in on}):
            v=[r['r2'] for r in on if r['seed']==seed and r['cond']==c and r['bench'] in benches]
            if v: vals.append(np.mean(v))
        summary[bench][c]=dict(mean=float(np.mean(vals)),sd=float(np.std(vals)))
comparisons={
 'dynamic_oracle_vs_fixed_best':paired('dynamic_oracle','fixed_best',VOL),
 'homeostatic_vs_fixed_best':paired('dynamic_homeostatic','fixed_best',VOL),
 'surprise_gate_vs_random_gate':paired('surprise_gate','random_gate_matched',VOL),
 'surprise_gate_vs_fixed_best':paired('surprise_gate','fixed_best',VOL),
 'surprise_precision_vs_shuffled':paired('surprise_precision','shuffled_precision',VOL),
 'surprise_precision_vs_fixed_best':paired('surprise_precision','fixed_best',VOL),
 'gaincond_dynamic_vs_dynamic_oracle':paired('gaincond_dynamic','dynamic_oracle',VOL),
 'gaincond_dynamic_vs_fixed_best':paired('gaincond_dynamic','fixed_best',VOL),
 'dynamic_oracle_vs_shuffled':paired('dynamic_oracle','dynamic_shuffled',VOL),
 'gaincond_dynamic_vs_gaincond_shuffled':paired('gaincond_dynamic','gaincond_shuffled',VOL),
 'gaincond_B1_vs_fixed':paired('gaincond_dynamic','fixed_best',['B1_delay']),
 'gaincond_B2_vs_fixed':paired('gaincond_dynamic','fixed_best',['B2_amp']),
 'gaincond_B3_vs_fixed':paired('gaincond_dynamic','fixed_best',['B3_combined']),
 'surprise_gate_B1_vs_random':paired('surprise_gate','random_gate_matched',['B1_delay']),
}
# static
static_summary={}
for drive in ['mixed','white']:
    static_summary[drive]={}
    for var in sorted({r['variant'] for r in st}):
        rows=[r for r in st if r['drive']==drive and r['variant']==var]
        if not rows: continue
        gains=sorted({r['gain'] for r in rows})
        curve=[]
        for g in gains:
            v=[r['memory'] for r in rows if r['gain']==g]
            e=[r['energy'] for r in rows if r['gain']==g]
            rec=[r['recovery'] for r in rows if r['gain']==g and r['recovery'] is not None]
            curve.append(dict(gain=g,memory=float(np.mean(v)),energy=float(np.mean(e)),
                              recovery=float(np.mean(rec)) if rec else None))
        best=max(curve,key=lambda x:x['memory'])
        static_summary[drive][var]=dict(curve=curve,peak=best)
# Pareto frontier mixed original: maximize memory, minimize energy
curve=static_summary['mixed']['original']['curve']
front=[]
for p in curve:
    if not any(q['energy']<=p['energy'] and q['memory']>=p['memory'] and q is not p for q in curve):
        front.append(p)
update_frac={c:float(np.mean([r['update_frac'] for r in on if r['cond']==c])) for c in conds}
energy={c:float(np.mean([r['energy'] for r in on if r['cond']==c and r['bench'] in VOL])) for c in conds}
out=dict(summary=summary,comparisons=comparisons,static=static_summary,
         pareto_mixed=front,update_frac=update_frac,energy_vol=energy)
with open(os.path.join(RES,'ablation_summary.json'),'w') as f: json.dump(out,f,indent=1)
print(json.dumps(comparisons,indent=1))
for b in ALL+['POOLED_VOL']:
    print(b, {c:round(summary[b][c]['mean'],3) for c in conds})
for drive in static_summary:
    for var,v in static_summary[drive].items(): print(drive,var,'peak',v['peak'])
print('pareto',[(round(p['gain'],2),round(p['memory'],3),round(p['energy'],1),p['recovery']) for p in front])
print('update_frac',update_frac)

# plot
fig,ax=plt.subplots(1,3,figsize=(15,4.5))
order=['fixed_best','dynamic_oracle','dynamic_shuffled','dynamic_homeostatic','surprise_gate','random_gate_matched','surprise_precision','shuffled_precision','gaincond_dynamic','gaincond_shuffled','no_feedback']
vals=[summary['POOLED_VOL'][c]['mean'] for c in order]; sds=[summary['POOLED_VOL'][c]['sd']/np.sqrt(20) for c in order]
ax[0].barh(order,vals,xerr=sds); ax[0].set_xlabel('pooled volatile R2'); ax[0].axvline(0,color='k',lw=.8)
for var in ['original','shuffledW','nofeedback']:
    c=static_summary['white'][var]['curve']; ax[1].plot([x['gain'] for x in c],[x['memory'] for x in c],marker='o',label=var)
ax[1].set_xscale('log'); ax[1].set_xlabel('gain g'); ax[1].set_ylabel('memory R2 (white)'); ax[1].legend()
c=curve; ax[2].plot([x['energy'] for x in c],[x['memory'] for x in c],marker='o')
for x in c: ax[2].annotate(f"{x['gain']:.2f}",(x['energy'],x['memory']),fontsize=7)
ax[2].plot([p['energy'] for p in front],[p['memory'] for p in front],'r-',lw=2,label='Pareto')
ax[2].set_xlabel('energy mean sum x^2'); ax[2].set_ylabel('memory R2 (mixed)'); ax[2].legend()
plt.tight_layout(); plt.savefig(os.path.join(RES,'ablation_plot.png'),dpi=150)
