// ============================================================================
// Astrolabe-QEC Wave 16 (`Q4-21` / `Q2-27`): 2-Stage Synchronous `0-DSP` RTL
// Fast-Path for Concatenated `[60, 10, (3, 5)]` Cellular-Automaton + `Rep_3`
// Elevator QEC with Guarded Stride-2 `4x17` Wafer De-Interleaving & `Beryllium`
// Programmable Dead-Resonator Super-Stabilizer Merger.
//
// Certified cycle-exact (`t + 2`) in Lean 4.34.1 (`0 sorry`, `0 Classical.choice`):
//   `lean/CatCircuits/CaElevatorFastPathAndDirtySelectSwap.lean`
// Bit-exact `#![no_std]` Rust mirror:
//   `solvers/astrolabe_qec/rust_nostd/src/lib.rs`
// ============================================================================

module ca20_syndrome_and_xparity (
    input  wire [19:0] z_in,
    input  wire [19:0] x_in,
    output wire [9:0]  syn_out,
    output wire [9:0]  x_flip_out
);
    assign syn_out[0] = z_in[0] ^ z_in[4] ^ z_in[9] ^ z_in[10];
    assign syn_out[1] = z_in[0] ^ z_in[1] ^ z_in[5] ^ z_in[11];
    assign syn_out[2] = z_in[1] ^ z_in[2] ^ z_in[6] ^ z_in[12];
    assign syn_out[3] = z_in[2] ^ z_in[3] ^ z_in[7] ^ z_in[13];
    assign syn_out[4] = z_in[3] ^ z_in[4] ^ z_in[8] ^ z_in[14];
    assign syn_out[5] = z_in[5] ^ z_in[6] ^ z_in[14] ^ z_in[15];
    assign syn_out[6] = z_in[6] ^ z_in[7] ^ z_in[10] ^ z_in[16];
    assign syn_out[7] = z_in[7] ^ z_in[8] ^ z_in[11] ^ z_in[17];
    assign syn_out[8] = z_in[8] ^ z_in[9] ^ z_in[12] ^ z_in[18];
    assign syn_out[9] = z_in[5] ^ z_in[9] ^ z_in[13] ^ z_in[19];
    assign x_flip_out[0] = x_in[0] ^ x_in[10] ^ x_in[11] ^ x_in[16] ^ x_in[17];
    assign x_flip_out[1] = x_in[1] ^ x_in[11] ^ x_in[12] ^ x_in[17] ^ x_in[18];
    assign x_flip_out[2] = x_in[2] ^ x_in[12] ^ x_in[13] ^ x_in[18] ^ x_in[19];
    assign x_flip_out[3] = x_in[3] ^ x_in[13] ^ x_in[14] ^ x_in[15] ^ x_in[19];
    assign x_flip_out[4] = x_in[4] ^ x_in[10] ^ x_in[14] ^ x_in[15] ^ x_in[16];
    assign x_flip_out[5] = x_in[5] ^ x_in[11] ^ x_in[15] ^ x_in[17] ^ x_in[19];
    assign x_flip_out[6] = x_in[6] ^ x_in[12] ^ x_in[15] ^ x_in[16] ^ x_in[18];
    assign x_flip_out[7] = x_in[7] ^ x_in[13] ^ x_in[16] ^ x_in[17] ^ x_in[19];
    assign x_flip_out[8] = x_in[8] ^ x_in[14] ^ x_in[15] ^ x_in[17] ^ x_in[18];
    assign x_flip_out[9] = x_in[9] ^ x_in[10] ^ x_in[16] ^ x_in[18] ^ x_in[19];
endmodule

