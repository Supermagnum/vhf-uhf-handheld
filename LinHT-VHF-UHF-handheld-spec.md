# LinHT VHF/UHF handheld – platform and enclosure spec

Status: draft, 12 December 2026. Dimensions are not fixed yet; this file records the locked decisions, the feature set and the candidate parts for the new aluminium enclosure.

---

## 1. Locked decisions

| Item | Decision | Reason |
|---|---|---|
| SoC | **NXP i.MX 93** (i.MX9352: 2× Cortex-A55 @ 1.7 GHz, Cortex-M33 @ 250 MHz, FPU, Ethos-U65 microNPU) | Lowest power in the current i.MX 9 range with this layout; the linht software already runs on it |
| Module | **CompuLab MCM-iMX93** (solder-down SMD SoM, as on LinHT) | Same boot images (`imx-boot-mcm-imx93-*`), same BSP, no software port |
| Not chosen: i.MX 93W | — | Its IW610 radio does Bluetooth **LE only**: no BR/EDR, so no HFP/HSP/A2DP headsets |
| Not chosen: i.MX 937 / 952 / 95 | — | More cores and a GPU (more current draw), and an eIQ Neutron NPU instead of Ethos-U (different model toolchain) |
| Keypad | **Grayhill 84LS-BB2-016-N** (16 keys, 4 × 4, IP67) | Sealed, snap domes, −55 to +85 °C, distributor-stocked |
| Case width | **85 mm** (provisional, set by the Grayhill 84LS-BB2-016-N keypad; revisit if a smaller sealed 16-key keypad is found) | 78.74 mm keypad + walls |
| Wall thickness | **5 mm** | CNC strength, seal land, PA heat path |
| Inside width | **75 mm** (85 − 2×5) | Keypad body behind the panel must be ≤ 75 mm — check the 84LS cut-out drawing; the 78.74 mm overall keypad only fits if the part behind the front panel is ≤ 75 mm |
| Main PCB | **100 × 74 mm** (0.5 mm clearance per side in the 75 mm inside width) | Board outline for the new enclosure; length/width may grow for the battery bay |
| Case length | Outside length = PCB length + 2 × 0.5 mm clearance + 2 × 5 mm walls (≥ **111 mm** for the current **100 mm** PCB) | Inside length ≥ PCB length + 1 mm; walls 5 mm each end |
| PCB corners | Radius ≥ case inside corner radius (board uses **2.5 mm** for now) | Avoid copper/edge clash with CNC fillet |
| Enclosure | CNC-machined aluminium, anodized, sealed | Heat sink for the PA, waterproof, EMI shield |
| Antennas | All external: main VHF/UHF, Bluetooth/Wi-Fi, GNSS | The metal chassis blocks internal antennas |
| Charger IC | **BQ25792** (as on LinHT), **2S** Li-ion/Li-Po | PROG sets 2S; pack nominal **7.4 V**, charge to **8.4 V** |

---

## 2. Radio modes

| Mode | Function |
|---|---|
| FM | TX and RX with pre-/de-emphasis, CTCSS and DCS, repeater shift, 1750 Hz tone |
| AM | RX |
| SSB | USB and LSB, TX and RX, adjustable audio filter |
| M17 | Voice and SMS, TX and RX; META text or live GNSS position; stream signing per M17 specification 2.2.0 (own transmissions signed with ECDSA, received signatures checked against a list of trusted public keys) |
| TETRA | TMO and DMO, voice and SDS, TX and RX (libtetra and the OpenACELP speech codec are in the image) |
| CARI | Radio as a remote SDR front-end: a CARI (Common Amateur Radio Interface) 2.1 slave streams raw I/Q to and from a master on the network, e.g. a PC over USB. RX 356–512 MHz at 125, 250 or 500 kS/s; TX 420–450 MHz at 125 kS/s; formats CF32, CS16 or CS8. The radio applies its own calibration and flattens the SX1255's frequency response, so the master gets what is on the air. Started from the CARI entry of the main menu |
| 64QAM demo | Transmission at 2 Mbps |
| FART | Fast Amateur Radio Transport: experimental IP packet network, GMSK to 256-QAM, in 25 kHz and about 110 kHz wide channels. Tested over a 162 km link between two Rev C units in November 2026 (see *TCP/IP over the air with LinHT*). Code not published yet |

