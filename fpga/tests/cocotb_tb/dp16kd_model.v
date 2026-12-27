// Behavioural model of the Lattice ECP5 DP16KD true-dual-port EBR,
// restricted to the configuration used by fls_fpga/comms/eth_mac.py:
// DATA_WIDTH_*=9, REGMODE=NOREG (1-clock read latency), WRITEMODE=
// READBEFOREWRITE, resets tied off in gateware. Stand-in vendor model
// for Verilator/cocotb: the declaration in yosys cells_sim.v carries
// no behaviour. Port list matches cells_sim.v (scalar pins).
module DP16KD(
  input DIA17, DIA16, DIA15, DIA14, DIA13, DIA12, DIA11, DIA10, DIA9,
  input DIA8, DIA7, DIA6, DIA5, DIA4, DIA3, DIA2, DIA1, DIA0,
  input ADA13, ADA12, ADA11, ADA10, ADA9, ADA8, ADA7,
  input ADA6, ADA5, ADA4, ADA3, ADA2, ADA1, ADA0,
  input CEA, OCEA, CLKA, WEA, RSTA, input CSA2, CSA1, CSA0,
  output DOA17, DOA16, DOA15, DOA14, DOA13, DOA12, DOA11, DOA10, DOA9,
  output DOA8, DOA7, DOA6, DOA5, DOA4, DOA3, DOA2, DOA1, DOA0,
  input DIB17, DIB16, DIB15, DIB14, DIB13, DIB12, DIB11, DIB10, DIB9,
  input DIB8, DIB7, DIB6, DIB5, DIB4, DIB3, DIB2, DIB1, DIB0,
  input ADB13, ADB12, ADB11, ADB10, ADB9, ADB8, ADB7,
  input ADB6, ADB5, ADB4, ADB3, ADB2, ADB1, ADB0,
  input CEB, OCEB, CLKB, WEB, RSTB, input CSB2, CSB1, CSB0,
  output DOB17, DOB16, DOB15, DOB14, DOB13, DOB12, DOB11, DOB10, DOB9,
  output DOB8, DOB7, DOB6, DOB5, DOB4, DOB3, DOB2, DOB1, DOB0
);
  parameter DATA_WIDTH_A = 9;
  parameter DATA_WIDTH_B = 9;
  parameter REGMODE_A = "NOREG";
  parameter REGMODE_B = "NOREG";
  parameter RESETMODE = "ASYNC";
  parameter ASYNC_RESET_RELEASE = "ASYNC";
  parameter CSDECODE_A = "0b000";
  parameter CSDECODE_B = "0b000";
  parameter WRITEMODE_A = "READBEFOREWRITE";
  parameter WRITEMODE_B = "READBEFOREWRITE";
  parameter CLKAMUX = "CLKA";
  parameter CLKBMUX = "CLKB";
  parameter GSR = "AUTO";

  localparam DEPTH = 2048;  // 9-bit datapath mode: 2K x 9

  reg [8:0] mem [0:DEPTH-1];
  reg [8:0] doa_r = 9'h0;
  reg [8:0] dob_r = 9'h0;

  wire [8:0] dia = {DIA8, DIA7, DIA6, DIA5, DIA4, DIA3, DIA2, DIA1, DIA0};
  wire [8:0] dib = {DIB8, DIB7, DIB6, DIB5, DIB4, DIB3, DIB2, DIB1, DIB0};
  wire [10:0] ada = {ADA10, ADA9, ADA8, ADA7, ADA6, ADA5, ADA4, ADA3,
                     ADA2, ADA1, ADA0};
  wire [10:0] adb = {ADB10, ADB9, ADB8, ADB7, ADB6, ADB5, ADB4, ADB3,
                     ADB2, ADB1, ADB0};
  wire sel_a = ({CSA2, CSA1, CSA0} == CSDECODE_A[2:0]);
  wire sel_b = ({CSB2, CSB1, CSB0} == CSDECODE_B[2:0]);

  // Port A: write (MAC producer) + read; READBEFOREWRITE returns the old
  // word on a same-address collision.
  always @(posedge CLKA) begin
    if (CEA && sel_a && WEA)
      mem[ada] <= dia;
    if (CEA && sel_a)
      doa_r <= mem[ada];
  end

  // Port B: MAC consumer read (WEB=0) + write; EBR address/CE capture
  // gives 1-clock latency even with REGMODE=NOREG.
  always @(posedge CLKB) begin
    if (CEB && sel_b && WEB)
      mem[adb] <= dib;
    if (CEB && sel_b)
      dob_r <= mem[adb];
  end

  assign {DOA8, DOA7, DOA6, DOA5, DOA4, DOA3, DOA2, DOA1, DOA0} = doa_r;
  assign {DOA17, DOA16, DOA15, DOA14, DOA13, DOA12, DOA11, DOA10, DOA9} = 9'h0;
  assign {DOB8, DOB7, DOB6, DOB5, DOB4, DOB3, DOB2, DOB1, DOB0} = dob_r;
  assign {DOB17, DOB16, DOB15, DOB14, DOB13, DOB12, DOB11, DOB10, DOB9} = 9'h0;
endmodule
