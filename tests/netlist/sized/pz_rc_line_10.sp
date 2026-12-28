* pz_rc_line, about 10 devices: .pz in 0 out 0 vol pol
* Written by sized.py; expected results: pz_rc_line_10.expected.json
.subckt s1 a b
r a b 1k
c b 0 1p
.ends
vin in 0 0 ac 1
x1 in n1 s1
x2 n1 n2 s1
x3 n2 n3 s1
x4 n3 n4 s1
x5 n4 out s1
.options reltol=1e-3 abstol=1e-12 vntol=1e-6
.pz in 0 out 0 vol pol
.end
