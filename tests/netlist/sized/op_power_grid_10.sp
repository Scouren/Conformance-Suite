* op_power_grid, about 10 devices: .op
* Written by sized.py; expected results: op_power_grid_10.expected.json
* a 100 nm process of no foundry, made up for this suite
.model nch nmos level=14 version=4.8 toxe=2.2n vth0=0.32 k1=0.35 k2=-0.0186 u0=0.028 vsat=1.1e5 ndep=2.5e17 xj=60n voff=-0.09 nfactor=1.3 eta0=0.03 cgso=0.25n cgdo=0.25n
.model pch pmos level=14 version=4.8 toxe=2.3n vth0=-0.33 k1=0.36 k2=-0.0186 u0=0.0095 vsat=0.9e5 ndep=2.3e17 xj=70n voff=-0.09 nfactor=1.4 eta0=0.03 cgso=0.25n cgdo=0.25n
.subckt row1 a1 a2 b1 b2 g
rh1 a1 a2 0.2
rv1 a1 b1 0.2
m1 a1 g 0 0 nch w=1u l=0.1u
rv2 a2 b2 0.2
m2 a2 g 0 0 nch w=1u l=0.1u
.ends
.subckt row2 a1 a2 c1 c2 g
x1 a1 a2 b1 b2 g row1
x2 b1 b2 c1 c2 g row1
.ends
vdd a1 0 1.1
vg g 0 0.45
x1 a1 a2 c1 c2 g row2
.options reltol=1e-3 abstol=1e-12 vntol=1e-6
.save v(a2) v(c2) i(vdd)
.op
.end
