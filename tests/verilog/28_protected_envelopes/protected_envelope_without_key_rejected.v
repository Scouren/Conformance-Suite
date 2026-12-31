// IEEE 1364-2005 §28.2: a tool decrypts an envelope "where the proper key is
// supplied by the user". This is protected_des_base64.v with no key file
// (no `//@ protect-keys`), so no key names the envelope's data_keyowner and
// data_keyname. Legal neighbour: protected_des_base64.v.
//! inherited IEEE 1364-2005 28.2
//! reject E0152
`define PROTECTED_VALUE 42
module protected_envelope_without_key_rejected;
`pragma protect begin_protected
`pragma protect data_keyowner="VerAConformance"
`pragma protect data_keyname="des-fixture"
`pragma protect data_method="des-cbc"
`pragma protect encoding=(enctype="base64",line_length=64,bytes=80)
`pragma protect data_block
gHbCKL32373t8sEGvD15nckvxrVeIl860S8eWw2QhIG1ZVCMR+++LjLuTsN2m/dY
N3sNtdQRLWi/uhem7bk4Jp0vCWN1q5BIQ0GHXjC9v7s=
`pragma protect end_protected
endmodule
