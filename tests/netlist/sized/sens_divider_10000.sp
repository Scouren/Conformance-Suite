* sens_divider, about 10,000 devices: .sens v(tap)
* Written by sized.py; expected results: sens_divider_10000.expected.json
.subckt s1 a b
r a b 1k
.ends
.subckt s10 a b
x1 a n1 s1
x2 n1 n2 s1
x3 n2 n3 s1
x4 n3 n4 s1
x5 n4 n5 s1
x6 n5 n6 s1
x7 n6 n7 s1
x8 n7 n8 s1
x9 n8 n9 s1
x10 n9 b s1
.ends
.subckt s100 a b
x1 a n1 s10
x2 n1 n2 s10
x3 n2 n3 s10
x4 n3 n4 s10
x5 n4 n5 s10
x6 n5 n6 s10
x7 n6 n7 s10
x8 n7 n8 s10
x9 n8 n9 s10
x10 n9 b s10
.ends
.subckt s1000 a b
x1 a n1 s100
x2 n1 n2 s100
x3 n2 n3 s100
x4 n3 n4 s100
x5 n4 n5 s100
x6 n5 n6 s100
x7 n6 n7 s100
x8 n7 n8 s100
x9 n8 n9 s100
x10 n9 b s100
.ends
vin in 0 1
r1 in n0 1k
x1 n0 n1 s1000
x2 n1 n2 s1000
x3 n2 tap s1000
x4 tap n4 s1000
x5 n4 n5 s1000
x6 n5 n6 s1000
x7 n6 n7 s1000
x8 n7 n8 s1000
x9 n8 n9 s1000
x10 n9 n10 s1000
r2 n10 0 1k
.options reltol=1e-3 abstol=1e-12 vntol=1e-6
.sens v(tap)
.end
