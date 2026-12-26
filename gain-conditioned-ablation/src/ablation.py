"""Gemini gain-conditioned readout ablation. See ../PROTOCOL.md (pre-registered)."""
import csv, json, os
import numpy as np
from multiprocessing import Pool

OUT = os.path.join(os.path.dirname(__file__), "..", "results")
N, BLOCK, NB, WASH = 120, 1200, 4, 200
T = BLOCK * NB
SEEDS = list(range(1,21))  # seed 0 used for smoke-test stabilisation, excluded
BENCH = {
    "B1_delay":    [(5,1.0),(2,1.0),(10,1.0),(5,1.0)],
    "B2_amp":      [(5,1.0),(5,3.0),(5,0.3),(5,1.0)],
    "B3_combined": [(5,1.0),(2,3.0),(10,0.3),(5,1.0)],
    "B4_stationary":[(5,1.0)]*4,
}
# Grok oracle optima: delay2 .511, delay5 .708, delay10 1.359, amp3 2.61, amp0.3 .369
def oracle_g(delay, amp):
    gd = {2:0.511, 5:0.708, 10:1.359}[delay]
    ga = {1.0:0.981, 3.0:2.61, 0.3:0.369}[amp]
    return float(np.sqrt(gd*ga)) if amp != 1.0 and delay != 5 else (ga if delay == 5 else gd)

def make_W(rng, n):
    W = rng.standard_normal((n,n)) * (rng.random((n,n)) < 0.1)
    rho = max(abs(np.linalg.eigvals(W)))
    return W/rho

def stream(seed, bench):
    rng = np.random.default_rng(10000+seed)
    u = rng.standard_normal(T+WASH+20)
    inp = np.zeros(T+WASH); tgt = np.zeros(T+WASH)
    for b,(delay,amp) in enumerate(BENCH[bench]):
        s = slice(b*BLOCK, (b+1)*BLOCK)
        # indices into u offset by WASH so target history exists
        idx = np.arange(b*BLOCK, (b+1)*BLOCK) + WASH
        inp[s] = amp*u[idx]
        tgt[s] = amp*u[idx-delay] if False else u[idx-delay]*amp
    return inp, tgt

def run_states(W, Win, inp, g_schedule):
    """g_schedule: array len T (scored steps); washout at first g."""
    n = W.shape[0]; x = np.zeros(n); S = np.empty((T,n))
    gfull = np.concatenate([np.full(WASH, g_schedule[0]), g_schedule])
    ufull = np.concatenate([inp[:WASH], inp])  # inp already len T; wash uses first WASH as warmup drive
    # simpler: drive with inp repeated warmup then inp
    for t in range(WASH+T):
        g = gfull[t]
        x = np.tanh(g*(W@x) + Win*ufull[t])
        if t >= WASH: S[t-WASH] = x
    return S

def rls_run(S, tgt, gate=None, lam_seq=None, lam=0.995, gaincond_c=None, adaptive=None):
    """Prequential RLS. gate: bool update mask. lam_seq: per-step forgetting.
    gaincond_c: per-step c; features [x, c*x], block-diagonal P (S already N=85)."""
    n = S.shape[1]
    if gaincond_c is None:
        w = np.zeros(n); P = np.eye(n)*1.0
        errs = np.empty(T); updates = 0
        ema_ms = 1.0; mask = np.zeros(T,bool); lams = np.full(T,lam)
        for t in range(T):
            x = S[t]; e = tgt[t] - x@w; errs[t] = e
            surprise = abs(e) > (1.0 if adaptive=='gate' else 1.2)*np.sqrt(ema_ms)
            ema_ms = 0.995*ema_ms + 0.005*e*e
            if adaptive=='gate':
                mask[t]=surprise
                if not surprise: continue
            if gate is not None and not gate[t]: continue
            updates += 1
            l = lam_seq[t] if lam_seq is not None else lam
            if adaptive=='precision':
                l = 0.975 if surprise else 0.995; lams[t]=l
            Px = P@x; k = Px/(l + x@Px); w += k*e; P = (P - np.outer(k,Px))/l
            tr = np.trace(P)
            if tr > 120.0: P *= 120.0/tr
        return errs, updates, (mask if adaptive=='gate' else lams if adaptive=='precision' else None)
    w1 = np.zeros(n); w2 = np.zeros(n); P1 = np.eye(n)*1.0; P2 = np.eye(n)*1.0
    errs = np.empty(T)
    for t in range(T):
        x = S[t]; c = gaincond_c[t]; e = tgt[t] - x@w1 - c*(x@w2); errs[t] = e
        for (w,P,feat) in [(w1,P1,x),(w2,P2,c*x)]:
            pass
        # block updates (sequential, same e)
        Px = P1@x; k = Px/(lam + x@Px); w1 += k*e; P1 = (P1-np.outer(k,Px))/lam
        tr=np.trace(P1)
        if tr>85.0: P1*=85.0/tr
        xf = c*x; Px = P2@xf; k = Px/(lam + xf@Px); w2 += k*e; P2 = (P2-np.outer(k,Px))/lam
        tr=np.trace(P2)
        if tr>85.0: P2*=85.0/tr
    return errs, T, None

