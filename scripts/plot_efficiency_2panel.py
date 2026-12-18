#!/usr/bin/env python3
"""
Generate the 2-panel efficiency characterization figure for the remarked
V17 MP1584EN (F4897057 / MPSF50) buck module from data/efficiency_measurements.csv.

Usage (from repository root):
    python scripts/plot_efficiency_2panel.py
"""

import csv
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt


REPO_ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = REPO_ROOT / "data" / "efficiency_measurements.csv"
OUT_PATH = REPO_ROOT / "assets" / "mp1584en_v17_efficiency_2panel.svg"


def parse_float(val: str):
    return float(val) if val.strip() else None


def compute_point(row: dict):
    """Return (x_vin, x_vout, eta_pct, err_pct) using uncapped RSS max bounds."""
    v_in = float(row["v_in_v"])
    v_out = float(row["v_out_v"])
    r_load = parse_float(row["r_load_ohm"])
    r_ser = parse_float(row["r_ser_ohm"])
    v_ser = parse_float(row["v_ser_v"])
    i_in_ma = parse_float(row["i_in_ma"])
    i_out_ma = parse_float(row["i_out_ma"])
    method = row["method"]

    if method == "shunt_v":
        i_in = v_ser / r_ser
        i_out = v_out / r_load
        p_in = v_in * i_in
        p_out = v_out * i_out
        eta = 100.0 * p_out / p_in

        # Relative max-bound terms
        rel_r_load = 0.5 / r_load if r_load < 20.0 else 0.015
        rel_r_ser = 0.015
        v_lsb = 0.001 if r_ser < 1.0 else 0.01
        rel_v_ser = v_lsb / v_ser
        rel_err = np.sqrt(rel_r_load**2 + rel_r_ser**2 + rel_v_ser**2)
        err = eta * rel_err

    elif method == "direct_i":
        p_in = v_in * (i_in_ma * 1e-3)
        p_out = v_out * (i_out_ma * 1e-3)
        eta = 100.0 * p_out / p_in
        rel_err = np.sqrt(0.015**2 + 0.015**2 + 0.005**2)
        err = eta * rel_err

    elif method == "dmm_600mA":
        p_in = v_in * (i_in_ma * 1e-3)
        p_out = v_out * (i_out_ma * 1e-3)
        eta = 100.0 * p_out / p_in
        # ~1.0% DMM current accuracy on each reading
        rel_err = np.sqrt(0.010**2 + 0.010**2 + 0.005**2)
        err = eta * rel_err

    elif method == "dmm_20A":
        p_in = v_in * (i_in_ma * 1e-3)
        p_out = v_out * (i_out_ma * 1e-3)
        eta = 100.0 * p_out / p_in
        # +/-10 mA quantization on both I_in and I_out
        rel_err = np.sqrt((10.0 / i_in_ma) ** 2 + (10.0 / i_out_ma) ** 2)
        err = eta * rel_err

    else:
        raise ValueError(f"Unknown measurement method: {method}")

    return v_in, v_out, eta, err


def weighted_linear_fit(x, y, err):
    w = 1.0 / np.asarray(err)
    slope, intercept = np.polyfit(x, y, 1, w=w)
    return slope, intercept


