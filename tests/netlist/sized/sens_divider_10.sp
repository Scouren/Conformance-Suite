* sens_divider, about 10 devices: .sens v(tap)
* Written by sized.py; expected results: sens_divider_10.expected.json
.subckt s1 a b
r a b 1k
.ends
vin in 0 1
r1 in n0 1k
x1 n0 n1 s1
x2 n1 n2 s1
x3 n2 tap s1
x4 tap n4 s1
x5 n4 n5 s1
x6 n5 n6 s1
x7 n6 n7 s1
x8 n7 n8 s1
x9 n8 n9 s1
x10 n9 n10 s1
r2 n10 0 1k
.options reltol=1e-3 abstol=1e-12 vntol=1e-6
.sens v(tap)
.end
