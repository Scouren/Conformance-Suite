* op_power_grid, about 100 devices: .op
* Written by sized.py; expected results: op_power_grid_100.expected.json
* a 100 nm process of no foundry, made up for this suite
.model nch nmos level=14 version=4.8 toxe=2.2n vth0=0.32 k1=0.35 k2=-0.0186 u0=0.028 vsat=1.1e5 ndep=2.5e17 xj=60n voff=-0.09 nfactor=1.3 eta0=0.03 cgso=0.25n cgdo=0.25n
.model pch pmos level=14 version=4.8 toxe=2.3n vth0=-0.33 k1=0.36 k2=-0.0186 u0=0.0095 vsat=0.9e5 ndep=2.3e17 xj=70n voff=-0.09 nfactor=1.4 eta0=0.03 cgso=0.25n cgdo=0.25n
.subckt row1 a1 a2 a3 a4 a5 a6 a7 a8 b1 b2 b3 b4 b5 b6 b7 b8 g
rh1 a1 a2 0.2
rv1 a1 b1 0.2
m1 a1 g 0 0 nch w=1u l=0.1u
rh2 a2 a3 0.2
rv2 a2 b2 0.2
m2 a2 g 0 0 nch w=1u l=0.1u
rh3 a3 a4 0.2
rv3 a3 b3 0.2
m3 a3 g 0 0 nch w=1u l=0.1u
rh4 a4 a5 0.2
rv4 a4 b4 0.2
m4 a4 g 0 0 nch w=1u l=0.1u
rh5 a5 a6 0.2
rv5 a5 b5 0.2
m5 a5 g 0 0 nch w=1u l=0.1u
rh6 a6 a7 0.2
rv6 a6 b6 0.2
m6 a6 g 0 0 nch w=1u l=0.1u
rh7 a7 a8 0.2
rv7 a7 b7 0.2
m7 a7 g 0 0 nch w=1u l=0.1u
rv8 a8 b8 0.2
m8 a8 g 0 0 nch w=1u l=0.1u
.ends
.subckt row2 a1 a2 a3 a4 a5 a6 a7 a8 c1 c2 c3 c4 c5 c6 c7 c8 g
x1 a1 a2 a3 a4 a5 a6 a7 a8 b1 b2 b3 b4 b5 b6 b7 b8 g row1
x2 b1 b2 b3 b4 b5 b6 b7 b8 c1 c2 c3 c4 c5 c6 c7 c8 g row1
.ends
.subckt row4 a1 a2 a3 a4 a5 a6 a7 a8 c1 c2 c3 c4 c5 c6 c7 c8 g
x1 a1 a2 a3 a4 a5 a6 a7 a8 b1 b2 b3 b4 b5 b6 b7 b8 g row2
x2 b1 b2 b3 b4 b5 b6 b7 b8 c1 c2 c3 c4 c5 c6 c7 c8 g row2
.ends
vdd a1 0 1.1
vg g 0 0.45
x1 a1 a2 a3 a4 a5 a6 a7 a8 c1 c2 c3 c4 c5 c6 c7 c8 g row4
.options reltol=1e-3 abstol=1e-12 vntol=1e-6
.save v(a8) v(c8) i(vdd)
.op
.end