def main():
    rows = []
    with CSV_PATH.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            rows.append(row)

    def extract(panel, series):
        pts = [compute_point(r) for r in rows if r["panel"] == panel and r["series"] == series]
        v_in = np.array([p[0] for p in pts])
        v_out = np.array([p[1] for p in pts])
        eta = np.array([p[2] for p in pts])
        err = np.array([p[3] for p in pts])
        return v_in, v_out, eta, err

    # Panel (a) data
    vin_hi, _, eta_hi, err_hi = extract("a", "0.5A")
    vin_lo, _, eta_lo, err_lo = extract("a", "50mA")
    vin_90, _, eta_90, err_90 = extract("a", "90mA")

    # Panel (b) data
    _, vout_600, eta_600, err_600 = extract("b", "600mA_shunt")
    _, vout_20a, eta_20a, err_20a = extract("b", "20A_shunt")
    vout_all = np.concatenate([vout_600, vout_20a])
    eta_b_all = np.concatenate([eta_600, eta_20a])
    err_b_all = np.concatenate([err_600, err_20a])

    # Weighted linear fits
    m_hi, b_hi = weighted_linear_fit(vin_hi, eta_hi, err_hi)
    m_lo, b_lo = weighted_linear_fit(vin_lo, eta_lo, err_lo)
    m_b, b_b = weighted_linear_fit(vout_all, eta_b_all, err_b_all)

    plt.rcParams["svg.fonttype"] = "path"
    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(13.5, 5.4), sharey=True, gridspec_kw={"width_ratios": [1.18, 1.0]}
    )
    fig.suptitle(
        'Remarked "MP1584EN" (V17 / F4897057): Bench Efficiency Characterization',
        fontsize=13,
        y=0.98,
    )

    # --- Panel (a): Efficiency vs. V_in ---
    ax1.axvspan(0.5, 4.35, color="#e8e8e8", alpha=0.75, zorder=0)
    ax1.axvline(4.35, color="#666666", linestyle="--", linewidth=1.1, zorder=1)
    ax1.axhline(100.0, color="#888888", linestyle="-.", linewidth=1.0, zorder=1)
    ax1.axhline(90.0, color="#999999", linestyle=":", linewidth=1.0, zorder=1)
    ax1.text(2.4, 89.8, "UVLO\nOFF\n(<4.3 V)", ha="center", va="center", fontsize=9, color="#555555")

    x_hi_fit = np.linspace(vin_hi.min(), vin_hi.max(), 100)
    x_lo_fit = np.linspace(vin_lo.min(), vin_lo.max(), 100)
    ax1.plot(x_hi_fit, m_hi * x_hi_fit + b_hi, color="#c62828", linewidth=2.2,
             label=f"~0.5 A linear fit ({m_hi:+.2f}%/V)")
    ax1.plot(x_lo_fit, m_lo * x_lo_fit + b_lo, color="#1565c0", linestyle="--", linewidth=2.0,
             label=f"~50 mA linear fit ({m_lo:+.2f}%/V)")

    ax1.errorbar(vin_hi, eta_hi, yerr=err_hi, fmt="o", color="#c62828", ecolor="#e57373",
                 capsize=4, markersize=6.5, linewidth=1.5,
                 label="~0.5 A (9.5 ± 0.5 Ω, V_out ≈ 5.0–5.16 V)")
    ax1.errorbar(vin_lo, eta_lo, yerr=err_lo, fmt="s", color="#1565c0", ecolor="#64b5f6",
                 capsize=4, markersize=6.0, linewidth=1.5,
                 label="~50 mA (100 Ω, V_out ≈ 4.74–5.05 V)")
    ax1.errorbar(vin_90, eta_90, yerr=err_90, fmt="D", color="#2e7d32", ecolor="#66bb6a",
                 capsize=4, markersize=6.0, linewidth=1.5,
                 label="~90 mA (54 Ω, 5.00 V, 600 mA shunt)")

    ax1.annotate(
        "Dropout (4.39 V @ 462 mA)",
        xy=(vin_hi[0], eta_hi[0]),
        xytext=(10.2, 104.2),
        arrowprops=dict(arrowstyle="->", color="#8e0000", connectionstyle="arc3,rad=-0.12"),
        fontsize=9,
        color="#8e0000",
    )

    ax1.set_title("(a) Efficiency vs. Input Voltage (V_out ≈ 5 V)", fontsize=11)
    ax1.set_xlabel("Input Voltage V_in (V)", fontsize=10.5)
    ax1.set_ylabel("Efficiency η (%)", fontsize=10.5)
    ax1.set_xlim(0.5, 25.2)
    ax1.set_ylim(75.0, 109.5)
    ax1.set_xticks(range(2, 26, 2))
    ax1.set_yticks(range(76, 110, 2))
    ax1.grid(True, linestyle="-", alpha=0.3)
    ax1.legend(loc="lower left", bbox_to_anchor=(0.18, 0.02), fontsize=8.5, framealpha=0.92)

    # --- Panel (b): Efficiency vs. V_out ---
    ax2.axvspan(12.29, 14.3, color="#e8e8e8", alpha=0.75, zorder=0)
    ax2.axvline(12.29, color="#666666", linestyle="--", linewidth=1.1, zorder=1)
    ax2.axvline(2.69, color="#888888", linestyle=":", linewidth=1.2, zorder=1)
    ax2.axhline(100.0, color="#888888", linestyle="-.", linewidth=1.0, zorder=1)
    ax2.axhline(90.0, color="#999999", linestyle=":", linewidth=1.0, zorder=1)

    ax2.text(2.85, 96.2, "Min trimpot\nstop (2.69 V;\nno η meas.)", ha="left", va="center",
             fontsize=8.5, color="#555555")
    ax2.text(13.28, 90.0, "V_out > V_in\n(12.29 V)", ha="center", va="center",
             fontsize=8.5, color="#555555")

    x_b_fit = np.linspace(4.7, 12.2, 100)
    ax2.plot(x_b_fit, m_b * x_b_fit + b_b, color="#388e3c", linewidth=2.2,
             label=f"Weighted linear fit ({m_b:+.2f}%/V)")

    ax2.errorbar(vout_600, eta_600, yerr=err_600, fmt="D", color="#2e7d32", ecolor="#66bb6a",
                 capsize=4, markersize=6.5, linewidth=1.5,
                 label="600 mA shunt (0.45–1.43 W)")
    ax2.errorbar(vout_20a, eta_20a, yerr=err_20a, fmt="^", color="#ef6c00", ecolor="#ffa726",
                 capsize=4, markersize=7.0, linewidth=1.5,
                 label="20 A shunt (2.55–2.62 W, ±10 mA LSB)")

    ax2.annotate(
        "Near/at max stop\n(11.90–12.12 V, D≈97–98.6%)",
        xy=(vout_20a[0], eta_20a[0]),
        xytext=(5.6, 103.5),
        arrowprops=dict(arrowstyle="->", color="#bf360c", connectionstyle="arc3,rad=-0.1"),
        fontsize=8.5,
        color="#bf360c",
    )

    ax2.set_title("(b) Efficiency vs. Output Voltage (V_in ≈ 12.3–12.4 V, 54 Ω)", fontsize=11)
    ax2.set_xlabel("Output Voltage V_out (V)", fontsize=10.5)
    ax2.set_xlim(2.0, 14.3)
    ax2.grid(True, linestyle="-", alpha=0.3)
    ax2.legend(loc="lower left", fontsize=8.5, framealpha=0.92)

    fig.text(
        0.5,
        0.012,
        "Error bars: uncapped RSS of max systematic/quantization bounds (≈ ±1.73σ Type B; ±0.5 Ω contact/load, shunt tol., DMM LSB; two units tested).",
        ha="center",
        fontsize=8.5,
        color="#444444",
    )

    plt.tight_layout(rect=[0.0, 0.035, 1.0, 0.94])
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_PATH, format="svg")
    print(f"Saved: {OUT_PATH}")


if __name__ == "__main__":
    main()