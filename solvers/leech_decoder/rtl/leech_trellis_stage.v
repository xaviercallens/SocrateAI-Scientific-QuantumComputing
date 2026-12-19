// Q5-04 PARTIAL RTL: one trellis section of the integer (multiplier-free) Leech decoder.
// Contents: 4 branch-metric ROM lookups (square LUT, no '*' operator) + LANES add-compare-select lanes.
// LANES=512 matches max trellis states of the annealed order (order.json). Edge labels are inputs here:
// this measures the datapath of ONE section only, not a full decoder.
module leech_trellis_stage #(parameter LANES = 512, parameter W = 24) (
    input  wire                 clk,
    input  wire signed [11:0]   d0, d1, d2, d3,        // quantised |y-x| candidate offsets (Q=16)
    input  wire [W*LANES-1:0]   pm_a, pm_b,             // predecessor path metrics
    input  wire [2*LANES-1:0]   lab_a, lab_b,           // 2-bit branch label per predecessor edge
    output reg  [W*LANES-1:0]   pm_o,
    output reg  [LANES-1:0]     dec_o
);
    reg [W-1:0] sq [0:2047];
    integer k;
    initial for (k = 0; k < 2048; k = k + 1) sq[k] = k * k; // ROM contents, evaluated at elaboration
    function [10:0] absv(input signed [11:0] v); absv = v[11] ? -v[10:0] : v[10:0]; endfunction
    reg [W-1:0] bm [0:3];
    reg signed [11:0] r0, r1, r2, r3;
    always @(posedge clk) begin
        r0 <= d0; r1 <= d1; r2 <= d2; r3 <= d3;
        bm[0] <= sq[absv(r0)]; bm[1] <= sq[absv(r1)]; bm[2] <= sq[absv(r2)]; bm[3] <= sq[absv(r3)];
    end
    genvar i;
    generate for (i = 0; i < LANES; i = i + 1) begin : lane
        wire [W-1:0] ma = pm_a[W*i +: W] + bm[lab_a[2*i +: 2]];
        wire [W-1:0] mb = pm_b[W*i +: W] + bm[lab_b[2*i +: 2]];
        wire sel = (mb < ma);
        always @(posedge clk) begin
            pm_o[W*i +: W] <= sel ? mb : ma;
            dec_o[i] <= sel;
        end
    end endgenerate
endmodule
