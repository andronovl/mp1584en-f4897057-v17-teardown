# Teardown & Bench Characterization: Remarked "MP1584EN" (`V17` / `F4897057`) Mini Buck Module

A hardware teardown, backlit PCB trace audit, reverse-engineered schematic, and bench characterization of a widely circulated Amazon/AliExpress `22 × 17 × 4 mm` green **"MP1584EN"** step-down converter module (`PCB rev: V17`, IC laser-marked `MP1584EN / F4897057 / MPSF50`).

## TL;DR — Key Findings

1. **Counterfeit IC & Bait-and-Switch Listing:** Product listings advertise genuine `MP1584EN` specifications (`4.5–28 V` in, `0.8–20 V` out, `1.5 MHz`, `< 30 mV` ripple) and mix photos of a genuine `MP1584EN` (`64940518 / MPSM18`) with the shipped `V17` clone. The shipped IC has a **completely different pinout**, an **internal synchronous low-side MOSFET**, and a **`0.922 V`** (`0.925 V` nominal) feedback reference instead of `0.800 V`.
2. **4 Cosmetic Decoy SMD Parts + Repurposed `SS34`:** Backlit transmission photography proves the PCB is a 2-layer board with **four populated SMD components sitting on completely isolated copper islands** (`3 × 104` `100 kΩ` resistors + `1 × MLCC` above the `4R7` inductor). Removing them has zero effect on operation. Because the clone die is synchronous, the onboard `SS34` Schottky is not connected to the switch node—it is wired **antiparallel across `IN+` / `IN−`** as a reverse-polarity crowbar diode.
3. **Strong Efficiency & Wide Verified Input Range (`4.58–24.75 V`):** Despite being a remarked clone, the unidentified synchronous PFM/PWM controller **outperforms a genuine `MP1584EN` in light-load efficiency (`~88.5–90.4%`), quiescent current (`262–346 µA`), and dropout (`98.55%` max duty cycle, `190 mV` dropout @ `462 mA`)**, with a clean rising UVLO between **`4.25 V` and `4.58 V`** and verified non-destructive operation up to **`23.32 V` @ `2.78 W` (`88.8%`)** and **`24.75 V` no-load (`346 µA`)**. *(Note: testing was limited to moderate loads up to `~0.54 A` / `2.8 W`; high-current ripple, heating, and dropout were not evaluated.)*
4. **High Raw Output Ripple (`127–166 mVpp`), Clean Stability:** Owon VDS1022I scope captures disprove online claims of `500 mV` sub-harmonic instability—the PFM/DCM waveforms are completely periodic (`90.9 kHz` @ `48 mA`, `325.1 kHz` @ `455 mA`). However, raw ripple is `4–5×` higher than the copy-pasted `< 30 mV` spec because the onboard output MLCC provides only **`4.19 µF`** of effective capacitance at `4.78 V` DC bias.
5. **Bonus 5-Pin External `FB` Mod:** Isolating the top-left `+OUT` through-hole with a single front-side trace cut and jumpering it to `Pin 5 (FB)` eliminates the fragile SMD trimpot and enables fixed-resistor, fail-low external potentiometer, or direct RC-PWM voltage control.

---

## 1. Visual Inspection & Transmission-Light Proof of Decoy Parts

| Listing Photo (Genuine `MP1584EN`) | Shipped `V17` Module (Front) | Shipped `V17` Module (Rear, Mirrored Image) | Transmission Light (Backlit) |
| :---: | :---: | :---: | :---: |
| ![Listing Photo](assets/listing_photo.webp) | ![Front](assets/MP1584EN_front.webp) | ![Rear Mirrored](assets/MP1584EN_rear_mirrored.webp) | ![Transmission](assets/MP1584EN_front_transmission.webp) |

