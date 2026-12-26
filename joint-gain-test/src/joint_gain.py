"""Joint-RLS gain-conditioning test. See ../PROTOCOL.md (pre-registered)."""
import csv, json, os
import numpy as np
from multiprocessing import Pool

OUT = os.path.join(os.path.dirname(__file__), "..", "results")
BLOCK, NB, WASH = 1200, 4, 200
T = BLOCK * NB
SEEDS = list(range(101, 131))
BENCH = {
    "B1_delay":     [(5,1.0),(2,1.0),(10,1.0),(5,1.0)],
    "B2_amp":       [(5,1.0),(5,3.0),(5,0.3),(5,1.0)],
    "B3_combined":  [(5,1.0),(2,3.0),(10,0.3),(5,1.0)],
    "B4_stationary":[(5,1.0)]*4,
}
GD = {2:0.511, 5:0.708, 10:1.359}
GA = {0.3:0.369, 1.0:0.708, 3.0:2.61}   # corrected: delay5/amp1 = 0.708, not 0.981

def oracle_g(delay, amp):
    if amp == 1.0: return GD[delay]
    if delay == 5: return GA[amp]
    return float(np.sqrt(GD[delay]*GA[amp]))

def make_W(rng, n, density=0.1):
    W = rng.standard_normal((n,n)) * (rng.random((n,n)) < density)
    return W / max(abs(np.linalg.eigvals(W)))

def stream(seed, bench):
    rng = np.random.default_rng(10000+seed)
    u = rng.standard_normal(T+WASH+20)
    inp = np.zeros(T); tgt = np.zeros(T)
    for b,(delay,amp) in enumerate(BENCH[bench]):
        idx = np.arange(b*BLOCK,(b+1)*BLOCK) + WASH
        inp[b*BLOCK:(b+1)*BLOCK] = amp*u[idx]
        tgt[b*BLOCK:(b+1)*BLOCK] = amp*u[idx-delay]
    return inp, tgt

def causal_schedule(inp, tgt):
    """Causal estimator: past u,y only. Returns g per scored step + diagnostics."""
    gs = np.empty(T); logg = np.log(0.708)
    ema_u2 = 1.0; s = {d:0.0 for d in (2,5,10)}; delay_cls = 5
    est_delay = np.empty(T,int); est_amp = np.empty(T)
    for t in range(T):
        gs[t] = np.exp(logg); est_delay[t]=delay_cls
        # classify amp from current EMA (past data only)
        amp_hat = np.sqrt(max(ema_u2,1e-9))
        amp_cls = 0.3 if amp_hat < np.sqrt(0.3) else (3.0 if amp_hat > np.sqrt(3.0) else 1.0)
        est_amp[t]=amp_cls
        # update statistics with current (u,y), available after prediction at t
        ema_u2 = 0.99*ema_u2 + 0.01*inp[t]**2
        for d in s:
            if t-d >= 0:
                s[d] = 0.99*s[d] + 0.01*inp[t-d]*tgt[t]
        norm = {d: s[d]/max(ema_u2,1e-9) for d in s}
        best = max(norm, key=norm.get)
        if norm[best] > 0.25: delay_cls = best
        amp_hat = np.sqrt(max(ema_u2,1e-9))
        amp_cls = 0.3 if amp_hat < np.sqrt(0.3) else (3.0 if amp_hat > np.sqrt(3.0) else 1.0)
        target = np.log(oracle_g(delay_cls, amp_cls))
        logg += np.clip(target-logg, -0.02, 0.02)
    return gs, est_delay, est_amp

def run_states(W, Win, inp, g_sched):
    n=W.shape[0]; x=np.zeros(n); S=np.empty((T,n))
    gfull=np.concatenate([np.full(WASH,g_sched[0]),g_sched])
    ufull=np.concatenate([inp[:WASH],inp])
    for t in range(WASH+T):
        x=np.tanh(gfull[t]*(W@x)+Win*ufull[t])
        if t>=WASH: S[t-WASH]=x
    return S

