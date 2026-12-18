// ============================================================================
// astrolabe_spacetime_magic_controller.v
// Wave 17 (QC-W17-SPACETIME-MAGIC-RTL-PROMPT-JEPA-V23 / Q4-23)
// Multiplierless (0-DSP, 0-BRAM) 2-Stage Synchronous Space-Time (`d_t = 3`)
// `[60, 10, (3, 5)]` CA-Elevator + `[[15, 1, 3]]` Biased-Cat Magic-State
// Heralding, 4-Lane Bounded FIFO & Reactive `Z_8` Clifford-S Controller
//
// Formally coupled bit-for-bit to:
//   `lean/CatCircuits/SpaceTimeFaultTolerantRtlAndMagicFactory.lean`
//   (`31` constructive theorems, `0 sorry`, `0 native_decide`, `0 Classical.choice`)
// ============================================================================
`timescale 1ns / 1ps

module spacetime_ca20_tile_lut (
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

module astrolabe_spacetime_magic_controller (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        in_valid,
    input  wire        allow_wt2_commit,
    input  wire        beryllium_enable,
    input  wire [2:0]  beryllium_dead_col,
    input  wire [67:0] wafer68_z_in,
    input  wire [67:0] wafer68_x_in,
    input  wire [9:0]  meas_err0_in,
    input  wire [9:0]  meas_err1_in,
    input  wire [9:0]  meas_err2_in,
    input  wire [14:0] lane0_z_err15_in,
    input  wire [14:0] lane0_x_err15_in,
    input  wire [2:0]  extra_lanes_accept3_in,
    input  wire        consume_req_in,
    input  wire [2:0]  target_phase_k_in,
    input  wire        meas_z_bit_in,
    output reg         out_valid,
    output reg  [9:0]  filt_syn0_out,
    output reg  [9:0]  filt_syn1_out,
    output reg  [9:0]  filt_syn2_out,
    output reg  [19:0] corr_z_mask0_out,
    output reg  [19:0] corr_z_mask1_out,
    output reg  [19:0] corr_z_mask2_out,
    output reg  [9:0]  outer_maj_x10_out,
    output reg         escalate_nvqlink_out,
    output reg         lane0_heralded_out,
    output reg  [2:0]  accepted_count_out,
    output reg         teleport_grant_out,
    output reg  [3:0]  fifo_count_out,
    output reg  [2:0]  clifford_fixup_z8_out
);

    wire [19:0] raw_tile_z0 = {wafer68_z_in[55], wafer68_z_in[54], wafer68_z_in[53], wafer68_z_in[52], wafer68_z_in[51], wafer68_z_in[38], wafer68_z_in[37], wafer68_z_in[36], wafer68_z_in[35], wafer68_z_in[34], wafer68_z_in[21], wafer68_z_in[20], wafer68_z_in[19], wafer68_z_in[18], wafer68_z_in[17], wafer68_z_in[4], wafer68_z_in[3], wafer68_z_in[2], wafer68_z_in[1], wafer68_z_in[0]};
    wire [19:0] tile_x0     = {wafer68_x_in[55], wafer68_x_in[54], wafer68_x_in[53], wafer68_x_in[52], wafer68_x_in[51], wafer68_x_in[38], wafer68_x_in[37], wafer68_x_in[36], wafer68_x_in[35], wafer68_x_in[34], wafer68_x_in[21], wafer68_x_in[20], wafer68_x_in[19], wafer68_x_in[18], wafer68_x_in[17], wafer68_x_in[4], wafer68_x_in[3], wafer68_x_in[2], wafer68_x_in[1], wafer68_x_in[0]};
    wire [19:0] raw_tile_z1 = {wafer68_z_in[61], wafer68_z_in[60], wafer68_z_in[59], wafer68_z_in[58], wafer68_z_in[57], wafer68_z_in[44], wafer68_z_in[43], wafer68_z_in[42], wafer68_z_in[41], wafer68_z_in[40], wafer68_z_in[27], wafer68_z_in[26], wafer68_z_in[25], wafer68_z_in[24], wafer68_z_in[23], wafer68_z_in[10], wafer68_z_in[9], wafer68_z_in[8], wafer68_z_in[7], wafer68_z_in[6]};
    wire [19:0] tile_x1     = {wafer68_x_in[61], wafer68_x_in[60], wafer68_x_in[59], wafer68_x_in[58], wafer68_x_in[57], wafer68_x_in[44], wafer68_x_in[43], wafer68_x_in[42], wafer68_x_in[41], wafer68_x_in[40], wafer68_x_in[27], wafer68_x_in[26], wafer68_x_in[25], wafer68_x_in[24], wafer68_x_in[23], wafer68_x_in[10], wafer68_x_in[9], wafer68_x_in[8], wafer68_x_in[7], wafer68_x_in[6]};
    wire [19:0] raw_tile_z2 = {wafer68_z_in[67], wafer68_z_in[66], wafer68_z_in[65], wafer68_z_in[64], wafer68_z_in[63], wafer68_z_in[50], wafer68_z_in[49], wafer68_z_in[48], wafer68_z_in[47], wafer68_z_in[46], wafer68_z_in[33], wafer68_z_in[32], wafer68_z_in[31], wafer68_z_in[30], wafer68_z_in[29], wafer68_z_in[16], wafer68_z_in[15], wafer68_z_in[14], wafer68_z_in[13], wafer68_z_in[12]};
    wire [19:0] tile_x2     = {wafer68_x_in[67], wafer68_x_in[66], wafer68_x_in[65], wafer68_x_in[64], wafer68_x_in[63], wafer68_x_in[50], wafer68_x_in[49], wafer68_x_in[48], wafer68_x_in[47], wafer68_x_in[46], wafer68_x_in[33], wafer68_x_in[32], wafer68_x_in[31], wafer68_x_in[30], wafer68_x_in[29], wafer68_x_in[16], wafer68_x_in[15], wafer68_x_in[14], wafer68_x_in[13], wafer68_x_in[12]};

    wire [2:0] d_col = (beryllium_dead_col < 3'd5) ? beryllium_dead_col : 3'd0;
    wire [4:0] q_dead_idx = 5'd10 + {2'b00, d_col};
    wire [19:0] dead_clear_mask = beryllium_enable ? ~(20'd1 << q_dead_idx) : 20'hfffff;
    wire [19:0] tile_z0 = raw_tile_z0 & dead_clear_mask;
    wire [19:0] tile_z1 = raw_tile_z1;
    wire [19:0] tile_z2 = raw_tile_z2;

    function [9:0] ca20_syn10;
        input [19:0] w;
        reg [9:0] s;
        begin
            s[0] = w[0] ^ w[4] ^ w[9] ^ w[10];
            s[1] = w[0] ^ w[1] ^ w[5] ^ w[11];
            s[2] = w[1] ^ w[2] ^ w[6] ^ w[12];
            s[3] = w[2] ^ w[3] ^ w[7] ^ w[13];
            s[4] = w[3] ^ w[4] ^ w[8] ^ w[14];
            s[5] = w[5] ^ w[6] ^ w[14] ^ w[15];
            s[6] = w[6] ^ w[7] ^ w[10] ^ w[16];
            s[7] = w[7] ^ w[8] ^ w[11] ^ w[17];
            s[8] = w[8] ^ w[9] ^ w[12] ^ w[18];
            s[9] = w[5] ^ w[9] ^ w[13] ^ w[19];
            ca20_syn10 = s;
        end
    endfunction

    function [9:0] ca20_xflip10;
        input [19:0] xw;
        reg [9:0] xf;
        begin
            xf[0] = xw[0] ^ xw[10] ^ xw[11] ^ xw[16] ^ xw[17];
            xf[1] = xw[1] ^ xw[11] ^ xw[12] ^ xw[17] ^ xw[18];
            xf[2] = xw[2] ^ xw[12] ^ xw[13] ^ xw[18] ^ xw[19];
            xf[3] = xw[3] ^ xw[13] ^ xw[14] ^ xw[15] ^ xw[19];
            xf[4] = xw[4] ^ xw[10] ^ xw[14] ^ xw[15] ^ xw[16];
            xf[5] = xw[5] ^ xw[11] ^ xw[15] ^ xw[17] ^ xw[19];
            xf[6] = xw[6] ^ xw[12] ^ xw[15] ^ xw[16] ^ xw[18];
            xf[7] = xw[7] ^ xw[13] ^ xw[16] ^ xw[17] ^ xw[19];
            xf[8] = xw[8] ^ xw[14] ^ xw[15] ^ xw[17] ^ xw[18];
            xf[9] = xw[9] ^ xw[10] ^ xw[16] ^ xw[18] ^ xw[19];
            ca20_xflip10 = xf;
        end
    endfunction

    function [9:0] beryllium_merge10;
        input [9:0] raw_s;
        input [2:0] dc;
        reg [3:0] r0;
        reg [3:0] r1;
        reg       mbit;
        reg [9:0] mask_clr;
        begin
            r0 = {1'b0, dc};
            case (dc)
                3'd0: r1 = 4'd6;
                3'd1: r1 = 4'd7;
                3'd2: r1 = 4'd8;
                3'd3: r1 = 4'd9;
                default: r1 = 4'd5;
            endcase
            mbit = raw_s[r0] ^ raw_s[r1];
            mask_clr = ~((10'd1 << r0) | (10'd1 << r1));
            beryllium_merge10 = (raw_s & mask_clr) | ({9'd0, mbit} << r0);
        end
    endfunction

    wire [9:0] syn0_clean = ca20_syn10(tile_z0);
    wire [9:0] syn0_base  = beryllium_enable ? beryllium_merge10(syn0_clean, d_col) : syn0_clean;
    wire [9:0] syn0_meas  = syn0_base ^ meas_err0_in;
    wire [9:0] syn1_meas  = ca20_syn10(tile_z1) ^ meas_err1_in;
    wire [9:0] syn2_meas  = ca20_syn10(tile_z2) ^ meas_err2_in;

    wire [9:0] xf0_w = ca20_xflip10(tile_x0);
    wire [9:0] xf1_w = ca20_xflip10(tile_x1);
    wire [9:0] xf2_w = ca20_xflip10(tile_x2);

    // Persistent `in_valid`-gated architectural registers: 2-round syndrome history + magic FIFO
    reg [9:0] hist1_t0, hist2_t0;
    reg [9:0] hist1_t1, hist2_t1;
    reg [9:0] hist1_t2, hist2_t2;
    reg [3:0] fifo_cnt_arch;

    wire [9:0] filt0_w = (hist2_t0 & hist1_t0) | (hist2_t0 & syn0_meas) | (hist1_t0 & syn0_meas);
    wire [9:0] filt1_w = (hist2_t1 & hist1_t1) | (hist2_t1 & syn1_meas) | (hist1_t1 & syn1_meas);
    wire [9:0] filt2_w = (hist2_t2 & hist1_t2) | (hist2_t2 & syn2_meas) | (hist1_t2 & syn2_meas);

    // `[[15, 1, 3]]` Reed-Muller magic-state heralding unit (4-bit H_X + 10-bit H_Z)
    wire [14:0] ze = lane0_z_err15_in;
    wire [14:0] xe = lane0_x_err15_in;
    wire [3:0]  rm15_syn_x4;
    wire [9:0]  rm15_syn_z10;
    assign rm15_syn_x4[0] = ze[0] ^ ze[2] ^ ze[4] ^ ze[6] ^ ze[8] ^ ze[10] ^ ze[12] ^ ze[14];
    assign rm15_syn_x4[1] = ze[1] ^ ze[2] ^ ze[5] ^ ze[6] ^ ze[9] ^ ze[10] ^ ze[13] ^ ze[14];
    assign rm15_syn_x4[2] = ze[3] ^ ze[4] ^ ze[5] ^ ze[6] ^ ze[11] ^ ze[12] ^ ze[13] ^ ze[14];
    assign rm15_syn_x4[3] = ze[7] ^ ze[8] ^ ze[9] ^ ze[10] ^ ze[11] ^ ze[12] ^ ze[13] ^ ze[14];
    assign rm15_syn_z10[0] = xe[2] ^ xe[6] ^ xe[10] ^ xe[14];
    assign rm15_syn_z10[1] = xe[4] ^ xe[6] ^ xe[12] ^ xe[14];
    assign rm15_syn_z10[2] = xe[8] ^ xe[10] ^ xe[12] ^ xe[14];
    assign rm15_syn_z10[3] = xe[5] ^ xe[6] ^ xe[13] ^ xe[14];
    assign rm15_syn_z10[4] = xe[9] ^ xe[10] ^ xe[13] ^ xe[14];
    assign rm15_syn_z10[5] = xe[11] ^ xe[12] ^ xe[13] ^ xe[14];
    assign rm15_syn_z10[6] = xe[0] ^ xe[4] ^ xe[8] ^ xe[12];
    assign rm15_syn_z10[7] = xe[1] ^ xe[2] ^ xe[9] ^ xe[10];
    assign rm15_syn_z10[8] = xe[3] ^ xe[4] ^ xe[5] ^ xe[6];
    assign rm15_syn_z10[9] = xe[7] ^ xe[9] ^ xe[11] ^ xe[13];
    wire lane0_herald_w = (rm15_syn_x4 == 4'd0) && (rm15_syn_z10 == 10'd0);
    wire [2:0] acc_cnt_w = {2'b00, lane0_herald_w}
                         + {2'b00, extra_lanes_accept3_in[0]}
                         + {2'b00, extra_lanes_accept3_in[1]}
                         + {2'b00, extra_lanes_accept3_in[2]};
    wire grant_w = consume_req_in && (fifo_cnt_arch != 4'd0);
    wire [3:0] after_pop_w = grant_w ? (fifo_cnt_arch - 4'd1) : fifo_cnt_arch;
    wire [4:0] raw_next_w  = {1'b0, after_pop_w} + {2'b00, acc_cnt_w};
    wire [3:0] fifo_next_w = (raw_next_w > 5'd8) ? 4'd8 : raw_next_w[3:0];

    // Stage-1 pipeline registers (`t + 1`)
    reg        s1_valid;
    reg        s1_allow_wt2;
    reg        s1_ber_en;
    reg [2:0]  s1_d_col;
    reg [9:0]  s1_filt0, s1_filt1, s1_filt2;
    reg [9:0]  s1_xf0, s1_xf1, s1_xf2;
    reg        s1_lane0_herald;
    reg [2:0]  s1_acc_cnt;
    reg        s1_grant;
    reg [3:0]  s1_fifo_next;
    reg [2:0]  s1_target_k;
    reg        s1_meas_z;

    always @(posedge clk) begin
        if (!rst_n) begin
            hist1_t0 <= 10'd0; hist2_t0 <= 10'd0;
            hist1_t1 <= 10'd0; hist2_t1 <= 10'd0;
            hist1_t2 <= 10'd0; hist2_t2 <= 10'd0;
            fifo_cnt_arch <= 4'd0;
            s1_valid <= 1'b0;
            s1_allow_wt2 <= 1'b0;
            s1_ber_en <= 1'b0;
            s1_d_col <= 3'd0;
            s1_filt0 <= 10'd0; s1_filt1 <= 10'd0; s1_filt2 <= 10'd0;
            s1_xf0 <= 10'd0; s1_xf1 <= 10'd0; s1_xf2 <= 10'd0;
            s1_lane0_herald <= 1'b0;
            s1_acc_cnt <= 3'd0;
            s1_grant <= 1'b0;
            s1_fifo_next <= 4'd0;
            s1_target_k <= 3'd0;
            s1_meas_z <= 1'b0;
        end else if (in_valid) begin
            hist1_t0 <= syn0_meas; hist2_t0 <= hist1_t0;
            hist1_t1 <= syn1_meas; hist2_t1 <= hist1_t1;
            hist1_t2 <= syn2_meas; hist2_t2 <= hist1_t2;
            fifo_cnt_arch <= fifo_next_w;
            s1_valid <= 1'b1;
            s1_allow_wt2 <= allow_wt2_commit;
            s1_ber_en <= beryllium_enable;
            s1_d_col <= d_col;
            s1_filt0 <= filt0_w; s1_filt1 <= filt1_w; s1_filt2 <= filt2_w;
            s1_xf0 <= xf0_w; s1_xf1 <= xf1_w; s1_xf2 <= xf2_w;
            s1_lane0_herald <= lane0_herald_w;
            s1_acc_cnt <= acc_cnt_w;
            s1_grant <= grant_w;
            s1_fifo_next <= fifo_next_w;
            s1_target_k <= target_phase_k_in;
            s1_meas_z <= meas_z_bit_in;
        end else begin
            s1_valid <= 1'b0;
            s1_allow_wt2 <= 1'b0;
            s1_ber_en <= 1'b0;
            s1_d_col <= 3'd0;
            s1_filt0 <= 10'd0; s1_filt1 <= 10'd0; s1_filt2 <= 10'd0;
            s1_xf0 <= 10'd0; s1_xf1 <= 10'd0; s1_xf2 <= 10'd0;
            s1_lane0_herald <= 1'b0;
            s1_acc_cnt <= 3'd0;
            s1_grant <= 1'b0;
            s1_fifo_next <= fifo_cnt_arch;
            s1_target_k <= 3'd0;
            s1_meas_z <= 1'b0;
        end
    end

    // Stage-2 parallel distributed-LUT combinational decode & reactive Z_8 Clifford-S fixup
    wire [19:0] c0_w, c1_w, c2_w;
    wire        esc0_w, esc1_w, esc2_w;
    spacetime_ca20_tile_lut u_lut0 (
        .syn10(s1_filt0), .allow_wt2(s1_allow_wt2), .ber_en(s1_ber_en), .ber_col(s1_d_col),
        .corr_mask20(c0_w), .escalate(esc0_w)
    );
    spacetime_ca20_tile_lut u_lut1 (
        .syn10(s1_filt1), .allow_wt2(s1_allow_wt2), .ber_en(1'b0), .ber_col(3'd0),
        .corr_mask20(c1_w), .escalate(esc1_w)
    );
    spacetime_ca20_tile_lut u_lut2 (
        .syn10(s1_filt2), .allow_wt2(s1_allow_wt2), .ber_en(1'b0), .ber_col(3'd0),
        .corr_mask20(c2_w), .escalate(esc2_w)
    );

    wire [9:0] maj_x10_w = (s1_xf0 & s1_xf1) | (s1_xf0 & s1_xf2) | (s1_xf1 & s1_xf2);
    wire [2:0] fixup_z8_w = (s1_grant && s1_meas_z) ? {s1_target_k[1:0], 1'b0} : 3'd0;

    always @(posedge clk) begin
        if (!rst_n) begin
            out_valid <= 1'b0;
            filt_syn0_out <= 10'd0; filt_syn1_out <= 10'd0; filt_syn2_out <= 10'd0;
            corr_z_mask0_out <= 20'd0; corr_z_mask1_out <= 20'd0; corr_z_mask2_out <= 20'd0;
            outer_maj_x10_out <= 10'd0;
            escalate_nvqlink_out <= 1'b0;
            lane0_heralded_out <= 1'b0;
            accepted_count_out <= 3'd0;
            teleport_grant_out <= 1'b0;
            fifo_count_out <= 4'd0;
            clifford_fixup_z8_out <= 3'd0;
        end else if (s1_valid) begin
            out_valid <= 1'b1;
            filt_syn0_out <= s1_filt0; filt_syn1_out <= s1_filt1; filt_syn2_out <= s1_filt2;
            corr_z_mask0_out <= c0_w; corr_z_mask1_out <= c1_w; corr_z_mask2_out <= c2_w;
            outer_maj_x10_out <= maj_x10_w;
            escalate_nvqlink_out <= esc0_w | esc1_w | esc2_w;
            lane0_heralded_out <= s1_lane0_herald;
            accepted_count_out <= s1_acc_cnt;
            teleport_grant_out <= s1_grant;
            fifo_count_out <= s1_fifo_next;
            clifford_fixup_z8_out <= fixup_z8_w;
        end else begin
            out_valid <= 1'b0;
            filt_syn0_out <= 10'd0; filt_syn1_out <= 10'd0; filt_syn2_out <= 10'd0;
            corr_z_mask0_out <= 20'd0; corr_z_mask1_out <= 20'd0; corr_z_mask2_out <= 20'd0;
            outer_maj_x10_out <= 10'd0;
            escalate_nvqlink_out <= 1'b0;
            lane0_heralded_out <= 1'b0;
            accepted_count_out <= 3'd0;
            teleport_grant_out <= 1'b0;
            fifo_count_out <= s1_fifo_next;
            clifford_fixup_z8_out <= 3'd0;
        end
    end

endmodule
