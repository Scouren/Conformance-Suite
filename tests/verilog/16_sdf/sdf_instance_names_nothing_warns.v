// sdf_absolute_path_delay.v with one more CELL, whose INSTANCE names no
// instance of the design: annotation applies the cell that matches (delay 1
// becomes 7) and leaves the other out, so the transcript is unchanged.
// VerA reports the cell it does not apply (W1105, a run-time warning).
//! inherited IEEE 1364-2005 16 16.1 16.2 16.2.1 17.2.10
//! warn W1105
`timescale 1ns/1ns
module sdf_cell(input a,output y);
  assign y=a;
  specify specparam delay_value=1; (a=>y)=delay_value; endspecify
endmodule
module sdf_instance_names_nothing_warns;
  reg a=0; wire y; integer fd; sdf_cell u(a,y);
  initial begin
    fd=$fopen("sdf_instance_names_nothing_warns.sdf","w");
    $fdisplay(fd,"(DELAYFILE");
    $fdisplay(fd," (SDFVERSION \"3.0\")");
    $fdisplay(fd," (TIMESCALE 1ns)");
    $fdisplay(fd," (CELL (CELLTYPE \"sdf_cell\") (INSTANCE) (DELAY (ABSOLUTE (IOPATH a y (7)))))");
    $fdisplay(fd," (CELL (CELLTYPE \"sdf_cell\") (INSTANCE nosuch) (DELAY (ABSOLUTE (IOPATH a y (3)))))");
    $fdisplay(fd,")");
    $fclose(fd);
    $sdf_annotate("sdf_instance_names_nothing_warns.sdf",u);
    #10 a=1;
    #6 $display("before=%b",y);
    #2 $display("after=%b",y); $finish(0);
  end
endmodule