Because `18–35 µm` PCB copper is completely opaque to visible light while FR4 fiberglass transmits green light, backlighting the board immediately confirms:
* **2-Layer Construction:** No hidden internal copper layers exist; every opaque trace matches the front or rear surface.
* **4 Floating Decoy Components:** The following populated parts sit on isolated rectangular pads surrounded 360° by bare translucent fiberglass (zero traces, zero vias):
  * Upper horizontal `104` (`100 kΩ`) resistor (top-center)
  * Lower horizontal `104` (`100 kΩ`) resistor (below the upper `104`)
  * Vertical `104` (`100 kΩ`) resistor (right of the IC)
  * Small horizontal MLCC directly above the `4R7` inductor
  * *(Plus an unpopulated 2-pad footprint at top-right, also completely floating.)*
* **Experimental Confirmation:** Desoldering three of the four decoy parts (leaving only one tight-clearance resistor) produced zero change in regulation, efficiency, or stability.

> **Why populate free components on a €0.50 board?** Buyers routinely count the `104` resistors around the SOIC-8 to spot fake `MP1584EN` modules. On a high-speed pick-and-place line, populating four dummy passives costs `< €0.005` per board—far cheaper than counterfeit disputes—while letting the factory use a cheaper domestic internally compensated synchronous die (no external `COMP`, `FREQ`, or freewheeling diode required) under a high-demand `MP1584EN` SKU.

---

## 2. Reverse-Engineered Pinout, Schematic & Candidate Die

![Reverse-Engineered Schematic of Remarked V17 MP1584EN Clone](assets/mp1584en_v17_clone_schematic.svg)

The editable KiCad 8 schematic is included in [`schematics/mp1584en_v17_clone.kicad_sch`](schematics/mp1584en_v17_clone.kicad_sch).

Using standard **counter-clockwise SOIC-8 numbering** from the white Pin-1 index dot at the bottom-left of the IC (front view), verified by DMM continuity and visual trace inspection:

| Pin | Shipped `V17` Clone (`F4897057 / MPSF50`) | Genuine `MP1584EN` Datasheet | Traced Connections on `V17` PCB |
| :---: | :--- | :--- | :--- |
| **1** | **`BST`** (Bootstrap) | `SW` | Thin trace up-left to right pad of `C_bst` |
| **2** | **`VIN`** (Input Supply) | `EN` | `2×2` via cluster → wide rear trace to `IN+`, `C_in`, and **`SS34` Cathode** |
| **3** | **`SW`** (Switch Node) | `COMP` | **Bridged under IC to Pin 8**, routed to `4R7` (`4.7 µH`) inductor & `C_bst` |
| **4** | **`GND`** | `FB` | Direct pour to `IN−` / `OUT−` ground plane & **`SS34` Anode** |
| **5** | **`FB`** (`0.922 V` ref) | `GND` | Right pads of `513` (`51 kΩ`) `||` `C_ff`, top trace to trimpot |
| **6** | **`NC`** *(used as `OUT+` bridge)* | `FREQ` | Left pads of `513` (`51 kΩ`) `||` `C_ff`, 2 vias → rear `OUT+` pour |
| **7** | **`EN`** (Enable) | `VIN` | Via → horizontal rear trace → `050` resistor → `IN+` |
| **8** | **`NC`** *(bridged to `SW`)* | `BST` | Bridged under IC to Pin 3 (`SW`) → `4R7` inductor |

### Notes on the Die & Repurposed `SS34`
* **`SS34` Wiring:** Confirmed by DMM continuity: **Anode → `GND` (`IN−`)**, **Cathode → `IN+` (`Pin 2`)**. It is *not* connected to the `4R7` switch node; it acts solely as an input reverse-polarity crowbar diode and sits idle in normal forward operation.
* **Unidentified Synchronous Controller (`RY3834` Pinout Match):** The pinout (`1:BST`, `2:VIN`, `3:SW`, `4:GND`, `5:FB @ 0.925 V`, `6:NC`, `7:EN`, `8:NC`), synchronous internal low-side MOSFET, internal compensation/soft-start, and PFM-to-`~500 kHz` PWM behavior closely match the **`RY3834`** (`ESOP-8`, `3 A`, `500 kHz`, `V_FB = 0.925 V`). However, because this module operated cleanly under active `2.78 W` switching at **`23.32 V`** and no-load at **`24.75 V`** (and third-party reports note `28 V` survival), the actual silicon is likely either a **`24–28 V`-rated sibling die** sharing the same pinout or a die with substantial breakdown headroom above `RY3834`'s `18 V` operating / `21 V` abs max rating. True destructive $V_{\text{IN(max)}}$ and onboard `C_in` voltage rating remain untested.

