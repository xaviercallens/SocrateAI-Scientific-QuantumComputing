#!/usr/bin/env python3
"""
Generate the 3 pedagogical publication-grade diagrams (300-DPI PNG + vector SVG)
for Astrolabe-QEC E8 — Niveau 1 (8 temporal slices, FPGA pipeline, H8/Steane/E8/4He triad).
"""

from __future__ import annotations

import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon


PALETTE = {
    "navy": "#102A43",
    "slate": "#334E68",
    "muted": "#627D98",
    "light_bg": "#F7F9FC",
    "panel_bg": "#FFFFFF",
    "border": "#BCCCDC",
    "blue": "#1D4ED8",
    "blue_soft": "#DBEAFE",
    "emerald": "#047857",
    "emerald_soft": "#D1FAE5",
    "amber": "#B45309",
    "amber_soft": "#FEF3C7",
    "crimson": "#B91C1C",
    "crimson_soft": "#FEE2E2",
    "purple": "#5B21B6",
    "purple_soft": "#EDE9FE",
}


def _configure_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.edgecolor": PALETTE["border"],
            "axes.linewidth": 1.0,
            "figure.facecolor": "#FFFFFF",
        }
    )


def _save_both(fig: plt.Figure, out_dirs: list[Path], stem: str) -> None:
    for d in out_dirs:
        d.mkdir(parents=True, exist_ok=True)
        fig.savefig(d / f"{stem}.png", dpi=300, bbox_inches="tight", facecolor="#FFFFFF")
        fig.savefig(d / f"{stem}.svg", bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


def make_fig01_temporal_slices(out_dirs: list[Path]) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.4), sharey=True)
    fig.suptitle(
        "Astrolabe-QEC E8 · Niveau 1 — Lecture Micro-Onde en 8 Tranches Temporelles (Échelle S = 4)",
        fontsize=13.5,
        fontweight="bold",
        color=PALETTE["navy"],
        y=0.98,
    )

    slices = list(range(8))
    x_labels = [f"t{i}" for i in slices]

    # Panel A: Isolated transient spike on slice t2 (severe spike +18 -> y[2] = +16 while others ~ -2)
    ax = axes[0]
    ax.set_facecolor(PALETTE["light_bg"])
    y_glitch = [-2, -2, 16, -2, -2, -2, -2, -2]
    y_mean_val = sum(y_glitch) / 8.0  # +0.25 > 0 -> wrong sign!
    # E8 decoded point in scale S=4 is 2 * w = ( -2, -2, +14, -2, -2, -2, -2, -2 ), majority state = -2
    e8_restored_state = [-2] * 8

    ax.axhspan(-4.5, 0.0, color=PALETTE["blue_soft"], alpha=0.30, label="Demi-plan logique |−⟩")
    ax.axhspan(0.0, 18.0, color=PALETTE["crimson_soft"], alpha=0.18, label="Demi-plan logique |+⟩")
    ax.axhline(0.0, color=PALETTE["slate"], linewidth=1.1, linestyle=":")

    ax.bar(
        slices,
        y_glitch,
        width=0.52,
        color=[PALETTE["amber"] if i == 2 else "#93C5FD" for i in slices],
        edgecolor=PALETTE["navy"],
        linewidth=0.9,
        zorder=3,
        label="Signal IQ mesuré (8 tranches)",
    )
    ax.axhline(
        y_mean_val,
        color=PALETTE["crimson"],
        linewidth=2.2,
        linestyle="--",
        zorder=4,
        label=f"Moyenne brute = +{y_mean_val:.2f} > 0 (Seuillage dur FAUX)",
    )
    ax.step(
        slices,
        e8_restored_state,
        where="mid",
        color=PALETTE["emerald"],
        linewidth=2.8,
        zorder=5,
        label="Vote E8 Astrolabe : 7/8 tranches < 0 (|−⟩ restauré)",
    )
    ax.annotate(
        "Parasite isolé (1 tranche)\nabsorbé localement sur E8\nsans basculer les 7 autres",
        xy=(2.25, 14.5),
        xytext=(3.45, 6.8),
        fontsize=9.2,
        fontweight="bold",
        color=PALETTE["amber"],
        bbox=dict(boxstyle="round,pad=0.38", facecolor=PALETTE["amber_soft"], edgecolor=PALETTE["amber"]),
        arrowprops=dict(arrowstyle="->", color=PALETTE["amber"], lw=1.5),
    )
    ax.set_title("Cas A — Parasite micro-onde isolé (tranche t2)", fontsize=11.5, fontweight="bold", color=PALETTE["navy"])
    ax.set_xticks(slices, x_labels)
    ax.set_xlabel("Tranches temporelles d'une lecture unique (< 1 µs)", color=PALETTE["slate"])
    ax.set_ylabel("Amplitude IQ quantifiée (virgule fixe S = 4)", color=PALETTE["slate"])
    ax.set_ylim(-4.5, 18.5)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(loc="upper left", fontsize=8.3, framealpha=0.96)

    # Panel B: Persistent mid-measurement quantum jump at t4
    ax2 = axes[1]
    ax2.set_facecolor(PALETTE["light_bg"])
    y_jump = [-2, -3, -2, -1, 2, 3, 2, 1]
    y_jump_mean = sum(y_jump) / 8.0  # 0.0 -> blind coin flip!
    e8_jump_root = [-2, -2, -2, -2, 2, 2, 2, 2]  # 2 * (-1,-1,-1,-1,+1,+1,+1,+1)

    ax2.axhspan(-4.5, 0.0, color=PALETTE["blue_soft"], alpha=0.30)
    ax2.axhspan(0.0, 18.5, color=PALETTE["crimson_soft"], alpha=0.18)
    ax2.axhline(0.0, color=PALETTE["slate"], linewidth=1.1, linestyle=":")
    ax2.axvline(3.5, color=PALETTE["purple"], linewidth=1.6, linestyle="-.", zorder=3)

    ax2.bar(
        slices,
        y_jump,
        width=0.52,
        color=["#93C5FD" if i < 4 else "#FCA5A5" for i in slices],
        edgecolor=PALETTE["navy"],
        linewidth=0.9,
        zorder=3,
        label="Signal IQ bruité avec saut à t4",
    )
    ax2.axhline(
        y_jump_mean,
        color=PALETTE["crimson"],
        linewidth=2.2,
        linestyle="--",
        zorder=4,
        label="Moyenne brute = 0.00 (Seuillage dur aveugle : 50/50)",
    )
    ax2.step(
        slices,
        e8_jump_root,
        where="mid",
        color=PALETTE["purple"],
        linewidth=2.8,
        zorder=5,
        label="Racine E8 décodée : (−1⁴, +1⁴) [Δ_demi = +8, Var = 2]",
    )
    ax2.annotate(
        "Saut persistant |−⟩ → |+⟩\nprojeté sur une racine E8\n(signature paroi-de-domaine séparable)",
        xy=(4.0, 2.3),
        xytext=(3.65, 7.2),
        fontsize=9.2,
        fontweight="bold",
        color=PALETTE["purple"],
        bbox=dict(boxstyle="round,pad=0.38", facecolor=PALETTE["purple_soft"], edgecolor=PALETTE["purple"]),
        arrowprops=dict(arrowstyle="->", color=PALETTE["purple"], lw=1.5),
    )
    ax2.set_title("Cas B — Saut quantique persistant à mi-mesure (t4)", fontsize=11.5, fontweight="bold", color=PALETTE["navy"])
    ax2.set_xticks(slices, x_labels)
    ax2.set_xlabel("Tranches temporelles d'une lecture unique (< 1 µs)", color=PALETTE["slate"])
    ax2.grid(axis="y", linestyle="--", alpha=0.35)
    ax2.legend(loc="upper left", fontsize=8.3, framealpha=0.96)

    fig.tight_layout(rect=[0, 0.0, 1, 0.94])
    _save_both(fig, out_dirs, "01_niveau1_8_tranches_temporelles")


