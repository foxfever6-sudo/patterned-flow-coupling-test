"""PF-J7 analysis: primary + falsifiers N1-N7, summary JSON, plot."""
import csv, json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE=os.path.join(os.path.dirname(__file__),".."); OUT=os.path.join(BASE,"results")
rows=list(csv.DictReader(open(os.path.join(OUT,"trials.csv"))))
for r in rows:
    r["seed"]=int(r["seed"])
    for k in ("r2","update_rate","mac_step","clip_frac","mean_R","memory_floats"): r[k]=float(r[k])
    r["blocks"]=[float(x) for x in r["block_rates"].split(";")]

def sel(**kw): return [r for r in rows if all(r[k]==v for k,v in kw.items())]
def mean(rs,k): return float(np.mean([r[k] for r in rs])) if rs else float("nan")
def paired(a,b,benches=None,**kw):
    A={(r["seed"],r["cls"],r["bench"]):r["r2"] for r in sel(mode=a,**kw) if benches is None or r["bench"] in benches}
    B={(r["seed"],r["cls"],r["bench"]):r["r2"] for r in sel(mode=b,**kw) if benches is None or r["bench"] in benches}
    keys=sorted(set(A)&set(B)); d=np.array([A[k]-B[k] for k in keys])
    se=d.std(ddof=1)/np.sqrt(len(d)) if len(d)>1 else 0.0
    return dict(delta=float(d.mean()),ci95=[float(d.mean()-1.96*se),float(d.mean()+1.96*se)],
                wins=int((d>0).sum()),n=len(d))

MODES=["fixed_kalman","adaptive_kalman","selective_bare","cont_nlms"]
CLASSES=["tanh","linear_ssm"]
BENCHES=["B1_white_delay","B2_ar2_delay","B3_amplitude_drift","B4_heavytail","B5_obsnoise_stress"]
STAT=BENCHES[:2]; STRESS=["B3_amplitude_drift","B5_obsnoise_stress"]
summary={"pooled":{},"by_class":{},"by_bench":{},"paired":{}}
for m in MODES:
    rs=sel(mode=m)
    summary["pooled"][m]=dict(r2=mean(rs,"r2"),update_rate=mean(rs,"update_rate"),
        mac_step=mean(rs,"mac_step"),memory_floats=mean(rs,"memory_floats"),mean_R=mean(rs,"mean_R"))
for cls in CLASSES:
    summary["by_class"][cls]={m:dict(r2=mean(sel(mode=m,cls=cls),"r2"),
        update_rate=mean(sel(mode=m,cls=cls),"update_rate"),
        mac_step=mean(sel(mode=m,cls=cls),"mac_step")) for m in MODES}
for b in BENCHES:
    summary["by_bench"][b]={m:dict(r2=mean(sel(mode=m,bench=b),"r2"),
        update_rate=mean(sel(mode=m,bench=b),"update_rate"),
        mac_step=mean(sel(mode=m,bench=b),"mac_step"),
        mean_R=mean(sel(mode=m,bench=b),"mean_R")) for m in MODES}
P=summary["paired"]
P["adaptive_minus_fixed_stress"]=paired("adaptive_kalman","fixed_kalman",benches=STRESS)
P["adaptive_minus_fixed_stationary"]=paired("adaptive_kalman","fixed_kalman",benches=STAT)
P["adaptive_minus_fixed_pooled"]=paired("adaptive_kalman","fixed_kalman")
P["adaptive_minus_selective_stress"]=paired("adaptive_kalman","selective_bare",benches=STRESS)
P["selective_minus_fixed_stress"]=paired("selective_bare","fixed_kalman",benches=STRESS)
for cls in CLASSES:
    P[f"adaptive_minus_fixed_stress_{cls}"]=paired("adaptive_kalman","fixed_kalman",benches=STRESS,cls=cls)
for b in BENCHES:
    P[f"adaptive_minus_fixed_{b}"]=paired("adaptive_kalman","fixed_kalman",bench=b)
summary["clip_frac_max"]=float(max(r["clip_frac"] for r in rows))
fals={
 "N1_stress_rescue": P["adaptive_minus_fixed_stress"]["delta"] < 0.02,
 "N2_stationary_cost": P["adaptive_minus_fixed_stationary"]["delta"] < -0.01,
 "N3_redundant_vs_selective": P["adaptive_minus_selective_stress"]["delta"] <= 0.005,
 "N4_amplitude_B3": P["adaptive_minus_fixed_B3_amplitude_drift"]["delta"] <= 0,
 "N5_obsnoise_B5": P["adaptive_minus_fixed_B5_obsnoise_stress"]["delta"] <= 0,
 "N6_class_scope": any(P[f"adaptive_minus_fixed_stress_{c}"]["delta"] <= 0 for c in CLASSES),
 "N7_heavytail_B4": P["adaptive_minus_fixed_B4_heavytail"]["delta"] < -0.05,
}
summary["falsifiers_triggered"]=fals
summary["primary_pass"]=bool(not any(fals.values())
    and P["adaptive_minus_fixed_stress"]["delta"]>=0.02
    and P["adaptive_minus_fixed_stationary"]["delta"]>=-0.01)
json.dump(summary,open(os.path.join(OUT,"pf_j7_summary.json"),"w"),indent=1)
print(json.dumps(summary,indent=1))

fig,axes=plt.subplots(1,3,figsize=(15,4.5))
x=np.arange(len(BENCHES)); wdt=0.2
for i,m in enumerate(MODES):
    axes[0].bar(x+(i-1.5)*wdt,[summary["by_bench"][b][m]["r2"] for b in BENCHES],wdt,label=m)
axes[0].set_xticks(x); axes[0].set_xticklabels([b.split("_")[0] for b in BENCHES])
axes[0].set_ylabel("R2"); axes[0].set_title("PF-J7 R2 by bench"); axes[0].legend(fontsize=7)
labels=["stress\nB3+B5","stationary\nB1+B2","B3","B5","B4"]
vals=[P["adaptive_minus_fixed_stress"],P["adaptive_minus_fixed_stationary"],
      P["adaptive_minus_fixed_B3_amplitude_drift"],P["adaptive_minus_fixed_B5_obsnoise_stress"],
      P["adaptive_minus_fixed_B4_heavytail"]]
axes[1].bar(labels,[v["delta"] for v in vals],
    yerr=[[v["delta"]-v["ci95"][0] for v in vals],[v["ci95"][1]-v["delta"] for v in vals]],
    color=["tab:green" if v["delta"]>=0 else "tab:red" for v in vals],capsize=3)
axes[1].axhline(0.02,color="k",ls="--",lw=1); axes[1].axhline(-0.01,color="gray",ls=":",lw=1)
axes[1].axhline(0,color="k",lw=0.8); axes[1].set_ylabel("delta R2 adaptive-fixed")
axes[1].set_title("Paired deltas (dashed +0.02, dotted -0.01)")
axes[2].bar(MODES,[summary["pooled"][m]["mac_step"] for m in MODES])
axes[2].set_ylabel("MAC/step"); axes[2].set_title("Compute (pooled)")
axes[2].tick_params(axis="x",rotation=20,labelsize=7)
fig.tight_layout(); fig.savefig(os.path.join(OUT,"pf_j7_plot.png"),dpi=130)
print("plot saved, primary_pass",summary["primary_pass"])
