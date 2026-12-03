// IEEE 1364-2005 §17.9.2: "the arguments mean, degree_of_freedom, and k_stage
// shall be greater than 0." The §17.9.3 listing warns and returns 0 for a
// mean of 0, leaving the seed alone. Neighbour with a variable mean:
// dist_nonpositive_warning.v.
//! inherited IEEE 1364-2005 17.9.2
//! warn W1151
module dist_exponential_mean_not_positive_warns;
  integer seed, r;
  initial begin
    seed = 1;
    r = $dist_exponential(seed, 0);
    $display("%0d %0d", r, seed);
  end
endmodule
