* dc_clock_tree, about 10 devices: .dc vin 0 1.1 0.1
* Written by sized.py; expected results: dc_clock_tree_10.expected.json
* a 100 nm process of no foundry, made up for this suite
.model nch nmos level=14 version=4.8 toxe=2.2n vth0=0.32 k1=0.35 k2=-0.0186 u0=0.028 vsat=1.1e5 ndep=2.5e17 xj=60n voff=-0.09 nfactor=1.3 eta0=0.03 cgso=0.25n cgdo=0.25n
.model pch pmos level=14 version=4.8 toxe=2.3n vth0=-0.33 k1=0.36 k2=-0.0186 u0=0.0095 vsat=0.9e5 ndep=2.3e17 xj=70n voff=-0.09 nfactor=1.4 eta0=0.03 cgso=0.25n cgdo=0.25n
.subckt b0 i o v
mp o i v v pch w=2u l=0.1u
mn o i 0 0 nch w=1u l=0.1u
cl o 0 5f
.ends
vdd v 0 1.1
vin in 0 0 pulse(0 1.1 0.1n 50p 50p 0.95n 2n)
x1 in out1 v b0
x2 in out2 v b0
x3 in out3 v b0
.options reltol=1e-3 abstol=1e-12 vntol=1e-6
.save v(out1) v(out3) i(vdd)
.dc vin 0 1.1 0.1
.end
