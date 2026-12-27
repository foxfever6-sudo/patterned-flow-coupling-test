"""PF-J8 analysis: primary + falsifiers P1-P7, summary JSON, plot."""
import csv, json, os
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
BASE=os.path.join(os.path.dirname(__file__),".."); OUT=os.path.join(BASE,"results")
rows=list(csv.DictReader(open(os.path.join(OUT,"trials.csv"))))
for r in rows:
    r["seed"]=int(r["seed"])
    for k in ("r2","update_rate","mac_step","clip_frac","mean_R","memory_floats"): r[k]=float(r[k])
def sel(**kw): return [r for r in rows if all(r[k]==v for k,v in kw.items())]
def mean(rs,k): return float(np.mean([r[k] for r in rs])) if rs else float("nan")
def paired(a,b,benches=None):
    A={(r["seed"],r["bench"]):r["r2"] for r in sel(mode=a) if benches is None or r["bench"] in benches}
    B={(r["seed"],r["bench"]):r["r2"] for r in sel(mode=b) if benches is None or r["bench"] in benches}
    keys=sorted(set(A)&set(B)); d=np.array([A[k]-B[k] for k in keys])
    se=d.std(ddof=1)/np.sqrt(len(d))
    # seed-clustered: mean per seed first
    seeds=sorted(set(k[0] for k in keys)); ds=np.array([np.mean([A[k]-B[k] for k in keys if k[0]==s]) for s in seeds])
    ses=ds.std(ddof=1)/np.sqrt(len(ds))
    return dict(delta=float(d.mean()),ci95=[float(d.mean()-1.96*se),float(d.mean()+1.96*se)],
        wins=int((d>0).sum()),n=len(d),seed_delta=float(ds.mean()),
        seed_ci95=[float(ds.mean()-1.96*ses),float(ds.mean()+1.96*ses)],seed_wins=int((ds>0).sum()),n_seeds=len(ds))
MODES=["fixed_kalman","adaptive_kalman","adaptive_scalenorm","selective_bare"]
BENCHES=["B1_white_delay","B2_ar2_delay","B3_amplitude_drift","B4_heavytail","B5_obsnoise_stress"]
STAT=BENCHES[:2]; STRESS=["B3_amplitude_drift","B5_obsnoise_stress"]
S={"pooled":{},"by_bench":{},"paired":{}}
for m in MODES:
    rs=sel(mode=m); S["pooled"][m]=dict(r2=mean(rs,"r2"),update_rate=mean(rs,"update_rate"),mac_step=mean(rs,"mac_step"),memory_floats=mean(rs,"memory_floats"),mean_R=mean(rs,"mean_R"))
for b in BENCHES:
    S["by_bench"][b]={m:dict(r2=mean(sel(mode=m,bench=b),"r2"),update_rate=mean(sel(mode=m,bench=b),"update_rate"),mac_step=mean(sel(mode=m,bench=b),"mac_step"),mean_R=mean(sel(mode=m,bench=b),"mean_R")) for m in MODES}
P=S["paired"]
P["adaptive_minus_fixed_stress"]=paired("adaptive_kalman","fixed_kalman",STRESS)
P["adaptive_minus_fixed_stationary"]=paired("adaptive_kalman","fixed_kalman",STAT)
P["adaptive_minus_fixed_pooled"]=paired("adaptive_kalman","fixed_kalman")
P["adaptive_minus_selective_stress"]=paired("adaptive_kalman","selective_bare",STRESS)
P["selective_minus_fixed_stress"]=paired("selective_bare","fixed_kalman",STRESS)
P["scalenorm_minus_fixed_stress"]=paired("adaptive_scalenorm","fixed_kalman",STRESS)
P["scalenorm_minus_fixed_stationary"]=paired("adaptive_scalenorm","fixed_kalman",STAT)
P["scalenorm_minus_selective_stress"]=paired("adaptive_scalenorm","selective_bare",STRESS)
for b in BENCHES: P[f"adaptive_minus_fixed_{b}"]=paired("adaptive_kalman","fixed_kalman",[b])
S["mean_R_adaptive_stress"]=mean([r for r in sel(mode="adaptive_kalman") if r["bench"] in STRESS],"mean_R")
S["clip_frac_max"]=float(max(r["clip_frac"] for r in rows))
fals={
 "P1_stress_rescue":P["adaptive_minus_fixed_stress"]["delta"]<0.02,
 "P2_stationary_cost":P["adaptive_minus_fixed_stationary"]["delta"]<-0.01,
 "P3_redundant_vs_selective":P["adaptive_minus_selective_stress"]["delta"]<=0.005,
 "P4_amplitude_B3":P["adaptive_minus_fixed_B3_amplitude_drift"]["delta"]<=0,
 "P5_obsnoise_B5":P["adaptive_minus_fixed_B5_obsnoise_stress"]["delta"]<=0,
 "P6_not_engaged":S["mean_R_adaptive_stress"]<=1.05,
 "P7_heavytail_B4":P["adaptive_minus_fixed_B4_heavytail"]["delta"]<-0.05}
S["falsifiers_triggered"]=fals
S["primary_pass"]=bool(not any(fals.values()))
json.dump(S,open(os.path.join(OUT,"pf_j8_summary.json"),"w"),indent=1)
print(json.dumps(S,indent=1))
fig,axes=plt.subplots(1,3,figsize=(15,4.5)); x=np.arange(len(BENCHES)); w=0.2
for i,m in enumerate(MODES): axes[0].bar(x+(i-1.5)*w,[S["by_bench"][b][m]["r2"] for b in BENCHES],w,label=m)
axes[0].set_xticks(x); axes[0].set_xticklabels([b.split("_")[0] for b in BENCHES]); axes[0].set_ylabel("R2"); axes[0].set_title("PF-J8 linear R2 by bench"); axes[0].legend(fontsize=7)
labels=["stress\nB3+B5","stationary\nB1+B2","B3","B5","B4"]
vals=[P["adaptive_minus_fixed_stress"],P["adaptive_minus_fixed_stationary"],P["adaptive_minus_fixed_B3_amplitude_drift"],P["adaptive_minus_fixed_B5_obsnoise_stress"],P["adaptive_minus_fixed_B4_heavytail"]]
axes[1].bar(labels,[v["delta"] for v in vals],yerr=[[v["delta"]-v["ci95"][0] for v in vals],[v["ci95"][1]-v["delta"] for v in vals]],color=["tab:green" if v["delta"]>=0 else "tab:red" for v in vals],capsize=3)
axes[1].axhline(0.02,color="k",ls="--",lw=1); axes[1].axhline(-0.01,color="gray",ls=":",lw=1); axes[1].axhline(0,color="k",lw=0.8)
axes[1].set_ylabel("delta R2 adaptive-fixed"); axes[1].set_title("Paired deltas (dashed +0.02)")
axes[2].bar(MODES,[S["pooled"][m]["mac_step"] for m in MODES]); axes[2].set_ylabel("MAC/step"); axes[2].set_title("Compute (pooled)"); axes[2].tick_params(axis="x",rotation=20,labelsize=7)
fig.tight_layout(); fig.savefig(os.path.join(OUT,"pf_j8_plot.png"),dpi=130)
print("plot saved primary_pass",S["primary_pass"])
