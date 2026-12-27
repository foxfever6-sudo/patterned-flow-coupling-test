"""PF-J5 second model class. Protocol committed before test seeds:
0d9cb02f2f3d7fe2c220ce16377a47d37456e2d5. Cal 701-710, test 801-840."""
import csv, json, os, time
import numpy as np

BASE=os.path.join(os.path.dirname(__file__),".."); OUT=os.path.join(BASE,"results")
N,T,WASH=80,2000,200
CAL=list(range(701,711)); TEST=list(range(801,841))
GRIDS={"linear_ssm":[0.1,0.3,0.5,0.7,0.85,1.0,1.15,1.3,1.6],
       "lif_spiking":[0.05,0.1,0.2,0.35,0.5,0.75,1.0,1.5,2.25]}
BENCHES=["Y1_white","Y2_ar2"]

def stream(seed,bench):
    rng=np.random.default_rng(90000+seed*31+BENCHES.index(bench)*977)
    L=T+WASH+40
    if bench=="Y1_white": u=rng.standard_normal(L)
    else:
        u=np.zeros(L); e=rng.standard_normal(L)
        for i in range(2,L): u[i]=1.2*u[i-1]-0.6*u[i-2]+0.7*e[i]
        u/=u.std()
    return u

def make(seed):
    rng=np.random.default_rng(seed)
    W=rng.standard_normal((N,N))*(rng.random((N,N))<0.1)
    W/=max(abs(np.linalg.eigvals(W)))
    return W, rng.standard_normal(N)*0.5

def states(cls,W,Win,u,g,delay_shift=False):
    """Return features S[T,N], target, clip_frac, fire_rate."""
    inp=u[WASH:WASH+T]
    if delay_shift:
        tgt=np.empty(T); tgt[:1000]=u[WASH-5:WASH-5+1000]; tgt[1000:]=u[WASH+1000-12:WASH+1000-12+1000]
    else:
        tgt=u[WASH-5:WASH-5+T]
    S=np.empty((T,N)); clips=0; spikes=0
    if cls=="linear_ssm":
        x=np.zeros(N)
        for t in range(WASH+T):
            x=0.5*x+0.5*(g*(W@x)+Win*u[t])
            c=np.abs(x)>10; clips+=int(c.sum()); x=np.clip(x,-10,10)
            if t>=WASH: S[t-WASH]=x
        return S,tgt,clips/((WASH+T)*N),float('nan')
    else:
        v=np.zeros(N); s=np.zeros(N); z=np.zeros(N)
        for t in range(WASH+T):
            v=0.9*v+g*(W@s)+Win*u[t]
            s=(v>=1.0).astype(float); v=np.where(s>0,0.0,v)
            z=0.9*z+s; spikes+=int(s.sum())
            if t>=WASH: S[t-WASH]=z
        return S,tgt,0.0,spikes/((WASH+T)*N)

def r2(e,y): return float(1-np.sum(e**2)/np.sum((y-y.mean())**2))

def sweep_seed(seed):
    W,Win=make(seed); rows=[]
    for bench in BENCHES:
        u=stream(seed,bench)
        for cls,grid in GRIDS.items():
            for g in grid:
                S,tgt,clip,fire=states(cls,W,Win,u,g)
                Str,ytr,Ste,yte=S[:900],tgt[:900],S[1100:],tgt[1100:]
                A=Str.T@Str+1.0*np.eye(N); w=np.linalg.solve(A,Str.T@ytr)
                rows.append(dict(seed=seed,bench=bench,cls=cls,g=g,
                    r2=r2(yte-Ste@w,yte),clip_frac=clip,fire_rate=fire))
    return rows

def online(S,tgt,mode,mu=None,q=None,theta=None):
    w=np.zeros(N); P=np.eye(N); errs=np.empty(T); upd=0
    for t in range(T):
        x=S[t]; e=tgt[t]-x@w; errs[t]=e
        do = (abs(e)>theta) if mode=="selective_bare" else (t<1000 if mode=="frozen" else True)
        if do:
            upd+=1
            if mode=="cont_nlms": w=w+mu*e*x/(1e-8+x@x)
            else:
                if mode=="cont_kalman": P[np.diag_indices(N)]+=q
                Px=P@x; lam=1.0 if mode=="cont_kalman" else 0.995
                gain=Px/(lam+x@Px); w=w+gain*e; P-=np.outer(gain,Px); P/=lam
                if mode!="cont_kalman":
                    tr=np.trace(P)
                    if tr>80: P*=80/tr
        # end
    return r2(errs,tgt),upd/T

