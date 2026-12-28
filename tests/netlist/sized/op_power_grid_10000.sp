* op_power_grid, about 10,000 devices: .op
* Written by sized.py; expected results: op_power_grid_10000.expected.json
* a 100 nm process of no foundry, made up for this suite
.model nch nmos level=14 version=4.8 toxe=2.2n vth0=0.32 k1=0.35 k2=-0.0186 u0=0.028 vsat=1.1e5 ndep=2.5e17 xj=60n voff=-0.09 nfactor=1.3 eta0=0.03 cgso=0.25n cgdo=0.25n
.model pch pmos level=14 version=4.8 toxe=2.3n vth0=-0.33 k1=0.36 k2=-0.0186 u0=0.0095 vsat=0.9e5 ndep=2.3e17 xj=70n voff=-0.09 nfactor=1.4 eta0=0.03 cgso=0.25n cgdo=0.25n
.subckt row1 a1 a2 a3 a4 a5 a6 a7 a8 a9 a10 a11 a12 a13 a14 a15 a16 a17 a18 a19 a20 a21 a22 a23 a24 a25 a26 a27 a28 a29 a30 a31 a32 a33 a34 a35 a36 a37
+ a38 a39 a40 a41 a42 a43 a44 a45 a46 a47 a48 a49 a50 a51 a52 b1 b2 b3 b4 b5 b6 b7 b8 b9 b10 b11 b12 b13 b14 b15 b16 b17 b18 b19 b20 b21 b22 b23 b24
+ b25 b26 b27 b28 b29 b30 b31 b32 b33 b34 b35 b36 b37 b38 b39 b40 b41 b42 b43 b44 b45 b46 b47 b48 b49 b50 b51 b52 g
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
rh8 a8 a9 0.2
rv8 a8 b8 0.2
m8 a8 g 0 0 nch w=1u l=0.1u
rh9 a9 a10 0.2
rv9 a9 b9 0.2
m9 a9 g 0 0 nch w=1u l=0.1u
rh10 a10 a11 0.2
rv10 a10 b10 0.2
m10 a10 g 0 0 nch w=1u l=0.1u
rh11 a11 a12 0.2
rv11 a11 b11 0.2
m11 a11 g 0 0 nch w=1u l=0.1u
rh12 a12 a13 0.2
rv12 a12 b12 0.2
m12 a12 g 0 0 nch w=1u l=0.1u
rh13 a13 a14 0.2
rv13 a13 b13 0.2
m13 a13 g 0 0 nch w=1u l=0.1u
rh14 a14 a15 0.2
rv14 a14 b14 0.2
m14 a14 g 0 0 nch w=1u l=0.1u
rh15 a15 a16 0.2
rv15 a15 b15 0.2
m15 a15 g 0 0 nch w=1u l=0.1u
rh16 a16 a17 0.2
rv16 a16 b16 0.2
m16 a16 g 0 0 nch w=1u l=0.1u
rh17 a17 a18 0.2
rv17 a17 b17 0.2
m17 a17 g 0 0 nch w=1u l=0.1u
rh18 a18 a19 0.2
rv18 a18 b18 0.2
m18 a18 g 0 0 nch w=1u l=0.1u
rh19 a19 a20 0.2
rv19 a19 b19 0.2
m19 a19 g 0 0 nch w=1u l=0.1u
rh20 a20 a21 0.2
rv20 a20 b20 0.2
m20 a20 g 0 0 nch w=1u l=0.1u
rh21 a21 a22 0.2
rv21 a21 b21 0.2
m21 a21 g 0 0 nch w=1u l=0.1u
rh22 a22 a23 0.2
rv22 a22 b22 0.2
m22 a22 g 0 0 nch w=1u l=0.1u
rh23 a23 a24 0.2
rv23 a23 b23 0.2
m23 a23 g 0 0 nch w=1u l=0.1u
rh24 a24 a25 0.2
rv24 a24 b24 0.2
m24 a24 g 0 0 nch w=1u l=0.1u
rh25 a25 a26 0.2
rv25 a25 b25 0.2
m25 a25 g 0 0 nch w=1u l=0.1u
rh26 a26 a27 0.2
rv26 a26 b26 0.2
m26 a26 g 0 0 nch w=1u l=0.1u
rh27 a27 a28 0.2
rv27 a27 b27 0.2
m27 a27 g 0 0 nch w=1u l=0.1u
rh28 a28 a29 0.2
rv28 a28 b28 0.2
m28 a28 g 0 0 nch w=1u l=0.1u
rh29 a29 a30 0.2
rv29 a29 b29 0.2
m29 a29 g 0 0 nch w=1u l=0.1u
rh30 a30 a31 0.2
rv30 a30 b30 0.2
m30 a30 g 0 0 nch w=1u l=0.1u
rh31 a31 a32 0.2
rv31 a31 b31 0.2
m31 a31 g 0 0 nch w=1u l=0.1u
rh32 a32 a33 0.2
rv32 a32 b32 0.2
m32 a32 g 0 0 nch w=1u l=0.1u
rh33 a33 a34 0.2
rv33 a33 b33 0.2
m33 a33 g 0 0 nch w=1u l=0.1u
rh34 a34 a35 0.2
rv34 a34 b34 0.2
m34 a34 g 0 0 nch w=1u l=0.1u
rh35 a35 a36 0.2
rv35 a35 b35 0.2
m35 a35 g 0 0 nch w=1u l=0.1u
rh36 a36 a37 0.2
rv36 a36 b36 0.2
m36 a36 g 0 0 nch w=1u l=0.1u
rh37 a37 a38 0.2
rv37 a37 b37 0.2
m37 a37 g 0 0 nch w=1u l=0.1u
rh38 a38 a39 0.2
rv38 a38 b38 0.2
m38 a38 g 0 0 nch w=1u l=0.1u
rh39 a39 a40 0.2
rv39 a39 b39 0.2
m39 a39 g 0 0 nch w=1u l=0.1u
rh40 a40 a41 0.2
rv40 a40 b40 0.2
m40 a40 g 0 0 nch w=1u l=0.1u
rh41 a41 a42 0.2
rv41 a41 b41 0.2
m41 a41 g 0 0 nch w=1u l=0.1u
rh42 a42 a43 0.2
rv42 a42 b42 0.2
m42 a42 g 0 0 nch w=1u l=0.1u
rh43 a43 a44 0.2
rv43 a43 b43 0.2
m43 a43 g 0 0 nch w=1u l=0.1u
rh44 a44 a45 0.2
rv44 a44 b44 0.2
m44 a44 g 0 0 nch w=1u l=0.1u
rh45 a45 a46 0.2
rv45 a45 b45 0.2
m45 a45 g 0 0 nch w=1u l=0.1u
rh46 a46 a47 0.2
rv46 a46 b46 0.2
m46 a46 g 0 0 nch w=1u l=0.1u
rh47 a47 a48 0.2
rv47 a47 b47 0.2
m47 a47 g 0 0 nch w=1u l=0.1u
rh48 a48 a49 0.2
rv48 a48 b48 0.2
m48 a48 g 0 0 nch w=1u l=0.1u
rh49 a49 a50 0.2
rv49 a49 b49 0.2
m49 a49 g 0 0 nch w=1u l=0.1u
rh50 a50 a51 0.2
rv50 a50 b50 0.2
m50 a50 g 0 0 nch w=1u l=0.1u
rh51 a51 a52 0.2
rv51 a51 b51 0.2
m51 a51 g 0 0 nch w=1u l=0.1u
rv52 a52 b52 0.2
m52 a52 g 0 0 nch w=1u l=0.1u
.ends
.subckt row2 a1 a2 a3 a4 a5 a6 a7 a8 a9 a10 a11 a12 a13 a14 a15 a16 a17 a18 a19 a20 a21 a22 a23 a24 a25 a26 a27 a28 a29 a30 a31 a32 a33 a34 a35 a36 a37
+ a38 a39 a40 a41 a42 a43 a44 a45 a46 a47 a48 a49 a50 a51 a52 c1 c2 c3 c4 c5 c6 c7 c8 c9 c10 c11 c12 c13 c14 c15 c16 c17 c18 c19 c20 c21 c22 c23 c24
+ c25 c26 c27 c28 c29 c30 c31 c32 c33 c34 c35 c36 c37 c38 c39 c40 c41 c42 c43 c44 c45 c46 c47 c48 c49 c50 c51 c52 g
x1 a1 a2 a3 a4 a5 a6 a7 a8 a9 a10 a11 a12 a13 a14 a15 a16 a17 a18 a19 a20 a21 a22 a23 a24 a25 a26 a27 a28 a29 a30 a31 a32 a33 a34 a35 a36 a37 a38 a39
+ a40 a41 a42 a43 a44 a45 a46 a47 a48 a49 a50 a51 a52 b1 b2 b3 b4 b5 b6 b7 b8 b9 b10 b11 b12 b13 b14 b15 b16 b17 b18 b19 b20 b21 b22 b23 b24 b25 b26
+ b27 b28 b29 b30 b31 b32 b33 b34 b35 b36 b37 b38 b39 b40 b41 b42 b43 b44 b45 b46 b47 b48 b49 b50 b51 b52 g row1
x2 b1 b2 b3 b4 b5 b6 b7 b8 b9 b10 b11 b12 b13 b14 b15 b16 b17 b18 b19 b20 b21 b22 b23 b24 b25 b26 b27 b28 b29 b30 b31 b32 b33 b34 b35 b36 b37 b38 b39
+ b40 b41 b42 b43 b44 b45 b46 b47 b48 b49 b50 b51 b52 c1 c2 c3 c4 c5 c6 c7 c8 c9 c10 c11 c12 c13 c14 c15 c16 c17 c18 c19 c20 c21 c22 c23 c24 c25 c26
+ c27 c28 c29 c30 c31 c32 c33 c34 c35 c36 c37 c38 c39 c40 c41 c42 c43 c44 c45 c46 c47 c48 c49 c50 c51 c52 g row1
.ends
.subckt row4 a1 a2 a3 a4 a5 a6 a7 a8 a9 a10 a11 a12 a13 a14 a15 a16 a17 a18 a19 a20 a21 a22 a23 a24 a25 a26 a27 a28 a29 a30 a31 a32 a33 a34 a35 a36 a37
+ a38 a39 a40 a41 a42 a43 a44 a45 a46 a47 a48 a49 a50 a51 a52 c1 c2 c3 c4 c5 c6 c7 c8 c9 c10 c11 c12 c13 c14 c15 c16 c17 c18 c19 c20 c21 c22 c23 c24
+ c25 c26 c27 c28 c29 c30 c31 c32 c33 c34 c35 c36 c37 c38 c39 c40 c41 c42 c43 c44 c45 c46 c47 c48 c49 c50 c51 c52 g
x1 a1 a2 a3 a4 a5 a6 a7 a8 a9 a10 a11 a12 a13 a14 a15 a16 a17 a18 a19 a20 a21 a22 a23 a24 a25 a26 a27 a28 a29 a30 a31 a32 a33 a34 a35 a36 a37 a38 a39
+ a40 a41 a42 a43 a44 a45 a46 a47 a48 a49 a50 a51 a52 b1 b2 b3 b4 b5 b6 b7 b8 b9 b10 b11 b12 b13 b14 b15 b16 b17 b18 b19 b20 b21 b22 b23 b24 b25 b26
+ b27 b28 b29 b30 b31 b32 b33 b34 b35 b36 b37 b38 b39 b40 b41 b42 b43 b44 b45 b46 b47 b48 b49 b50 b51 b52 g row2
x2 b1 b2 b3 b4 b5 b6 b7 b8 b9 b10 b11 b12 b13 b14 b15 b16 b17 b18 b19 b20 b21 b22 b23 b24 b25 b26 b27 b28 b29 b30 b31 b32 b33 b34 b35 b36 b37 b38 b39
+ b40 b41 b42 b43 b44 b45 b46 b47 b48 b49 b50 b51 b52 c1 c2 c3 c4 c5 c6 c7 c8 c9 c10 c11 c12 c13 c14 c15 c16 c17 c18 c19 c20 c21 c22 c23 c24 c25 c26
+ c27 c28 c29 c30 c31 c32 c33 c34 c35 c36 c37 c38 c39 c40 c41 c42 c43 c44 c45 c46 c47 c48 c49 c50 c51 c52 g row2
.ends
.subckt row8 a1 a2 a3 a4 a5 a6 a7 a8 a9 a10 a11 a12 a13 a14 a15 a16 a17 a18 a19 a20 a21 a22 a23 a24 a25 a26 a27 a28 a29 a30 a31 a32 a33 a34 a35 a36 a37
+ a38 a39 a40 a41 a42 a43 a44 a45 a46 a47 a48 a49 a50 a51 a52 c1 c2 c3 c4 c5 c6 c7 c8 c9 c10 c11 c12 c13 c14 c15 c16 c17 c18 c19 c20 c21 c22 c23 c24
+ c25 c26 c27 c28 c29 c30 c31 c32 c33 c34 c35 c36 c37 c38 c39 c40 c41 c42 c43 c44 c45 c46 c47 c48 c49 c50 c51 c52 g
x1 a1 a2 a3 a4 a5 a6 a7 a8 a9 a10 a11 a12 a13 a14 a15 a16 a17 a18 a19 a20 a21 a22 a23 a24 a25 a26 a27 a28 a29 a30 a31 a32 a33 a34 a35 a36 a37 a38 a39
+ a40 a41 a42 a43 a44 a45 a46 a47 a48 a49 a50 a51 a52 b1 b2 b3 b4 b5 b6 b7 b8 b9 b10 b11 b12 b13 b14 b15 b16 b17 b18 b19 b20 b21 b22 b23 b24 b25 b26
+ b27 b28 b29 b30 b31 b32 b33 b34 b35 b36 b37 b38 b39 b40 b41 b42 b43 b44 b45 b46 b47 b48 b49 b50 b51 b52 g row4
x2 b1 b2 b3 b4 b5 b6 b7 b8 b9 b10 b11 b12 b13 b14 b15 b16 b17 b18 b19 b20 b21 b22 b23 b24 b25 b26 b27 b28 b29 b30 b31 b32 b33 b34 b35 b36 b37 b38 b39
+ b40 b41 b42 b43 b44 b45 b46 b47 b48 b49 b50 b51 b52 c1 c2 c3 c4 c5 c6 c7 c8 c9 c10 c11 c12 c13 c14 c15 c16 c17 c18 c19 c20 c21 c22 c23 c24 c25 c26
+ c27 c28 c29 c30 c31 c32 c33 c34 c35 c36 c37 c38 c39 c40 c41 c42 c43 c44 c45 c46 c47 c48 c49 c50 c51 c52 g row4
.ends
.subckt row16 a1 a2 a3 a4 a5 a6 a7 a8 a9 a10 a11 a12 a13 a14 a15 a16 a17 a18 a19 a20 a21 a22 a23 a24 a25 a26 a27 a28 a29 a30 a31 a32 a33 a34 a35 a36
+ a37 a38 a39 a40 a41 a42 a43 a44 a45 a46 a47 a48 a49 a50 a51 a52 c1 c2 c3 c4 c5 c6 c7 c8 c9 c10 c11 c12 c13 c14 c15 c16 c17 c18 c19 c20 c21 c22 c23
+ c24 c25 c26 c27 c28 c29 c30 c31 c32 c33 c34 c35 c36 c37 c38 c39 c40 c41 c42 c43 c44 c45 c46 c47 c48 c49 c50 c51 c52 g
x1 a1 a2 a3 a4 a5 a6 a7 a8 a9 a10 a11 a12 a13 a14 a15 a16 a17 a18 a19 a20 a21 a22 a23 a24 a25 a26 a27 a28 a29 a30 a31 a32 a33 a34 a35 a36 a37 a38 a39
+ a40 a41 a42 a43 a44 a45 a46 a47 a48 a49 a50 a51 a52 b1 b2 b3 b4 b5 b6 b7 b8 b9 b10 b11 b12 b13 b14 b15 b16 b17 b18 b19 b20 b21 b22 b23 b24 b25 b26
+ b27 b28 b29 b30 b31 b32 b33 b34 b35 b36 b37 b38 b39 b40 b41 b42 b43 b44 b45 b46 b47 b48 b49 b50 b51 b52 g row8
x2 b1 b2 b3 b4 b5 b6 b7 b8 b9 b10 b11 b12 b13 b14 b15 b16 b17 b18 b19 b20 b21 b22 b23 b24 b25 b26 b27 b28 b29 b30 b31 b32 b33 b34 b35 b36 b37 b38 b39
+ b40 b41 b42 b43 b44 b45 b46 b47 b48 b49 b50 b51 b52 c1 c2 c3 c4 c5 c6 c7 c8 c9 c10 c11 c12 c13 c14 c15 c16 c17 c18 c19 c20 c21 c22 c23 c24 c25 c26
+ c27 c28 c29 c30 c31 c32 c33 c34 c35 c36 c37 c38 c39 c40 c41 c42 c43 c44 c45 c46 c47 c48 c49 c50 c51 c52 g row8
.ends
.subckt row32 a1 a2 a3 a4 a5 a6 a7 a8 a9 a10 a11 a12 a13 a14 a15 a16 a17 a18 a19 a20 a21 a22 a23 a24 a25 a26 a27 a28 a29 a30 a31 a32 a33 a34 a35 a36
+ a37 a38 a39 a40 a41 a42 a43 a44 a45 a46 a47 a48 a49 a50 a51 a52 c1 c2 c3 c4 c5 c6 c7 c8 c9 c10 c11 c12 c13 c14 c15 c16 c17 c18 c19 c20 c21 c22 c23
+ c24 c25 c26 c27 c28 c29 c30 c31 c32 c33 c34 c35 c36 c37 c38 c39 c40 c41 c42 c43 c44 c45 c46 c47 c48 c49 c50 c51 c52 g
x1 a1 a2 a3 a4 a5 a6 a7 a8 a9 a10 a11 a12 a13 a14 a15 a16 a17 a18 a19 a20 a21 a22 a23 a24 a25 a26 a27 a28 a29 a30 a31 a32 a33 a34 a35 a36 a37 a38 a39
+ a40 a41 a42 a43 a44 a45 a46 a47 a48 a49 a50 a51 a52 b1 b2 b3 b4 b5 b6 b7 b8 b9 b10 b11 b12 b13 b14 b15 b16 b17 b18 b19 b20 b21 b22 b23 b24 b25 b26
+ b27 b28 b29 b30 b31 b32 b33 b34 b35 b36 b37 b38 b39 b40 b41 b42 b43 b44 b45 b46 b47 b48 b49 b50 b51 b52 g row16
x2 b1 b2 b3 b4 b5 b6 b7 b8 b9 b10 b11 b12 b13 b14 b15 b16 b17 b18 b19 b20 b21 b22 b23 b24 b25 b26 b27 b28 b29 b30 b31 b32 b33 b34 b35 b36 b37 b38 b39
+ b40 b41 b42 b43 b44 b45 b46 b47 b48 b49 b50 b51 b52 c1 c2 c3 c4 c5 c6 c7 c8 c9 c10 c11 c12 c13 c14 c15 c16 c17 c18 c19 c20 c21 c22 c23 c24 c25 c26
+ c27 c28 c29 c30 c31 c32 c33 c34 c35 c36 c37 c38 c39 c40 c41 c42 c43 c44 c45 c46 c47 c48 c49 c50 c51 c52 g row16
.ends
.subckt row64 a1 a2 a3 a4 a5 a6 a7 a8 a9 a10 a11 a12 a13 a14 a15 a16 a17 a18 a19 a20 a21 a22 a23 a24 a25 a26 a27 a28 a29 a30 a31 a32 a33 a34 a35 a36
+ a37 a38 a39 a40 a41 a42 a43 a44 a45 a46 a47 a48 a49 a50 a51 a52 c1 c2 c3 c4 c5 c6 c7 c8 c9 c10 c11 c12 c13 c14 c15 c16 c17 c18 c19 c20 c21 c22 c23
+ c24 c25 c26 c27 c28 c29 c30 c31 c32 c33 c34 c35 c36 c37 c38 c39 c40 c41 c42 c43 c44 c45 c46 c47 c48 c49 c50 c51 c52 g
x1 a1 a2 a3 a4 a5 a6 a7 a8 a9 a10 a11 a12 a13 a14 a15 a16 a17 a18 a19 a20 a21 a22 a23 a24 a25 a26 a27 a28 a29 a30 a31 a32 a33 a34 a35 a36 a37 a38 a39
+ a40 a41 a42 a43 a44 a45 a46 a47 a48 a49 a50 a51 a52 b1 b2 b3 b4 b5 b6 b7 b8 b9 b10 b11 b12 b13 b14 b15 b16 b17 b18 b19 b20 b21 b22 b23 b24 b25 b26
+ b27 b28 b29 b30 b31 b32 b33 b34 b35 b36 b37 b38 b39 b40 b41 b42 b43 b44 b45 b46 b47 b48 b49 b50 b51 b52 g row32
x2 b1 b2 b3 b4 b5 b6 b7 b8 b9 b10 b11 b12 b13 b14 b15 b16 b17 b18 b19 b20 b21 b22 b23 b24 b25 b26 b27 b28 b29 b30 b31 b32 b33 b34 b35 b36 b37 b38 b39
+ b40 b41 b42 b43 b44 b45 b46 b47 b48 b49 b50 b51 b52 c1 c2 c3 c4 c5 c6 c7 c8 c9 c10 c11 c12 c13 c14 c15 c16 c17 c18 c19 c20 c21 c22 c23 c24 c25 c26
+ c27 c28 c29 c30 c31 c32 c33 c34 c35 c36 c37 c38 c39 c40 c41 c42 c43 c44 c45 c46 c47 c48 c49 c50 c51 c52 g row32
.ends
vdd a1 0 1.1
vg g 0 0.45
x1 a1 a2 a3 a4 a5 a6 a7 a8 a9 a10 a11 a12 a13 a14 a15 a16 a17 a18 a19 a20 a21 a22 a23 a24 a25 a26 a27 a28 a29 a30 a31 a32 a33 a34 a35 a36 a37 a38 a39
+ a40 a41 a42 a43 a44 a45 a46 a47 a48 a49 a50 a51 a52 c1 c2 c3 c4 c5 c6 c7 c8 c9 c10 c11 c12 c13 c14 c15 c16 c17 c18 c19 c20 c21 c22 c23 c24 c25 c26
+ c27 c28 c29 c30 c31 c32 c33 c34 c35 c36 c37 c38 c39 c40 c41 c42 c43 c44 c45 c46 c47 c48 c49 c50 c51 c52 g row64
.options reltol=1e-3 abstol=1e-12 vntol=1e-6
.save v(a52) v(c52) i(vdd)
.op
.end
