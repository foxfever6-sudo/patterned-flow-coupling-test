import pandas as pd, numpy as np, json
from scipy import stats
base='/home/hatch/workspace/proactivity/patterned-flow-coupling-test/joint-gain-test/results/'
df=pd.read_csv(base+'online_trials.csv'); topo=pd.read_csv(base+'topology_trials.csv')
def ci(d):
    d=np.asarray(d); m=d.mean(); se=d.std(ddof=1)/np.sqrt(len(d))
    h=stats.t.ppf(.975,len(d)-1)*se; p=stats.ttest_1samp(d,0).pvalue
    return dict(delta=float(m),lo=float(m-h),hi=float(m+h),p=float(p),n=len(d),wins=int((d>0).sum()))
piv=df.pivot_table(index=['seed','bench'],columns='cond',values='r2')
pool=piv.reset_index()
pool=pool[pool.bench.isin(['B1_delay','B2_amp','B3_combined'])].groupby('seed').mean(numeric_only=True)
print("POOLED volatile means"); print(pool.mean().sort_values(ascending=False).round(4))
print("\nPer bench means"); print(df.groupby(['bench','cond']).r2.mean().unstack().round(3).to_string())
print("\nMACs"); print(df.groupby('cond').macs_per_step.agg(['min','mean','max']).round(0))
print("\nEstimator acc",df.groupby('bench')[['est_delay_acc','est_amp_acc','g_causal_mean']].mean().round(3).to_string())
pairs=[('J1 joint_oracle-fixed','joint_oracle','fixed_best',pool),
('joint_oracle_ampnorm-fixed','joint_oracle_ampnorm','fixed_best',pool),
('J2 joint_causal-fixed','joint_causal','fixed_best',pool),
('J2 joint_causal-plain_causal','joint_causal','plain_causal',pool),
('joint_causal_ampnorm-fixed','joint_causal_ampnorm','fixed_best',pool),
('J4 joint_causal-wrongc','joint_causal','joint_causal_wrongc',pool),
('J5 dyn_oracle_corr-fixed','dynamic_oracle_corrected','fixed_best',pool),
('plain_causal-fixed','plain_causal','fixed_best',pool),
('joint_fixed-fixed','joint_fixed','fixed_best',pool),
('ampnorm_oracle-joint_oracle pooled','joint_oracle_ampnorm','joint_oracle',pool),
('ampnorm_causal-joint_causal pooled','joint_causal_ampnorm','joint_causal',pool)]
out={}
for name,a,b,src in pairs:
    r=ci(src[a]-src[b]); out[name]=r; print(name,{k:round(v,4) if isinstance(v,float) else v for k,v in r.items()})
for bench in ['B1_delay','B2_amp','B3_combined','B4_stationary']:
    sub=piv.xs(bench,level='bench')
    print('\n',bench)
    for a in ['joint_oracle','joint_oracle_ampnorm','joint_causal','joint_causal_ampnorm','dynamic_oracle_corrected','plain_causal']:
        r=ci(sub[a]-sub['fixed_best']); print(a,'vs fixed',{k:round(v,4) if isinstance(v,float) else v for k,v in r.items()})
    r=ci(sub['joint_oracle_ampnorm']-sub['joint_oracle']); print('ampnorm-joint_oracle',{k:round(v,4) if isinstance(v,float) else v for k,v in r.items()})
print("\nTOPOLOGY means"); print(topo.groupby(['topology','gain'])[['memory','energy']].mean().round(3).to_string())
tp=topo.pivot_table(index=['seed','gain'],columns='topology',values='memory')
te=topo.pivot_table(index=['seed','gain'],columns='topology',values='energy')
for g in [0.708,0.981]:
    for kind in ['modular','local']:
        r=ci(tp.xs(g,level='gain')[kind]-tp.xs(g,level='gain')['random'])
        print(f'topo {kind}-random g={g}',{k:round(v,4) if isinstance(v,float) else v for k,v in r.items()},
              'energy',round(te.xs(g,level='gain')[kind].mean(),2),round(te.xs(g,level='gain')['random'].mean(),2))
peak=topo.groupby(['seed','topology']).memory.max().unstack()
for kind in ['modular','local']:
    r=ci(peak[kind]-peak['random']); print(f'topo peak {kind}-random',{k:round(v,4) if isinstance(v,float) else v for k,v in r.items()})
print('peak means',peak.mean().round(4).to_dict())
json.dump(out,open(base+'joint_summary.json','w'),indent=1)