def online_seed(seed,gstar,knobs):
    W,Win=make(seed); rows=[]
    for bench in BENCHES:
        u=stream(seed,bench)
        for cls in GRIDS:
            S,tgt,clip,fire=states(cls,W,Win,u,gstar[cls],delay_shift=True)
            nnz=int(np.count_nonzero(W))
            for mode,kw,updmac in [("cont_nlms",dict(mu=knobs["mu"]),3*N),
                    ("cont_kalman",dict(q=knobs["q"]),2*N*N),
                    ("selective_bare",dict(theta=knobs["theta"]),2*N*N),
                    ("frozen",dict(),2*N*N)]:
                v,rate=online(S,tgt,mode,**kw)
                rows.append(dict(seed=seed,bench=bench,cls=cls,mode=mode,r2=v,
                    update_rate=rate,mac_step=nnz+N+rate*updmac,
                    clip_frac=clip,fire_rate=fire))
    return rows

def main():
    t0=time.time(); os.makedirs(OUT,exist_ok=True)
    # calibration sweep -> g*
    cal=[]
    for s in CAL: cal+=sweep_seed(s)
    gstar={}
    for cls,grid in GRIDS.items():
        means={g:np.mean([r["r2"] for r in cal if r["cls"]==cls and r["g"]==g]) for g in grid}
        gstar[cls]=float(max(means,key=means.get))
        print(cls,"cal sweep",{g:round(float(v),3) for g,v in means.items()},"g*=",gstar[cls],flush=True)
    # calibration online knobs pooled classes/benches
    def cal_online(mode,**kw):
        vals=[];rates=[]
        for s in CAL:
            W,Win=make(s)
            for bench in BENCHES:
                u=stream(s,bench)
                for cls in GRIDS:
                    S,tgt,_,_=states(cls,W,Win,u,gstar[cls],delay_shift=True)
                    v,r=online(S,tgt,mode,**kw); vals.append(v); rates.append(r)
        return float(np.mean(vals)),float(np.mean(rates))
    mu=max([0.1,0.3,0.5,1.0],key=lambda m:cal_online("cont_nlms",mu=m)[0])
    q=max([1e-4,1e-3,1e-2],key=lambda v:cal_online("cont_kalman",q=v)[0])
    lo,hi=0.01,3.0
    for _ in range(7):
        mid=float(np.sqrt(lo*hi)); rate=cal_online("selective_bare",theta=mid)[1]
        print(f"cal theta={mid:.4f} rate={rate:.3f}",flush=True)
        if rate>0.25: lo=mid
        else: hi=mid
    theta=float(np.sqrt(lo*hi))
    knobs=dict(mu=mu,q=q,theta=theta)
    json.dump(dict(gstar=gstar,knobs=knobs,cal_seeds=CAL),open(os.path.join(OUT,"calibration.json"),"w"),indent=1)
    print("frozen",gstar,knobs,flush=True)
    # test once
    sweep=[]; onl=[]
    for s in TEST:
        sweep+=sweep_seed(s); onl+=online_seed(s,gstar,knobs)
        print("seed",s,"done",round(time.time()-t0),flush=True)
    for name,rows in [("sweep_trials.csv",sweep),("online_trials.csv",onl)]:
        with open(os.path.join(OUT,name),"w",newline="") as f:
            wr=csv.DictWriter(f,fieldnames=list(rows[0].keys())); wr.writeheader(); wr.writerows(rows)
    json.dump(dict(wall_s=time.time()-t0,protocol_commit="0d9cb02f2f3d7fe2c220ce16377a47d37456e2d5"),
              open(os.path.join(OUT,"run_info.json"),"w"),indent=1)
    print("DONE wall",time.time()-t0)

if __name__=="__main__": main()