def r2(errs, tgt):
    return float(1 - np.sum(errs**2)/np.sum((tgt-tgt.mean())**2))

def homeostatic_states(W, Win, inp):
    n = W.shape[0]; x = np.zeros(n); S = np.empty((T,n)); gs = np.empty(T)
    logg = np.log(0.981); target = 21.0
    ufull = np.concatenate([inp[:WASH], inp])
    for t in range(WASH+T):
        g = float(np.exp(np.clip(logg, np.log(0.1), np.log(3.0))))
        x = np.tanh(g*(W@x) + Win*ufull[t])
        logg += 0.002*(target - np.sum(x**2))/target
        if t >= WASH: S[t-WASH] = x; gs[t-WASH] = g
    return S, gs

def online_seed(seed):
    rows = []
    rng = np.random.default_rng(seed)
    W = make_W(rng, N); Win = rng.standard_normal(N)*0.5
    rng85 = np.random.default_rng(500+seed)
    W85 = make_W(rng85, 85); Win85 = rng85.standard_normal(85)*0.5
    for bench in BENCH:
        inp, tgt = stream(seed, bench)
        g_or = np.concatenate([np.full(BLOCK, oracle_g(d,a)) for d,a in BENCH[bench]])
        g_block = [oracle_g(d,a) for d,a in BENCH[bench]]
        g_sh = np.concatenate([np.full(BLOCK, g_block[(b+1)%NB]) for b in range(NB)])
        states = {}
        states['fixed'] = run_states(W, Win, inp, np.full(T,0.981))
        states['fixed071'] = run_states(W, Win, inp, np.full(T,0.708))
        states['dyn'] = run_states(W, Win, inp, g_or)
        states['shuf'] = run_states(W, Win, inp, g_sh)
        states['nofb'] = run_states(W, Win, inp, np.zeros(T))
        S_home, g_home = homeostatic_states(W, Win, inp)
        states['home'] = S_home
        S85_dyn = run_states(W85, Win85, inp, g_or)
        S85_sh = run_states(W85, Win85, inp, g_sh)
        S85_fix = run_states(W85, Win85, inp, np.full(T,0.981))
        def add(cond, errs, updates, S, extra=None):
            rows.append(dict(seed=seed, bench=bench, cond=cond, r2=r2(errs,tgt),
                             updates=int(updates), update_frac=float(updates/T),
                             energy=float(np.mean(np.sum(S**2,axis=1))),
                             **(extra or {})))
        e,u,_ = rls_run(states['fixed'], tgt); add('fixed_best', e, u, states['fixed'])
        e,u,_ = rls_run(states['fixed071'], tgt); add('fixed_071', e, u, states['fixed071'])
        e,u,_ = rls_run(states['dyn'], tgt); add('dynamic_oracle', e, u, states['dyn'])
        e,u,_ = rls_run(states['shuf'], tgt); add('dynamic_shuffled', e, u, states['shuf'])
        e,u,_ = rls_run(states['home'], tgt); add('dynamic_homeostatic', e, u, states['home'],
                                                 dict(g_mean=float(g_home.mean())))
        e,u,_ = rls_run(states['nofb'], tgt); add('no_feedback', e, u, states['nofb'])
        # surprise gate: truly online, decided from current pre-update error
        e,u,gate = rls_run(states['fixed'], tgt, adaptive='gate'); add('surprise_gate', e, u, states['fixed'])
        rngr = np.random.default_rng(777+seed); gate_r = np.zeros(T,bool)
        for b in range(NB):
            k = int(gate[b*BLOCK:(b+1)*BLOCK].sum())
            idx = rngr.choice(BLOCK, size=k, replace=False)
            gate_r[b*BLOCK+idx] = True
        e,u,_ = rls_run(states['fixed'], tgt, gate=gate_r); add('random_gate_matched', e, u, states['fixed'])
        e,u,lam_seq = rls_run(states['fixed'], tgt, adaptive='precision')
        add('surprise_precision', e, u, states['fixed'], dict(prec_frac=float(np.mean(lam_seq<0.995))))
        lam_sh = lam_seq.copy()
        for b in range(NB):
            lam_sh[b*BLOCK:(b+1)*BLOCK] = rngr.permutation(lam_sh[b*BLOCK:(b+1)*BLOCK])
        e,u,_ = rls_run(states['fixed'], tgt, lam_seq=lam_sh); add('shuffled_precision', e, u, states['fixed'])
        # gain-conditioned
        c_dyn = np.log(g_or/0.981); c_sh = np.log(g_sh/0.981)
        e,u,_ = rls_run(S85_dyn, tgt, gaincond_c=c_dyn); add('gaincond_dynamic', e, u, S85_dyn)
        e,u,_ = rls_run(S85_sh, tgt, gaincond_c=c_sh); add('gaincond_shuffled', e, u, S85_sh)
        e,u,_ = rls_run(S85_fix, tgt, gaincond_c=np.zeros(T)); add('gaincond_fixed_N85', e, u, S85_fix)
    return rows

