# VHF/UHF handheld

Open hardware for a dual-band VHF/UHF Linux SDR handheld, derived from the LinHT (M17) platform. Goal: keep the CompuLab MCM-iMX93 software stack and move into a sealed aluminium enclosure with a VHF-capable RF path, Grayhill sealed keypad, and on-board Wi-Fi/Bluetooth.

This repository is early schematic and enclosure work. It is not a finished product and is not certified for transmission. Builders and operators are responsible for local regulations.

## Status

Draft platform and enclosure specification; KiCad project renamed from LinHT-hw and adjusted for the new board outline and schematic-only dual-band / Wi-Fi changes.

Please read the github issues for this repo.

The main PCB has **not been routed** yet. Treat `hardware/vhf-uhf-handheld.kicad_pcb` as an unrouted placeholder while the schematics are still changing.

Locked so far (see the [spec](LinHT-VHF-UHF-handheld-spec.md)):

| Item | Choice |
|---|---|
| SoM | CompuLab MCM-iMX93 (i.MX9352) |
| Main PCB | 100 × 74 mm, 2.5 mm corner radius |
| Enclosure | 85 mm outside width; outside length ≥ 111 mm (PCB length + 2×0.5 mm + 2×5 mm walls) |
| Keypad | Grayhill 84LS-BB2-016-N (16-key, IP67) |
| Display | Newhaven NHD-2.4-240320AF-CSXP (40-pin 0.5 mm FFC/ZIF) |
| Charger | BQ25792, 2S (7.4 V nominal / 8.4 V charge) |
| Battery | LP713580 2S 7.4 V 2500 mAh (7.1 × 35.0 × 80.0 mm) |
| RFIC direction | [Heimdall](https://github.com/Supermagnum/heimdall) X1 / HT13G-M (SX1255 pin-compatible footprint) |
| Band path | SDR-repeater Design C sheets under `hardware/rf-path/` (PE42820 U205–U208, dual GRF5604, VHF LPF, LFCN-490+) |
| RF / PA monitor | TI MSPM0L1304 (shared circuit with SDR-repeater; replaces ADS1118) |
| Wi-Fi / Bluetooth | Murata Type 2EL (LBES5PL2EL, NXP IW612) |

USDHC2 (SDIO to U15) must stay at 3.3 V I/O: in the device tree, keep the SDIO bus at 3.3 V and do not allow 1.8 V signalling (U15 SD_VIO = +3V3).

Codec reset moved off the 1.8 V SD3 bank: hardware uses SoM pin 124 (`GPIO2_IO5`, 3.3 V). When updating the device tree, change the codec reset GPIO from `GPIO3_IO24` to `GPIO2_IO5`.

Bluetooth PCM path (issue #1): HFP/HSP SCO voice is planned to share SAI3 with the audio codec (U10) in TDM. No spare SAI is free (SAI1 = Heimdall I/Q, SAI3 = codec, SAI2 conflicts with ENET2/keyboard). Wiring is planned in the schematic via level translators U17/U18; acceptance criteria are unchanged.
- A2DP and LE Audio are not affected: their audio travels over the HCI UART (LPUART5).
- Check 4 (I/O voltage) is resolved with level translation: SN74AXC4T774 (U17, 3.3 V to 1.8 V) for SAI3 BCLK, FS and TX_DATA0 to U15 PCM_CLK / PCM_SYNC / PCM_DIN; SN74LV1T32 OR gate (U18, accepts 1.8 V inputs at 3.3 V VCC) merges U10 DOUT and U15 PCM_DOUT onto the single SAI3_RX_DATA0 line. Both DOUTs have 4.7 kOhm pull-downs and must be tri-stated outside their TDM slot. Option (b) (second SAI3 RX lane) is not needed; the OR gate replaces it.
- Codec fix: U10 IOVDD is moved from +1V8 to +3V3 to match SAI3 (3.3 V per CompuLab MCM-iMX93 Reference Guide, Table 12). DVDD stays on +1V8. LinHT Rev D has U10 IOVDD on 1.8 V with SAI3 at 3.3 V; the same mismatch is inherited from upstream.
- Check 1 (shared frame rate) remains open: during a Bluetooth call SAI3 runs at 8 or 16 kHz for both codec and U15; verify no clicks or dropouts when switching.
- HFP/HSP voice (SCO) fallback if TDM acceptance fails: SCO over HCI if the NXP IW612 firmware/driver supports it; otherwise leave HFP unsupported.

The chassis is sized for commercial screen/keypad parts (not Retevis C62 donors) and for the dual-band RF switching path that does not fit on the LinHT board. Open items (SoC mapping for BT UART/PCM and `WL_PD_N`, dual-PA match) are listed in the spec section 9.

## RF / PA monitor (MSPM0L1304)

A TI **MSPM0L1304** is planned as the RF/PA monitor, identical in this handheld and the [SDR-repeater](https://github.com/Supermagnum/SDR-repeater) module (same circuit, firmware and register map).

- It reads forward and reverse power (Schottky detectors on the **RDC-20-52** coupler outputs `Forward_vswr` / `Reverse_vswr`) and the UHF and VHF PA temperatures (NTC thermistors), as in the repeater sheet `swr-volts.kicad_sch` (handheld sheet today: `hardware/rf-path/swr-adc.kicad_sch`, still showing the ADS1118 to be replaced).
- Its comparator (32 ns, threshold from the internal 8-bit DAC) trips on high reverse power and disables the **GRF5604** PAs via `VSHDN` in hardware, independent of the SoC.
- Host interface: SPI plus an `ALERT` line (**i.MX 93** in this handheld, FPGA in the repeater).

These pad values keep the detector diode below its 4 V reverse rating at full power, give about 1.4 V DC at the ADC, and keep the input matched to the coupler's 50 Ω:

| Board / max power | R18 / R19 (series) | R20 / R21 (shunt) | Detector peak voltage | DC to ADC | Diode reverse voltage | Size (R18/R19) |
|---|---|---|---|---|---|---|
| Handheld, 5 W | 20 Ω | 30 Ω | 1.59 V | ~1.4 V | ~3.0 V | 0603 |
| Repeater, 10 W | 27 Ω | 22 Ω | 1.60 V | ~1.4 V | ~3.0 V | 0805 |
| Repeater, 20 W | 36 Ω | 15 Ω | 1.56 V | ~1.4 V | ~3.0 V | 1206 |

It replaces the **ADS1118** used in the repeater's `swr-volts` sheet.

## Repository layout

```
.
├── LinHT-VHF-UHF-handheld-spec.md   Platform and enclosure specification
├── README.md
├── docs/rf-from-sdr-repeater/       Dual-band RF docs and datasheets (from SDR-repeater)
├── backups/                         Local schematic/PCB backups (gitignored)
└── hardware/                        KiCad 9/10 project
    ├── vhf-uhf-handheld.kicad_pro
    ├── vhf-uhf-handheld.kicad_sch   Root schematic (hierarchical sheets)
    ├── vhf-uhf-handheld.kicad_pcb   Present but not routed yet
    ├── rf.kicad_sch                 RF / Heimdall / band path
    ├── wifi-bt.kicad_sch            Murata 2EL
    ├── schematics/                  Exported PDF schematics
    │   ├── vhf-uhf-handheld.pdf
    │   ├── vhf-uhf-handheld_bw.pdf
    │   └── side-pcb.pdf
    ├── side-pcb/                    Side-button PCB project
    └── parts/                       Custom symbols and footprints
```

Open `hardware/vhf-uhf-handheld.kicad_pro` in KiCad. Exported schematics live under `hardware/schematics/` (regenerate with the project Makefile or KiCad Plot when sheets change). Local helpers under `hardware/scripts/` and anything in `backups/` are gitignored.

RF path notes, switch/filter write-ups and part datasheets copied from the SDR-repeater project are in [docs/rf-from-sdr-repeater/](docs/rf-from-sdr-repeater/).

## Relation to LinHT

Software, boot images, and much of the carrier design come from [LinHT-hw](https://github.com/M17-Project/LinHT-hw) and the M17 LinHT software stack. LinHT revisions are UHF-only (SX1255). This project targets VHF+UHF in a new enclosure rather than a C62 donor case.

Modes intended to keep (from LinHT software): FM, AM (RX), SSB, M17, TETRA, CARI, experimental FART / QAM demos.

## License

Hardware design files under `hardware/` remain under **Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International** (CC BY-NC-SA 4.0), as in the upstream LinHT-hw project. See `hardware/LICENSE.txt`.
