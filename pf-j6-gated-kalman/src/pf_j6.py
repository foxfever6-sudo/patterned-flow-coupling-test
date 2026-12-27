"""PF-J6 gated Kalman. Protocol committed before test seeds:
ae53c563de1ab4d3d662bb77b5913aae1c5f398f. Cal 901-910, test 1001-1040."""
import csv, json, os, time
import numpy as np
from multiprocessing import Pool

BASE=os.path.join(os.path.dirname(__file__),".."); OUT=os.path.join(BASE,"results")
N,T,BLOCK,WASH=80,4000,1000,200
CAL=list(range(901,911)); TEST=list(range(1001,1041))
CLASSES=["tanh","linear_ssm"]
BENCHES=["B1_white_delay","B2_ar2_delay","B3_amplitude_drift","B4_heavytail"]
REGIMES={  # (delay, amp) per block
 "B1_white_delay":[(5,1),(13,1),(6,1),(5,1)],
 "B2_ar2_delay":[(5,1),(13,1),(6,1),(5,1)],
 "B3_amplitude_drift":[(5,1),(5,0.25),(5,4.0),(5,1)],
 "B4_heavytail":[(4,1),(9,1),(4,1),(4,1)],
}
DIAG=np.diag_indices(N)

def stream(seed,bench):
    rng=np.random.default_rng(110000+seed*37+BENCHES.index(bench)*131)
    L=T+WASH+40
    if bench=="B2_ar2_delay":
        u=np.zeros(L); e=rng.standard_normal(L)
        for i in range(2,L): u[i]=1.2*u[i-1]-0.6*u[i-2]+0.7*e[i]
        u/=u.std()
    elif bench=="B4_heavytail":
        u=rng.standard_t(3,L)/np.sqrt(3.0)
    else:
        u=rng.standard_normal(L)
    inp=np.zeros(T); tgt=np.zeros(T)
    for b,(delay,amp) in enumerate(REGIMES[bench]):
        idx=np.arange(b*BLOCK,(b+1)*BLOCK)+WASH
        inp[b*BLOCK:(b+1)*BLOCK]=amp*u[idx]
        tgt[b*BLOCK:(b+1)*BLOCK]=amp*u[idx-delay]
    return inp,tgt

def make(seed):
    rng=np.random.default_rng(seed)
    W=rng.standard_normal((N,N))*(rng.random((N,N))<0.1)
    W/=max(abs(np.linalg.eigvals(W)))  # spectral radius 1
    return W, rng.standard_normal(N)*0.5

def states(cls,W,Win,inp):
    S=np.empty((T,N)); clips=0; x=np.zeros(N)
    ufull=np.concatenate([inp[:WASH],inp])
    for t in range(WASH+T):
        if cls=="tanh":
            x=np.tanh(0.981*(W@x)+Win*ufull[t])
        else:
            x=0.5*x+0.5*(1.0*(W@x)+Win*ufull[t])
            c=np.abs(x)>10; clips+=int(c.sum()); x=np.clip(x,-10,10)
        if t>=WASH: S[t-WASH]=x
    return S, clips/((WASH+T)*N)

def r2(e,y): return float(1-np.sum(e**2)/np.sum((y-y.mean())**2))

