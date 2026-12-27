# PF-J5 — Second model class: verdict
Protocol committed before test seeds: 0d9cb02f2f3d7fe2c220ce16377a47d37456e2d5
Calibration 701-710 froze g* linear=1.0, LIF=2.25 (grid edge), mu=0.1,
q=1e-4, theta=1.007. Test 801-840 run once.

## Primary: FAILED as stated (L1 triggered)
- linear_ssm: clean inverted-U. Peak g=1.15 R2=0.691 vs low 0.229 /
  high 0.432; paired delta vs best edge +0.240 [0.188,0.292], 37/40.
  Transfer to a purely linear state-space substrate: YES.
  Caveat L5: clip fraction at peak 4.1% (>1% guard) — peak regime is
  partly saturation/clipping, i.e. the guard acted as a nonlinearity.
  At g=1.0 (calibration g*) R2=0.687 with clip only 0.03% — near-peak performance without the guard, so transfer is not a clipping artefact.
- lif_spiking: NO inverted-U in grid. R2 rises monotonically to grid
  edge g=2.25, peak 0.117 (just above L2 feasibility floor 0.10, so
  not declared infeasible), firing 8.4% (not degenerate). Primary
  (smaller class) = 0. Either optimum lies beyond grid (stronger
  synaptic gain) or spiking traces here are too weak a substrate;
  this harness cannot distinguish. Claim scoped: inverted-U transfers
  to linear SSM, unshown in LIF as configured.

## Online learning at g* (delay shift 5->12)
Linear: Kalman 0.507 > selective 0.491 (14.7% updates) > NLMS 0.331
> frozen -0.005. L3 not triggered (selective beats neither class's
both). But NLMS efficiency did NOT transfer to linear (0.176 below
Kalman; mu tuned pooled across classes, a stated-design weakness).
LIF: all arms ~0 or negative online (NLMS 0.021 best, Kalman -0.062,
selective -0.129) despite offline R2 0.117 — online readout on spike
traces at edge g* fails; L4 formal pass is vacuous there (NLMS "within
0.02 of Kalman" because Kalman collapsed).

## Honest bottom line
Substrate inverted-U is not tanh-specific (linear transfers strongly,
with clipping caveat). Spiking transfer unshown — needs wider gain
grid / stronger input scaling / better trace features before any
claim either way; that is a new protocol, not a rerun tweak.
Learning ranking partly transfers (Kalman top in linear, selective
close niche), NLMS efficiency does not transfer here.
Nothing about consciousness or proof. Toy classes, 1D delay memory.
