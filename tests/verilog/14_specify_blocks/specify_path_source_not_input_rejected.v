// IEEE 1364-2005 §14.2.1: a module path's source is a module input or inout
// port. `t` is an internal net, so `(t => y)` names no path source. Legal
// neighbour: the same module with `(a => y)`.
//! inherited IEEE 1364-2005 14.2.1
//! reject E0245
module specify_path_source_not_input_rejected(input a, output y);
  wire t;
  assign y = a;
  specify
    (t => y) = 1;
  endspecify
endmodule
