import csv,json,os
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
BASE=os.path.join(os.path.dirname(__file__),".."); OUT=os.path.join(BASE,"results")
def load(n):
    with open(os.path.join(OUT,n)) as f: return list(csv.DictReader(f))
sw=load("sweep_trials.csv"); on=load("online_trials.csv")
for r in sw+on:
    for k in ("g","r2","clip_frac","fire_rate","update_rate","mac_step"):
        if k in r and r[k] not in ("","nan"): r[k]=float(r[k])
summary={"protocol_commit":"0d9cb02f2f3d7fe2c220ce16377a47d37456e2d5","classes":{}}
fig,axes=plt.subplots(1,3,figsize=(15,4.5))
for ax,cls in zip(axes[:2],["linear_ssm","lif_spiking"]):
    grid=sorted(set(r["g"] for r in sw if r["cls"]==cls))
    means=[]; per_seed={}
    for g in grid:
        vals=[np.mean([r["r2"] for r in sw if r["cls"]==cls and r["g"]==g and r["seed"]==str(s)]) for s in range(801,841)]
        per_seed[g]=np.array(vals); means.append(np.mean(vals))
    peak_i=int(np.argmax(means)); peak_g=grid[peak_i]
    deltas=per_seed[peak_g]-np.maximum(per_seed[grid[0]],per_seed[grid[-1]])
    ci=1.96*deltas.std(ddof=1)/np.sqrt(len(deltas))
    summary["classes"][cls]=dict(grid=grid,means=[float(x) for x in means],peak_g=peak_g,
        peak_r2=float(means[peak_i]),low_r2=float(means[0]),high_r2=float(means[-1]),
        primary_delta=float(deltas.mean()),ci95=[float(deltas.mean()-ci),float(deltas.mean()+ci)],
        seeds_peak_beats_edges=int((deltas>0).sum()),interior=bool(0<peak_i<len(grid)-1),
        clip_at_peak=float(np.mean([r["clip_frac"] for r in sw if r["cls"]==cls and r["g"]==peak_g])),
        fire_at_peak=float(np.nanmean([r["fire_rate"] for r in sw if r["cls"]==cls and r["g"]==peak_g])) if cls=="lif_spiking" else None)
    ax.errorbar(grid,means,yerr=[per_seed[g].std(ddof=1)/np.sqrt(40) for g in grid],marker="o")
    ax.set_xscale("log"); ax.set_title(cls); ax.set_xlabel("coupling g"); ax.set_ylabel("test R2"); ax.grid(alpha=.3)
# online
summary["online"]={}
for cls in ["linear_ssm","lif_spiking"]:
    summary["online"][cls]={}
    for mode in ["cont_nlms","cont_kalman","selective_bare","frozen"]:
        rows=[r for r in on if r["cls"]==cls and r["mode"]==mode]
        per=[np.mean([r["r2"] for r in rows if r["seed"]==str(s)]) for s in range(801,841)]
        summary["online"][cls][mode]=dict(r2=float(np.mean(per)),se=float(np.std(per,ddof=1)/np.sqrt(40)),
            update_rate=float(np.mean([r["update_rate"] for r in rows])),
            mac_step=float(np.mean([r["mac_step"] for r in rows])))
modes=["cont_nlms","cont_kalman","selective_bare","frozen"]; x=np.arange(len(modes)); w=.38
for i,cls in enumerate(["linear_ssm","lif_spiking"]):
    axes[2].bar(x+(i-.5)*w,[summary["online"][cls][m]["r2"] for m in modes],w,label=cls)
axes[2].set_xticks(x,modes,rotation=20); axes[2].set_title("online at g* (delay shift)"); axes[2].legend(); axes[2].grid(alpha=.3,axis="y")
fig.tight_layout(); fig.savefig(os.path.join(OUT,"pf_j5_plot.png"),dpi=130)
# falsifiers
lin=summary["classes"]["linear_ssm"]; lif=summary["classes"]["lif_spiking"]
summary["primary_smaller_class_delta"]=float(min(lin["primary_delta"],lif["primary_delta"]))
summary["falsifiers"]={
 "L1_invertedU_transfer": bool(summary["primary_smaller_class_delta"]<=0.05 or not lin["interior"] or not lif["interior"]),
 "L2_lif_feasibility_peak_lt_0.10": bool(lif["peak_r2"]<0.10),
 "L3_selective_beats_both": {cls: bool(summary["online"][cls]["selective_bare"]["r2"]>summary["online"][cls]["cont_nlms"]["r2"]+0.01 and summary["online"][cls]["selective_bare"]["r2"]>summary["online"][cls]["cont_kalman"]["r2"]+0.01) for cls in summary["online"]},
 "L4_nlms_efficiency_neither": bool(all(not(summary["online"][c]["cont_kalman"]["r2"]-summary["online"][c]["cont_nlms"]["r2"]<=0.02 and summary["online"][c]["cont_nlms"]["mac_step"]<summary["online"][c]["cont_kalman"]["mac_step"]/5) for c in summary["online"])),
 "L5_degenerate_at_peak": bool(lin["clip_at_peak"]>0.01 or not(0.001<=lif["fire_at_peak"]<=0.5))}
json.dump(summary,open(os.path.join(OUT,"pf_j5_summary.json"),"w"),indent=1)
print(json.dumps(summary,indent=1))
