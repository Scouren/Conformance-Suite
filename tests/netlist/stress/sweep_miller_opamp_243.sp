* Miller op-amp over 243 sizes: five sizes of three values each
* Oracle: ngspice, one run of the circuit a size, the sizes written as numbers.
* Expected results: sweep_miller_opamp_243.expected.json
* The cards are our own round numbers for a generic 0.18 um process at 1.8 V (BSIM4 4.8):
* no foundry's, free for any use. Junction areas follow the width by dmcg and dmci.
* Second stage: m7 = 2 w6 wide carries ibias w6/5u, so the density of m6 goes by ibias alone.
* rz is 1/(15 i7), about 1/gm6. At DC lfb closes the loop at a gain of one, and nothing is
* loaded; at 10 Hz and above it is open and cfb holds inn still. The input is driven at 180
* degrees, so the phase of v(out) at unity gain IS the phase margin and cannot wrap round.
* The sizes are stepped in um, nm, fF and nA, so that the names of the plots hold whole numbers.
.param w1u=20 l1n=250 w6u=10 ccf=500 ibn=3000
.param w1={w1u*1u} l1={l1n*1n} w6={w6u*1u} cc={ccf*1f} ibias={ibn*1n}
.options reltol=1e-6 temp=27 tnom=27
.model nch nmos level=54 version=4.8 toxe=4n toxp=4n toxm=4n vth0=0.45 k1=0.5 k2=0.01 u0=0.035 ua=1e-10 ub=1e-18
+ vsat=9e4 rdsw=150 ndep=3e17 nfactor=1.3 voff=-0.1 eta0=0.03 pclm=0.8 pdiblc1=0.2 pdiblc2=2m pvag=0
+ cgso=0.3n cgdo=0.3n cjs=1m cjsws=0.2n cjswgs=0.2n dmcg=0.25u dmci=0.25u
.model pch pmos level=54 version=4.8 toxe=4n toxp=4n toxm=4n vth0=-0.45 k1=0.55 k2=0.01 u0=0.009 ua=1e-10 ub=1e-18
+ vsat=8e4 rdsw=300 ndep=3e17 nfactor=1.3 voff=-0.1 eta0=0.03 pclm=1 pdiblc1=0.2 pdiblc2=2m pvag=0
+ cgso=0.3n cgdo=0.3n cjs=1m cjsws=0.2n cjswgs=0.2n dmcg=0.25u dmci=0.25u
vdd vdd 0 1.8
vin inp 0 dc 0.7 ac 1 180
iref b 0 {ibias}
m8 b    b    vdd vdd pch w=10u    l=0.5u
m5 t    b    vdd vdd pch w=20u    l=0.5u
m7 out  b    vdd vdd pch w={2*w6} l=0.5u
m1 d1   inn  t   vdd pch w={w1}   l={l1}
m2 d2   inp  t   vdd pch w={w1}   l={l1}
m3 d1   d1   0   0   nch w=10u    l={l1}
m4 d2   d1   0   0   nch w=10u    l={l1}
m6 out  d2   0   0   nch w={w6}   l=0.18u
rz d2 z {1/(3meg*ibias*w6)}
cc z out {cc}
cl out 0 5p
lfb out inn 1g
cfb inn 0 1
.op
.ac dec 20 10 1g
.noise v(out) vin lin 1 10k 10k
.save v(t) v(d2) v(out) i(vdd) inoise_spectrum
.step param w1u list 20 80 320
.step param l1n list 250 700 1800
.step param w6u list 10 40 160
.step param ccf list 500 1500 4500
.step param ibn list 3000 10000 40000
.end
