// ==========================================================================
//  ex30/rtl/ex30_top.sv
//  CDC training example 30 - Subsystem soft reset with a shared clock
// ==========================================================================
module ex30_top (
  input  logic       clk,
  input  logic       rst_main_n,
  input  logic       rst_sub_n,     // subsystem soft reset (synchronized to clk)
  input  logic       sub_wr,
  input  logic [7:0] sub_wdata,
  output logic [7:0] main_q,
  output logic [7:0] main_acc
);
  // ---------------- subsystem (soft-resettable) ----------------
  logic [7:0] sub_reg;
  always_ff @(posedge clk or negedge rst_sub_n) begin
    if (!rst_sub_n)  sub_reg <= 8'hA5;
    else if (sub_wr) sub_reg <= sub_wdata;
  end

  // ---------------- main logic (only reset at power-on) ----------------
  always_ff @(posedge clk or negedge rst_main_n) begin
    if (!rst_main_n) begin
      main_q   <= '0;
      main_acc <= '0;
    end else begin
      main_q   <= sub_reg;
      main_acc <= main_acc + sub_reg;
    end
  end
endmodule