def _draw_box(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    subtitle: str = "",
    fc: str = "#FFFFFF",
    ec: str = "#102A43",
    title_color: str = "#102A43",
    fontsize: float = 9.8,
) -> None:
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.12,rounding_size=0.18",
        facecolor=fc,
        edgecolor=ec,
        linewidth=1.5,
        zorder=3,
    )
    ax.add_patch(patch)
    if subtitle:
        ax.text(
            x + w / 2,
            y + h * 0.66,
            title,
            ha="center",
            va="center",
            fontsize=fontsize,
            fontweight="bold",
            color=title_color,
            zorder=4,
        )
        ax.text(
            x + w / 2,
            y + h * 0.30,
            subtitle,
            ha="center",
            va="center",
            fontsize=fontsize - 1.3,
            color=PALETTE["slate"],
            zorder=4,
        )
    elif title:
        ax.text(
            x + w / 2,
            y + h / 2,
            title,
            ha="center",
            va="center",
            fontsize=fontsize,
            fontweight="bold",
            color=title_color,
            zorder=4,
        )


def _draw_arrow(ax: plt.Axes, x0: float, y0: float, x1: float, y1: float, color: str = "#334E68") -> None:
    arr = FancyArrowPatch(
        (x0, y0),
        (x1, y1),
        arrowstyle="-|>",
        mutation_scale=14,
        linewidth=1.7,
        color=color,
        zorder=2,
    )
    ax.add_patch(arr)


