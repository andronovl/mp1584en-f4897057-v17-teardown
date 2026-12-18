import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import os

def load_owon(path):
    df = pd.read_csv(path)
    t_raw_s = df.iloc[:, 1].values.astype(float) * 1e-3  # Time(ms) -> s
    v_mv = df.iloc[:, 2].values.astype(float)
    dt_raw = abs(t_raw_s[1] - t_raw_s[0])
    # CSV exports from florentbr/OWON-VDS1022 at < 2.5 us/div have a known Java exporter
    # bug that reverses Time(ms) and under-scales dt below the 100 MSa/s (10.0 ns) floor;
    # clamp dt to 10.0 ns and reconstruct causal forward time (10.0 ns / 20.0 ns).
    dt_true = max(dt_raw, 10e-9)
    t_us = np.arange(len(v_mv)) * dt_true * 1e6
    return t_us, v_mv

from pathlib import Path

def resolve_data_file(filename):
    repo_root = Path(__file__).resolve().parent.parent
    for base in (repo_root / "data" / "scope", repo_root / "data", Path("data/scope"), Path("data"), Path(".")):
        p = base / filename
        if p.exists():
            return p
    raise FileNotFoundError(f"Could not find {filename} in data/scope/, data/, or current directory.")

def find_hs_pulses(t_us, v_v, thresh=11.0, min_gap_us=1.5):
    cross = np.where((v_v[:-1] < thresh) & (v_v[1:] >= thresh))[0]
    edges = []
    for c in cross:
        if not edges or (t_us[c] - t_us[edges[-1]]) > min_gap_us:
            edges.append(c)
    return np.array(edges)

# Load the 4 captures
t_sw100, v_sw100_mv = load_owon(resolve_data_file("SW_V_in=12.44V,V_out=4.78V,R_load=100R_1usdiv.csv"))
t_sw10,  v_sw10_mv  = load_owon(resolve_data_file("SW_V_in=12.39V,V_out=4.55V,R_load=10R_1usdiv.csv"))
t_ac100, v_ac100_mv = load_owon(resolve_data_file("AC _Vout;V_in=12.44V,V_out=4.78V,R_load=100R_5usdiv.csv"))
t_ac10,  v_ac10_mv  = load_owon(resolve_data_file("AC _Vout;V_in=12.39V,V_out=4.55V,R_load=10R_5usdiv.csv"))

v_sw100 = v_sw100_mv * 1e-3
v_sw10  = v_sw10_mv * 1e-3

# Measure exact switching frequencies from HS rising edges (>11.0 V, ignoring ~10.5 V DCM ringing)
e100 = find_hs_pulses(t_sw100, v_sw100, thresh=11.0, min_gap_us=2.0)
e10  = find_hs_pulses(t_sw10,  v_sw10,  thresh=11.0, min_gap_us=1.5)
f100_khz = 1e3 / np.mean(np.diff(t_sw100[e100]))
f10_khz  = 1e3 / np.mean(np.diff(t_sw10[e10]))

print(f"100R SW: {len(e100)} HS pulses, t={np.round(t_sw100[e100], 2)} us -> f_sw = {f100_khz:.1f} kHz")
print(f" 10R SW: {len(e10)} HS pulses, t={np.round(t_sw10[e10[:6]], 2)}... us -> f_sw = {f10_khz:.1f} kHz")

# Align SW windows so t = 0 is just before the first active pulse
t0_sw100 = t_sw100[e100[0]] - 1.0
t0_sw10  = t_sw10[e10[0]] - 0.5

# Unified 25 us window across all 4 panels (~2.3 PFM cycles @ 100R, ~8.1 PWM cycles @ 10R)
WINDOW_US = 25.0
m_sw100 = (t_sw100 >= t0_sw100) & (t_sw100 <= t0_sw100 + WINDOW_US)
m_sw10  = (t_sw10  >= t0_sw10)  & (t_sw10  <= t0_sw10  + WINDOW_US)
m_ac100 = (t_ac100 >= 0.0) & (t_ac100 <= WINDOW_US)
m_ac10  = (t_ac10  >= 0.0) & (t_ac10  <= WINDOW_US)

vpp_100 = v_ac100_mv.max() - v_ac100_mv.min()
vpp_10  = v_ac10_mv.max()  - v_ac10_mv.min()
vrms_100 = np.std(v_ac100_mv)
vrms_10  = np.std(v_ac10_mv)

# Build publication-grade 2x2 figure
plt.rcParams.update({
    "font.size": 9.5,
    "axes.titlesize": 10.6,
    "axes.labelsize": 9.8,
    "svg.fonttype": "path",
})

fig, axes = plt.subplots(2, 2, figsize=(12.4, 6.8), dpi=180)
(ax_sw100, ax_sw10), (ax_ac100, ax_ac10) = axes