Later candidates: FreeDV, APRS, others.

**Band limitation:** the LinHT RF hardware (SX1255) is UHF only. VHF needs added hardware and VHF filters, which do not fit on the current PCB. This is the main reason for the new enclosure (see section 7).

---

## 3. Software (from linht)

The radio boots straight into its main menu (`linht-menu`): radio modes, messages, GNSS, spectrum view, satellites, setup, system and power information, and calibration. The boot splash shows the station's callsign (the M17 source callsign from the settings) from the bootloader until the menu, with no white screen in between. From SoC reset to the menu takes about 5.7 s (December 2026); work on a faster boot continues.

### Transmit power levels

Each mode has its own power level, set in its settings window (FM SET, M17 SET, TETRA SET, or with the `*` key in SSB):

| Mode | Levels |
|---|---|
| FM, M17 | 0.1, 0.2, 0.5, 1, 2, 5 W (5 W gives about 4.5 W) |
| TETRA | 0.1, 0.2, 0.5, 1, 1.2 W average; adjacent channel power −53 to −56 dBc at every level |
| SSB | 0.2, 0.4, 1, 2, 2.5 W PEP |

TETRA and SSB stay in the PA's linear range with digital predistortion (DPD) per level. The levels were calibrated on one unit at 435 MHz and serve as defaults for all units; output varies by about 1 dB over 420–450 MHz.

### Calibration

The CAL screen measures the radio's own corrections with no test equipment: TX LO leakage, RX DC offset, reference frequency (from a DVB-T signal), PA DPD (needs a dummy load; this also creates the power-level entries), and RX/TX IQ balance. Results are stored in `/usr/share/linht/settings.yaml` and `/var/lib/linht/factory/tx_cal.yaml`.

### System services (images v0.2.0 and later)

- **linht-chargerd** – battery charger daemon. Learns the pack capacity, estimates remaining runtime, publishes battery status on D-Bus (`org.m17project.linht.Charger1`). Config: `/etc/linht/chargerd.conf`.
- **linht-gnssd** – GNSS receiver daemon with a D-Bus API. Supplies position and time and can set the clock from a satellite fix. The receiver is switched on/off in the menu (Setup, GNSS). gpsd reads its NMEA feed.
- **linht-menu** – main menu, started at boot. Runs the mode programs (`linht-analog` for FM, AM and SSB, `linht-m17`, `linht-tetra`), the CARI slave (`linht-cari`) and calibration (`linht-cal`).
- Hardware watchdog fed by systemd (30 s); system clock set at boot from the battery-backed RTC.

### Software impact of new hardware

