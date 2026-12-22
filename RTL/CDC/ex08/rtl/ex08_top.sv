// ==========================================================================
//  ex08/rtl/ex08_top.sv
//  CDC training example 08 - Mode enable for a high-speed serializer
// ==========================================================================
module ex08_top (
  input  logic       clk_cfg,
  input  logic       rst_cfg_n,
  input  logic       clk_ser,
  input  logic       rst_ser_n,
  input  logic       clk_lp,
  input  logic       rst_lp_n,
  input  logic       set_en,
  input  logic       clr_en,
  input  logic [7:0] par_data,
  output logic       ser_active,
  output logic [7:0] ser_q,
  output logic       lp_wake
);
  // ---------------- config domain ----------------
  logic ser_en;
  always_ff @(posedge clk_cfg or negedge rst_cfg_n) begin
    if (!rst_cfg_n)  ser_en <= 1'b0;
    else if (set_en) ser_en <= 1'b1;
    else if (clr_en) ser_en <= 1'b0;
  end

  // ---------------- serializer domain (fast: 3 stages) ----------------
  logic ser_en_s;
  cdc_sync_2ff #(.STAGES(3)) u_sync_ser (
    .clk_dst  (clk_ser),
    .rst_dst_n(rst_ser_n),
    .d_async  (ser_en),
    .q_sync   (ser_en_s)
  );

  always_ff @(posedge clk_ser or negedge rst_ser_n) begin
    if (!rst_ser_n) begin
      ser_active <= 1'b0;
      ser_q      <= '0;
    end else begin
      ser_active <= ser_en_s;
      if (ser_en_s) ser_q <= par_data;
    end
  end

  // ---------------- low-power domain (2 stages) ----------------
  logic ser_en_lp;
  cdc_sync_2ff #(.STAGES(2)) u_sync_lp (
    .clk_dst  (clk_lp),
    .rst_dst_n(rst_lp_n),
    .d_async  (ser_en),
    .q_sync   (ser_en_lp)
  );

  always_ff @(posedge clk_lp or negedge rst_lp_n) begin
    if (!rst_lp_n) lp_wake <= 1'b0;
    else           lp_wake <= ser_en_lp;
  end
endmodule