# ---------- static sweep: shuffled W, no-feedback, pooled vs per-gain, Pareto ----------
def ridge_fit(X,y,lam=1e-4):
    A = X.T@X + lam*len(X)*np.eye(X.shape[1]); return np.linalg.solve(A, X.T@y)
def r2_pred(X,y,w): return float(1-np.sum((y-X@w)**2)/np.sum((y-y.mean())**2))

def static_seed(seed):
    rng = np.random.default_rng(seed)
    W = make_W(rng,N); Win = rng.standard_normal(N)*0.5
    # entry-shuffled W, rescaled to same spectral radius 1
    Ws = rng.permutation(W.ravel()).reshape(N,N)
    Ws = Ws/max(abs(np.linalg.eigvals(Ws)))
    gains = np.logspace(-1,0.7,15)
    rows=[]; store={}
    for drive in ['mixed','white']:
        rngu = np.random.default_rng(20000+seed)
        t = np.arange(2500)
        if drive=='mixed':
            u = np.sin(0.11*t)+0.6*np.sin(0.031*t+1.7)+0.35*rngu.standard_normal(len(t)); u/=u.std()
        else:
            u = rngu.standard_normal(len(t))
        for variant,Wv in [('original',W),('shuffledW',Ws),('nofeedback',np.zeros_like(W))]:
            for gi,g in enumerate(gains):
                gg = 0.0 if variant=='nofeedback' else g
                x=np.zeros(N); S=np.empty((len(u),N))
                for i in range(len(u)):
                    x=np.tanh(gg*(Wv@x)+Win*u[i]); S[i]=x
                S2,uu=S[200:],u[200:]
                Xtr,ytr=S2[5:1500],uu[:1495]; Xte,yte=S2[1505:],uu[1500:-5]
                # align lengths
                m=min(len(Xte),len(yte)); Xte,yte=Xte[:m],yte[:m]
                w=ridge_fit(Xtr,ytr); mem=r2_pred(Xte,yte,w)
                energy=float(np.mean(np.sum(Xte**2,axis=1)))
                # recovery (original only, mixed)
                rec=None
                if variant=='original' and drive=='mixed':
                    x0=Xte[len(Xte)//2].copy(); xp=x0+0.5*rng.standard_normal(N); xx=x0.copy(); rec=200
                    for step in range(200):
                        idx=1500+len(Xte)//2+step
                        if idx>=len(uu): break
                        xx=np.tanh(g*(W@xx)+Win*uu[idx]); xp=np.tanh(g*(W@xp)+Win*uu[idx])
                        if np.linalg.norm(xx-xp)<0.05*np.sqrt(N): rec=step+1; break
                rows.append(dict(seed=seed,drive=drive,variant=variant,gain=float(g),
                                 memory=mem,energy=energy,recovery=rec))
                if variant=='original':
                    store[(drive,gi)]=(Xtr,ytr,Xte,yte)
        # pooled readout: train on even gains, test odd gains; plain vs gain-conditioned
        for gi,g in enumerate(gains):
            if gi%2==0: continue
            Xtr=np.vstack([store[(drive,j)][0] for j in range(0,15,2)])
            ytr=np.concatenate([store[(drive,j)][1] for j in range(0,15,2)])
            Xte,yte=store[(drive,gi)][2],store[(drive,gi)][3]
            w=ridge_fit(Xtr,ytr); pooled=r2_pred(Xte,yte,w)
            # gain-conditioned pooled: features [x, c x]
            def aug(X,gg): return np.hstack([X, np.log(gg/0.981)*X])
            Xtr_a=np.vstack([aug(store[(drive,j)][0],gains[j]) for j in range(0,15,2)])
            wa=ridge_fit(Xtr_a,ytr,lam=1e-3); gc=r2_pred(aug(Xte,g),yte,wa)
            # per-gain oracle readout for reference
            wp=ridge_fit(store[(drive,gi)][0],store[(drive,gi)][1]); perg=r2_pred(Xte,yte,wp)
            rows.append(dict(seed=seed,drive=drive,variant='pooled_interp',gain=float(g),
                             memory=pooled,energy=float(np.mean(np.sum(Xte**2,axis=1))),recovery=None))
            rows.append(dict(seed=seed,drive=drive,variant='gaincond_pooled_interp',gain=float(g),
                             memory=gc,energy=float(np.mean(np.sum(Xte**2,axis=1))),recovery=None))
            rows.append(dict(seed=seed,drive=drive,variant='pergain_interp',gain=float(g),
                             memory=perg,energy=float(np.mean(np.sum(Xte**2,axis=1))),recovery=None))
    return rows

def main():
    os.makedirs(OUT, exist_ok=True)
    with Pool(4) as p:
        online=[r for rows in p.map(online_seed,SEEDS) for r in rows]
        static=[r for rows in p.map(static_seed,SEEDS) for r in rows]
    for name,data in [('online_trials.csv',online),('static_trials.csv',static)]:
        keys=sorted({k for r in data for k in r})
        with open(os.path.join(OUT,name),'w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=keys); w.writeheader(); w.writerows(data)
    print(len(online),len(static))

if __name__=='__main__':
    main()