# --- (a) SW Light Load (100 Ohm, PFM) ---
ax_sw100.plot(t_sw100[m_sw100] - t0_sw100, v_sw100[m_sw100], color="#1565c0", lw=1.15)
ax_sw100.axhline(0.0, color="#666666", ls="--", lw=0.85, alpha=0.8)
ax_sw100.axhline(4.78, color="#2e7d32", ls=":", lw=0.95, alpha=0.85)
ax_sw100.text(
    20.5, 5.45, "V_out = 4.78 V", ha="center", va="bottom", fontsize=8.1, color="#2e7d32",
    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.8),
)
ax_sw100.annotate(
    "~0 V sync valley\\n(no −0.4 V Schottky drop)",
    xy=(1.9, 0.0), xytext=(5.8, -1.55),
    fontsize=7.9, color="#333333",
    arrowprops=dict(arrowstyle="->", color="#444444", lw=0.8),
    va="center"
)
ax_sw100.annotate(
    "~5 MHz DCM ringing",
    xy=(3.5, 7.6), xytext=(5.6, 11.4),
    fontsize=7.9, color="#0d47a1",
    arrowprops=dict(arrowstyle="->", color="#1565c0", lw=0.8),
    va="center"
)
ax_sw100.set_title(f"(a) SW Node — Light Load (100 Ω, ~48 mA): PFM @ {f100_khz:.1f} kHz", pad=7)
ax_sw100.set_xlabel("Time (µs)")
ax_sw100.set_ylabel("SW Voltage (V)")
ax_sw100.set_xlim(0, WINDOW_US)
ax_sw100.set_ylim(-2.6, 14.2)
ax_sw100.grid(True, alpha=0.3, lw=0.7)

# --- (b) SW High Load (10 Ohm, near-CCM) ---
ax_sw10.plot(t_sw10[m_sw10] - t0_sw10, v_sw10[m_sw10], color="#c62828", lw=1.15)
ax_sw10.axhline(0.0, color="#666666", ls="--", lw=0.85, alpha=0.8)
ax_sw10.axhline(4.55, color="#2e7d32", ls=":", lw=0.95, alpha=0.85)
ax_sw10.text(
    24.5, 5.15, "V_out = 4.55 V", ha="right", va="bottom", fontsize=8.0, color="#2e7d32",
    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85),
)
ax_sw10.annotate(
    "Sync low-side valley (~0 V)",
    xy=(1.6, 0.0), xytext=(8.5, -1.75),
    fontsize=7.9, color="#333333",
    arrowprops=dict(arrowstyle="->", color="#444444", lw=0.8),
    va="center"
)
ax_sw10.set_title(f"(b) SW Node — High Load (10 Ω, ~455 mA): PWM @ {f10_khz:.1f} kHz", pad=7)
ax_sw10.set_xlabel("Time (µs)")
ax_sw10.set_ylabel("SW Voltage (V)")
ax_sw10.set_xlim(0, WINDOW_US)
ax_sw10.set_ylim(-2.6, 14.2)
ax_sw10.grid(True, alpha=0.3, lw=0.7)

# --- (c) AC V_out Light Load (100 Ohm) ---
ax_ac100.plot(t_ac100[m_ac100], v_ac100_mv[m_ac100], color="#1565c0", lw=1.0)
ax_ac100.axhline(0.0, color="#888888", ls="--", lw=0.8, alpha=0.7)
ax_ac100.text(
    0.98, 0.93,
    f"V_pp = {vpp_100:.1f} mV\nV_rms = {vrms_100:.1f} mV",
    transform=ax_ac100.transAxes, ha="right", va="top",
    fontsize=8.3, bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#cccccc", alpha=0.92)
)
ax_ac100.set_title("(c) Output Ripple (AC-Coupled) — 100 Ω (~48 mA, 5 µs/div)", pad=7)
ax_ac100.set_xlabel("Time (µs)")
ax_ac100.set_ylabel("ΔV_out (mV)")
ax_ac100.set_xlim(0, WINDOW_US)
ax_ac100.set_ylim(-105, 105)
ax_ac100.grid(True, alpha=0.3, lw=0.7)

# --- (d) AC V_out High Load (10 Ohm) ---
ax_ac10.plot(t_ac10[m_ac10], v_ac10_mv[m_ac10], color="#c62828", lw=1.0)
ax_ac10.axhline(0.0, color="#888888", ls="--", lw=0.8, alpha=0.7)
ax_ac10.text(
    0.98, 0.93,
    f"V_pp = {vpp_10:.1f} mV\nV_rms = {vrms_10:.1f} mV",
    transform=ax_ac10.transAxes, ha="right", va="top",
    fontsize=8.3, bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#cccccc", alpha=0.92)
)
ax_ac10.set_title("(d) Output Ripple (AC-Coupled) — 10 Ω (~455 mA, 5 µs/div)", pad=7)
ax_ac10.set_xlabel("Time (µs)")
ax_ac10.set_ylabel("ΔV_out (mV)")
ax_ac10.set_xlim(0, 25)
ax_ac10.set_ylim(-105, 105)
ax_ac10.grid(True, alpha=0.3, lw=0.7)

fig.suptitle(
    "Remarked \"MP1584EN\" (V17 / F4897057): OWON VDS1022I Switching & Ripple Waveforms (V_in ≈ 12.4 V)",
    fontsize=12.2, fontweight="bold", y=0.98
)
fig.text(
    0.5, 0.01,
    "SW traces reconstructed at true 100 MSa/s (dt = 10 ns) to correct OWON CSV timebase-scaling bug below 2.5 µs/div; AC V_out sampled at 50 MSa/s (dt = 20 ns).",
    ha="center", fontsize=8.1, color="#555555", style="italic"
)

plt.tight_layout(rect=[0, 0.03, 1, 0.94])
repo_root = Path(__file__).resolve().parent.parent
out_dir = repo_root / "assets" if (repo_root / "assets").is_dir() else Path(".")
svg_path = out_dir / "mp1584en_v17_scope_summary.svg"
plt.savefig(svg_path, format="svg")
print(f"Saved {svg_path} ({os.path.getsize(svg_path)/1024:.1f} KB)")