def rls(F, tgt, lam=0.995):
    """Proper joint RLS on feature matrix F (T,D). Prequential."""
    D=F.shape[1]; w=np.zeros(D); P=np.eye(D); errs=np.empty(T)
    for t in range(T):
        f=F[t]; e=tgt[t]-f@w; errs[t]=e
        Pf=P@f; k=Pf/(lam+f@Pf); w+=k*e; P=(P-np.outer(k,Pf))/lam
        tr=np.trace(P)
        if tr>D: P*=D/tr
    return errs

def r2(errs,tgt): return float(1-np.sum(errs**2)/np.sum((tgt-tgt.mean())**2))

def macs(W,D,estimator=False,ampnorm=False):
    n=W.shape[0]
    return int(np.count_nonzero(W)+2*n + 2*D*D+3*D + (20 if estimator else 0) + (3*n if ampnorm else 0))

def online_seed(seed):
    rows=[]
    rng=np.random.default_rng(seed); W=make_W(rng,120); Win=rng.standard_normal(120)*0.5
    rng60=np.random.default_rng(500+seed); W60=make_W(rng60,60); Win60=rng60.standard_normal(60)*0.5
    for bench in BENCH:
        inp,tgt=stream(seed,bench)
        g_or=np.concatenate([np.full(BLOCK,oracle_g(d,a)) for d,a in BENCH[bench]])
        g_ca,est_d,est_a=causal_schedule(inp,tgt)
        # wrong-c: block-rotated causal schedule for c only
        g_wrong=np.concatenate([g_ca[(b+1)%NB*BLOCK:((b+1)%NB+1)*BLOCK] if False else
                                g_ca[((b+1)%NB)*BLOCK:((b+1)%NB+1)*BLOCK] for b in range(NB)])
        S={}
        S['fixed']=run_states(W,Win,inp,np.full(T,0.981))
        S['fixed0708']=run_states(W,Win,inp,np.full(T,0.708))
        S['dyn_or']=run_states(W,Win,inp,g_or)
        S['causal120']=run_states(W,Win,inp,g_ca)
        S60_or=run_states(W60,Win60,inp,g_or)
        S60_ca=run_states(W60,Win60,inp,g_ca)
        S60_fix=run_states(W60,Win60,inp,np.full(T,0.981))
        def amp_norm(X):
            rms=np.sqrt(np.mean(X**2,axis=1,keepdims=True)+1e-9)
            return X*(0.45/rms)
        def joint(X,g):
            c=np.log(g/0.981)[:,None]
            return np.hstack([X,c*X])
        # estimator diagnostics: accuracy in last 600 steps of each block
        acc_d=[];acc_a=[]
        for b,(d,a) in enumerate(BENCH[bench]):
            sl=slice(b*BLOCK+600,(b+1)*BLOCK)
            acc_d.append(np.mean(est_d[sl]==d)); acc_a.append(np.mean(est_a[sl]==a))
        diag=dict(est_delay_acc=float(np.mean(acc_d)),est_amp_acc=float(np.mean(acc_a)),
                  g_causal_mean=float(g_ca.mean()))
        def add(cond,F,Wm,estimator=False,ampnorm=False,energy_S=None):
            e=rls(F,tgt)
            rows.append(dict(seed=seed,bench=bench,cond=cond,r2=r2(e,tgt),
                             macs_per_step=macs(Wm,F.shape[1],estimator,ampnorm),
                             energy=float(np.mean(np.sum(energy_S**2,axis=1))),**diag))
        add('fixed_best',S['fixed'],W,energy_S=S['fixed'])
        add('fixed_0708',S['fixed0708'],W,energy_S=S['fixed0708'])
        add('dynamic_oracle_corrected',S['dyn_or'],W,energy_S=S['dyn_or'])
        add('plain_causal',S['causal120'],W,estimator=True,energy_S=S['causal120'])
        add('joint_oracle',joint(S60_or,g_or),W60,energy_S=S60_or)
        add('joint_oracle_ampnorm',joint(amp_norm(S60_or),g_or),W60,ampnorm=True,energy_S=S60_or)
        add('joint_causal',joint(S60_ca,g_ca),W60,estimator=True,energy_S=S60_ca)
        add('joint_causal_ampnorm',joint(amp_norm(S60_ca),g_ca),W60,estimator=True,ampnorm=True,energy_S=S60_ca)
        add('joint_causal_wrongc',joint(S60_ca,g_wrong),W60,estimator=True,energy_S=S60_ca)
        add('joint_fixed',joint(S60_fix,np.full(T,0.981)),W60,energy_S=S60_fix)
    return rows