- **Display:** `linht-menu` is drawn for the C62 donor display. A panel with another resolution or controller needs UI and driver work. Pick the panel early.
- **Keypad:** Grayhill 84LS-BB2-016-N, 16 keys (4 × 4 matrix, 0–9, *, #, A–D); the key codes must be mapped to what `linht-menu` expects.
- **Bluetooth:** BlueZ plus the NXP firmware for IW612; route SCO/LE Audio voice into the mode programs.

---

## 4. Bluetooth / Wi-Fi

The MCM-iMX93 has no wireless on the module, so a radio module goes on the carrier board.

**Candidate: Murata Type 2EL (LBES5PL2EL), NXP IW612**
- Wi-Fi 6 (2.4/5 GHz), Bluetooth 5.4 **BR/EDR + LE**, 802.15.4.
- Interfaces: SDIO 3.0 for Wi-Fi; 4-wire UART + PCM for Bluetooth.
- NXP lists for the IW612: A2DP source/sink, AVRCP, HFP, SPP, SCO/eSCO, wideband speech (PCM WBS) and LE Audio (unicast and broadcast).
- Same chip family as NXP's FRDM-IMX93 board, so the NXP Linux driver and firmware already support it on i.MX 93.
- Evaluation board: Embedded Artists 2EL M.2, EAR00464 (u.FL antenna version).

Profiles to support: HFP/HSP (headset voice), A2DP + AVRCP, SPP (CAT/KISS-TNC style serial), BLE GATT, LE Audio.

**Antenna chain (LBES5PL2EL → outside):**

| Item | Part number | Notes |
|---|---|---|
| PCB connector | **Hirose U.FL-R-SMT-1(10)** | U.FL receptacle, 50 Ω, DC–6 GHz, SMT, mated height max 2.5 mm; LCSC C88373 (stocked for PCB assembly) |
| Pigtail + bulkhead | **Molex ASMG010YD113S11** | I-PEX MHF I (U.FL compatible) → RP-SMA female, rear-mount bulkhead with O-ring, IP67, 100 mm, 1.13 mm cable (50 / 150 / 200 mm versions: ASMG005… / ASMG015… / ASMG020…) |
| External antenna, IP67 | **Taoglas GW.53.A151** | Dual-band 2.4 / 5.1–5.85 GHz dipole, RP-SMA male, straight, IP67, gain 4.03 / 6.51 dBi |
| External antenna, compact | **TE Connectivity 001-0012** | Dual-band stubby, RP-SMA, 2 dBi; IP rating not stated – check datasheet |

- **Antenna count:** use the module's shared Wi-Fi + Bluetooth antenna port (one U.FL, one RP-SMA). The 2EL can also run a dedicated BT/802.15.4 antenna; that would need a second identical chain. Take the RF pin assignment from the Type 2EL datasheet / unified design guide.
- **Feed line:** 50 Ω grounded coplanar line from the module RF pad to the U.FL, as short as possible, with the pi-matching footprint from Murata's hardware application note.
- **Radio approval:** Murata's radio-law reference uses a trace antenna of 3.6 dBi (2.4 GHz) / 4.6 dBi (5 GHz). The GW.53.A151 exceeds that at 5 GHz (6.51 dBi); either limit Wi-Fi TX power on 5 GHz, use 2.4 GHz only, or use the lower-gain TE 001-0012.

---

## 5. Enclosure

- **Material:** 6061 aluminium, CNC-machined. PCBWay offers CNC milling (3-, 4- and 5-axis) with anodizing, hard anodizing and bead blast.
- **Outside width:** **85 mm** (provisional; set by the Grayhill 84LS-BB2-016-N).
- **Wall thickness:** **5 mm** → **75 mm** inside width.
- **Main PCB:** **100 × 74 mm** (0.5 mm clearance each side in the 75 mm inside width). Current Edge.Cuts length is **100 mm**.
- **Chassis length:** outside length = PCB length + 2 × 0.5 mm clearance + 2 × 5 mm walls. For the current 100 mm PCB that is **≥ 111 mm** outside (inside ≥ **101 mm**). If the PCB length changes, recompute with the same formula.
- **PCB corners:** radius at least equal to the case inside corner radius (**2.5 mm** on the board until the CNC tool and fillet are fixed).
- **Keypad fit:** the Grayhill 84LS is about **78.74 mm** wide overall. It only fits this case if the portion behind the front panel is **≤ 75 mm** — confirm against Grayhill’s 84LS cut-out / mounting drawing before locking the panel machining.

### Why the chassis is this size

- The case is large because it uses a commercially available screen (Newhaven NHD-2.4-240320AF-CSXP) and keypad (Grayhill 84LS), not the Retevis C62 donor display and keypad that LinHT uses.
- The dual-band RF band-switching method taken from the SDR-repeater module does not fit on the existing LinHT board, so the main PCB has been enlarged (100 × 74 mm outline).
- A better RF switching method may exist, and also a better keypad, chassis and screen, if a suitable factory can be persuaded to manufacture a dual-band version with Bluetooth and Wi-Fi.
- **Battery bay:** pack sits in the enclosure depth or in length beyond the PCB; the PCB outline may be adjusted (outline only) to leave room. See section 6.9 for pack candidates that match the LinHT **2S / BQ25792** charger and **BT-003E** spring contacts (or a short pigtail to that connector).
- **Sealing:** O-ring groove between the two shells; every opening is sealed (table below).
- **Pressure vent:** a GORE adhesive vent (VE series) so temperature and altitude changes do not stress the seals.
- **Grounding:** mask the anodizing where the PCB ground, the SMA flanges and the gasket contact the chassis. Anodizing is an insulator.
- **Thermal:** thermal pad from the PA area to the chassis wall.
- **Design tool:** FreeCAD; export STEP for PCBWay.

### Openings and how each is sealed

| Opening | Sealing |
|---|---|
| Main antenna (SMA female, top) | O-ring bulkhead |
| BT/Wi-Fi (RP-SMA) | IP67 bulkhead with O-ring |
| GNSS (SMA female) | IP67 bulkhead with O-ring |
| USB-C in a recessed pocket | IP67 receptacle with gasket + tethered silicone plug |
| Speaker-mic jacks (K1) | IP-rated jacks + rubber cover |
| Speaker grille | IP67 speaker + acoustic mesh |
| Microphone port | IP57 MEMS mic + acoustic membrane |
| Volume encoder | IP68 encoder, nut + O-ring |
| Display window | Cover glass bonded with PSA/gasket |
| Keypad | Grayhill 84LS sealed keypad, front-panel mounted, O-ring/gasket to the panel |

---

## 6. Parts (candidates, all distributor-stocked → usable for PCBWay assembly)

### 6.1 USB in a recessed pocket

- **Receptacle: GCT USB4720-03-A** – USB 2.0 Type-C, 16 pins, horizontal mid-mount, IP67, pre-fitted LIM gasket (survives reflow). Full CC/D+/D− pins: supports charging, device mode (CARI/RNDIS to a PC) and host mode (Nitrokey).
  - Alternative: **GCT USB4730-GF-A-KIT** (top-mount, gasket USBTJ-04 fitted after soldering).
  - **Do not use USB4715 / USB4736 / USB4750**: they are 6-pin power-only (no data).
- **Role switching:** add a Type-C CC controller (dual-role) so the port can be host for a dongle and device for a PC. Pick one supported by the mainline `typec` drivers.
- **Pocket:** the receptacle sits at the bottom of a pocket machined into the end face, so the plug shell and the solder joints never take side loads.
  - The **Nitrokey 3C NFC** is about 40 mm long including the plug and 1.9 cm wide (Nitrokey support). A pocket that hides the dongle completely therefore needs about 21 × 42 mm of floor area plus clearance. A shallow pocket (about 8–10 mm deep) protects only the plug part.
  - Leave room for common cable overmolds (the USB-C spec's recommended maximum overmold is about 12.35 × 6.5 mm; check against the cables you use).
  - Close with a tethered silicone plug when not in use.
- Earlier wish noted: a USB-A receptacle for USB-A tokens (Nitrokey 3A). Decide whether USB-C alone is enough (section 9).

### 6.2 Colour display

- **Newhaven NHD-2.4-240320AF-CSXP** – 2.4", 240 × 320, IPS, 1,200 nit (sunlight readable), ST7789VI, 3-wire SPI or 8/16-bit 8080 parallel.
  - Outline 42.8 × 59.91 × 2.55 mm, viewing area 38.32 × 50.56 mm.
  - 40-pin FFC, 0.5 mm pitch. Mating: 40-pin 0.5 mm bottom-contact ZIF, e.g. Hirose FH12-40S-0.5SH(55) or Molex 54132-4062 (Newhaven datasheet). FFC gold fingers face the PCB.
  - Pinout (Newhaven Rev2B): 1 GND; 2–5 NC; 6 SDO; 7 VDD; 8 VDDI; 9 SDA; 10 CSX; 11 SCL (3/4-wire SPI) / DCX (parallel); 12 DCX (4-wire SPI) / WRX (parallel); 13 RDX; 14–29 DB0–DB15; 30 RESX; 31–33 IM0–IM2; 34–37 LED-K1–K4; 38 LED-A; 39 GND; 40 TE.
  - Operating −20 to +70 °C. LCD response slows in the cold, which matters for north European winters.
  - Check that the 9-bit 3-wire SPI mode works with the i.MX 93 LPSPI under the Linux MIPI-DBI driver. If not, use the 8080 parallel mode or choose a DSI panel. The MCM-iMX93 offers MIPI-DSI, LVDS and parallel RGB.
- A larger panel (2.8–3.5") is possible if the case grows. Same rule: FFC/ZIF connector, IPS, ≥ 800 nit.

### 6.3 Keypad – LOCKED: Grayhill 84LS-BB2-016-N

- 16 keys, 4 × 4 matrix output, telephone format with A–D legends, white on black.
- Sealed silicone rubber (IP67), snap-dome contacts (audible, tactile), shielded, 3,000,000 operations per key, −55 to +85 °C.
- 19.05 mm (0.750") key pitch → keypad about 78.74 mm square; 5.3 mm depth behind the panel.
- Front panel mount, termination by pin header (2.54 mm).
- **Enclosure consequence:** case width set to **85 mm** (provisional, until a smaller keypad is found); machine the panel cut-out and mounting to Grayhill's 84LS drawing.
- **Sealing:** the keypad seals to the front panel with an O-ring/gasket; machine the matching seal face in the panel.
- **Connection:** 2.54 mm socket on a short ribbon/cable to a latching header on the main board (8 matrix lines, plus the shield terminal to chassis/GND; take the pinout from the 84LS datasheet).
- PTT and any side keys are separate switches, not part of the keypad.

### 6.4 Microphone (internal)

- **Infineon IM72D128V01** – digital PDM MEMS microphone, **IP57 at component level**, bottom port, 72 dB(A) SNR, 128 dBSPL AOP, 4.00 × 3.00 × 1.20 mm, 980 µA.
- Smaller alternative: Infineon IM66D130M (IP57, 3.0 × 2.0 mm, 510 µA).
- Connects to the i.MX 93 PDM interface (MICFIL).
- Put an acoustic membrane (ePTFE) between the case hole and the mic port, sealed with a gasket.

### 6.5 Speaker-mic jack (Kenwood K1 style: 2.5 mm + 3.5 mm)

- 2.5 mm: **Same Sky SJ3-25014A-X7** (panel mount, 3 conductors, 1 switch, IPX7).
- 3.5 mm: Same Sky **SJ1-353x** series (IP67, right angle, threaded bushing with nut) or **SJ-3551B-MSMT-TR-67** (IP67, mid-mount SMT, 1 switch).
- **Check:** the two jack centres must match the K1 plug spacing, and the panel nuts must fit side by side at that spacing. Measure a real K1 speaker-mic plug before fixing the layout.
- Add a rubber cover (screwed) over both jacks.
- Needs an analogue codec with mic bias, PTT sense and speaker/headphone out. Keep the LinHT Rev C audio chain if it has these; otherwise add a codec on the SAI bus.

### 6.6 Loudspeaker

- **Same Sky CES-434313-28PM-67** – enclosed, 8 Ω, 2 W, top port, 106 dB, IP67. Enclosed, so it needs no separate acoustic chamber in the case.
- Alternatives:
  - Visaton K 36 WP (36 mm, 8 Ω, 1 W nominal / 2 W max, waterproof, 6 mm deep)
  - Taoglas SPKM.36.8.B (36 mm, IP67)
- **Connector:** latching 2-pin wire-to-board, JST GH (1.25 mm), on the main PCB.
- **Amplifier:** I2S class-D mono amp on the SAI bus (e.g. MAX98357A class), or the codec's speaker driver.

### 6.7 Volume knob

- **Elma E33**, IP68, mechanical incremental encoder with push button, threaded M7 × 0.75 bushing with nut, THT or SMT, vertical or horizontal mount, 16 detents.
  - Push = mute/power or menu.
  - The nut plus an O-ring seals the panel hole.
- Optional second E33 as a channel knob, if the top has room.
- Connection: on the main PCB, or on a small top board with a 6-pin JST GH lead.
- Cheaper but not sealed: Bourns PEC11R (IP44); it needs its own shaft seal.

### 6.8 Antenna feed-throughs

| Port | Connector | Part |
|---|---|---|
| Main VHF/UHF | SMA female, top (handheld standard) | Bulkhead with O-ring; RF board-side choice depends on the PA/filter board |
| Bluetooth / Wi-Fi | RP-SMA female | Hirose U.FL-R-SMT-1(10) on PCB → Molex ASMG010YD113S11 → Taoglas GW.53.A151 / TE 001-0012 (see section 4) |
| GNSS | SMA female | Taoglas CAB.0252 (MHF I/U.FL → SMA(F) bulkhead straight, O-ring, 150 mm, 1.37 mm cable) or Taoglas CAB.01029 (waterproof, 250 mm) |

- **GNSS antenna:** active L1 (or L1/L5) antenna on SMA. The board needs a bias-tee with current limiting, so an antenna that shorts DC cannot damage the supply.
- **Placement:** keep the GNSS and main SMA ports far apart, and mark them, so a GNSS antenna does not end up on the 5 W port.

### 6.9 Battery pack (candidates for the new enclosure)

LinHT charger path: **BQ25792RQMR**, PROG set for **2S** (nominal **7.4 V**, charge **8.4 V**). Board connector **J2** is **JBL BT-003E** (3-way spring contact, 4.1 mm pitch SMT) — same style as the Retevis C62 pack contacts. `linht-chargerd` learns pack capacity over D-Bus; any 2S pack with PCM and enough continuous current for 5 W TX peaks is electrically in family.

Fit limit for an internal pack: stay under the **75 mm** inside width (prefer ≤ **70 mm** for foam/tolerances). Depth and length of the case are still open; favour flat pouch packs for a thin rear bay behind/beside the 100 × 74 mm PCB.

| Candidate | Voltage / capacity | Size (T × W × L) | Connector | Notes |
|---|---|---|---|---|
| **Retevis C62 OEM pack** | 7.4 V / **2000 mAh** | Slide-on C62 shell (measure sample; radio body ~58 × 35 × 121 mm with pack) | Spring contacts → **BT-003E** on PCB | Keeps LinHT mechanical/electrical interface; not IP-sealed; confirm whether the C62 shell is reused or only the cell block |
| **LP326080** (LiPol / similar) | 7.4 V 2S / **2000 mAh** (14.8 Wh), PCM | **6.8 × 61 × 82 mm** | Leads + **JST PHR-2** (70 mm) | Fits width; needs a short pigtail or adapter to BT-003E / solder pads |
| **ZERNE 523979-2S** | 7.4 V / **2000 mAh** | **11 × 41 × 83 mm** | Leads (order connector) | Narrow; good for a side or rear pocket |
| **ZERNE 623879-2S** | 7.4 V / **2000 mAh** | **13 × 49 × 83 mm** | Leads (order connector) | Still under 75 mm width |
| **ZERNE 683982-2S** | 7.4 V / **2800 mAh** | **15 × 41 × 86 mm** | Leads (order connector) | Higher capacity option |
| **LP713580** (LiPol / similar) | 7.4 V 2S / **2500 mAh** (18.5 Wh), PCM | ~**7.1 × 35 × 80 mm** (confirm datasheet) | Leads 40 mm | Compact 2S pouch |
| **PHILLEQU / generic 2S 18650 pack** | 7.4 V / **2000 mAh** | **~19 × 36.5 × 68 mm** | Often SM-2P / barrel — **re-terminate** | Easy to buy; must rewire to BT-003E and verify PCM current for TX |

**Requirements for any pack:** 2S Li-ion/Li-Po with PCM (over-charge / over-discharge / over-current); continuous discharge ≥ radio TX current (C62-class TX ~1.6 A; design for ≥ **3 A** continuous with margin); charge current compatible with BQ25792 settings; polarity and middle contact of BT-003E must match the C62/LinHT wiring (measure a C62 pack before customising).

**Not suitable without redesign:** 1S (3.7 V) packs; 3S+ packs; packs wider than ~70–75 mm; packs without PCM.

---

## 7. VHF

- The LinHT SKY13330 / single-GRF5604 antenna path has been **replaced** by the SDR-repeater Design C RF sheets in `hardware/rf-path/`: four PE42820 switches (refs +200 → U205–U208), dual GRF5604 PAs (U201 UHF, U202 VHF), VHF elliptic LPF, UHF LFCN-490+, and antenna/coupler sheet. Control bridges: `RF_BAND_SEL`↔`BAND_SEL`, `RF_SW_CTRL`↔`TR_SW`, `RF_PA_ENABLE`↔`RF_PA_ENABLE_UHF`/`_VHF`.
- Heimdall X1 / HT13G-M and the PE4312 DSA chain stay on `rf.kicad_sch`, joined through global nets `RF_OUT` / `RF_IN`.
- Reserve chassis heat path for the PA area. Power levels and DPD for VHF need their own calibration entries (today's LinHT levels are calibrated at 435 MHz).

---

## 8. Connectors summary

| Link | Connector |
|---|---|
| Display ↔ main | 40-pin 0.5 mm bottom-contact FFC/ZIF (Newhaven NHD-2.4-240320AF-CSXP; Hirose FH12-40S-0.5SH(55) / Molex 54132-4062) |
| Keypad (Grayhill 84LS-BB2-016-N) ↔ main | 2.54 mm pin header on keypad → socket + short cable → latching header on main board (8 matrix lines + shield) |
| Speaker ↔ main | JST GH 2-pin, latching |
| Encoder (if off-board) ↔ main | JST GH 6-pin |
| Microphone | On main PCB |
| BT / Wi-Fi antenna | Hirose U.FL-R-SMT-1(10) → Molex ASMG010YD113S11 (RP-SMA F, IP67) → Taoglas GW.53.A151 or TE 001-0012 |
| GNSS antenna | U.FL on PCB → IP67 SMA bulkhead pigtail (Taoglas CAB.0252) |
| USB | GCT USB4720 on main PCB edge, inside the pocket |

---

## 9. Open decisions

1. Overall dimensions: width fixed at 85 mm for now (5 mm walls → 75 mm inside); length ≥ 111 mm outside for a 100 mm PCB; depth still depends on display, battery bay and VHF board. A smaller sealed 16-key keypad would allow a narrower case. Confirm 84LS behind-panel width ≤ 75 mm.
2. Display size and interface (2.4" SPI vs. larger DSI); UI resolution for `linht-menu`.
3. USB-C only, or an added USB-A for USB-A tokens; pocket depth (protect plug only vs. hide whole dongle).
4. Battery pack choice among section 6.9 candidates (C62 spring pack vs flat 2S pouch + pigtail to BT-003E); final bay depth; `linht-chargerd` capacity learning for the chosen pack.
5. Audio chain: reuse LinHT Rev C audio, or new codec + PDM mic + I2S amp.
6. Second knob (channel) yes/no.
8. Dual GRF5604 VHF/UHF PA split vs shared PA; VHF input/output match values.
9. Wi-Fi use (5 GHz) or Bluetooth only; antenna type for RP-SMA port.

---

## 10. Sources

- LinHT hardware (M17 Project): https://gh.r-mj.com/M17-Project/LinHT-hw
- MCM-iMX93 overview: https://linuxgizmos.com/compulabs-mcm-imx93-affordable-smd-system-on-module-with-flexible-connectivity-and-nxp-i-mx-93-soc/
- i.MX 93W fact sheet: https://www.nxp.com/docs/en/fact-sheet/IMX93WFS.pdf
- NXP Wi-Fi/BT feature tables (IW610 vs IW612): https://mcuxpresso.nxp.com/mcuxsdk/latest/html/middleware/wireless/WiFi-Bluetooth-802.15.4/topics/bluetooth_radio.html
- i.MX 937: https://www.cnx-software.com/2026/03/11/nxp-i-mx-937-cost-effective-cortex-a55-m7-m33-mpu-is-a-drop-in-replacement-for-nxp-i-mx-95-soc-family/
- Murata Type 2EL: https://www.murata.com/en-sg/products/connectivitymodule/wi-fi-bluetooth/overview/lineup/type2el
- Embedded Artists 2EL M.2 (EAR00464): https://static.chipdip.ru/lib/773/DOC030773691.pdf
- FRDM-IMX93 with IW612: https://www.nxp.com/company/about-nxp/smarter-world-blog/BL-FRDM-IMX93-DEVELOPMENT-BOARD-LAUNCHES-ON-BOARD
- GCT USB4720/USB4730: https://www.digikey.co.uk/en/product-highlight/g/gct/usb4720-and-usb4730-ip67-usb-type-c-connectors-for-usb-2-0
- GCT USB4715 (power only): https://www.digikey.ca/en/products/detail/gct/USB4715-GF-A/16669072
- Nitrokey 3C NFC size: https://support.nitrokey.com/t/physical-dimensions-of-nitrokey-3c-nfc/6377
- Newhaven NHD-2.4-240320AF-CSXP: https://newhavendisplay.com/2-4-inch-high-brightness-ips-tft-without-touchscreen
- Infineon IM72D128V01: https://www.infineon.com/content/dam/infineon/row/public/documents/24/45/infineon-mems-im72d128v01-productbrief-en.pdf
- Same Sky waterproof jacks: https://www.sameskydevices.com/waterproof-audio-jacks and https://www.cui.com/waterproof-audio-jacks
- Same Sky IP67 speakers: https://www.digikey.com/en/product-highlight/c/cui-devices/ip67-rated-enclosed-speaker
- Elma E33 encoder: https://onlinecomponents.com/upload/globalresourcefiles/elma - e33.pdf
- Molex ASMG RP-SMA pigtails: https://docs.rs-online.com/1a6f/A700000015827842.pdf
- Hirose U.FL-R-SMT-1(10): https://jlcpcb.com/partdetail/HRS_Hirose-U_FL_R_SMT_1_10/C88373
- Taoglas GW.53.A151: https://www.digikey.com.br/en/products/detail/taoglas-limited/GW-53-A151/22470045
- TE 001-0012: https://uk.rs-online.com/web/p/wifi-antennas/2097241
- Murata Type 2EL antenna report (FCC): https://fcc.report/FCC-ID/VPYLBES5PL2EL/6440564.pdf
- Taoglas CAB.0252: https://www.taoglas.com/product/cab-0252-i-pex-mhf-i-u-fl-to-150mm-o1-37-to-smafbulkhead-straight-with-o-ring
- Grayhill 84LS datasheet: https://www.grayhill.com/wp-content/uploads/media/84ls-datasheet.pdf
- Grayhill 84LS-BB2-016-N: https://www.digikey.co.uk/en/products/detail/grayhill-inc/84LS-BB2-016-N/770115
- Storm 70160103: https://www.digikey.com/en/products/detail/storm-interface/70160103/151485
- Multicomp MCAK1604NSSBWPMM: https://uk.farnell.com/multicomp/mcak1604nssbwpmm/keypad-metal-ip67-4x4/dp/1182221
- C&K KSC series: https://ro.mouser.com/ck-ksc-tact-switches and https://www.littelfuse.com/products/switches/tactile-switches/ksc11
- Snaptron dome design guide: https://storage.googleapis.com/m.storage.refocus.store/manuals/nisi/nisi-athena-14mm-t24.pdf
- GORE adhesive vents: https://www.gore.com/products/venting/adhesive-vents
- PCBWay CNC: https://pcbway.com/rapid-prototyping/cnc-machining/cnc-milling.html

- BQ25792 1–4 cell charger (LinHT power sheet): https://www.ti.com/product/BQ25792
- JBL BT-003E battery spring connector: https://www.jbl-ec.com/bt-003be-3-way-spring-battery-connector-4-1mm-pitch-smt-product/
- Retevis C62 7.4 V 2000 mAh pack (OEM reference): https://www.retevis.com/products/retevis-c62-5-w-long-range-uv-dual-band-ai-noise-reducation-business-radio-us
- Example 2S pouch packs (LP326080 etc.): https://www.lithium-polymer-akkus.de/category/akkus/2000mah/
- ZERNE walkie-talkie 2S pouch size table: https://www.zerne-battery.com/walkie-talkie.html