module ca20_fast_tile_lut (
    input  wire [9:0]  syn10,
    input  wire        allow_wt2,
    input  wire        ber_en,
    input  wire [2:0]  ber_col,
    output reg  [19:0] corr_mask20,
    output reg         escalate
);
    wire [2:0] d_clean = (ber_col < 3'd5) ? ber_col : 3'd0;
    always @(*) begin
        corr_mask20 = 20'd0;
        escalate    = 1'b0;
        if (syn10 == 10'd0) begin
            corr_mask20 = 20'd0;
            escalate    = 1'b0;
        end else if (ber_en) begin
            case ({d_clean, syn10})
                13'h0003: begin corr_mask20 = 20'h00001; escalate = 1'b0; end
                13'h0006: begin corr_mask20 = 20'h00002; escalate = 1'b0; end
                13'h000c: begin corr_mask20 = 20'h00004; escalate = 1'b0; end
                13'h0018: begin corr_mask20 = 20'h00008; escalate = 1'b0; end
                13'h0011: begin corr_mask20 = 20'h00010; escalate = 1'b0; end
                13'h0222: begin corr_mask20 = 20'h00020; escalate = 1'b0; end
                13'h0025: begin corr_mask20 = 20'h00040; escalate = 1'b0; end
                13'h0089: begin corr_mask20 = 20'h00080; escalate = 1'b0; end
                13'h0190: begin corr_mask20 = 20'h00100; escalate = 1'b0; end
                13'h0301: begin corr_mask20 = 20'h00200; escalate = 1'b0; end
                13'h0082: begin corr_mask20 = 20'h00800; escalate = 1'b0; end
                13'h0104: begin corr_mask20 = 20'h01000; escalate = 1'b0; end
                13'h0208: begin corr_mask20 = 20'h02000; escalate = 1'b0; end
                13'h0030: begin corr_mask20 = 20'h04000; escalate = 1'b0; end
                13'h0020: begin corr_mask20 = 20'h08000; escalate = 1'b0; end
                13'h0001: begin corr_mask20 = 20'h10000; escalate = 1'b0; end
                13'h0080: begin corr_mask20 = 20'h20000; escalate = 1'b0; end
                13'h0100: begin corr_mask20 = 20'h40000; escalate = 1'b0; end
                13'h0200: begin corr_mask20 = 20'h80000; escalate = 1'b0; end
                13'h0403: begin corr_mask20 = 20'h00001; escalate = 1'b0; end
                13'h0406: begin corr_mask20 = 20'h00002; escalate = 1'b0; end
                13'h040c: begin corr_mask20 = 20'h00004; escalate = 1'b0; end
                13'h0418: begin corr_mask20 = 20'h00008; escalate = 1'b0; end
                13'h0411: begin corr_mask20 = 20'h00010; escalate = 1'b0; end
                13'h0622: begin corr_mask20 = 20'h00020; escalate = 1'b0; end
                13'h0464: begin corr_mask20 = 20'h00040; escalate = 1'b0; end
                13'h044a: begin corr_mask20 = 20'h00080; escalate = 1'b0; end
                13'h0512: begin corr_mask20 = 20'h00100; escalate = 1'b0; end
                13'h0701: begin corr_mask20 = 20'h00200; escalate = 1'b0; end
                13'h0441: begin corr_mask20 = 20'h00400; escalate = 1'b0; end
                13'h0504: begin corr_mask20 = 20'h01000; escalate = 1'b0; end
                13'h0608: begin corr_mask20 = 20'h02000; escalate = 1'b0; end
                13'h0430: begin corr_mask20 = 20'h04000; escalate = 1'b0; end
                13'h0420: begin corr_mask20 = 20'h08000; escalate = 1'b0; end
                13'h0440: begin corr_mask20 = 20'h10000; escalate = 1'b0; end
                13'h0402: begin corr_mask20 = 20'h20000; escalate = 1'b0; end
                13'h0500: begin corr_mask20 = 20'h40000; escalate = 1'b0; end
                13'h0600: begin corr_mask20 = 20'h80000; escalate = 1'b0; end
                13'h0803: begin corr_mask20 = 20'h00001; escalate = 1'b0; end
                13'h0806: begin corr_mask20 = 20'h00002; escalate = 1'b0; end
                13'h080c: begin corr_mask20 = 20'h00004; escalate = 1'b0; end
                13'h0818: begin corr_mask20 = 20'h00008; escalate = 1'b0; end
                13'h0811: begin corr_mask20 = 20'h00010; escalate = 1'b0; end
                13'h0a22: begin corr_mask20 = 20'h00020; escalate = 1'b0; end
                13'h0864: begin corr_mask20 = 20'h00040; escalate = 1'b0; end
                13'h08c8: begin corr_mask20 = 20'h00080; escalate = 1'b0; end
                13'h0894: begin corr_mask20 = 20'h00100; escalate = 1'b0; end
                13'h0a05: begin corr_mask20 = 20'h00200; escalate = 1'b0; end
                13'h0841: begin corr_mask20 = 20'h00400; escalate = 1'b0; end
                13'h0882: begin corr_mask20 = 20'h00800; escalate = 1'b0; end
                13'h0a08: begin corr_mask20 = 20'h02000; escalate = 1'b0; end
                13'h0830: begin corr_mask20 = 20'h04000; escalate = 1'b0; end
                13'h0820: begin corr_mask20 = 20'h08000; escalate = 1'b0; end
                13'h0840: begin corr_mask20 = 20'h10000; escalate = 1'b0; end
                13'h0880: begin corr_mask20 = 20'h20000; escalate = 1'b0; end
                13'h0804: begin corr_mask20 = 20'h40000; escalate = 1'b0; end
                13'h0a00: begin corr_mask20 = 20'h80000; escalate = 1'b0; end
                13'h0c03: begin corr_mask20 = 20'h00001; escalate = 1'b0; end
                13'h0c06: begin corr_mask20 = 20'h00002; escalate = 1'b0; end
                13'h0c0c: begin corr_mask20 = 20'h00004; escalate = 1'b0; end
                13'h0c18: begin corr_mask20 = 20'h00008; escalate = 1'b0; end
                13'h0c11: begin corr_mask20 = 20'h00010; escalate = 1'b0; end
                13'h0c2a: begin corr_mask20 = 20'h00020; escalate = 1'b0; end
                13'h0c64: begin corr_mask20 = 20'h00040; escalate = 1'b0; end
                13'h0cc8: begin corr_mask20 = 20'h00080; escalate = 1'b0; end
                13'h0d90: begin corr_mask20 = 20'h00100; escalate = 1'b0; end
                13'h0d09: begin corr_mask20 = 20'h00200; escalate = 1'b0; end
                13'h0c41: begin corr_mask20 = 20'h00400; escalate = 1'b0; end
                13'h0c82: begin corr_mask20 = 20'h00800; escalate = 1'b0; end
                13'h0d04: begin corr_mask20 = 20'h01000; escalate = 1'b0; end
                13'h0c30: begin corr_mask20 = 20'h04000; escalate = 1'b0; end
                13'h0c20: begin corr_mask20 = 20'h08000; escalate = 1'b0; end
                13'h0c40: begin corr_mask20 = 20'h10000; escalate = 1'b0; end
                13'h0c80: begin corr_mask20 = 20'h20000; escalate = 1'b0; end
                13'h0d00: begin corr_mask20 = 20'h40000; escalate = 1'b0; end
                13'h0c08: begin corr_mask20 = 20'h80000; escalate = 1'b0; end
                13'h1003: begin corr_mask20 = 20'h00001; escalate = 1'b0; end
                13'h1006: begin corr_mask20 = 20'h00002; escalate = 1'b0; end
                13'h100c: begin corr_mask20 = 20'h00004; escalate = 1'b0; end
                13'h1018: begin corr_mask20 = 20'h00008; escalate = 1'b0; end
                13'h1011: begin corr_mask20 = 20'h00010; escalate = 1'b0; end
                13'h1212: begin corr_mask20 = 20'h00020; escalate = 1'b0; end
                13'h1054: begin corr_mask20 = 20'h00040; escalate = 1'b0; end
                13'h10c8: begin corr_mask20 = 20'h00080; escalate = 1'b0; end
                13'h1190: begin corr_mask20 = 20'h00100; escalate = 1'b0; end
                13'h1301: begin corr_mask20 = 20'h00200; escalate = 1'b0; end
                13'h1041: begin corr_mask20 = 20'h00400; escalate = 1'b0; end
                13'h1082: begin corr_mask20 = 20'h00800; escalate = 1'b0; end
                13'h1104: begin corr_mask20 = 20'h01000; escalate = 1'b0; end
                13'h1208: begin corr_mask20 = 20'h02000; escalate = 1'b0; end
                13'h1010: begin corr_mask20 = 20'h08000; escalate = 1'b0; end
                13'h1040: begin corr_mask20 = 20'h10000; escalate = 1'b0; end
                13'h1080: begin corr_mask20 = 20'h20000; escalate = 1'b0; end
                13'h1100: begin corr_mask20 = 20'h40000; escalate = 1'b0; end
                13'h1200: begin corr_mask20 = 20'h80000; escalate = 1'b0; end
                default: begin corr_mask20 = 20'd0; escalate = 1'b1; end
            endcase
        end else begin
            case (syn10)
                10'h003: begin corr_mask20 = 20'h00001; escalate = 1'b0; end
                10'h006: begin corr_mask20 = 20'h00002; escalate = 1'b0; end
                10'h00c: begin corr_mask20 = 20'h00004; escalate = 1'b0; end
                10'h018: begin corr_mask20 = 20'h00008; escalate = 1'b0; end
                10'h011: begin corr_mask20 = 20'h00010; escalate = 1'b0; end
                10'h222: begin corr_mask20 = 20'h00020; escalate = 1'b0; end
                10'h064: begin corr_mask20 = 20'h00040; escalate = 1'b0; end
                10'h0c8: begin corr_mask20 = 20'h00080; escalate = 1'b0; end
                10'h190: begin corr_mask20 = 20'h00100; escalate = 1'b0; end
                10'h301: begin corr_mask20 = 20'h00200; escalate = 1'b0; end
                10'h041: begin corr_mask20 = 20'h00400; escalate = 1'b0; end
                10'h082: begin corr_mask20 = 20'h00800; escalate = 1'b0; end
                10'h104: begin corr_mask20 = 20'h01000; escalate = 1'b0; end
                10'h208: begin corr_mask20 = 20'h02000; escalate = 1'b0; end
                10'h030: begin corr_mask20 = 20'h04000; escalate = 1'b0; end
                10'h020: begin corr_mask20 = 20'h08000; escalate = 1'b0; end
                10'h040: begin corr_mask20 = 20'h10000; escalate = 1'b0; end
                10'h080: begin corr_mask20 = 20'h20000; escalate = 1'b0; end
                10'h100: begin corr_mask20 = 20'h40000; escalate = 1'b0; end
                10'h200: begin corr_mask20 = 20'h80000; escalate = 1'b0; end
                10'h005: begin if (allow_wt2) begin corr_mask20 = 20'h00003; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h00f: begin if (allow_wt2) begin corr_mask20 = 20'h00005; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h01b: begin if (allow_wt2) begin corr_mask20 = 20'h00009; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h012: begin if (allow_wt2) begin corr_mask20 = 20'h00011; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h221: begin if (allow_wt2) begin corr_mask20 = 20'h00021; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h067: begin if (allow_wt2) begin corr_mask20 = 20'h00041; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h0cb: begin if (allow_wt2) begin corr_mask20 = 20'h00081; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h193: begin if (allow_wt2) begin corr_mask20 = 20'h00101; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h302: begin if (allow_wt2) begin corr_mask20 = 20'h00201; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h042: begin if (allow_wt2) begin corr_mask20 = 20'h00401; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h081: begin if (allow_wt2) begin corr_mask20 = 20'h00801; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h107: begin if (allow_wt2) begin corr_mask20 = 20'h01001; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h20b: begin if (allow_wt2) begin corr_mask20 = 20'h02001; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h033: begin if (allow_wt2) begin corr_mask20 = 20'h04001; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h023: begin if (allow_wt2) begin corr_mask20 = 20'h08001; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h043: begin if (allow_wt2) begin corr_mask20 = 20'h10001; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h083: begin if (allow_wt2) begin corr_mask20 = 20'h20001; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h103: begin if (allow_wt2) begin corr_mask20 = 20'h40001; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h203: begin if (allow_wt2) begin corr_mask20 = 20'h80001; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h00a: begin if (allow_wt2) begin corr_mask20 = 20'h00006; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h01e: begin if (allow_wt2) begin corr_mask20 = 20'h0000a; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h017: begin if (allow_wt2) begin corr_mask20 = 20'h00012; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h224: begin if (allow_wt2) begin corr_mask20 = 20'h00022; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h062: begin if (allow_wt2) begin corr_mask20 = 20'h00042; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h0ce: begin if (allow_wt2) begin corr_mask20 = 20'h00082; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h196: begin if (allow_wt2) begin corr_mask20 = 20'h00102; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h307: begin if (allow_wt2) begin corr_mask20 = 20'h00202; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h047: begin if (allow_wt2) begin corr_mask20 = 20'h00402; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h084: begin if (allow_wt2) begin corr_mask20 = 20'h00802; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h102: begin if (allow_wt2) begin corr_mask20 = 20'h01002; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h20e: begin if (allow_wt2) begin corr_mask20 = 20'h02002; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h036: begin if (allow_wt2) begin corr_mask20 = 20'h04002; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h026: begin if (allow_wt2) begin corr_mask20 = 20'h08002; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h046: begin if (allow_wt2) begin corr_mask20 = 20'h10002; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h086: begin if (allow_wt2) begin corr_mask20 = 20'h20002; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h106: begin if (allow_wt2) begin corr_mask20 = 20'h40002; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h206: begin if (allow_wt2) begin corr_mask20 = 20'h80002; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h014: begin if (allow_wt2) begin corr_mask20 = 20'h0000c; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h01d: begin if (allow_wt2) begin corr_mask20 = 20'h00014; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h22e: begin if (allow_wt2) begin corr_mask20 = 20'h00024; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h068: begin if (allow_wt2) begin corr_mask20 = 20'h00044; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h0c4: begin if (allow_wt2) begin corr_mask20 = 20'h00084; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h19c: begin if (allow_wt2) begin corr_mask20 = 20'h00104; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h30d: begin if (allow_wt2) begin corr_mask20 = 20'h00204; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h04d: begin if (allow_wt2) begin corr_mask20 = 20'h00404; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h08e: begin if (allow_wt2) begin corr_mask20 = 20'h00804; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h108: begin if (allow_wt2) begin corr_mask20 = 20'h01004; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h204: begin if (allow_wt2) begin corr_mask20 = 20'h02004; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h03c: begin if (allow_wt2) begin corr_mask20 = 20'h04004; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h02c: begin if (allow_wt2) begin corr_mask20 = 20'h08004; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h04c: begin if (allow_wt2) begin corr_mask20 = 20'h10004; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h08c: begin if (allow_wt2) begin corr_mask20 = 20'h20004; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h10c: begin if (allow_wt2) begin corr_mask20 = 20'h40004; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h20c: begin if (allow_wt2) begin corr_mask20 = 20'h80004; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h009: begin if (allow_wt2) begin corr_mask20 = 20'h00018; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h23a: begin if (allow_wt2) begin corr_mask20 = 20'h00028; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h07c: begin if (allow_wt2) begin corr_mask20 = 20'h00048; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h0d0: begin if (allow_wt2) begin corr_mask20 = 20'h00088; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h188: begin if (allow_wt2) begin corr_mask20 = 20'h00108; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h319: begin if (allow_wt2) begin corr_mask20 = 20'h00208; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h059: begin if (allow_wt2) begin corr_mask20 = 20'h00408; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h09a: begin if (allow_wt2) begin corr_mask20 = 20'h00808; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h11c: begin if (allow_wt2) begin corr_mask20 = 20'h01008; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h210: begin if (allow_wt2) begin corr_mask20 = 20'h02008; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h028: begin if (allow_wt2) begin corr_mask20 = 20'h04008; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h038: begin if (allow_wt2) begin corr_mask20 = 20'h08008; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h058: begin if (allow_wt2) begin corr_mask20 = 20'h10008; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h098: begin if (allow_wt2) begin corr_mask20 = 20'h20008; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h118: begin if (allow_wt2) begin corr_mask20 = 20'h40008; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h218: begin if (allow_wt2) begin corr_mask20 = 20'h80008; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h233: begin if (allow_wt2) begin corr_mask20 = 20'h00030; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h075: begin if (allow_wt2) begin corr_mask20 = 20'h00050; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h0d9: begin if (allow_wt2) begin corr_mask20 = 20'h00090; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h181: begin if (allow_wt2) begin corr_mask20 = 20'h00110; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h310: begin if (allow_wt2) begin corr_mask20 = 20'h00210; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h050: begin if (allow_wt2) begin corr_mask20 = 20'h00410; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h093: begin if (allow_wt2) begin corr_mask20 = 20'h00810; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h115: begin if (allow_wt2) begin corr_mask20 = 20'h01010; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h219: begin if (allow_wt2) begin corr_mask20 = 20'h02010; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h021: begin if (allow_wt2) begin corr_mask20 = 20'h04010; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h031: begin if (allow_wt2) begin corr_mask20 = 20'h08010; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h051: begin if (allow_wt2) begin corr_mask20 = 20'h10010; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h091: begin if (allow_wt2) begin corr_mask20 = 20'h20010; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h111: begin if (allow_wt2) begin corr_mask20 = 20'h40010; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h211: begin if (allow_wt2) begin corr_mask20 = 20'h80010; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h246: begin if (allow_wt2) begin corr_mask20 = 20'h00060; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h2ea: begin if (allow_wt2) begin corr_mask20 = 20'h000a0; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h3b2: begin if (allow_wt2) begin corr_mask20 = 20'h00120; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h123: begin if (allow_wt2) begin corr_mask20 = 20'h00220; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h263: begin if (allow_wt2) begin corr_mask20 = 20'h00420; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h2a0: begin if (allow_wt2) begin corr_mask20 = 20'h00820; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h326: begin if (allow_wt2) begin corr_mask20 = 20'h01020; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h02a: begin if (allow_wt2) begin corr_mask20 = 20'h02020; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h212: begin if (allow_wt2) begin corr_mask20 = 20'h04020; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h202: begin if (allow_wt2) begin corr_mask20 = 20'h08020; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h262: begin if (allow_wt2) begin corr_mask20 = 20'h10020; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h2a2: begin if (allow_wt2) begin corr_mask20 = 20'h20020; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h322: begin if (allow_wt2) begin corr_mask20 = 20'h40020; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h022: begin if (allow_wt2) begin corr_mask20 = 20'h80020; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h0ac: begin if (allow_wt2) begin corr_mask20 = 20'h000c0; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h1f4: begin if (allow_wt2) begin corr_mask20 = 20'h00140; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h365: begin if (allow_wt2) begin corr_mask20 = 20'h00240; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h025: begin if (allow_wt2) begin corr_mask20 = 20'h00440; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h0e6: begin if (allow_wt2) begin corr_mask20 = 20'h00840; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h160: begin if (allow_wt2) begin corr_mask20 = 20'h01040; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h26c: begin if (allow_wt2) begin corr_mask20 = 20'h02040; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h054: begin if (allow_wt2) begin corr_mask20 = 20'h04040; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h044: begin if (allow_wt2) begin corr_mask20 = 20'h08040; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h024: begin if (allow_wt2) begin corr_mask20 = 20'h10040; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h0e4: begin if (allow_wt2) begin corr_mask20 = 20'h20040; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h164: begin if (allow_wt2) begin corr_mask20 = 20'h40040; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h264: begin if (allow_wt2) begin corr_mask20 = 20'h80040; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h158: begin if (allow_wt2) begin corr_mask20 = 20'h00180; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h3c9: begin if (allow_wt2) begin corr_mask20 = 20'h00280; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h089: begin if (allow_wt2) begin corr_mask20 = 20'h00480; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h04a: begin if (allow_wt2) begin corr_mask20 = 20'h00880; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h1cc: begin if (allow_wt2) begin corr_mask20 = 20'h01080; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h2c0: begin if (allow_wt2) begin corr_mask20 = 20'h02080; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h0f8: begin if (allow_wt2) begin corr_mask20 = 20'h04080; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h0e8: begin if (allow_wt2) begin corr_mask20 = 20'h08080; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h088: begin if (allow_wt2) begin corr_mask20 = 20'h10080; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h048: begin if (allow_wt2) begin corr_mask20 = 20'h20080; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h1c8: begin if (allow_wt2) begin corr_mask20 = 20'h40080; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h2c8: begin if (allow_wt2) begin corr_mask20 = 20'h80080; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h291: begin if (allow_wt2) begin corr_mask20 = 20'h00300; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h1d1: begin if (allow_wt2) begin corr_mask20 = 20'h00500; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h112: begin if (allow_wt2) begin corr_mask20 = 20'h00900; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h094: begin if (allow_wt2) begin corr_mask20 = 20'h01100; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h398: begin if (allow_wt2) begin corr_mask20 = 20'h02100; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h1a0: begin if (allow_wt2) begin corr_mask20 = 20'h04100; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h1b0: begin if (allow_wt2) begin corr_mask20 = 20'h08100; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h1d0: begin if (allow_wt2) begin corr_mask20 = 20'h10100; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h110: begin if (allow_wt2) begin corr_mask20 = 20'h20100; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h090: begin if (allow_wt2) begin corr_mask20 = 20'h40100; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h390: begin if (allow_wt2) begin corr_mask20 = 20'h80100; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h340: begin if (allow_wt2) begin corr_mask20 = 20'h00600; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h383: begin if (allow_wt2) begin corr_mask20 = 20'h00a00; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h205: begin if (allow_wt2) begin corr_mask20 = 20'h01200; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h109: begin if (allow_wt2) begin corr_mask20 = 20'h02200; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h331: begin if (allow_wt2) begin corr_mask20 = 20'h04200; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h321: begin if (allow_wt2) begin corr_mask20 = 20'h08200; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h341: begin if (allow_wt2) begin corr_mask20 = 20'h10200; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h381: begin if (allow_wt2) begin corr_mask20 = 20'h20200; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h201: begin if (allow_wt2) begin corr_mask20 = 20'h40200; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h101: begin if (allow_wt2) begin corr_mask20 = 20'h80200; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h0c3: begin if (allow_wt2) begin corr_mask20 = 20'h00c00; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h145: begin if (allow_wt2) begin corr_mask20 = 20'h01400; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h249: begin if (allow_wt2) begin corr_mask20 = 20'h02400; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h071: begin if (allow_wt2) begin corr_mask20 = 20'h04400; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h061: begin if (allow_wt2) begin corr_mask20 = 20'h08400; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h001: begin if (allow_wt2) begin corr_mask20 = 20'h10400; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h0c1: begin if (allow_wt2) begin corr_mask20 = 20'h20400; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h141: begin if (allow_wt2) begin corr_mask20 = 20'h40400; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h241: begin if (allow_wt2) begin corr_mask20 = 20'h80400; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h186: begin if (allow_wt2) begin corr_mask20 = 20'h01800; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h28a: begin if (allow_wt2) begin corr_mask20 = 20'h02800; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h0b2: begin if (allow_wt2) begin corr_mask20 = 20'h04800; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h0a2: begin if (allow_wt2) begin corr_mask20 = 20'h08800; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h0c2: begin if (allow_wt2) begin corr_mask20 = 20'h10800; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h002: begin if (allow_wt2) begin corr_mask20 = 20'h20800; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h182: begin if (allow_wt2) begin corr_mask20 = 20'h40800; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h282: begin if (allow_wt2) begin corr_mask20 = 20'h80800; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h30c: begin if (allow_wt2) begin corr_mask20 = 20'h03000; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h134: begin if (allow_wt2) begin corr_mask20 = 20'h05000; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h124: begin if (allow_wt2) begin corr_mask20 = 20'h09000; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h144: begin if (allow_wt2) begin corr_mask20 = 20'h11000; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h184: begin if (allow_wt2) begin corr_mask20 = 20'h21000; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h004: begin if (allow_wt2) begin corr_mask20 = 20'h41000; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h304: begin if (allow_wt2) begin corr_mask20 = 20'h81000; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h238: begin if (allow_wt2) begin corr_mask20 = 20'h06000; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h228: begin if (allow_wt2) begin corr_mask20 = 20'h0a000; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h248: begin if (allow_wt2) begin corr_mask20 = 20'h12000; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h288: begin if (allow_wt2) begin corr_mask20 = 20'h22000; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h308: begin if (allow_wt2) begin corr_mask20 = 20'h42000; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h008: begin if (allow_wt2) begin corr_mask20 = 20'h82000; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h010: begin if (allow_wt2) begin corr_mask20 = 20'h0c000; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h070: begin if (allow_wt2) begin corr_mask20 = 20'h14000; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h0b0: begin if (allow_wt2) begin corr_mask20 = 20'h24000; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h130: begin if (allow_wt2) begin corr_mask20 = 20'h44000; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h230: begin if (allow_wt2) begin corr_mask20 = 20'h84000; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h060: begin if (allow_wt2) begin corr_mask20 = 20'h18000; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h0a0: begin if (allow_wt2) begin corr_mask20 = 20'h28000; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h120: begin if (allow_wt2) begin corr_mask20 = 20'h48000; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h220: begin if (allow_wt2) begin corr_mask20 = 20'h88000; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h0c0: begin if (allow_wt2) begin corr_mask20 = 20'h30000; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h140: begin if (allow_wt2) begin corr_mask20 = 20'h50000; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h240: begin if (allow_wt2) begin corr_mask20 = 20'h90000; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h180: begin if (allow_wt2) begin corr_mask20 = 20'h60000; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h280: begin if (allow_wt2) begin corr_mask20 = 20'ha0000; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                10'h300: begin if (allow_wt2) begin corr_mask20 = 20'hc0000; escalate = 1'b0; end else begin corr_mask20 = 20'd0; escalate = 1'b1; end end
                default: begin corr_mask20 = 20'd0; escalate = 1'b1; end
            endcase
        end
    end
endmodule

module astrolabe_ca_elevator_fastpath (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        in_valid,
    input  wire        allow_wt2_commit,
    input  wire        beryllium_enable,
    input  wire [2:0]  beryllium_dead_col,
    input  wire [67:0] wafer68_z_in,
    input  wire [67:0] wafer68_x_in,
    output reg         out_valid,
    output reg  [19:0] corr_z0,
    output reg  [19:0] corr_z1,
    output reg  [19:0] corr_z2,
    output reg  [9:0]  outer_maj_x10,
    output reg  [9:0]  outer_syn01_10,
    output reg  [9:0]  outer_syn12_10,
    output reg         escalate_nvqlink
);
    // Stage 1: Guarded Stride-2 4x17 Wafer De-Interleaver (`0` LUTs, pure wire routing)
    wire [19:0] raw_z0_w, raw_z1_w, raw_z2_w;
    wire [19:0] raw_x0_w, raw_x1_w, raw_x2_w;
    assign raw_z0_w[0] = wafer68_z_in[0];
    assign raw_x0_w[0] = wafer68_x_in[0];
    assign raw_z0_w[1] = wafer68_z_in[1];
    assign raw_x0_w[1] = wafer68_x_in[1];
    assign raw_z0_w[2] = wafer68_z_in[2];
    assign raw_x0_w[2] = wafer68_x_in[2];
    assign raw_z0_w[3] = wafer68_z_in[3];
    assign raw_x0_w[3] = wafer68_x_in[3];
    assign raw_z0_w[4] = wafer68_z_in[4];
    assign raw_x0_w[4] = wafer68_x_in[4];
    assign raw_z0_w[5] = wafer68_z_in[17];
    assign raw_x0_w[5] = wafer68_x_in[17];
    assign raw_z0_w[6] = wafer68_z_in[18];
    assign raw_x0_w[6] = wafer68_x_in[18];
    assign raw_z0_w[7] = wafer68_z_in[19];
    assign raw_x0_w[7] = wafer68_x_in[19];
    assign raw_z0_w[8] = wafer68_z_in[20];
    assign raw_x0_w[8] = wafer68_x_in[20];
    assign raw_z0_w[9] = wafer68_z_in[21];
    assign raw_x0_w[9] = wafer68_x_in[21];
    assign raw_z0_w[10] = wafer68_z_in[34];
    assign raw_x0_w[10] = wafer68_x_in[34];
    assign raw_z0_w[11] = wafer68_z_in[35];
    assign raw_x0_w[11] = wafer68_x_in[35];
    assign raw_z0_w[12] = wafer68_z_in[36];
    assign raw_x0_w[12] = wafer68_x_in[36];
    assign raw_z0_w[13] = wafer68_z_in[37];
    assign raw_x0_w[13] = wafer68_x_in[37];
    assign raw_z0_w[14] = wafer68_z_in[38];
    assign raw_x0_w[14] = wafer68_x_in[38];
    assign raw_z0_w[15] = wafer68_z_in[51];
    assign raw_x0_w[15] = wafer68_x_in[51];
    assign raw_z0_w[16] = wafer68_z_in[52];
    assign raw_x0_w[16] = wafer68_x_in[52];
    assign raw_z0_w[17] = wafer68_z_in[53];
    assign raw_x0_w[17] = wafer68_x_in[53];
    assign raw_z0_w[18] = wafer68_z_in[54];
    assign raw_x0_w[18] = wafer68_x_in[54];
    assign raw_z0_w[19] = wafer68_z_in[55];
    assign raw_x0_w[19] = wafer68_x_in[55];
    assign raw_z1_w[0] = wafer68_z_in[6];
    assign raw_x1_w[0] = wafer68_x_in[6];
    assign raw_z1_w[1] = wafer68_z_in[7];
    assign raw_x1_w[1] = wafer68_x_in[7];
    assign raw_z1_w[2] = wafer68_z_in[8];
    assign raw_x1_w[2] = wafer68_x_in[8];
    assign raw_z1_w[3] = wafer68_z_in[9];
    assign raw_x1_w[3] = wafer68_x_in[9];
    assign raw_z1_w[4] = wafer68_z_in[10];
    assign raw_x1_w[4] = wafer68_x_in[10];
    assign raw_z1_w[5] = wafer68_z_in[23];
    assign raw_x1_w[5] = wafer68_x_in[23];
    assign raw_z1_w[6] = wafer68_z_in[24];
    assign raw_x1_w[6] = wafer68_x_in[24];
    assign raw_z1_w[7] = wafer68_z_in[25];
    assign raw_x1_w[7] = wafer68_x_in[25];
    assign raw_z1_w[8] = wafer68_z_in[26];
    assign raw_x1_w[8] = wafer68_x_in[26];
    assign raw_z1_w[9] = wafer68_z_in[27];
    assign raw_x1_w[9] = wafer68_x_in[27];
    assign raw_z1_w[10] = wafer68_z_in[40];
    assign raw_x1_w[10] = wafer68_x_in[40];
    assign raw_z1_w[11] = wafer68_z_in[41];
    assign raw_x1_w[11] = wafer68_x_in[41];
    assign raw_z1_w[12] = wafer68_z_in[42];
    assign raw_x1_w[12] = wafer68_x_in[42];
    assign raw_z1_w[13] = wafer68_z_in[43];
    assign raw_x1_w[13] = wafer68_x_in[43];
    assign raw_z1_w[14] = wafer68_z_in[44];
    assign raw_x1_w[14] = wafer68_x_in[44];
    assign raw_z1_w[15] = wafer68_z_in[57];
    assign raw_x1_w[15] = wafer68_x_in[57];
    assign raw_z1_w[16] = wafer68_z_in[58];
    assign raw_x1_w[16] = wafer68_x_in[58];
    assign raw_z1_w[17] = wafer68_z_in[59];
    assign raw_x1_w[17] = wafer68_x_in[59];
    assign raw_z1_w[18] = wafer68_z_in[60];
    assign raw_x1_w[18] = wafer68_x_in[60];
    assign raw_z1_w[19] = wafer68_z_in[61];
    assign raw_x1_w[19] = wafer68_x_in[61];
    assign raw_z2_w[0] = wafer68_z_in[12];
    assign raw_x2_w[0] = wafer68_x_in[12];
    assign raw_z2_w[1] = wafer68_z_in[13];
    assign raw_x2_w[1] = wafer68_x_in[13];
    assign raw_z2_w[2] = wafer68_z_in[14];
    assign raw_x2_w[2] = wafer68_x_in[14];
    assign raw_z2_w[3] = wafer68_z_in[15];
    assign raw_x2_w[3] = wafer68_x_in[15];
    assign raw_z2_w[4] = wafer68_z_in[16];
    assign raw_x2_w[4] = wafer68_x_in[16];
    assign raw_z2_w[5] = wafer68_z_in[29];
    assign raw_x2_w[5] = wafer68_x_in[29];
    assign raw_z2_w[6] = wafer68_z_in[30];
    assign raw_x2_w[6] = wafer68_x_in[30];
    assign raw_z2_w[7] = wafer68_z_in[31];
    assign raw_x2_w[7] = wafer68_x_in[31];
    assign raw_z2_w[8] = wafer68_z_in[32];
    assign raw_x2_w[8] = wafer68_x_in[32];
    assign raw_z2_w[9] = wafer68_z_in[33];
    assign raw_x2_w[9] = wafer68_x_in[33];
    assign raw_z2_w[10] = wafer68_z_in[46];
    assign raw_x2_w[10] = wafer68_x_in[46];
    assign raw_z2_w[11] = wafer68_z_in[47];
    assign raw_x2_w[11] = wafer68_x_in[47];
    assign raw_z2_w[12] = wafer68_z_in[48];
    assign raw_x2_w[12] = wafer68_x_in[48];
    assign raw_z2_w[13] = wafer68_z_in[49];
    assign raw_x2_w[13] = wafer68_x_in[49];
    assign raw_z2_w[14] = wafer68_z_in[50];
    assign raw_x2_w[14] = wafer68_x_in[50];
    assign raw_z2_w[15] = wafer68_z_in[63];
    assign raw_x2_w[15] = wafer68_x_in[63];
    assign raw_z2_w[16] = wafer68_z_in[64];
    assign raw_x2_w[16] = wafer68_x_in[64];
    assign raw_z2_w[17] = wafer68_z_in[65];
    assign raw_x2_w[17] = wafer68_x_in[65];
    assign raw_z2_w[18] = wafer68_z_in[66];
    assign raw_x2_w[18] = wafer68_x_in[66];
    assign raw_z2_w[19] = wafer68_z_in[67];
    assign raw_x2_w[19] = wafer68_x_in[67];

    wire [2:0] d_col_s1 = (beryllium_dead_col < 3'd5) ? beryllium_dead_col : 3'd0;
    reg  [19:0] ber_dead_mask0;
    always @(*) begin
        case (d_col_s1)
            3'd0: ber_dead_mask0 = 20'h00400;
            3'd1: ber_dead_mask0 = 20'h00800;
            3'd2: ber_dead_mask0 = 20'h01000;
            3'd3: ber_dead_mask0 = 20'h02000;
            default: ber_dead_mask0 = 20'h04000;
        endcase
    end
    wire [19:0] clean_z0_w = beryllium_enable ? (raw_z0_w & (~ber_dead_mask0)) : raw_z0_w;

    wire [9:0] syn0_raw_w, syn1_w, syn2_w;
    wire [9:0] xflip0_w, xflip1_w, xflip2_w;
    ca20_syndrome_and_xparity u_sx0 (.z_in(clean_z0_w), .x_in(raw_x0_w), .syn_out(syn0_raw_w), .x_flip_out(xflip0_w));
    ca20_syndrome_and_xparity u_sx1 (.z_in(raw_z1_w),   .x_in(raw_x1_w), .syn_out(syn1_w),     .x_flip_out(xflip1_w));
    ca20_syndrome_and_xparity u_sx2 (.z_in(raw_z2_w),   .x_in(raw_x2_w), .syn_out(syn2_w),     .x_flip_out(xflip2_w));

    reg [9:0] syn0_merged_w;
    always @(*) begin
        syn0_merged_w = syn0_raw_w;
        if (beryllium_enable) begin
            case (d_col_s1)
                3'd0: begin syn0_merged_w[0] = syn0_raw_w[0] ^ syn0_raw_w[6]; syn0_merged_w[6] = 1'b0; end
                3'd1: begin syn0_merged_w[1] = syn0_raw_w[1] ^ syn0_raw_w[7]; syn0_merged_w[7] = 1'b0; end
                3'd2: begin syn0_merged_w[2] = syn0_raw_w[2] ^ syn0_raw_w[8]; syn0_merged_w[8] = 1'b0; end
                3'd3: begin syn0_merged_w[3] = syn0_raw_w[3] ^ syn0_raw_w[9]; syn0_merged_w[9] = 1'b0; end
                default: begin syn0_merged_w[4] = syn0_raw_w[4] ^ syn0_raw_w[5]; syn0_merged_w[5] = 1'b0; end
            endcase
        end
    end

    // Stage 1 Pipeline Registers (`t + 1`)
    reg        s1_valid, s1_allow_wt2, s1_ber_en;
    reg [2:0]  s1_ber_col;
    reg [9:0]  s1_syn0, s1_syn1, s1_syn2;
    reg [19:0] s1_z0, s1_z1, s1_z2;
    reg [9:0]  s1_xf0, s1_xf1, s1_xf2;

    always @(posedge clk) begin
        if (!rst_n) begin
            s1_valid     <= 1'b0;
            s1_allow_wt2 <= 1'b0;
            s1_ber_en    <= 1'b0;
            s1_ber_col   <= 3'd0;
            s1_syn0      <= 10'd0;
            s1_syn1      <= 10'd0;
            s1_syn2      <= 10'd0;
            s1_z0        <= 20'd0;
            s1_z1        <= 20'd0;
            s1_z2        <= 20'd0;
            s1_xf0       <= 10'd0;
            s1_xf1       <= 10'd0;
            s1_xf2       <= 10'd0;
        end else begin
            s1_valid     <= in_valid;
            s1_allow_wt2 <= allow_wt2_commit;
            s1_ber_en    <= beryllium_enable;
            s1_ber_col   <= d_col_s1;
            s1_syn0      <= syn0_merged_w;
            s1_syn1      <= syn1_w;
            s1_syn2      <= syn2_w;
            s1_z0        <= clean_z0_w;
            s1_z1        <= raw_z1_w;
            s1_z2        <= raw_z2_w;
            s1_xf0       <= xflip0_w;
            s1_xf1       <= xflip1_w;
            s1_xf2       <= xflip2_w;
        end
    end

    // Stage 2: 3x Parallel `CA20` `0-DSP` Fast-Path + 1-Cycle `Rep_3` Elevator Majority
    wire [19:0] c0_w, c1_w, c2_w;
    wire        esc0_w, esc1_w, esc2_w;
    ca20_fast_tile_lut u_lut0 (.syn10(s1_syn0), .allow_wt2(s1_allow_wt2), .ber_en(s1_ber_en), .ber_col(s1_ber_col), .corr_mask20(c0_w), .escalate(esc0_w));
    ca20_fast_tile_lut u_lut1 (.syn10(s1_syn1), .allow_wt2(s1_allow_wt2), .ber_en(1'b0),      .ber_col(3'd0),       .corr_mask20(c1_w), .escalate(esc1_w));
    ca20_fast_tile_lut u_lut2 (.syn10(s1_syn2), .allow_wt2(s1_allow_wt2), .ber_en(1'b0),      .ber_col(3'd0),       .corr_mask20(c2_w), .escalate(esc2_w));

    wire [9:0] maj_x_w = (s1_xf0 & s1_xf1) | (s1_xf0 & s1_xf2) | (s1_xf1 & s1_xf2);
    wire [9:0] syn01_w = s1_xf0 ^ s1_xf1;
    wire [9:0] syn12_w = s1_xf1 ^ s1_xf2;

    always @(posedge clk) begin
        if (!rst_n) begin
            out_valid        <= 1'b0;
            corr_z0          <= 20'd0;
            corr_z1          <= 20'd0;
            corr_z2          <= 20'd0;
            outer_maj_x10    <= 10'd0;
            outer_syn01_10   <= 10'd0;
            outer_syn12_10   <= 10'd0;
            escalate_nvqlink <= 1'b0;
        end else begin
            out_valid        <= s1_valid;
            corr_z0          <= s1_z0 ^ c0_w;
            corr_z1          <= s1_z1 ^ c1_w;
            corr_z2          <= s1_z2 ^ c2_w;
            outer_maj_x10    <= maj_x_w;
            outer_syn01_10   <= syn01_w;
            outer_syn12_10   <= syn12_w;
            escalate_nvqlink <= s1_valid & (esc0_w | esc1_w | esc2_w);
        end
    end
endmodule
