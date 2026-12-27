"""PF-J6 analysis: primary + falsifiers M1-M6, summary JSON, plot."""
import csv, json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from collections import defaultdict

BASE=os.path.join(os.path.dirname(__file__),".."); OUT=os.path.join(BASE,"results")
rows=list(csv.DictReader(open(os.path.join(OUT,"trials.csv"))))
for r in rows:
    for k in ("seed",): r[k]=int(r[k])
    for k in ("r2","update_rate","mac_step","clip_frac"): r[k]=float(r[k])
    r["blocks"]=[float(x) for x in r["block_rates"].split(";")]

def sel(**kw): return [r for r in rows if all(r[k]==v for k,v in kw.items())]
def mean(rs,k): return float(np.mean([r[k] for r in rs])) if rs else float("nan")
def paired(a,b,**kw):
    A={(r["seed"],r["cls"],r["bench"]):r["r2"] for r in sel(mode=a,**kw)}
    B={(r["seed"],r["cls"],r["bench"]):r["r2"] for r in sel(mode=b,**kw)}
    keys=sorted(set(A)&set(B)); d=np.array([A[k]-B[k] for k in keys])
    se=d.std(ddof=1)/np.sqrt(len(d)) if len(d)>1 else 0.0
    return dict(delta=float(d.mean()),ci95=[float(d.mean()-1.96*se),float(d.mean()+1.96*se)],
                wins=int((d>0).sum()),n=len(d))

MODES=["cont_kalman","gated_kalman","selective_bare","cont_nlms"]
CLASSES=["tanh","linear_ssm"]; BENCHES=["B1_white_delay","B2_ar2_delay","B3_amplitude_drift","B4_heavytail"]
summary={"pooled":{},"by_class":{},"by_bench":{},"paired":{}}
for m in MODES:
    rs=sel(mode=m)
    summary["pooled"][m]=dict(r2=mean(rs,"r2"),update_rate=mean(rs,"update_rate"),mac_step=mean(rs,"mac_step"))
for cls in CLASSES:
    summary["by_class"][cls]={m:dict(r2=mean(sel(mode=m,cls=cls),"r2"),
        update_rate=mean(sel(mode=m,cls=cls),"update_rate"),
        mac_step=mean(sel(mode=m,cls=cls),"mac_step")) for m in MODES}
for b in BENCHES:
    summary["by_bench"][b]={m:dict(r2=mean(sel(mode=m,bench=b),"r2"),
        update_rate=mean(sel(mode=m,bench=b),"update_rate"),
        mac_step=mean(sel(mode=m,bench=b),"mac_step")) for m in MODES}
summary["paired"]["gated_minus_kalman"]=paired("gated_kalman","cont_kalman")
summary["paired"]["gated_minus_selective"]=paired("gated_kalman","selective_bare")
summary["paired"]["gated_minus_nlms"]=paired("gated_kalman","cont_nlms")
for cls in CLASSES:
    summary["paired"][f"gated_minus_kalman_{cls}"]=paired("gated_kalman","cont_kalman",cls=cls)
for b in BENCHES:
    summary["paired"][f"gated_minus_kalman_{b}"]=paired("gated_kalman","cont_kalman",bench=b)
mac_ratio=summary["pooled"]["gated_kalman"]["mac_step"]/summary["pooled"]["cont_kalman"]["mac_step"]
summary["mac_ratio_gated_vs_kalman"]=float(mac_ratio)
# B3 block rates gated
b3=sel(mode="gated_kalman",bench="B3_amplitude_drift")
summary["b3_gated_block_rates"]=[float(np.mean([r["blocks"][i] for r in b3])) for i in range(4)]
summary["clip_frac_max"]=float(max(r["clip_frac"] for r in rows))
d=summary["paired"]["gated_minus_kalman"]["delta"]
fals={
 "M1_accuracy": d < -0.02,
 "M2_efficiency": mac_ratio>0.40 or summary["pooled"]["gated_kalman"]["update_rate"]>0.40,
 "M3_redundant_vs_selective": summary["paired"]["gated_minus_selective"]["delta"] <= 0.005,
 "M4_amplitude": summary["paired"]["gated_minus_kalman_B3_amplitude_drift"]["delta"] < -0.05
    or any(not (0.02<=x<=0.80) for x in summary["b3_gated_block_rates"][1:3]),
 "M5_heavytail": summary["paired"]["gated_minus_kalman_B4_heavytail"]["delta"] < -0.05,
 "M6_class_scope": any(summary["paired"][f"gated_minus_kalman_{c}"]["delta"] < -0.02 for c in CLASSES),
}
summary["falsifiers_triggered"]=fals
summary["primary_survives"]=bool(d>=-0.02 and mac_ratio<=0.40
    and summary["pooled"]["gated_kalman"]["update_rate"]<=0.40 and not any(fals.values()))
json.dump(summary,open(os.path.join(OUT,"pf_j6_summary.json"),"w"),indent=1)
print(json.dumps(summary,indent=1))

# plot: pooled R2 vs MAC, and per-bench gated-kalman delta
fig,axes=plt.subplots(1,2,figsize=(12,5))
for m in MODES:
    p=summary["pooled"][m]
    axes[0].scatter(p["mac_step"],p["r2"],s=90,label=m)
    axes[0].annotate(m,(p["mac_step"],p["r2"]),fontsize=8,xytext=(4,4),textcoords="offset points")
axes[0].set_xlabel("MAC/step (counted)"); axes[0].set_ylabel("pooled prequential R2")
axes[0].set_title("PF-J6 pooled: accuracy vs compute"); axes[0].grid(alpha=.3)
labels=[b.split("_")[0] for b in BENCHES]+CLASSES
deltas=[summary["paired"][f"gated_minus_kalman_{b}"]["delta"] for b in BENCHES]+\
       [summary["paired"][f"gated_minus_kalman_{c}"]["delta"] for c in CLASSES]
axes[1].bar(labels,deltas,color=["#c0392b" if x<-0.02 else "#2471a3" for x in deltas])
axes[1].axhline(-0.02,color="red",ls="--",label="non-inferiority -0.02")
axes[1].axhline(0,color="k",lw=.8); axes[1].legend(fontsize=8)
axes[1].set_ylabel("gated - cont Kalman R2"); axes[1].set_title("Paired delta by bench / class")
axes[1].grid(alpha=.3,axis="y")
fig.tight_layout(); fig.savefig(os.path.join(OUT,"pf_j6_plot.png"),dpi=150)
print("plot saved")