def make_fig02_fpga_pipeline(out_dirs: list[Path]) -> None:
    fig, ax = plt.subplots(figsize=(13.6, 6.2))
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 6.8)
    ax.axis("off")

    ax.text(
        7.0,
        6.45,
        "Pipeline Matériel FPGA « Tapis Roulant 8 Cases » — Décodeur Astrolabe-QEC E8 (0 FPU · 0 DSP)",
        ha="center",
        va="center",
        fontsize=13.5,
        fontweight="bold",
        color=PALETTE["navy"],
    )
    ax.text(
        7.0,
        6.08,
        "Uniquement additions, décalages binaires (>> 2), XOR de parité, arbre de comparateurs et table LUT {0, 1, 4, 9, 16}",
        ha="center",
        va="center",
        fontsize=9.8,
        color=PALETTE["slate"],
    )

    # Stage 1: ADC input
    _draw_box(
        ax, 0.35, 3.05, 1.85, 1.35,
        "Flux ADC IQ",
        "8 tranches / lecture\nVirgule fixe S = 4 (i8/i16)",
        fc=PALETTE["light_bg"],
        ec=PALETTE["slate"],
    )

    # Stage 2: 8-cell shift register conveyor belt
    _draw_box(
        ax, 2.65, 2.75, 2.55, 1.95,
        "",
        "",
        fc=PALETTE["blue_soft"],
        ec=PALETTE["blue"],
    )
    ax.text(3.925, 4.36, "Registre « Tapis Roulant »", ha="center", va="center", fontsize=9.8, fontweight="bold", color=PALETTE["blue"], zorder=5)
    ax.text(3.925, 3.96, "8 cases parallèles [t0 .. t7]", ha="center", va="center", fontsize=8.3, color=PALETTE["slate"], zorder=5)
    for k in range(8):
        cx = 2.78 + k * 0.29
        cell = FancyBboxPatch(
            (cx, 2.98), 0.24, 0.62,
            boxstyle="round,pad=0.02,rounding_size=0.04",
            facecolor="#FFFFFF",
            edgecolor=PALETTE["blue"],
            linewidth=1.0,
            zorder=4,
        )
        ax.add_patch(cell)
        ax.text(cx + 0.12, 3.29, f"y{k}", ha="center", va="center", fontsize=7.6, fontweight="bold", color=PALETTE["navy"], zorder=5)

    _draw_arrow(ax, 2.22, 3.72, 2.63, 3.72, PALETTE["navy"])

    # Branch A (Top): Even coset D8
    _draw_box(
        ax, 5.85, 4.15, 2.85, 1.40,
        "Bloc Coset Pair D8",
        "Arrondi (y + 2) >> 2 · Parité XOR\nArbre argmax |e_i| + bascule ±1",
        fc=PALETTE["emerald_soft"],
        ec=PALETTE["emerald"],
        title_color=PALETTE["emerald"],
    )
    _draw_box(
        ax, 9.05, 4.15, 1.75, 1.40,
        "Métrique LUT 5",
        "d²_pair ∈ Σ {0,1,4,9,16}\n(0 multiplication)",
        fc="#FFFFFF",
        ec=PALETTE["emerald"],
        title_color=PALETTE["emerald"],
    )

    # Branch B (Bottom): Odd coset D8 + 1/2*1
    _draw_box(
        ax, 5.85, 1.90, 2.85, 1.40,
        "Bloc Coset Décalé D8 + ½·1",
        "Décalage (y − 2) · Arrondi >> 2\nArbre argmax |e_i| + bascule ±1",
        fc=PALETTE["amber_soft"],
        ec=PALETTE["amber"],
        title_color=PALETTE["amber"],
    )
    _draw_box(
        ax, 9.05, 1.90, 1.75, 1.40,
        "Métrique LUT 5",
        "d²_impair ∈ Σ {0,1,4,9,16}\n(0 multiplication)",
        fc="#FFFFFF",
        ec=PALETTE["amber"],
        title_color=PALETTE["amber"],
    )

    _draw_arrow(ax, 5.22, 4.15, 5.83, 4.80, PALETTE["emerald"])
    _draw_arrow(ax, 5.22, 3.25, 5.83, 2.60, PALETTE["amber"])
    _draw_arrow(ax, 8.72, 4.85, 9.03, 4.85, PALETTE["emerald"])
    _draw_arrow(ax, 8.72, 2.60, 9.03, 2.60, PALETTE["amber"])

    # Stage 4: Integer comparator & temporal invariant extractor
    _draw_box(
        ax, 11.20, 2.80, 2.45, 1.85,
        "Comparateur & Diagnostic",
        "Choix d²_pair ≤ d²_impair → w* ∈ 2E8\nÉtat logique + Flag saut (Δ_demi, Var)",
        fc=PALETTE["purple_soft"],
        ec=PALETTE["purple"],
        title_color=PALETTE["purple"],
    )
    _draw_arrow(ax, 10.82, 4.75, 11.20, 4.05, PALETTE["purple"])
    _draw_arrow(ax, 10.82, 2.70, 11.20, 3.40, PALETTE["purple"])

    # Bottom Timing Budget Bar (< 1 us)
    _draw_box(
        ax, 0.55, 0.45, 12.90, 0.95,
        "Budget Temps Réel QEC : ~4 à 6 cycles FPGA @ 200 MHz (20–30 ns)  ≪  Plafond 1 000 ns (1 µs)",
        "Ressources arithmétiques : 0 FPU · 0 bloc DSP48/MULT18 · Conformité bit-à-bit certifiée avec le noyau Lean 4 (decodeE8Int)",
        fc=PALETTE["light_bg"],
        ec=PALETTE["navy"],
        title_color=PALETTE["navy"],
        fontsize=9.6,
    )

    fig.tight_layout()
    _save_both(fig, out_dirs, "02_pipeline_fpga_tapis_roulant_e8")


