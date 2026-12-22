// ==========================================================================
//  ex35/rtl/ex35_top.sv
//  CDC training example 35 - Boot-time configuration of a filter datapath
// ==========================================================================
module ex35_top (
  input  logic        clk_cfg,
  input  logic        rst_cfg_n,
  input  logic        clk_dp,
  input  logic        rst_dp_n,
  input  logic        wr,
  input  logic [1:0]  addr,
  input  logic [15:0] wdata,
  input  logic        in_valid,
  input  logic [15:0] in_data,
  output logic        out_valid,
  output logic [15:0] out_data
);
  // ---------------- config domain ----------------
  logic        dp_enable;
  logic [15:0] cfg_offset;
  logic [3:0]  cfg_shift;

  always_ff @(posedge clk_cfg or negedge rst_cfg_n) begin
    if (!rst_cfg_n) begin
      dp_enable  <= 1'b0;
      cfg_offset <= '0;
      cfg_shift  <= '0;
    end else if (wr) begin
      case (addr)
        2'd0: dp_enable <= wdata[0];
        // Offset/shift may only be written while dp_enable == 0
        2'd1: if (!dp_enable) cfg_offset <= wdata;
        2'd2: if (!dp_enable) cfg_shift  <= wdata[3:0];
        default: ;
      endcase
    end
  end

  // ---------------- datapath domain ----------------
  logic dp_enable_s;
  cdc_sync_2ff u_sync_en (
    .clk_dst(clk_dp), .rst_dst_n(rst_dp_n), .d_async(dp_enable), .q_sync(dp_enable_s)
  );

  always_ff @(posedge clk_dp or negedge rst_dp_n) begin
    if (!rst_dp_n) begin
      out_valid <= 1'b0;
      out_data  <= '0;
    end else begin
      out_valid <= in_valid & dp_enable_s;
      if (in_valid & dp_enable_s)
        out_data <= (in_data >>> cfg_shift) + cfg_offset;
    end
  end
endmodule
