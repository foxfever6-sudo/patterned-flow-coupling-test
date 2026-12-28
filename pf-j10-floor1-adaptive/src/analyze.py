import csv, json, os, numpy as np
BASE=os.path.join(os.path.dirname(__file__),"..")
rows=list(csv.DictReader(open(os.path.join(BASE,"results/trials.csv"))))
for r in rows:
 for k in ('r2','update_rate','mac_step','mean_R','clip_frac'): r[k]=float(r[k])
 r['seed']=int(r['seed']); r['blocks']=[float(x) for x in r['block_r2'].split(';')]
 r['eq']=float(np.mean(r['blocks'])); r['post']=r['blocks'][3]
idx={(r['seed'],r['bench'],r['cls'],r['mode']):r for r in rows}
B={'stat':['B1_white_delay','B2_ar2_delay'],'stress':['B3_amplitude_drift','B5_obsnoise_stress'],
'B3':['B3_amplitude_drift'],'B5':['B5_obsnoise_stress'],'B4':['B4_heavytail'],
'all':sorted(set(r['bench'] for r in rows))}
def delta(a,b,benches,cls=None,metric='r2'):
 ds=[]; per_seed={}
 for s in range(2001,2041):
  vals=[]
  for be in benches:
   for c in ([cls] if cls else ['tanh','linear_ssm']):
    v=idx[s,be,c,a][metric]-idx[s,be,c,b][metric]; ds.append(v); vals.append(v)
  per_seed[s]=float(np.mean(vals))
 ds=np.array(ds); se=ds.std(ddof=1)/np.sqrt(len(ds))
 ps=np.array(list(per_seed.values())); pse=ps.std(ddof=1)/np.sqrt(len(ps))
 return dict(mean=float(ds.mean()),ci=[float(ds.mean()-1.96*se),float(ds.mean()+1.96*se)],
  seed_ci=[float(ps.mean()-1.96*pse),float(ps.mean()+1.96*pse)],
  wins=int((ds>0).sum()),n=len(ds),seed_wins=int((ps>0).sum()))
pairs=[('adaptive_floor1','adaptive_slope'),('adaptive_floor1','adaptive_kalman'),
('adaptive_floor1','fixed_kalman'),('adaptive_floor1','selective_bare'),
('adaptive_floor1','continuous_control'),('adaptive_slope','adaptive_kalman'),
('adaptive_kalman','fixed_kalman'),('selective_bare','continuous_control')]
out={}
for a,b in pairs:
 d={k:delta(a,b,v) for k,v in B.items()}
 d['stress_tanh']=delta(a,b,B['stress'],'tanh'); d['stress_linear']=delta(a,b,B['stress'],'linear_ssm')
 d['stat_tanh']=delta(a,b,B['stat'],'tanh'); d['stat_linear']=delta(a,b,B['stat'],'linear_ssm')
 d['stress_eq']=delta(a,b,B['stress'],metric='eq'); d['all_eq']=delta(a,b,B['all'],metric='eq')
 d['stress_post']=delta(a,b,B['stress'],metric='post'); d['B3_post']=delta(a,b,B['B3'],metric='post')
 d['B5_post']=delta(a,b,B['B5'],metric='post')
 out[f"{a}-{b}"]=d
means={}
for mode in sorted(set(r['mode'] for r in rows)):
 for cls in ['tanh','linear_ssm','pooled']:
  sel=[r for r in rows if r['mode']==mode and (cls=='pooled' or r['cls']==cls)]
  st=[r for r in sel if r['bench'] in B['stress']]; sa=[r for r in sel if r['bench'] in B['stat']]
  means[f"{mode}/{cls}"]=dict(r2=float(np.mean([r['r2'] for r in sel])),
   eq=float(np.mean([r['eq'] for r in sel])),mac=float(np.mean([r['mac_step'] for r in sel])),
   upd=float(np.mean([r['update_rate'] for r in sel])),meanR=float(np.mean([r['mean_R'] for r in sel])),
   stress_r2=float(np.mean([r['r2'] for r in st])),stress_eq=float(np.mean([r['eq'] for r in st])),
   stress_post=float(np.mean([r['post'] for r in st])),stat_r2=float(np.mean([r['r2'] for r in sa])),
   stress_meanR=float(np.mean([r['mean_R'] for r in st])),
   clip=float(np.mean([r['clip_frac'] for r in sel])))
blocks={}
for mode in sorted(set(r['mode'] for r in rows)):
 for be in B['all']:
  sel=[r for r in rows if r['mode']==mode and r['bench']==be]
  blocks[f"{mode}/{be}"]=[float(np.mean([r['blocks'][i] for r in sel])) for i in range(4)]
res=dict(rows=len(rows),deltas=out,means=means,block_r2=blocks)
json.dump(res,open(os.path.join(BASE,"results/summary.json"),'w'),indent=1)
for k,v in out.items():
 print(k,'stress',round(v['stress']['mean'],4),v['stress']['wins'],'/',v['stress']['n'],
  'CI',[round(x,4) for x in v['stress']['ci']],'seedCI',[round(x,4) for x in v['stress']['seed_ci']],
  'eqStress',round(v['stress_eq']['mean'],4),'post',round(v['stress_post']['mean'],4),
  'stat',round(v['stat']['mean'],4),'B4',round(v['B4']['mean'],4),
  'tanh',round(v['stress_tanh']['mean'],4),'lin',round(v['stress_linear']['mean'],4))
for k,v in means.items(): print(k,{kk:round(vv,4) for kk,vv in v.items()})
