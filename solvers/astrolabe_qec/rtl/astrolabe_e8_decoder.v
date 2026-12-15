// solvers/astrolabe_qec/rtl/astrolabe_e8_decoder.v
// Synthesizable Verilog-2005 RTL — Astrolabe-QEC E8 · Niveau 1 ("Tapis Roulant 8 Cases")
//
// Properties verified by Yosys + nextpnr-ecp5 and Icarus Verilog testbench:
//   - Bit-exact match with Lean 4 `decodeE8Int` (AstrolabeQEC_Temporal8_E8.lean)
//     and Rust `#![no_std]` `decode_e8_temporal8` (src/lib.rs).
//   - Zero floating-point units (0 FPU) and zero multiplier cells (0 DSP / 0 MULT18X18D):
//     uses exclusively additions, subtractions, arithmetic bit shifts (>>> 2, <<< 1, <<< 2),
//     XOR/LSB parity test, sequential comparator tree, and the 5-entry LUT {0, 1, 4, 9, 16}.
//   - Deterministic 2-clock-cycle synchronous pipeline (`in_valid` -> Stage 1 -> Stage 2 `out_valid`).

`default_nettype none

module astrolabe_e8_decoder (
    input  wire               clk,
    input  wire               rst_n,
    input  wire               in_valid,
    input  wire signed [15:0] y0,
    input  wire signed [15:0] y1,
    input  wire signed [15:0] y2,
    input  wire signed [15:0] y3,
    input  wire signed [15:0] y4,
    input  wire signed [15:0] y5,
    input  wire signed [15:0] y6,
    input  wire signed [15:0] y7,

    output reg                out_valid,
    output reg  signed [15:0] w0,
    output reg  signed [15:0] w1,
    output reg  signed [15:0] w2,
    output reg  signed [15:0] w3,
    output reg  signed [15:0] w4,
    output reg  signed [15:0] w5,
    output reg  signed [15:0] w6,
    output reg  signed [15:0] w7,
    output reg  signed [15:0] dist_sq_s4,
    output reg                is_odd_coset,
    output reg  signed [15:0] slice_majority_vote,
    output reg  signed [15:0] temporal_half_diff,
    output reg  signed [15:0] temporal_variation,
    output reg                mid_measurement_jump_detected
);

    function automatic signed [15:0] abs16;
        input signed [15:0] z;
        begin
            abs16 = (z >= 16'sd0) ? z : -z;
        end
    endfunction

    // Exact mirror of Lean 4 `roundDiv4`:
    //   if y >= 0 then (y + 2) / 4 else -((-y + 2) / 4)
    function automatic signed [15:0] round_div4_fn;
        input signed [15:0] y;
        reg signed [15:0] neg_y;
        begin
            if (y >= 16'sd0) begin
                round_div4_fn = (y + 16'sd2) >>> 2;
            end else begin
                neg_y = -y;
                round_div4_fn = -((neg_y + 16'sd2) >>> 2);
            end
        end
    endfunction

    // Exact mirror of Lean 4 `roundErr4`: y - 4 * roundDiv4(y) via shift <<< 2 (0 multipliers)
    function automatic signed [15:0] round_err4_fn;
        input signed [15:0] y;
        reg signed [15:0] q;
        begin
            q = round_div4_fn(y);
            round_err4_fn = y - (q <<< 2);
        end
    endfunction

    // 5-entry bounded-residual square LUT {0, 1, 4, 9, 16} (0 multipliers, 0 DSP blocks)
    function automatic signed [15:0] sq_lut5_fn;
        input signed [15:0] r;
        reg signed [15:0] a;
        begin
            a = abs16(r);
            case (a)
                16'sd0:  sq_lut5_fn = 16'sd0;
                16'sd1:  sq_lut5_fn = 16'sd1;
                16'sd2:  sq_lut5_fn = 16'sd4;
                16'sd3:  sq_lut5_fn = 16'sd9;
                default: sq_lut5_fn = 16'sd16;
            endcase
        end
    endfunction

    function automatic signed [15:0] sign_vote_fn;
        input signed [15:0] z;
        begin
            if (z > 16'sd0)
                sign_vote_fn = 16'sd1;
            else if (z < 16'sd0)
                sign_vote_fn = -16'sd1;
            else
                sign_vote_fn = 16'sd0;
        end
    endfunction

    // =========================================================================
    // Combinational Stage 1: Parallel D8 (even) and D8 + 1/2*1 (odd) cosets
    // =========================================================================
    reg signed [15:0] y_in [0:7];
    reg signed [15:0] ys_in [0:7];
    reg signed [15:0] q_ev [0:7];
    reg signed [15:0] e_ev [0:7];
    reg signed [15:0] q_od [0:7];
    reg signed [15:0] e_od [0:7];
    reg signed [15:0] sum_q_ev;
    reg signed [15:0] sum_q_od;
    reg [2:0]         idx_ev;
    reg signed [15:0] best_ev;
    reg [2:0]         idx_od;
    reg signed [15:0] best_od;
    reg signed [15:0] w_ev_c [0:7];
    reg signed [15:0] w_od_c [0:7];
    reg signed [15:0] dist_ev_c;
    reg signed [15:0] dist_od_c;
    integer i;

    always @(*) begin
        y_in[0] = y0; y_in[1] = y1; y_in[2] = y2; y_in[3] = y3;
        y_in[4] = y4; y_in[5] = y5; y_in[6] = y6; y_in[7] = y7;

        for (i = 0; i < 8; i = i + 1) begin
            ys_in[i] = y_in[i] - 16'sd2;
            q_ev[i]  = round_div4_fn(y_in[i]);
            e_ev[i]  = round_err4_fn(y_in[i]);
            q_od[i]  = round_div4_fn(ys_in[i]);
            e_od[i]  = round_err4_fn(ys_in[i]);
        end

        sum_q_ev = q_ev[0] + q_ev[1] + q_ev[2] + q_ev[3] + q_ev[4] + q_ev[5] + q_ev[6] + q_ev[7];
        sum_q_od = q_od[0] + q_od[1] + q_od[2] + q_od[3] + q_od[4] + q_od[5] + q_od[6] + q_od[7];

        idx_ev  = 3'd0;
        best_ev = abs16(e_ev[0]);
        for (i = 1; i < 8; i = i + 1) begin
            if (abs16(e_ev[i]) > best_ev) begin
                idx_ev  = i[2:0];
                best_ev = abs16(e_ev[i]);
            end
        end

        idx_od  = 3'd0;
        best_od = abs16(e_od[0]);
        for (i = 1; i < 8; i = i + 1) begin
            if (abs16(e_od[i]) > best_od) begin
                idx_od  = i[2:0];
                best_od = abs16(e_od[i]);
            end
        end

        if (sum_q_ev[0] != 1'b0) begin
            q_ev[idx_ev] = q_ev[idx_ev] + ((e_ev[idx_ev] >= 16'sd0) ? 16'sd1 : -16'sd1);
        end
        if (sum_q_od[0] != 1'b0) begin
            q_od[idx_od] = q_od[idx_od] + ((e_od[idx_od] >= 16'sd0) ? 16'sd1 : -16'sd1);
        end

        for (i = 0; i < 8; i = i + 1) begin
            w_ev_c[i] = q_ev[i] <<< 1;
            w_od_c[i] = (q_od[i] <<< 1) + 16'sd1;
        end

        dist_ev_c = sq_lut5_fn(y_in[0] - (w_ev_c[0] <<< 1))
                  + sq_lut5_fn(y_in[1] - (w_ev_c[1] <<< 1))
                  + sq_lut5_fn(y_in[2] - (w_ev_c[2] <<< 1))
                  + sq_lut5_fn(y_in[3] - (w_ev_c[3] <<< 1))
                  + sq_lut5_fn(y_in[4] - (w_ev_c[4] <<< 1))
                  + sq_lut5_fn(y_in[5] - (w_ev_c[5] <<< 1))
                  + sq_lut5_fn(y_in[6] - (w_ev_c[6] <<< 1))
                  + sq_lut5_fn(y_in[7] - (w_ev_c[7] <<< 1));

        dist_od_c = sq_lut5_fn(y_in[0] - (w_od_c[0] <<< 1))
                  + sq_lut5_fn(y_in[1] - (w_od_c[1] <<< 1))
                  + sq_lut5_fn(y_in[2] - (w_od_c[2] <<< 1))
                  + sq_lut5_fn(y_in[3] - (w_od_c[3] <<< 1))
                  + sq_lut5_fn(y_in[4] - (w_od_c[4] <<< 1))
                  + sq_lut5_fn(y_in[5] - (w_od_c[5] <<< 1))
                  + sq_lut5_fn(y_in[6] - (w_od_c[6] <<< 1))
                  + sq_lut5_fn(y_in[7] - (w_od_c[7] <<< 1));
    end

    // Pipeline Register Stage 1 -> Stage 2
    reg               s1_valid;
    reg signed [15:0] s1_w_ev [0:7];
    reg signed [15:0] s1_w_od [0:7];
    reg signed [15:0] s1_dist_ev;
    reg signed [15:0] s1_dist_od;
    integer k;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            s1_valid   <= 1'b0;
            s1_dist_ev <= 16'sd0;
            s1_dist_od <= 16'sd0;
            for (k = 0; k < 8; k = k + 1) begin
                s1_w_ev[k] <= 16'sd0;
                s1_w_od[k] <= 16'sd0;
            end
        end else begin
            s1_valid   <= in_valid;
            s1_dist_ev <= dist_ev_c;
            s1_dist_od <= dist_od_c;
            for (k = 0; k < 8; k = k + 1) begin
                s1_w_ev[k] <= w_ev_c[k];
                s1_w_od[k] <= w_od_c[k];
            end
        end
    end

    // Combinational Stage 2: Coset comparison & temporal-8 invariants
    reg signed [15:0] win_w [0:7];
    reg signed [15:0] win_dist;
    reg               win_odd;
    reg signed [15:0] vote_c;
    reg signed [15:0] hdiff_c;
    reg signed [15:0] var_c;
    reg               jump_c;
    integer m;

    always @(*) begin
        if (s1_dist_ev <= s1_dist_od) begin
            for (m = 0; m < 8; m = m + 1) win_w[m] = s1_w_ev[m];
            win_dist = s1_dist_ev;
            win_odd  = 1'b0;
        end else begin
            for (m = 0; m < 8; m = m + 1) win_w[m] = s1_w_od[m];
            win_dist = s1_dist_od;
            win_odd  = 1'b1;
        end

        vote_c = sign_vote_fn(win_w[0]) + sign_vote_fn(win_w[1])
               + sign_vote_fn(win_w[2]) + sign_vote_fn(win_w[3])
               + sign_vote_fn(win_w[4]) + sign_vote_fn(win_w[5])
               + sign_vote_fn(win_w[6]) + sign_vote_fn(win_w[7]);

        hdiff_c = (win_w[4] + win_w[5] + win_w[6] + win_w[7])
                - (win_w[0] + win_w[1] + win_w[2] + win_w[3]);

        var_c = abs16(win_w[1] - win_w[0]) + abs16(win_w[2] - win_w[1])
              + abs16(win_w[3] - win_w[2]) + abs16(win_w[4] - win_w[3])
              + abs16(win_w[5] - win_w[4]) + abs16(win_w[6] - win_w[5])
              + abs16(win_w[7] - win_w[6]);

        jump_c = (abs16(hdiff_c) >= 16'sd6) && (var_c == 16'sd2);
    end

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            out_valid                     <= 1'b0;
            w0 <= 16'sd0; w1 <= 16'sd0; w2 <= 16'sd0; w3 <= 16'sd0;
            w4 <= 16'sd0; w5 <= 16'sd0; w6 <= 16'sd0; w7 <= 16'sd0;
            dist_sq_s4                    <= 16'sd0;
            is_odd_coset                  <= 1'b0;
            slice_majority_vote           <= 16'sd0;
            temporal_half_diff            <= 16'sd0;
            temporal_variation            <= 16'sd0;
            mid_measurement_jump_detected <= 1'b0;
        end else begin
            out_valid                     <= s1_valid;
            w0 <= win_w[0]; w1 <= win_w[1]; w2 <= win_w[2]; w3 <= win_w[3];
            w4 <= win_w[4]; w5 <= win_w[5]; w6 <= win_w[6]; w7 <= win_w[7];
            dist_sq_s4                    <= win_dist;
            is_odd_coset                  <= win_odd;
            slice_majority_vote           <= vote_c;
            temporal_half_diff            <= hdiff_c;
            temporal_variation            <= var_c;
            mid_measurement_jump_detected <= jump_c;
        end
    end

endmodule

`default_nettype wire
