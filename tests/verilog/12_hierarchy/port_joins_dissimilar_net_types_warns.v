// IEEE 1364-2005 §12.3.10, Table 12-1: a `wor` connected to a `wand` port is
// a `warn` cell. Neighbour: net_type_warning.v (the other way round).
//! inherited IEEE 1364-2005 12.3.10
//! warn W1160
module child(p);
  inout p;
  wand p;
endmodule
module port_joins_dissimilar_net_types_warns;
  wor n;
  child c(n);
  initial $display("ok");
endmodule