# ---------- topology sub-test ----------
def topo_W(rng,kind,n=120,edges=1440):
    idx=np.arange(n)
    if kind=='random':
        pairs=rng.choice(n*n,size=edges,replace=False)
    elif kind=='modular':
        mod=idx//20
        intra=np.array([i*n+j for i in range(n) for j in range(n) if mod[i]==mod[j]])
        inter=np.array([i*n+j for i in range(n) for j in range(n) if mod[i]!=mod[j]])
        pairs=np.concatenate([rng.choice(intra,size=int(0.8*edges),replace=False),
                              rng.choice(inter,size=edges-int(0.8*edges),replace=False)])
    else: # local
        dist=np.minimum(np.abs(idx[:,None]-idx[None,:]),n-np.abs(idx[:,None]-idx[None,:]))
        loc=np.array([i*n+j for i in range(n) for j in range(n) if dist[i,j]<=10])
        far=np.array([i*n+j for i in range(n) for j in range(n) if dist[i,j]>10])
        pairs=np.concatenate([rng.choice(loc,size=int(0.8*edges),replace=False),
                              rng.choice(far,size=edges-int(0.8*edges),replace=False)])
    W=np.zeros((n,n)); W.ravel()[pairs]=rng.standard_normal(edges)
    return W/max(abs(np.linalg.eigvals(W)))

def ridge_fit(X,y,lam=1e-4):
    return np.linalg.solve(X.T@X+lam*len(X)*np.eye(X.shape[1]),X.T@y)

def topo_seed(seed):
    rows=[]; rngu=np.random.default_rng(20000+seed); u=rngu.standard_normal(2500)
    for kind in ['random','modular','local']:
        rng=np.random.default_rng(seed*7+hash(kind)%1000)
        W=topo_W(rng,kind); Win=rng.standard_normal(120)*0.5
        for g in [0.3,0.5,0.708,0.981,1.359,2.0]:
            x=np.zeros(120); S=np.empty((len(u),120))
            for i in range(len(u)):
                x=np.tanh(g*(W@x)+Win*u[i]); S[i]=x
            S2,uu=S[200:],u[200:]
            Xtr,ytr=S2[5:1500],uu[:1495]; Xte,yte=S2[1505:],uu[1500:-5]
            m=min(len(Xte),len(yte)); Xte,yte=Xte[:m],yte[:m]
            w=ridge_fit(Xtr,ytr)
            mem=float(1-np.sum((yte-Xte@w)**2)/np.sum((yte-yte.mean())**2))
            rows.append(dict(seed=seed,topology=kind,gain=g,memory=mem,
                             energy=float(np.mean(np.sum(Xte**2,axis=1))),
                             edges=int(np.count_nonzero(W))))
    return rows

def main():
    os.makedirs(OUT,exist_ok=True)
    with Pool(4) as p:
        online=[r for rows in p.map(online_seed,SEEDS) for r in rows]
        topo=[r for rows in p.map(topo_seed,SEEDS) for r in rows]
    for name,data in [('online_trials.csv',online),('topology_trials.csv',topo)]:
        keys=sorted({k for r in data for k in r})
        with open(os.path.join(OUT,name),'w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=keys); w.writeheader(); w.writerows(data)
    print(len(online),len(topo))

if __name__=='__main__':
    main()
