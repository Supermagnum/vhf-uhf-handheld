# VHF/UHF handheld

Open hardware for a dual-band VHF/UHF Linux SDR handheld, derived from the LinHT (M17) platform. Goal: keep the CompuLab MCM-iMX93 software stack and move into a sealed aluminium enclosure with a VHF-capable RF path, Grayhill sealed keypad, and on-board Wi-Fi/Bluetooth.

This repository is early schematic and enclosure work. It is not a finished product and is not certified for transmission. Builders and operators are responsible for local regulations.

## Status

Draft platform and enclosure specification; KiCad project renamed from LinHT-hw and adjusted for the new board outline and schematic-only dual-band / Wi-Fi changes.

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
| RFIC direction | Heimdall X1 / HT13G-M (SX1255 pin-compatible footprint) |
| Band path | SDR-repeater Design C sheets under `hardware/rf-path/` (PE42820 U205–U208, dual GRF5604, VHF LPF, LFCN-490+) |
| Wi-Fi / Bluetooth | Murata Type 2EL (LBES5PL2EL, NXP IW612) |

The chassis is sized for commercial screen/keypad parts (not Retevis C62 donors) and for the dual-band RF switching path that does not fit on the LinHT board. Open items (SoC mapping for BT UART/PCM and `WL_PD_N`, dual-PA match) are listed in the spec section 9.

## Repository layout

```
.
├── LinHT-VHF-UHF-handheld-spec.md   Platform and enclosure specification
├── README.md
├── docs/rf-from-sdr-repeater/       Dual-band RF docs and datasheets (from SDR-repeater)
└── hardware/                        KiCad 9/10 project
    ├── vhf-uhf-handheld.kicad_pro
    ├── vhf-uhf-handheld.kicad_sch   Root schematic (hierarchical sheets)
    ├── vhf-uhf-handheld.kicad_pcb
    ├── rf.kicad_sch                 RF / Heimdall / band path
    ├── wifi-bt.kicad_sch            Murata 2EL
    ├── schematics/                  Exported PDF schematics
    │   ├── vhf-uhf-handheld.pdf
    │   ├── vhf-uhf-handheld_bw.pdf
    │   └── side-pcb.pdf
    ├── side-pcb/                    Side-button PCB project
    ├── parts/                       Custom symbols and footprints
    └── scripts/                     Schematic edit helpers
```

Open `hardware/vhf-uhf-handheld.kicad_pro` in KiCad. Exported schematics live under `hardware/schematics/` (regenerate with the project Makefile or KiCad Plot when sheets change).

RF path notes, switch/filter write-ups and part datasheets copied from the SDR-repeater project are in [docs/rf-from-sdr-repeater/](docs/rf-from-sdr-repeater/).

## Relation to LinHT

Software, boot images, and much of the carrier design come from [LinHT-hw](https://github.com/M17-Project/LinHT-hw) and the M17 LinHT software stack. LinHT revisions are UHF-only (SX1255). This project targets VHF+UHF in a new enclosure rather than a C62 donor case.

Modes intended to keep (from LinHT software): FM, AM (RX), SSB, M17, TETRA, CARI, experimental FART / QAM demos.

## License

Hardware design files under `hardware/` remain under **Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International** (CC BY-NC-SA 4.0), as in the upstream LinHT-hw project. See `hardware/LICENSE.txt`.