def make_fig03_triad_overview(out_dirs: list[Path]) -> None:
    fig, ax = plt.subplots(figsize=(13.8, 6.5))
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 7.0)
    ax.axis("off")

    ax.text(
        7.0,
        6.62,
        "Architecture Conceptuelle : Dualité 4He sur Graphite, Pavage A2 / Steane [[7,1,3]], Code H8 et Réseau E8",
        ha="center",
        va="center",
        fontsize=13.0,
        fontweight="bold",
        color=PALETTE["navy"],
    )
    ax.text(
        7.0,
        6.24,
        "Continuité mathématique vérifiée au noyau Lean 4 : de la boussole physique 2D jusqu'au décodage temps réel Astrolabe-QEC",
        ha="center",
        va="center",
        fontsize=9.7,
        color=PALETTE["slate"],
    )

    # Pillar 1: 4He duality bridge
    _draw_box(
        ax, 0.35, 1.45, 3.00, 4.30,
        "",
        "",
        fc=PALETTE["light_bg"],
        ec=PALETTE["blue"],
    )
    ax.text(1.85, 5.38, "1. Boussole Physique 4He\n(Films 2D sur Graphite)", ha="center", va="center", fontsize=10.4, fontweight="bold", color=PALETTE["blue"])
    _draw_box(
        ax, 0.58, 3.55, 2.54, 1.20,
        "Bras V (2e couche A2)",
        "Bosons ↔ Vortex (quantique)\nSignature miroir forcée",
        fc=PALETTE["emerald_soft"],
        ec=PALETTE["emerald"],
        title_color=PALETTE["emerald"],
        fontsize=9.0,
    )
    _draw_box(
        ax, 0.58, 1.95, 2.54, 1.20,
        "Bras 0 (Contrôle Négatif)",
        "Film épais KT thermique\nPlasma classique → pas de miroir",
        fc=PALETTE["crimson_soft"],
        ec=PALETTE["crimson"],
        title_color=PALETTE["crimson"],
        fontsize=9.0,
    )

    # Pillar 2: A2 & Steane [[7,1,3]]
    _draw_box(
        ax, 3.75, 1.45, 3.00, 4.30,
        "",
        "",
        fc=PALETTE["light_bg"],
        ec=PALETTE["emerald"],
    )
    ax.text(5.25, 5.38, "2. Pavage A2 & Steane\nCode CSS [[7, 1, 3]]", ha="center", va="center", fontsize=10.4, fontweight="bold", color=PALETTE["emerald"])
    # Draw crisp Fano / Steane triangle inside Pillar 2
    tri_pts = [(4.35, 2.55), (6.15, 2.55), (5.25, 4.10)]
    mid_pts = [
        ((tri_pts[0][0] + tri_pts[1][0]) / 2, (tri_pts[0][1] + tri_pts[1][1]) / 2),
        ((tri_pts[1][0] + tri_pts[2][0]) / 2, (tri_pts[1][1] + tri_pts[2][1]) / 2),
        ((tri_pts[2][0] + tri_pts[0][0]) / 2, (tri_pts[2][1] + tri_pts[0][1]) / 2),
    ]
    center = (5.25, 3.07)
    poly = Polygon(tri_pts, closed=True, fill=False, edgecolor=PALETTE["emerald"], linewidth=1.6, zorder=4)
    ax.add_patch(poly)
    for v, m in zip(tri_pts, [mid_pts[1], mid_pts[2], mid_pts[0]]):
        ax.plot([v[0], m[0]], [v[1], m[1]], color=PALETTE["muted"], linewidth=1.1, zorder=4)
    incircle = Circle(center, 0.45, fill=False, edgecolor=PALETTE["emerald"], linestyle="--", linewidth=1.2, zorder=4)
    ax.add_patch(incircle)
    for pt in tri_pts + mid_pts + [center]:
        c = Circle(pt, 0.11, facecolor="#FFFFFF", edgecolor=PALETTE["navy"], linewidth=1.3, zorder=5)
        ax.add_patch(c)
    ax.text(
        5.25, 1.92,
        "Dual de A2 · H_X H_Zᵀ = 0 (mod 2)\n3 stabilisateurs poids 4 · 1 erreur isolée",
        ha="center", va="center", fontsize=8.3, color=PALETTE["slate"],
    )

    # Pillar 3: Extended Hamming H8 [8,4,4]
    _draw_box(
        ax, 7.15, 1.45, 3.00, 4.30,
        "",
        "",
        fc=PALETTE["light_bg"],
        ec=PALETTE["amber"],
    )
    ax.text(8.65, 5.38, "3. Code Binaire Auto-Dual\nHamming Étendu H8 [8, 4, 4]", ha="center", va="center", fontsize=10.4, fontweight="bold", color=PALETTE["amber"])
    _draw_box(
        ax, 7.38, 3.55, 2.54, 1.15,
        "Auto-Orthogonal & Pair",
        "G · Gᵀ = 0 (mod 2), H8 = H8⊥\n16 mots : poids ∈ {0, 4, 8}",
        fc=PALETTE["amber_soft"],
        ec=PALETTE["amber"],
        title_color=PALETTE["amber"],
        fontsize=8.9,
    )
    _draw_box(
        ax, 7.38, 1.95, 2.54, 1.20,
        "Distribution Exacte (1, 14, 1)",
        "Distance minimale d = 4\n14 octades de poids 4",
        fc="#FFFFFF",
        ec=PALETTE["amber"],
        title_color=PALETTE["navy"],
        fontsize=8.9,
    )

    # Pillar 4: E8 Lattice (240 roots) & Astrolabe-QEC
    _draw_box(
        ax, 10.55, 1.45, 3.10, 4.30,
        "",
        "",
        fc=PALETTE["light_bg"],
        ec=PALETTE["purple"],
    )
    ax.text(12.10, 5.38, "4. Cristal E8 (240 Voisins)\n& Astrolabe-QEC Niveau 1", ha="center", va="center", fontsize=10.4, fontweight="bold", color=PALETTE["purple"])
    # Symmetric 8-gon Petrie-style ring icon
    cx0, cy0, rad = 12.10, 3.85, 0.62
    pts8 = [(cx0 + rad * math.cos(2 * math.pi * k / 8), cy0 + rad * math.sin(2 * math.pi * k / 8)) for k in range(8)]
    for i in range(8):
        for j in range(i + 1, 8):
            if (j - i) in (1, 3, 4, 5, 7):
                ax.plot([pts8[i][0], pts8[j][0]], [pts8[i][1], pts8[j][1]], color="#C4B5FD", linewidth=0.9, zorder=4)
    for px, py in pts8:
        ax.add_patch(Circle((px, py), 0.08, facecolor=PALETTE["purple"], edgecolor="#FFFFFF", linewidth=0.9, zorder=5))
    ax.text(
        12.10, 2.38,
        "Construction A : 16 + 14×2⁴ = 240\nE8 = D8 ∪ (D8 + ½·1)\nDécodage souple 8 tranches\nsans multiplication (< 1 µs)",
        ha="center", va="center", fontsize=8.5, fontweight="bold", color=PALETTE["navy"],
    )

    # Connecting arrows between pillars
    _draw_arrow(ax, 3.38, 3.60, 3.73, 3.60, PALETTE["navy"])
    _draw_arrow(ax, 6.78, 3.60, 7.13, 3.60, PALETTE["navy"])
    _draw_arrow(ax, 10.18, 3.60, 10.53, 3.60, PALETTE["navy"])
    ax.text(6.95, 3.92, "+ parité", ha="center", va="center", fontsize=8.0, fontweight="bold", color=PALETTE["amber"])
    ax.text(10.35, 3.92, "Constr. A", ha="center", va="center", fontsize=8.0, fontweight="bold", color=PALETTE["purple"])

    # Bottom Tier A banner
    _draw_box(
        ax, 0.55, 0.30, 12.90, 0.82,
        "Socle Formel Lean 4 (Tier A · 0 sorry · axiomes standards uniquement) → Cœur Rust #![no_std] → Banc Qubit de Chat (Tier B / Tier X)",
        "",
        fc=PALETTE["blue_soft"],
        ec=PALETTE["navy"],
        title_color=PALETTE["navy"],
        fontsize=9.5,
    )

    fig.tight_layout()
    _save_both(fig, out_dirs, "03_triade_H8_Steane_E8_et_dualite_He4")


def main() -> None:
    _configure_style()
    repo_figs = Path(__file__).resolve().parent / "figures"
    home_figs = Path("/home/antigravity/quantum-frustration-piste3/figures")
    out_dirs = [repo_figs, home_figs]
    make_fig01_temporal_slices(out_dirs)
    make_fig02_fpga_pipeline(out_dirs)
    make_fig03_triad_overview(out_dirs)
    print("Generated 3 PNG (300 DPI) + 3 SVG figures in:", [str(d) for d in out_dirs])


if __name__ == "__main__":
    main()
