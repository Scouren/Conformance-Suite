// IEEE 1364-2005 §17.2.9: "A warning message shall be issued if the number of
// data words in the file differs from the number of words in the range
// implied by the start through finish addresses and no address
// specifications appear within the data file." two_words.hex holds 2 words
// for the range 0..3.
//! inherited IEEE 1364-2005 17.2.9
//! warn W1150
module readmem_fewer_words_than_range_warns;
  reg [3:0] m [0:7];
  initial begin
    $readmemh("two_words.hex", m, 0, 3);
    $display("%h %h", m[0], m[1]);
  end
endmodule