### Feedback Divider Values
* **`R_top` (`513`):** `51.0 kΩ` nominal (**`51.29 kΩ`** effective measured on Unit #1), paralleled with a small feedforward capacitor (`C_ff`).
* **`R_bot` (trimpot):** Connected between `Pin 5 (FB)` and `GND`.
* **Transfer Function:**
  $$V_{\text{OUT}} = V_{\text{FB}}\left(1 + \frac{R_{\text{top}}}{R_{\text{bot}}}\right), \quad V_{\text{FB}} = 0.922\,\text{V}\text{ (measured on pins)}$$

---

## 3. Bench Characterization

### 3.1 Efficiency Across Input Voltage, Output Voltage & Load

![Bench Efficiency Characterization — 2-Panel Plot](assets/mp1584en_v17_efficiency_2panel.svg)

* **Reproducible Data & Script:** All raw DMM readings are archived in [`data/efficiency_measurements.csv`](data/efficiency_measurements.csv) and plotted by [`scripts/plot_efficiency_2panel.py`](scripts/plot_efficiency_2panel.py).
* **Tested Current Range & High-Current Caveat:** All bench tests were performed at low-to-moderate loads (**up to `~0.54 A` / `2.8 W`**), where the module ran cool with clean regulation and low dropout. Higher currents (`1–3 A` advertised rating) were **not** tested; given the compact `22 × 17 mm` PCB, small `4R7` inductor, and `4.19 µF` effective output capacitance, higher loads are likely to exhibit higher output ripple, significant heating, steeper voltage droop/dropout, and inductor saturation.
* **Test Setup & Measurement Uncertainty:** Measurements span **two units from the same `V17 / F4897057` batch** (Unit #1 soldered with the 5-pin `FB` mod; Unit #2 stock trimpot on unsoldered pressure-fit breadboard pins). Breadboard/contact resistance (`~0.5 Ω` on the `9.5 Ω` load), shunt/resistor tolerance, and DMM LSB quantization (`±10 mA` on the `20 A` shunt) dominate over DMM voltage precision. Plotted error bars show the **uncapped RSS of maximum systematic/quantization bounds** (`≈ ±1.73σ` GUM Type B).

### 3.2 UVLO & No-Load Quiescent Current ($I_Q$) Summary (`1.5–24.75 V`)

| $V_{\text{in}}$ | Load State | $V_{\text{out}}$ | $I_{\text{in}}$ | Standby Power | Controller State |
| :---: | :--- | :---: | :---: | :---: | :--- |
| **`1.5–3.0 V`** | Loaded | `0.00 V` | — | — | **UVLO OFF** |
| **`2.85 V`** | No load (`4.8 V` trim) | `< 0.2 V` | **`130 µA`** | `0.37 mW` | **UVLO OFF** (internal bias only) |
| **`2.96 V`** | No load (`4.8 V` trim) | `~181 mV` *(OC)* | **`164 µA`** | `0.49 mW` | **UVLO OFF** |
| **`4.25 V`** | No load (`4.8 V` trim) | `> 300 mV` *(0 V loaded)* | **`302 µA`** | `1.28 mW` | **UVLO OFF** (just below threshold) |
| **`4.58 V`** | `9.5 Ω` (`462 mA`) | **`4.39 V`** | `453 mA` | `2.08 W` | **ON** (active dropout, `D ≈ 98.5%`) |
| **`12.44 V`** | No load (`5.0 V` trim) | `5.00 V` | **`262 µA`** | `3.26 mW` | **ON** (PFM sleep) |
| **`22.72 V`** | No load (`5.0 V` trim) | `5.04 V` | **`335 µA`** | `7.61 mW` | **ON** (PFM sleep) |
| **`24.75 V`** | No load (`5.0 V` trim) | `5.02 V` | **`346 µA`** | `8.57 mW` | **ON** (PFM sleep; zero breakdown leakage) |

Rising UVLO is cleanly bracketed in **`4.25 V < V_UVLO(rise) ≤ 4.58 V`**, and no-load quiescent current rises by only `+84 µA` across `12.44 → 24.75 V`, confirming zero avalanche breakdown leakage up to `24.75 V`.

---

## 4. Oscilloscope Waveforms (`SW` Node & `AC V_out` Ripple)

![Owon VDS1022I Scope Summary](assets/mp1584en_v17_scope_summary.svg)

* **Raw Captures & Script:** Original OWON VDS1022I CSV captures are stored in [`data/scope/`](data/scope/) and plotted by [`scripts/plot_scope_summary.py`](scripts/plot_scope_summary.py).

| Parameter | `R_load = 100 Ω` (`47.8 mA`) | `R_load = 10 Ω` (`455 mA`) | Engineering Takeaway |
| :--- | :---: | :---: | :--- |
| $V_{\text{in}} \to V_{\text{out}}$ | `12.44 V → 4.78 V` | `12.39 V → 4.55 V` | Clean regulation |
| **Switching Frequency ($f_{\text{sw}}$)** | **`90.9 kHz`** (`T = 11.01 µs`) | **`325.1 kHz`** (`T = 3.08 µs`) | True PFM/DCM frequency scaling (approaches `~500 kHz` CCM above `~0.6–0.7 A`) |
| **High-Side On-Time ($t_{\text{on}}$)** | **`495 ns`** (`I_pk = 0.81 A`) | **`816 ns`** (`I_pk = 1.36 A`) | Jitter-free pulses (`< 15 ns` spread) |
| **Low-Side Sync Conduction ($t_{\text{LS}}$)** | **`800 ns`** *(theory: `793 ns`)* | **`1357 ns`** *(theory: `1406 ns`)* | `< 1–3.5%` match to ideal DCM $t_{\text{LS}} = t_{\text{on}}(V_{\text{in}}-V_{\text{out}})/V_{\text{out}}$ |
| **Low-Side `SW` Valley Voltage** | **`+0.08 V`** | **`−0.08 V`** | **Direct proof of synchronous internal LS MOSFET** (`~0 V`, *not* `−0.4 V` Schottky; $R_{\text{DS(on),LS}} \approx 100\,\text{m}\Omega$) |
| **DCM Inductor Ringing** | `5.49 MHz` around `4.78 V` | `~5.5 MHz` around `4.55 V` | Clean zero-current turn-off ringing ($C_{\text{sw}} \approx 179\,\text{pF}$ with `4.7 µH`) |
| **Output Ripple (`AC V_out`)** | **`127 mVpp`** (`33.1 mVrms`) | **`166 mVpp`** (`51.8 mVrms`) | Periodic, zero sub-harmonic instability |

### Why Raw Ripple Is `127–166 mVpp` (Not `< 30 mV`)
From the linear PFM discharge slope between pulses at `100 Ω` (`-11.42 mV/µs` at `47.8 mA`), the effective DC-biased output capacitance of the stock onboard MLCC is only:
$$C_{\text{out,eff}}(4.78\,\text{V}) = \frac{47.8\,\text{mA}}{11.42\,\text{mV}/\mu\text{s}} = \mathbf{4.19\,\mu\text{F}}$$
Adding an external `22–100 µF` low-ESR capacitor across `OUT+` / `GND` drops the output ripple well below `20–30 mVpp`.

---

## 5. Dropout, Quirks & Mechanical Notes

* **Maximum Duty Cycle ($D_{\max}$):** **`98.55%`** (`12.26 V / 12.44 V` unloaded), vs. `~90–93%` on a genuine `MP1584EN`.
* **Pass-Path Resistance ($R_{\text{DS(on)}} + R_{\text{DCR}}$):** **`~0.22 Ω`** at `12 V` (`~0.27 Ω` at `4.58 V` gate drive), verified at **`190 mV` dropout @ `4.58 V` in / `462 mA` out** (vs. `450–600 mV` on a genuine `MP1584EN`).
* **Unloaded Open-`R_bot` Creep:** Removing the trimpot (`R_bot = ∞`) removes the normal `~75 µA` feedback-divider bleed. With only a `10 MΩ` DMM (`0.5 µA`) on `OUT+`, high-side switch leakage / refresh pulses slowly charge `C_out` past `5 V`. Adding a `100 Ω` load (or a `1 kΩ` bleed resistor) immediately clamps `V_out` cleanly to **`0.922 V`** (fail-low).
* **Non-`2.54 mm` Across-Board Hole Pitch:** Each corner pair (`IN+`/`IN+`, `OUT+`/`OUT+`, etc.) is spaced at `2.54 mm`, but the across-board X/Y distance between opposite corners is metric (`19 mm × 13.5 mm`). Use individual header pins rather than rigid dual-row headers when mounting on `2.54 mm` perfboard.

---

## 6. Recommended Modification: Clean 5-Pin External `FB` Breakout

The stock single-turn SMD trimpot becomes hypersensitive above `11 V` (`~2.6 mV/Ω` at `12 V`) and is prone to vibration failure. Because each power rail has two redundant through-holes, you can repurpose the **top-left (outermost) `+OUT` hole** as a dedicated `FB` pin:

<p align="center">
  <img src="assets/FB_breakout_mod.webp" alt="5-Pin External FB Breakout Modification" width="420">
</p>

1. **Desolder the SMD trimpot.** *(Note: the 3 floating decoy resistors and the decoy capacitor were also removed on the modified board shown above; this is optional and has no effect on operation.)*
2. **Isolate the top-left `+OUT` pad (front side only):** Cut a single straight trench between the upper and lower `+OUT` pads on the front side of the PCB (red arrow above)—the two pads are already disconnected on the rear side. Verify `OL` (`> 10 MΩ`) between the upper and lower `+OUT` holes while the lower `+OUT` hole retains `0.0 Ω` continuity to `4R7` and `C_out`.
3. **Jumper `FB`:** Solder a short wire from the `FB` pad (non-`GND` ex-trimpot pad or Pin-5 side of `513`) to the isolated top-left hole (red dotted line above).

### Verified External `FB` Configurations (`R_top = 51.29 kΩ`, `V_FB = 0.922 V`)
* **Fixed + RC-PWM Dynamic Control (e.g., MPPT / MCU Trim):**
  * `R_bot = 12.09 kΩ` (`FB → GND`) + `R_fb1 = 68 kΩ` → `C_flt = 1 µF` → `R_pwm1 = 22 kΩ` → `3.3 V` MCU PWM.
  * Bench-verified output: **`5.357 V`** (`0%` / `GND`), **`4.812 V`** (Hi-Z / MCU reset default), **`3.48 V`** (`3.154 V` input).
* **Wide-Range External Potentiometer Bench Supply (`0.92 V – 17.3 V`, Fail-Low):**
  * Wire a 3-terminal `10 kΩ` potentiometer with **Top → `OUT+`**, **Wiper → `FB`**, and **Bottom → `470 Ω` → `GND`** (or `680 Ω` for `0.92–12.3 V`, `1.0 kΩ` for `0.92–8.6 V`), plus a **`1 kΩ` bleed resistor** across `OUT+`/`GND`. If the wiper ever opens, the onboard `513` resistor still pulls `FB` to `OUT+`, failing safely low to `0.922 V`.