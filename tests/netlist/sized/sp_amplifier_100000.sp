* sp_amplifier, about 100,000 devices: .sp dec 5 1meg 100g
* Written by sized.py; expected results: sp_amplifier_100000.expected.json
* a 100 nm process of no foundry, made up for this suite
.model nch nmos level=14 version=4.8 toxe=2.2n vth0=0.32 k1=0.35 k2=-0.0186 u0=0.028 vsat=1.1e5 ndep=2.5e17 xj=60n voff=-0.09 nfactor=1.3 eta0=0.03 cgso=0.25n cgdo=0.25n
.model pch pmos level=14 version=4.8 toxe=2.3n vth0=-0.33 k1=0.36 k2=-0.0186 u0=0.0095 vsat=0.9e5 ndep=2.3e17 xj=70n voff=-0.09 nfactor=1.4 eta0=0.03 cgso=0.25n cgdo=0.25n
.subckt b0 i o v
rg i g 1k
m d g 0 0 nch w=2u l=0.1u
rl v d 5k
cl d 0 5f
ro d o 5k
.ends
.subckt b1 i o v
rg i w 100
cg w 0 50f
ro z o 500
x1 w z v b0
x2 w z v b0
x3 w z v b0
x4 w z v b0
x5 w z v b0
x6 w z v b0
x7 w z v b0
x8 w z v b0
x9 w z v b0
x10 w z v b0
.ends
.subckt b2 i o v
rg i w 10
cg w 0 500f
ro z o 50
x1 w z v b1
x2 w z v b1
x3 w z v b1
x4 w z v b1
x5 w z v b1
x6 w z v b1
x7 w z v b1
x8 w z v b1
x9 w z v b1
x10 w z v b1
.ends
.subckt b3 i o v
rg i w 1
cg w 0 5000f
ro z o 5
x1 w z v b2
x2 w z v b2
x3 w z v b2
x4 w z v b2
x5 w z v b2
x6 w z v b2
x7 w z v b2
x8 w z v b2
x9 w z v b2
x10 w z v b2
.ends
.subckt b4 i o v
rg i w 0.1
cg w 0 50000f
ro z o 0.5
x1 w z v b3
x2 w z v b3
x3 w z v b3
x4 w z v b3
x5 w z v b3
x6 w z v b3
x7 w z v b3
x8 w z v b3
x9 w z v b3
x10 w z v b3
.ends
vdd v 0 1.1
vp1 in 0 0.5 ac 1 portnum 1 z0 50
cout out p2 1
vp2 p2 0 0 ac 0 portnum 2 z0 50
x1 in out v b4
x2 in out v b4
.options reltol=1e-3 abstol=1e-12 vntol=1e-6
.sp dec 5 1meg 100g
.end
