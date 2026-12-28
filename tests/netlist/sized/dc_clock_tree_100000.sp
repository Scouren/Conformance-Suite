* dc_clock_tree, about 100,000 devices: .dc vin 0 1.1 0.1
* Written by sized.py; expected results: dc_clock_tree_100000.expected.json
* a 100 nm process of no foundry, made up for this suite
.model nch nmos level=14 version=4.8 toxe=2.2n vth0=0.32 k1=0.35 k2=-0.0186 u0=0.028 vsat=1.1e5 ndep=2.5e17 xj=60n voff=-0.09 nfactor=1.3 eta0=0.03 cgso=0.25n cgdo=0.25n
.model pch pmos level=14 version=4.8 toxe=2.3n vth0=-0.33 k1=0.36 k2=-0.0186 u0=0.0095 vsat=0.9e5 ndep=2.3e17 xj=70n voff=-0.09 nfactor=1.4 eta0=0.03 cgso=0.25n cgdo=0.25n
.subckt b0 i o v
mp o i v v pch w=2u l=0.1u
mn o i 0 0 nch w=1u l=0.1u
cl o 0 5f
.ends
.subckt b1 i o v
mp m i v v pch w=2u l=0.1u
mn m i 0 0 nch w=1u l=0.1u
rw m w 100
cw w 0 20f
x1 w o1 v b0
x2 w o2 v b0
x3 w o3 v b0
x4 w o4 v b0
x5 w o5 v b0
x6 w o6 v b0
x7 w o7 v b0
x8 w o8 v b0
x9 w o9 v b0
x10 w o v b0
.ends
.subckt b2 i o v
mp m i v v pch w=2u l=0.1u
mn m i 0 0 nch w=1u l=0.1u
rw m w 100
cw w 0 20f
x1 w o1 v b1
x2 w o2 v b1
x3 w o3 v b1
x4 w o4 v b1
x5 w o5 v b1
x6 w o6 v b1
x7 w o7 v b1
x8 w o8 v b1
x9 w o9 v b1
x10 w o v b1
.ends
.subckt b3 i o v
mp m i v v pch w=2u l=0.1u
mn m i 0 0 nch w=1u l=0.1u
rw m w 100
cw w 0 20f
x1 w o1 v b2
x2 w o2 v b2
x3 w o3 v b2
x4 w o4 v b2
x5 w o5 v b2
x6 w o6 v b2
x7 w o7 v b2
x8 w o8 v b2
x9 w o9 v b2
x10 w o v b2
.ends
.subckt b4 i o v
mp m i v v pch w=2u l=0.1u
mn m i 0 0 nch w=1u l=0.1u
rw m w 100
cw w 0 20f
x1 w o1 v b3
x2 w o2 v b3
x3 w o3 v b3
x4 w o4 v b3
x5 w o5 v b3
x6 w o6 v b3
x7 w o7 v b3
x8 w o8 v b3
x9 w o9 v b3
x10 w o v b3
.ends
vdd v 0 1.1
vin in 0 0 pulse(0 1.1 0.1n 50p 50p 0.95n 2n)
x1 in out1 v b4
x2 in out2 v b4
x3 in out3 v b4
.options reltol=1e-3 abstol=1e-12 vntol=1e-6
.save v(out1) v(out3) i(vdd)
.dc vin 0 1.1 0.1
.end
