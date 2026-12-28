import csv, json, numpy as np, collections
rows=list(csv.DictReader(open('/home/hatch/workspace/proactivity/patterned-flow-coupling-test/pf-j9-cross-class-scalenorm/results/trials.csv')))
for r in rows:
 for k in ('r2','update_rate','mac_step','mean_R'): r[k]=float(r[k])
 r['seed']=int(r['seed'])
idx={(r['seed'],r['bench'],r['cls'],r['mode']):r for r in rows}
B={'stat':['B1_white_delay','B2_ar2_delay'],'stress':['B3_amplitude_drift','B5_obsnoise_stress'],'B3':['B3_amplitude_drift'],'B5':['B5_obsnoise_stress'],'B4':['B4_heavytail'],'all':sorted(set(r['bench'] for r in rows))}
def delta(a,b,benches,cls=None):
 ds=[]
 for s in range(1801,1841):
  for be in benches:
   for c in ([cls] if cls else ['tanh','linear_ssm']):
    ds.append(idx[s,be,c,a]['r2']-idx[s,be,c,b]['r2'])
 ds=np.array(ds); se=ds.std(ddof=1)/np.sqrt(len(ds))
 return dict(mean=float(ds.mean()),ci=[float(ds.mean()-1.96*se),float(ds.mean()+1.96*se)],wins=int((ds>0).sum()),n=len(ds))
out={}
for pair in [('adaptive_scalenorm','fixed_kalman'),('adaptive_kalman','fixed_kalman'),('adaptive_scalenorm','adaptive_kalman'),('adaptive_scalenorm','selective_bare'),('selective_bare','continuous_control'),('adaptive_scalenorm','continuous_control')]:
 out[f"{pair[0]}-{pair[1]}"]={k:delta(pair[0],pair[1],v) for k,v in B.items()}
 out[f"{pair[0]}-{pair[1]}"]['stress_tanh']=delta(pair[0],pair[1],B['stress'],'tanh')
 out[f"{pair[0]}-{pair[1]}"]['stress_linear']=delta(pair[0],pair[1],B['stress'],'linear_ssm')
 out[f"{pair[0]}-{pair[1]}"]['stat_tanh']=delta(pair[0],pair[1],B['stat'],'tanh')
 out[f"{pair[0]}-{pair[1]}"]['stat_linear']=delta(pair[0],pair[1],B['stat'],'linear_ssm')
means={}
for mode in sorted(set(r['mode'] for r in rows)):
 for cls in ['tanh','linear_ssm','pooled']:
  sel=[r for r in rows if r['mode']==mode and (cls=='pooled' or r['cls']==cls)]
  means[f"{mode}/{cls}"]=dict(r2=float(np.mean([r['r2'] for r in sel])),mac=float(np.mean([r['mac_step'] for r in sel])),upd=float(np.mean([r['update_rate'] for r in sel])),meanR=float(np.mean([r['mean_R'] for r in sel])),
    stress_r2=float(np.mean([r['r2'] for r in sel if r['bench'] in B['stress']])),stat_r2=float(np.mean([r['r2'] for r in sel if r['bench'] in B['stat']])),
    stress_meanR=float(np.mean([r['mean_R'] for r in sel if r['bench'] in B['stress']])))
# per-block
blocks={}
for mode in sorted(set(r['mode'] for r in rows)):
 for be in B['all']:
  sel=[r for r in rows if r['mode']==mode and r['bench']==be]
  blocks[f"{mode}/{be}"]=[float(np.mean([float(r['block_r2'].split(';')[i]) for r in sel])) for i in range(4)]
res=dict(rows=len(rows),deltas=out,means=means,block_r2=blocks)
json.dump(res,open('/home/hatch/workspace/proactivity/patterned-flow-coupling-test/pf-j9-cross-class-scalenorm/results/summary.json','w'),indent=1)
for k,v in out.items(): print(k, {kk:round(vv['mean'],4) for kk,vv in v.items()}, 'stress wins',v['stress']['wins'],'/',v['stress']['n'],'CI',[round(x,4) for x in v['stress']['ci']])
for k,v in means.items(): print(k, {kk:round(vv,4) for kk,vv in v.items()})