def online(S,tgt,mode,mu=None,q=None,theta=None):
    w=np.zeros(N); P=np.eye(N); errs=np.empty(T); upd=0
    block_upd=[0]*4; gap=0
    for t in range(T):
        x=S[t]; e=tgt[t]-x@w; errs[t]=e
        if mode in ("gated_kalman","selective_bare"):
            do=abs(e)>theta
        else:
            do=True
        if do:
            upd+=1; block_upd[t//BLOCK]+=1
            if mode=="cont_nlms":
                w=w+mu*e*x/(1e-8+x@x)
            elif mode in ("cont_kalman","gated_kalman"):
                P[DIAG]+=q*(gap+1)  # process noise accumulates over skipped steps
                Px=P@x; gain=Px/(1.0+x@Px); w=w+gain*e; P-=np.outer(gain,Px)
            else:  # selective_bare trace-cap RLS
                Px=P@x; gain=Px/(0.995+x@Px); w=w+gain*e; P-=np.outer(gain,Px); P/=0.995
                tr=np.trace(P)
                if tr>80: P*=80/tr
            gap=0
        else:
            gap+=1
    return r2(errs,tgt), upd/T, [b/BLOCK for b in block_upd]

# ---- calibration via fork-shared datasets ----
CAL_DATA=[]  # (seed,cls,bench,S,tgt,nnz,clip)
def cal_eval(job):
    idx,mode,kw=job
    seed,cls,bench,S,tgt,nnz,clip=CAL_DATA[idx]
    v,rate,_=online(S,tgt,mode,**kw)
    return idx,cls,v,rate

def build_cal_data():
    for s in CAL:
        W,Win=make(s); nnz=int(np.count_nonzero(W))
        for bench in BENCHES[:2]:
            inp,tgt=stream(s,bench)
            for cls in CLASSES:
                S,clip=states(cls,W,Win,inp)
                CAL_DATA.append((s,cls,bench,S,tgt,nnz,clip))

def calibrate(pool):
    knobs={}
    for cls in CLASSES:
        idxs=[i for i,d in enumerate(CAL_DATA) if d[1]==cls]
        def mean_eval(mode,kw):
            res=pool.map(cal_eval,[(i,mode,kw) for i in idxs])
            return float(np.mean([r[2] for r in res])), float(np.mean([r[3] for r in res]))
        mu=max([0.1,0.3,0.5,1.0],key=lambda m:mean_eval("cont_nlms",dict(mu=m))[0])
        q=max([1e-4,1e-3,1e-2],key=lambda v:mean_eval("cont_kalman",dict(q=v))[0])
        thetas={}
        for arm,key in [("gated_kalman","theta_gk"),("selective_bare","theta_sel")]:
            lo,hi=0.01,5.0
            for _ in range(7):
                mid=float(np.sqrt(lo*hi))
                kw=dict(theta=mid,q=q) if arm=="gated_kalman" else dict(theta=mid)
                rate=mean_eval(arm,kw)[1]
                print(cls,arm,f"theta={mid:.4f} rate={rate:.3f}",flush=True)
                if rate>0.25: lo=mid
                else: hi=mid
            thetas[key]=float(np.sqrt(lo*hi))
        knobs[cls]=dict(mu=mu,q=q,**thetas)
        print(cls,"frozen",knobs[cls],flush=True)
    return knobs

def test_seed(args):
    seed,knobs=args; rows=[]
    W,Win=make(seed); nnz=int(np.count_nonzero(W))
    for bench in BENCHES:
        inp,tgt=stream(seed,bench)
        for cls in CLASSES:
            S,clip=states(cls,W,Win,inp); k=knobs[cls]
            for mode,kw,updmac,gate in [
                    ("cont_kalman",dict(q=k["q"]),2*N*N,0),
                    ("gated_kalman",dict(q=k["q"],theta=k["theta_gk"]),2*N*N,1),
                    ("selective_bare",dict(theta=k["theta_sel"]),2*N*N,1),
                    ("cont_nlms",dict(mu=k["mu"]),3*N,0)]:
                v,rate,blocks=online(S,tgt,mode,**kw)
                rows.append(dict(seed=seed,bench=bench,cls=cls,mode=mode,r2=v,
                    update_rate=rate,mac_step=nnz+N+N+gate+rate*updmac,
                    clip_frac=clip,
                    block_rates=";".join(f"{b:.3f}" for b in blocks)))
    return rows

def main():
    t0=time.time(); os.makedirs(OUT,exist_ok=True)
    build_cal_data()  # before Pool fork, so workers inherit CAL_DATA
    with Pool(4) as pool:
        knobs=calibrate(pool)
        json.dump(dict(knobs=knobs,cal_seeds=CAL),open(os.path.join(OUT,"calibration.json"),"w"),indent=1)
        rows=[]
        for i,r in enumerate(pool.imap_unordered(test_seed,[(s,knobs) for s in TEST])):
            rows+=r; print("test seed done",i+1,"/",len(TEST),round(time.time()-t0),flush=True)
    rows.sort(key=lambda r:(r["seed"],r["bench"],r["cls"],r["mode"]))
    with open(os.path.join(OUT,"trials.csv"),"w",newline="") as f:
        wr=csv.DictWriter(f,fieldnames=list(rows[0].keys())); wr.writeheader(); wr.writerows(rows)
    json.dump(dict(wall_s=time.time()-t0,protocol_commit="ae53c563de1ab4d3d662bb77b5913aae1c5f398f",rows=len(rows)),
              open(os.path.join(OUT,"run_info.json"),"w"),indent=1)
    print("DONE wall",time.time()-t0,"rows",len(rows))

if __name__=="__main__": main()
